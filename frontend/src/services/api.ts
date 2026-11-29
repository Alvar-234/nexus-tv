// Cliente REST del backend. El launcher corre en la misma laptop (loopback),
// así que no necesita token de sesión.

export type Action =
  | 'up' | 'down' | 'left' | 'right'
  | 'select' | 'back' | 'home'
  | 'play_pause' | 'vol_up' | 'vol_down'

export interface Application {
  id: string
  name: string
  type: 'web' | 'streaming' | 'native'
  url: string
  mode: 'app' | 'kiosk' | 'external'
  icon: string | null
  enabled: boolean
}

export interface Status {
  type: 'status'
  active_app: string | null
  player: { active: boolean; media_id: string | null }
}

export interface PairingInfo {
  pin: string
  expires_in: number
  url: string
  qr_svg: string
}

export interface PairedSession {
  id: string
  device_name: string
  created_at: number
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!res.ok) throw new Error(`${init?.method ?? 'GET'} ${path} → ${res.status}`)
  return res.json() as Promise<T>
}

export const api = {
  status: () => request<Status>('/api/status'),
  applications: () => request<Application[]>('/api/applications'),
  launch: (id: string) => request(`/api/applications/${encodeURIComponent(id)}/launch`, { method: 'POST' }),
  home: () => request('/api/system/home', { method: 'POST' }),
  startPairing: () => request<PairingInfo>('/api/pairing/start', { method: 'POST' }),
  sessions: () => request<PairedSession[]>('/api/pairing/sessions'),
  revokeSession: (id: string) => request(`/api/pairing/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' }),
}
