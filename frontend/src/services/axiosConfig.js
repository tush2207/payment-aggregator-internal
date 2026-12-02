import axios from 'axios';
import { getCookie, removeCookie } from '&src/utils/cookies';
import { encryptPayload, decryptPayload } from '&src/utils/crypto';

/**
 * Checks whether E2E AES-256-GCM payload encryption is enabled via environment variables.
 * Active consistently across UAT and PROD whenever VITE_E2E_ENCRYPTION_ENABLED="true"
 * and a valid VITE_ENCRYPTION_KEY is supplied.
 */
const ENCRYPTION_FLAG = String(import.meta.env.VITE_E2E_ENCRYPTION_ENABLED || '').trim().toLowerCase();
const HAS_ENCRYPTION_KEY = Boolean(String(import.meta.env.VITE_ENCRYPTION_KEY || '').trim());

export const IS_CRYPTO_ENABLED =
  ['true', '1', 'yes', 'on'].includes(ENCRYPTION_FLAG) && HAS_ENCRYPTION_KEY;

if (['true', '1', 'yes', 'on'].includes(ENCRYPTION_FLAG) && !HAS_ENCRYPTION_KEY) {
  console.error('[CRYPTO INTERCEPTOR] VITE_E2E_ENCRYPTION_ENABLED is true but VITE_ENCRYPTION_KEY is missing.');
}

/**
 * Transparently decrypts encrypted API response bodies returned by EndToEndCryptoMiddleware.
 * Supports minimal `{ data, status }` ciphertext envelopes (standard) as well as legacy `{ encrypted_data }`.
 *
 * @param {import('axios').AxiosResponse} resObj - Axios response or error.response object.
 * @returns {Promise<import('axios').AxiosResponse>} Same response object with `resObj.data` replaced by decrypted JSON.
 */
const decryptResponseEnvelope = async (resObj) => {
  const d = resObj?.data;
  if (!d || typeof d !== 'object') return resObj;

  // Backend attaches X-Encrypted-Payload: true header (exposed via CORS) on encrypted responses
  const headerFlag =
    String(resObj?.headers?.['x-encrypted-payload'] || '').toLowerCase() === 'true';
  // Fallback structural check for minimal `{ data: "<ciphertext>", status: <http_code> }` envelopes
  const isMinimalEnvelope =
    typeof d.data === 'string' &&
    typeof d.status === 'number' &&
    Object.keys(d).every((k) => k === 'data' || k === 'status');

  const cipherStr =
    typeof d.encrypted_data === 'string'
      ? d.encrypted_data
      : headerFlag || isMinimalEnvelope
      ? d.data
      : null;

  if (typeof cipherStr === 'string' && cipherStr.length >= 28) {
    resObj.data = await decryptPayload(cipherStr);
  }
  return resObj;
};

// ── In-Flight Request Deduplication & In-Memory Response Cache ────────────────
const inFlightRequests = new Map();
const apiMemoryCache = new Map();
const DEFAULT_CACHE_TTL_MS = 4000; // 4 seconds TTL for read-only GET requests

/** Clears all cached GET responses after mutating operations or logout. */
export const clearApiCache = () => {
  apiMemoryCache.clear();
};

/**
 * Attaches the Bearer JWT token from cookies or session/local storage to outgoing requests.
 *
 * @param {import('axios').InternalAxiosRequestConfig} config - Axios request config.
 * @param {boolean} [isTokenRequired=true] - Whether to attach Authorization header.
 * @returns {import('axios').InternalAxiosRequestConfig}
 */
const setHeaders = (config, isTokenRequired = true) => {
  if (isTokenRequired) {
    const token =
      getCookie('accessToken') ||
      (typeof window !== 'undefined'
        ? sessionStorage.getItem('accessToken') || localStorage.getItem('accessToken')
        : null);
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
  }
  return config;
};

// Singleton Base API Instance shared across all portal services
const defaultBaseURL = import.meta.env.VITE_BASE_API_URL || 'http://localhost:8000/api';
export const baseApi = axios.create({
  baseURL: defaultBaseURL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
  withCredentials: false,
});

/**
 * Outgoing Request Interceptor:
 * 1. Attaches JWT Bearer token.
 * 2. Signals `Accept-Encryption` on non-binary requests when E2E crypto is active.
 * 3. Encrypts JSON bodies into `{ data: "<ciphertext>" }` with `X-Encrypted-Payload: true`.
 */
baseApi.interceptors.request.use(
  async (config) => {
    config = setHeaders(config);
    const isBinaryResponse = config.responseType === 'blob' || config.responseType === 'arraybuffer';
    const isFormData = typeof FormData !== 'undefined' && config.data instanceof FormData;

    if (IS_CRYPTO_ENABLED && !isBinaryResponse) {
      config.headers['Accept-Encryption'] = 'aes256gcm';
    }

    if (IS_CRYPTO_ENABLED && !isFormData && config.data !== undefined && config.data !== null) {
      const alreadyEncryptedHeader =
        String(config.headers?.['X-Encrypted-Payload'] || '').toLowerCase() === 'true';

      if (!alreadyEncryptedHeader) {
        const payloadToEncrypt =
          typeof config.data === 'string' ? config.data : JSON.stringify(config.data);
        if (payloadToEncrypt && payloadToEncrypt !== 'null') {
          const ciphertext = await encryptPayload(
            typeof config.data === 'object' ? config.data : payloadToEncrypt
          );
          config.data = { data: ciphertext };
          config.headers['X-Encrypted-Payload'] = 'true';
        }
      }
    }

    return config;
  },
  (error) => {
    console.error('API Request Configuration Error:', error);
    return Promise.reject(error);
  }
);

// Response Interceptor (Transparent Decryption & Error Handling)
baseApi.interceptors.response.use(
  async (response) => {
    try {
      await decryptResponseEnvelope(response);
    } catch (err) {
      console.error('[CRYPTO INTERCEPTOR] Response payload decryption failed:', err);
      return Promise.reject(err);
    }
    return response;
  },
  async (error) => {
    if (error?.response) {
      try {
        await decryptResponseEnvelope(error.response);
      } catch (err) {
        console.error('[CRYPTO INTERCEPTOR] Error response decryption failed:', err);
      }
    }

    const status = error.response?.status;
    const isNetworkError = !error.response && error.code !== 'ECONNABORTED';

    // 401 Unauthorized -> clear token and redirect to login
    if (status === 401) {
      removeCookie('accessToken');
      removeCookie('role');
      removeCookie('username');
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }

    // 503 Service Unavailable or Network Error (Backend down)
    if (status === 503 || status === 502 || status === 504 || isNetworkError) {
      console.warn('Backend service is unreachable or returned 503/502/504:', error.message);
      if (typeof window !== 'undefined') {
        window.dispatchEvent(
          new CustomEvent('service-health-event', {
            detail: { status: 'down', error: error.message },
          })
        );
      }
    }

    return Promise.reject(error);
  }
);

// Handle API Service Errors
const apiServiceErrorHandler = (error) => {
  console.error('API Service Failed:', {
    data: error?.response?.data,
    status: error?.response?.status,
    requestUrl: error?.config?.url,
    message: error?.message,
  });
  throw error;
};

// Handle API Requests with Deduplication & SWR Caching
const handleRequest = async (method, url, payload = {}, config = {}) => {
  try {
    const isGet = method === 'get';
    const cacheKey = isGet ? `${url}_${JSON.stringify(config.params || {})}` : null;
    const now = Date.now();

    // 1. Return cached response for idempotent GET requests if within TTL
    if (isGet && !config.bypassCache && cacheKey && apiMemoryCache.has(cacheKey)) {
      const cached = apiMemoryCache.get(cacheKey);
      if (now - cached.timestamp < (config.cacheTTL || DEFAULT_CACHE_TTL_MS)) {
        return cached.data;
      }
      apiMemoryCache.delete(cacheKey);
    }

    // 2. Return in-flight promise if an identical GET is already resolving
    if (isGet && cacheKey && inFlightRequests.has(cacheKey)) {
      return await inFlightRequests.get(cacheKey);
    }

    // 3. Clear cache on mutations (POST / PUT / DELETE / PATCH)
    if (!isGet) {
      clearApiCache();
    }

    // 4. Execute HTTP Request with Deduplication Promise Tracking
    const executePromise = (async () => {
      let res;
      if (['get', 'delete'].includes(method)) {
        res = await baseApi[method](url, config);
      } else {
        res = await baseApi[method](url, payload, config);
      }

      // Store in memory cache for GETs
      if (isGet && cacheKey) {
        apiMemoryCache.set(cacheKey, {
          data: res,
          timestamp: Date.now(),
        });
      }
      return res;
    })();

    if (isGet && cacheKey) {
      inFlightRequests.set(cacheKey, executePromise);
    }

    try {
      const response = await executePromise;
      return response;
    } finally {
      if (isGet && cacheKey) {
        inFlightRequests.delete(cacheKey);
      }
    }
  } catch (error) {
    apiServiceErrorHandler(error);
  }
};

// Export HTTP Methods
export const getMethod = (url, config = {}) => handleRequest('get', url, null, config);
export const postMethod = (url, data = {}, config = {}) => handleRequest('post', url, data, config);
export const putMethod = (url, data = {}, config = {}) => handleRequest('put', url, data, config);
export const deleteMethod = (url, config = {}) => handleRequest('delete', url, null, config);
export const patchMethod = (url, data = {}, config = {}) => handleRequest('patch', url, data, config);
