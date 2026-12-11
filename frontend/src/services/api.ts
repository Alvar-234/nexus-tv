// Cliente REST del backend. El launcher corre en la misma laptop (loopback) y
// comparte origen con la API, así que no necesita token (sección 12).

export type Action =
  | 'up' | 'down' | 'left' | 'right'
  | 'select' | 'back' | 'home'
  | 'play_pause' | 'vol_up' | 'vol_down'

/** Lo que el backend publica de cada app: nunca su URL. */
export interface Application {
  id: string
  name: string
  type: 'web' | 'streaming' | 'music' | 'native'
  color: string | null
}

export interface Volume {
  level: number
  muted: boolean
  device: string
}

export interface Status {
  type: 'status'
  active_app: string | null
  open_apps: string[]
  volume: Volume | null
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

const post = <T = unknown>(path: string, body?: unknown) =>
  request<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) })

export const api = {
  status: () => request<Status>('/api/status'),
  applications: () => request<Application[]>('/api/applications'),
  launch: (id: string) => post(`/api/applications/${encodeURIComponent(id)}/launch`),
  close: (id: string) => post(`/api/applications/${encodeURIComponent(id)}/close`),
  home: () => post('/api/system/home'),
  input: (action: Action) => post('/api/input', { action }),
  volume: (body: { level?: number; delta?: number; muted?: boolean }) => post<Volume>('/api/system/volume', body),
  startPairing: () => post<PairingInfo>('/api/pairing/start'),
  sessions: () => request<PairedSession[]>('/api/pairing/sessions'),
  revokeSession: (id: string) => request(`/api/pairing/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' }),
}
