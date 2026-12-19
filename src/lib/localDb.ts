/**
 * Local Persistent SQLite Database Client (backed by Zenith-Mesh Node :9944).
 * Replaces unreachable remote Supabase with a real, persistent, local SQLite database
 * with salted PBKDF2 password hashing and blockchain-anchored audit events.
 */

const DB_ENDPOINTS = ['http://127.0.0.1:9944', '/zenith']

export interface LocalUserProfile {
  id: string
  email: string
  encrypted_passphrase?: string | null
  passphrase_iv?: string | null
  passphrase_salt?: string | null
  keycode?: string | null
  keyfile_minted?: boolean
  created_at?: string
  updated_at?: string
}

async function requestDb(path: string, options: RequestInit = {}): Promise<Response | null> {
  for (const base of DB_ENDPOINTS) {
    try {
      const res = await fetch(`${base}${path}`, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...(options.headers || {}),
        },
        signal: AbortSignal.timeout(2500),
      })
      if (res.ok || res.status === 401 || res.status === 404 || res.status === 400) {
        return res
      }
    } catch {
      // try next base
    }
  }
  return null
}

export async function dbUpsertProfile(payload: {
  email: string
  id?: string
  password?: string
  encrypted_passphrase?: string
  passphrase_iv?: string
  passphrase_salt?: string
  keycode?: string
  keyfile_minted?: boolean
}): Promise<LocalUserProfile | null> {
  const res = await requestDb('/api/auth/profile', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
  if (!res || !res.ok) return null
  const data = await res.json()
  return data.profile || data.user || null
}

export async function dbLogin(
  email: string,
  password: string
): Promise<{ user: LocalUserProfile | null; invalidCredentials: boolean; offline: boolean }> {
  const res = await requestDb('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  if (!res) return { user: null, invalidCredentials: false, offline: true }
  if (res.status === 401) return { user: null, invalidCredentials: true, offline: false }
  if (!res.ok) return { user: null, invalidCredentials: false, offline: true }
  const data = await res.json()
  return { user: data.user || null, invalidCredentials: false, offline: false }
}

export async function dbGetProfileById(id: string): Promise<LocalUserProfile | null> {
  const res = await requestDb(`/api/auth/profile?id=${encodeURIComponent(id)}`)
  if (!res || !res.ok) return null
  const data = await res.json()
  return data.profile || null
}

export async function dbGetProfileByEmail(email: string): Promise<LocalUserProfile | null> {
  const res = await requestDb(`/api/auth/profile?email=${encodeURIComponent(email)}`)
  if (!res || !res.ok) return null
  const data = await res.json()
  return data.profile || null
}

export async function dbRequestPasswordReset(email: string): Promise<{ token: string; expiresAt: number } | null> {
  const res = await requestDb('/api/auth/reset-request', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
  if (!res || !res.ok) return null
  const data = await res.json()
  return data.token ? { token: data.token, expiresAt: data.expiresAt } : null
}

export async function dbConfirmPasswordReset(
  email: string,
  token: string,
  newPassword: string
): Promise<{ ok: boolean; user?: LocalUserProfile; error?: string }> {
  const res = await requestDb('/api/auth/reset-confirm', {
    method: 'POST',
    body: JSON.stringify({ email, token, new_password: newPassword }),
  })
  if (!res) return { ok: false, error: 'Database offline' }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) return { ok: false, error: data.detail || 'Reset failed' }
  return { ok: true, user: data.user }
}

export async function chainVerifyIntegrity(): Promise<{
  valid: boolean
  totalBlocks: number
  errors: any[]
  tipHash?: string
  verifiedAt?: string
} | null> {
  const res = await requestDb('/ledger/verify')
  if (!res || !res.ok) return null
  return res.json()
}

export async function dbFetchForensicIncidents(): Promise<any[]> {
  const res = await requestDb('/ledger/forensic')
  if (!res || !res.ok) return []
  const data = await res.json()
  return Array.isArray(data.incidents) ? data.incidents : []
}
