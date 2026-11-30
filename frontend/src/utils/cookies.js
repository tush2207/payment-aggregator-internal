// ─────────────────────────────────────────────────────────────────────────────
// CENTRAL BANK OF INDIA — PAPG SESSION & COOKIE MANAGEMENT
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Sets one or more cookies and synchronizes with sessionStorage and localStorage.
 * @param {Object|Array} cookieData - { name: string, value: string } or array of such objects
 */
const setCookies = (cookieData) => {
  if (typeof window === 'undefined') return;
  const items = Array.isArray(cookieData) ? cookieData : [cookieData];
  items.forEach((item) => {
    if (!item || !item.name) return;
    const { name, value } = item;
    const strVal = typeof value === 'object' ? JSON.stringify(value) : String(value ?? '');

    try {
      sessionStorage.setItem(name, strVal);
    } catch (e) {
      console.warn(`[STORAGE] Could not write ${name} to sessionStorage:`, e);
    }

    try {
      localStorage.setItem(name, strVal);
    } catch (e) {
      console.warn(`[STORAGE] Could not write ${name} to localStorage:`, e);
    }

    try {
      // 7-day expiration with path=/ and SameSite=Lax
      document.cookie = `${encodeURIComponent(name)}=${encodeURIComponent(strVal)}; path=/; max-age=604800; SameSite=Lax`;
    } catch (e) {
      console.warn(`[COOKIE] Could not write ${name} to document.cookie:`, e);
    }
  });
};

const setCookie = setCookies;

/**
 * Gets a cookie/session value by name across sessionStorage, localStorage, and document.cookie.
 * @param {string} name
 * @returns {string|null}
 */
const getCookie = (name) => {
  if (typeof window === 'undefined' || !name) return null;

  try {
    const sVal = sessionStorage.getItem(name);
    if (sVal) return sVal;
  } catch {}

  try {
    const lVal = localStorage.getItem(name);
    if (lVal) return lVal;
  } catch {}

  try {
    const match = document.cookie.match(new RegExp('(^|;\\s*)' + encodeURIComponent(name) + '=([^;]*)'));
    if (match) return decodeURIComponent(match[2]);
  } catch {}

  return null;
};

/**
 * Removes a cookie across all storage layers.
 * @param {string} name
 */
const removeCookie = (name) => {
  if (typeof window === 'undefined' || !name) return;

  try {
    sessionStorage.removeItem(name);
  } catch {}

  try {
    localStorage.removeItem(name);
  } catch {}

  try {
    document.cookie = `${encodeURIComponent(name)}=; path=/; max-age=0; SameSite=Lax`;
  } catch {}
};

/**
 * Clears all auth session cookies and tokens.
 */
const clearAllCookie = () => {
  if (typeof window === 'undefined') return;

  try {
    sessionStorage.clear();
  } catch {}

  try {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('role');
    localStorage.removeItem('userDetails');
    localStorage.removeItem('userId');
    localStorage.removeItem('username');
  } catch {}

  try {
    ['accessToken', 'role', 'userDetails', 'userId', 'username'].forEach((k) => {
      document.cookie = `${encodeURIComponent(k)}=; path=/; max-age=0; SameSite=Lax`;
    });
  } catch {}
};

export {
  setCookie,
  setCookies,
  getCookie,
  removeCookie,
  clearAllCookie,
};
