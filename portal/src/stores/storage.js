export const STORAGE_KEY = 'portal_token'
export const STORAGE = sessionStorage

export function readToken() {
  try {
    return STORAGE.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

export function writeToken(token) {
  try {
    if (token) {
      STORAGE.setItem(STORAGE_KEY, token)
    } else {
      STORAGE.removeItem(STORAGE_KEY)
    }
  } catch {}
}

export function clearToken() {
  try {
    STORAGE.removeItem(STORAGE_KEY)
  } catch {}
}
