import ApiUrls from '&src/services/apiUrls';
import { getMethod, postMethod } from '&src/services/axiosConfig';

const AuthServices = {
  // ── Load UAT Role Selector from JSON-backed API (UAT/DEV only) ────────────
  getUatRoles: async (config) => {
    try {
      return await getMethod(ApiUrls.UAT_ROLES, { bypassCache: true, ...config });
    } catch (error) {
      console.error(`Error in ${ApiUrls.UAT_ROLES}:`, error);
      throw error;
    }
  },

  // ── Single UAT/DEV Login API (/auth/dev-token) ─────────────────────────────
  devLogin: async (data = {}, config) => {
    try {
      const pfId = data.pfId || data.username || '';
      const role = data.role || '';
      const params = new URLSearchParams();
      if (pfId) params.append('pfId', pfId);
      if (role) params.append('role', role);
      return await getMethod(`/auth/dev-token?${params.toString()}`, config);
    } catch (error) {
      console.error(`Error in /auth/dev-token:`, error);
      throw error;
    }
  },

  // ── Standard LDAP / PROD Login API ──────────────────────────────────────────
  login: async (data, config) => {
    try {
      if (data && typeof data === 'object' && ('data' in data || 'username' in data)) {
        return await postMethod(ApiUrls.LOGIN, data, config);
      }
      const formData = new URLSearchParams();
      Object.keys(data).forEach(key => formData.append(key, data[key]));
      const headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
      };
      return await postMethod(ApiUrls.LOGIN, formData, { ...config, headers });
    } catch (error) {
      console.error(`Error in ${ApiUrls.LOGIN}:`, error);
      throw error;
    }
  },

  // ── Get User Details ────────────────────────────────────────────────────────
  userDetails: async (userId, config) => {
    try {
      return await getMethod(ApiUrls.GET_USER_DETAILS(userId), config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.GET_USER_DETAILS}:`, error);
      throw error;
    }
  },
};

export default AuthServices;
