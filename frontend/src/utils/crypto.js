/**
 * Central Bank of India - Payment Aggregator & RFQ Portal (Admin Frontend)
 * Client-Side Payload Encryption & Decryption Helper (AES-256-GCM / Web Crypto API)
 */

/**
 * Cipher prefix used when storing field-level values or optional prefixed ciphertexts.
 */
export const CIPHER_PREFIX = "enc:aes256gcm:";

/**
 * Resolves the standard Web Crypto API instance across browser and Node/Vitest environments.
 * @returns {Crypto} Browser or global Web Crypto object with subtle crypto support.
 */
const getCryptoApi = () => {
  const api = typeof globalThis !== "undefined" ? globalThis.crypto : undefined;
  if (!api || !api.subtle) {
    throw new Error("Web Crypto API (AES-GCM) is unavailable in this environment.");
  }
  return api;
};

/**
 * Derives a non-extractable 256-bit AES-GCM CryptoKey from the environment secret
 * using SHA-256 hashing so frontend key derivation matches backend Python key derivation.
 *
 * @param {string|null} secretPassphrase - Optional override passphrase; defaults to VITE_ENCRYPTION_KEY.
 * @returns {Promise<CryptoKey>} Imported Web Crypto key usable for encrypt/decrypt.
 */
async function deriveKey(secretPassphrase) {
  const configuredKey = String(secretPassphrase || import.meta.env.VITE_ENCRYPTION_KEY || "").trim();
  if (!configuredKey) {
    throw new Error("VITE_ENCRYPTION_KEY is not configured in environment.");
  }
  const cryptoApi = getCryptoApi();
  const encoder = new TextEncoder();
  const rawKeyData = encoder.encode(configuredKey);
  // Stretch arbitrary-length secret string to exact 32-byte (256-bit) digest
  const hash = await cryptoApi.subtle.digest("SHA-256", rawKeyData);
  return cryptoApi.subtle.importKey(
    "raw",
    hash,
    { name: "AES-GCM" },
    false,
    ["encrypt", "decrypt"]
  );
}

/**
 * Encrypts a JSON object or primitive string using AES-256-GCM authenticated encryption.
 * Generates a fresh 12-byte cryptographic nonce/IV per call and packs:
 * [12-byte IV | ciphertext | 16-byte GCM auth tag] -> Base64 string.
 *
 * @param {object|string} data - Plaintext object or string payload.
 * @param {string|null} [secretPassphrase=null] - Optional custom passphrase.
 * @param {boolean} [includePrefix=false] - Whether to prepend CIPHER_PREFIX on the encoded string.
 * @returns {Promise<string>} Base64-encoded ciphertext payload.
 */
export async function encryptPayload(data, secretPassphrase = null, includePrefix = false) {
  const plaintext = typeof data === "object" ? JSON.stringify(data) : String(data);
  const key = await deriveKey(secretPassphrase);
  const cryptoApi = getCryptoApi();

  // NIST SP 800-38D recommends a unique 96-bit (12-byte) IV per AES-GCM operation
  const iv = cryptoApi.getRandomValues(new Uint8Array(12));
  const encoder = new TextEncoder();
  const encodedData = encoder.encode(plaintext);

  const encryptedBuffer = await cryptoApi.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    encodedData
  );

  // Concatenate IV + Ciphertext+Tag into a single contiguous byte buffer
  const combined = new Uint8Array(iv.length + encryptedBuffer.byteLength);
  combined.set(iv, 0);
  combined.set(new Uint8Array(encryptedBuffer), iv.length);

  // Convert byte array via loop instead of argument spread to handle large JSON payloads safely
  let binary = "";
  for (let i = 0; i < combined.byteLength; i++) {
    binary += String.fromCharCode(combined[i]);
  }
  const encoded = btoa(binary);
  return includePrefix ? `${CIPHER_PREFIX}${encoded}` : encoded;
}

/**
 * Decrypts a Base64-encoded AES-256-GCM payload (with or without CIPHER_PREFIX),
 * verifies the 128-bit GCM authentication tag, and parses JSON if applicable.
 *
 * @param {string} ciphertextWithPrefix - Encrypted Base64 string received from the API.
 * @param {string|null} [secretPassphrase=null] - Optional custom passphrase.
 * @returns {Promise<any>} Parsed JSON object/array, or decoded plaintext string if non-JSON.
 */
export async function decryptPayload(ciphertextWithPrefix, secretPassphrase = null) {
  if (!ciphertextWithPrefix || typeof ciphertextWithPrefix !== "string") {
    return ciphertextWithPrefix;
  }

  let rawB64 = ciphertextWithPrefix;
  if (rawB64.startsWith(CIPHER_PREFIX)) {
    rawB64 = rawB64.slice(CIPHER_PREFIX.length);
  }

  const binary = atob(rawB64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }

  // Minimum valid AES-GCM packet length: 12 bytes (IV) + 16 bytes (Auth Tag)
  if (bytes.length < 28) {
    throw new Error("Ciphertext too short to contain valid IV and GCM tag.");
  }

  const iv = bytes.slice(0, 12);
  const ciphertextAndTag = bytes.slice(12);
  const key = await deriveKey(secretPassphrase);
  const cryptoApi = getCryptoApi();

  const decryptedBuffer = await cryptoApi.subtle.decrypt(
    { name: "AES-GCM", iv },
    key,
    ciphertextAndTag
  );

  const decoder = new TextDecoder();
  const plaintext = decoder.decode(decryptedBuffer);

  try {
    return JSON.parse(plaintext);
  } catch {
    return plaintext;
  }
}
