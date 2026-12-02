import useStatusWiseAlert from "&src/components/feedback/ToastNotifications/useStatusWiseAlert";
import { APPLICATION_ROUTES_URLS } from "&src/routes/routesConfig";
import AuthServices from "&src/services/authServices";
import { setStoredItem } from "&src/utils/storage";
import { setCookies, clearAllCookie } from "&src/utils/cookies";
import { getLoginSchema } from "&src/utils/validationSchemas";
import { setUserRole } from "&src/store/applicationFlowSlice";
import { useFormik } from "formik";
import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { useNavigate } from "react-router-dom";

/**
 * Evaluates whether the application runs in UAT or local DEV mode based strictly on environment config.
 * PROD mode forces full Active Directory / DB credential login while UAT allows JSON quick-role login.
 */
export const IS_DEV_OR_UAT = (() => {
  const mode = String(import.meta.env.VITE_MODE || '').trim().toUpperCase();
  if (mode === 'PROD' || mode === 'PRODUCTION') return false;
  if (mode === 'DEV' || mode === 'DEVELOPMENT' || mode === 'UAT') return true;

  const devMode = String(import.meta.env.VITE_DEV_MODE ?? '').trim().toLowerCase();
  if (devMode === 'false' || devMode === '0' || devMode === 'off' || devMode === 'no') {
    return false;
  }
  if (devMode === 'true' || devMode === '1' || devMode === 'on' || devMode === 'yes') {
    return true;
  }

  return Boolean(import.meta.env.DEV);
})();

/**
 * Encapsulates authentication state, UAT role loading, Formik validation,
 * and session persistence across cookies, localStorage, sessionStorage, and Redux.
 */
export const useLogin = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const { errorNotification, successNotification } = useStatusWiseAlert();
  const [isLoading, setLoading] = useState(false);
  const [uatRoles, setUatRoles] = useState([]);
  const [devRole, setDevRole] = useState("");

  // Fetch non-sensitive UAT role presets from backend uat_users.json when UAT/DEV mode is active
  useEffect(() => {
    if (!IS_DEV_OR_UAT) return;
    let active = true;
    AuthServices.getUatRoles()
      .then((res) => {
        if (!active) return;
        const payload = res?.data || res;
        const roles = payload?.enabled && Array.isArray(payload?.roles) ? payload.roles : [];
        setUatRoles(roles);
        if (roles.length > 0) {
          setDevRole((prev) => prev || roles[0].role);
        }
      })
      .catch(() => {
        if (active) setUatRoles([]);
      });
    return () => {
      active = false;
    };
  }, []);

  const formik = useFormik({
    initialValues: {
      username: "",
      password: "",
    },
    validationSchema: getLoginSchema(IS_DEV_OR_UAT),
    onSubmit: (values) => login(values),
  });

  /**
   * Selects a UAT quick-role button and populates the PF ID input field.
   * @param {string} role - Bank office role code (CO/ZO/RO/BO).
   * @param {string} pfId - PF ID mapped in backend uat_users.json.
   */
  const handleRoleSelect = (role, pfId) => {
    setDevRole(role);
    formik.setFieldValue("username", pfId || "");
  };

  /**
   * Triggers immediate login for a selected UAT role pill.
   * @param {string} targetRole - Target role code to sign in with.
   */
  const quickDevLogin = (targetRole) => {
    const roleDef = uatRoles.find((r) => r.role === targetRole) || uatRoles[0];
    if (!roleDef) return;
    handleRoleSelect(roleDef.role, roleDef.pfId);
    login({ username: roleDef.pfId, password: "" }, roleDef.role);
  };

  /**
   * Authenticates the user against either the UAT role endpoint or the PROD LDAP/DB endpoint
   * (with all payloads automatically encrypted via axiosConfig), then initializes session state.
   */
  const login = async (values = {}, roleOverride = null) => {
    setLoading(true);
    try {
      let cleanUsername = String(values?.username || "").trim();
      let cleanPassword = String(values?.password || "");

      const matchedQuickRole = uatRoles.find((r) => String(r.pfId).trim() === cleanUsername);
      const activeRole = roleOverride || (matchedQuickRole ? matchedQuickRole.role : "");

      if (IS_DEV_OR_UAT && !cleanUsername && uatRoles.length > 0) {
        const matched = uatRoles.find((r) => r.role === (devRole || "")) || uatRoles[0];
        cleanUsername = String(matched?.pfId || "").trim();
      }

      if (!cleanUsername) {
        throw new Error("Please enter your Bank PF ID.");
      }

      if (!IS_DEV_OR_UAT && !cleanPassword) {
        throw new Error("Please enter your Bank PF ID and password.");
      }

      let res;
      if (IS_DEV_OR_UAT) {
        // In DEV and UAT modes: Use UAT/DEV login API backed by uat_users.json
        res = await AuthServices.devLogin({
          pfId: cleanUsername,
          username: cleanUsername,
          ...(activeRole ? { role: activeRole } : {}),
        });
      } else {
        // In PROD mode: Standard authentic login API (/api/auth/login)
        const payload = {
          username: cleanUsername,
          password: cleanPassword,
        };
        res = await AuthServices.login(payload);
      }

      const resBody = res?.data || res;
      if (resBody?.status === "error" || resBody?.statusCode >= 400) {
        throw new Error(resBody?.message || "Invalid credentials.");
      }

      const resData = resBody?.data || resBody;
      const token = resData?.access_token || resData?.token || resBody?.access_token;
      const employeeDetails =
        resData?.employeeDetails ||
        resData?.user ||
        resBody?.employeeDetails ||
        resBody?.user;

      if (!token) {
        throw new Error(resBody?.message || "Authentication succeeded but no security token received.");
      }

      if (!employeeDetails) {
        throw new Error("Employee record could not be retrieved from the directory.");
      }

      const role =
        employeeDetails?.role ||
        activeRole ||
        (employeeDetails?.locationType === "DO" ? "CO" : employeeDetails?.locationType) ||
        "CO";

      const userDetails = {
        ...employeeDetails,
        role,
      };

      // Persist authentic database profile across all storage layers
      setCookies([
        { name: "accessToken", value: token },
        { name: "role", value: role },
        { name: "userId", value: userDetails?.pfId || userDetails?.employeeId || cleanUsername },
        { name: "username", value: cleanUsername },
      ]);

      setStoredItem("accessToken", token);
      setStoredItem("userDetails", userDetails);
      setStoredItem("role", role);
      setStoredItem("userId", userDetails?.pfId || userDetails?.employeeId || cleanUsername);

      sessionStorage.setItem("accessToken", token);
      sessionStorage.setItem("userDetails", JSON.stringify(userDetails));
      sessionStorage.setItem("originalUserDetails", JSON.stringify(userDetails));
      sessionStorage.setItem("role", role);
      sessionStorage.setItem("userId", userDetails?.pfId || userDetails?.employeeId || cleanUsername);

      try {
        dispatch(setUserRole(role));
      } catch (e) {
        console.warn("Could not dispatch setUserRole:", e);
      }

      window.dispatchEvent(new Event("user-session-changed"));

      const greetingName = userDetails.employeeName || userDetails.Name || "Officer";
      successNotification(`Welcome, ${greetingName} (${role})! Login successful.`);

      // Immediate SPA navigation with seamless fallback
      navigate(APPLICATION_ROUTES_URLS.DASHBOARD, { replace: true });
      setTimeout(() => {
        if (window.location.pathname === '/login' || window.location.pathname === '/') {
          window.location.href = APPLICATION_ROUTES_URLS.DASHBOARD;
        }
      }, 120);
    } catch (err) {
      console.error("Login error:", err);
      const msg =
        err?.response?.data?.detail?.message ||
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        err?.message ||
        "Login failed, please check your credentials.";
      errorNotification(msg);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    clearAllCookie();
    sessionStorage.clear();
    localStorage.removeItem("accessToken");
    localStorage.removeItem("userDetails");
    localStorage.removeItem("role");
    localStorage.removeItem("userId");
    window.dispatchEvent(new Event("user-session-changed"));
    window.location.href = APPLICATION_ROUTES_URLS.LOGIN;
  };

  return {
    login,
    logout,
    isLoading,
    formik,
    devRole,
    uatRoles,
    setDevRole,
    handleRoleSelect,
    quickDevLogin,
    isDevOrUat: IS_DEV_OR_UAT,
  };
};

export default useLogin;
