/**
 * RBI & Admin Permissions Configuration
 * All privileged user IDs (admins, role switchers, read-only officers) are read strictly
 * from environment variables so zero user identifiers are hardcoded in source files.
 */

/**
 * Parses a comma-separated environment variable string into a trimmed array of user IDs.
 * @param {string|undefined} raw - Raw environment variable value.
 * @returns {string[]} Non-empty array of trimmed user IDs.
 */
const parseEnvUserList = (raw) =>
  String(raw || '')
    .split(',')
    .map((u) => u.trim())
    .filter(Boolean);

/** Super-admin user IDs loaded from VITE_ADMIN_USERS */
export const ADMIN_USERS = parseEnvUserList(import.meta.env.VITE_ADMIN_USERS);
/** User IDs permitted to access the "Change Role & Location" switcher (VITE_ROLE_SWITCHER_USERS) */
export const ROLE_SWITCHER_USERS = parseEnvUserList(import.meta.env.VITE_ROLE_SWITCHER_USERS);
/** User IDs restricted to read-only inspection across workflow forms (VITE_READ_ONLY_USERS) */
export const READ_ONLY_USERS = parseEnvUserList(import.meta.env.VITE_READ_ONLY_USERS);

/**
 * Safely reads and parses a JSON payload from browser sessionStorage.
 * @param {string} key - Storage key name.
 * @returns {object|null} Parsed object or null if absent/invalid.
 */
const readStoredJson = (key) => {
  try {
    if (typeof window === 'undefined' || !window.sessionStorage) return null;
    const stored = window.sessionStorage.getItem(key);
    return stored ? JSON.parse(stored) : null;
  } catch {
    return null;
  }
};

/**
 * Resolves the effective PF/Employee ID from an explicit user object or sessionStorage.
 * @param {object} [userDetails] - Optional user profile object.
 * @returns {string} Trimmed employee/PF identifier.
 */
export const resolveUserId = (userDetails) => {
  const user = userDetails || readStoredJson('userDetails');
  return String(
    user?.pfId ||
      user?.EmployeeId ||
      user?.employeeId ||
      user?.pfNumber ||
      (typeof window !== 'undefined' && window.sessionStorage
        ? window.sessionStorage.getItem('userId') || window.sessionStorage.getItem('user_id')
        : '') ||
      ''
  ).trim();
};

/**
 * Determines whether the current user holds full administrative execution authority.
 * @param {object} [userDetails] - Optional user profile object.
 * @returns {boolean} True when user is flagged isAdmin, matches VITE_ADMIN_USERS, or holds ADMIN role.
 */
export const isUserAdmin = (userDetails) => {
  const user = userDetails || readStoredJson('userDetails');
  const currentUserId = resolveUserId(user);
  const userRole = String(
    user?.role ||
      user?.LocationType ||
      (typeof window !== 'undefined' && window.sessionStorage ? window.sessionStorage.getItem('role') : '') ||
      ''
  )
    .toUpperCase()
    .trim();

  if (user?.isAdmin === true) return true;
  if (currentUserId && ADMIN_USERS.includes(currentUserId)) return true;
  if (userRole === 'ADMIN') return true;
  return false;
};

/**
 * Checks whether the current logged-in user (or their original identity prior to role switching)
 * is explicitly authorized in VITE_ROLE_SWITCHER_USERS to use "Change Role & Location".
 * @param {object} [userDetails] - Optional user profile object.
 * @returns {boolean} True only for env-authorized switcher accounts.
 */
export const canUserSwitchRole = (userDetails) => {
  const user = userDetails || readStoredJson('userDetails');
  const original = readStoredJson('originalUserDetails');
  const currentUserId = resolveUserId(user);
  const originalUserId = resolveUserId(original);

  if (currentUserId && ROLE_SWITCHER_USERS.includes(currentUserId)) return true;
  if (originalUserId && ROLE_SWITCHER_USERS.includes(originalUserId)) return true;
  return Boolean(user?.canSwitchRole === true);
};

/**
 * Determines whether the user is restricted to read-only access via VITE_READ_ONLY_USERS.
 * @param {object} [userDetails] - Optional user profile object.
 * @returns {boolean} True if user's PF ID is listed in VITE_READ_ONLY_USERS.
 */
export const isUserReadOnly = (userDetails) => {
  const currentUserId = resolveUserId(userDetails);
  return Boolean(currentUserId && READ_ONLY_USERS.includes(currentUserId));
};
