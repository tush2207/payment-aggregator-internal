import useStatusWiseAlert from "&src/components/feedback/ToastNotifications/useStatusWiseAlert";
import { APPLICATION_ROUTES_URLS } from "&src/routes/routesConfig";
import AuthServices from "&src/services/authServices";
import { setStoredItem } from "&src/utils/storage";
import { setCookies, clearAllCookie } from "&src/utils/cookies";
import { loginSchema } from "&src/utils/validationSchemas";
import { setUserRole } from "&src/store/applicationFlowSlice";
import { useFormik } from "formik";
import { useState } from "react";
import { useDispatch } from "react-redux";
import { useNavigate } from "react-router-dom";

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

export const DEV_ROLES = [
  { role: "CO", label: "CO", pfId: "145538", color: "#c0392b", title: "Central Office Administrator" },
  { role: "ZO", label: "ZO", pfId: "145539", color: "#2e7d32", title: "West Zonal Head" },
  { role: "RO", label: "RO", pfId: "145540", color: "#1565c0", title: "Mumbai South Regional Head" },
  { role: "BO", label: "BO", pfId: "145541", color: "#7b1fa2", title: "Mumbai Main Branch Officer" },
];

export const useLogin = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const { errorNotification, successNotification } = useStatusWiseAlert();
  const [isLoading, setLoading] = useState(false);
  const [devRole, setDevRole] = useState("CO");

  const formik = useFormik({
    initialValues: {
      username: IS_DEV_OR_UAT ? "145538" : "",
      password: IS_DEV_OR_UAT ? "Password123" : "",
    },
    validationSchema: loginSchema,
    onSubmit: (values) => login(values),
  });

  const handleRoleSelect = (role, pfId) => {
    setDevRole(role);
    formik.setFieldValue("username", pfId);
    if (!formik.values.password) {
      formik.setFieldValue("password", "Password123");
    }
  };

  const quickDevLogin = (targetRole = "CO") => {
    const roleDef = DEV_ROLES.find((r) => r.role === targetRole) || DEV_ROLES[0];
    handleRoleSelect(roleDef.role, roleDef.pfId);
    login({ username: roleDef.pfId, password: "Password123" }, roleDef.role);
  };

  const login = async (values = {}, roleOverride = null) => {
    setLoading(true);
    try {
      const activeRole = roleOverride || devRole || "CO";
      let cleanUsername = String(values?.username || "").trim();
      let cleanPassword = String(values?.password || "");

      if (IS_DEV_OR_UAT && !cleanUsername) {
        const defaultDef = DEV_ROLES.find((r) => r.role === activeRole) || DEV_ROLES[0];
        cleanUsername = defaultDef.pfId;
      }

      if (!IS_DEV_OR_UAT && (!cleanUsername || !cleanPassword)) {
        throw new Error("Please enter your Bank PF ID and password.");
      }

      let res;
      if (IS_DEV_OR_UAT) {
        // In DEV and UAT modes: Use DEV login API (/auth/dev-token or /api/dev-login)
        res = await AuthServices.devLogin({
          pfId: cleanUsername,
          username: cleanUsername,
          role: activeRole,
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
    setDevRole,
    handleRoleSelect,
    quickDevLogin,
    isDevOrUat: IS_DEV_OR_UAT,
  };
};

export default useLogin;
