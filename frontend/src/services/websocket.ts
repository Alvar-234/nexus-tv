// Canal en tiempo real con el backend: recibe el estado y las acciones
// que el Input Manager dirige al launcher (p. ej. desde el celular).

import type { Action, Status } from './api'

type Message = Status | { type: 'input'; action: Action }

interface Handlers {
  onStatus: (status: Status) => void
  onInput: (action: Action) => void
  onConnection: (online: boolean) => void
}

export function connectLauncherSocket(handlers: Handlers): () => void {
  let ws: WebSocket | null = null
  let retry = 0
  let stopped = false
  let timer: ReturnType<typeof setTimeout> | undefined

  const open = () => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    ws = new WebSocket(`${proto}://${location.host}/ws/launcher`)
    ws.onopen = () => {
      retry = 0
      handlers.onConnection(true)
    }
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data) as Message
      if (msg.type === 'status') handlers.onStatus(msg)
      else if (msg.type === 'input') handlers.onInput(msg.action)
    }
    ws.onclose = () => {
      handlers.onConnection(false)
      if (stopped) return
      retry = Math.min(retry + 1, 10)
      timer = setTimeout(open, retry * 1000)
    }
  }

  open()
  return () => {
    stopped = true
    clearTimeout(timer)
    ws?.close()
  }
}
