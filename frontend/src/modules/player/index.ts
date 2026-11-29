// Control del reproductor desde el launcher (v0.4).
// La reproducción ocurre en MPV, controlado por el backend; aquí solo se
// envían órdenes por ID de medio, nunca rutas de archivo.

async function post(path: string, body?: unknown): Promise<void> {
  await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })
}

export const player = {
  play: (mediaId: string) => post('/api/player/play', { media_id: mediaId }),
  pause: () => post('/api/player/pause'),
  stop: () => post('/api/player/stop'),
  seek: (seconds: number) => post('/api/player/seek', { seconds, relative: true }),
  volume: (delta: number) => post('/api/player/volume', { delta }),
}
