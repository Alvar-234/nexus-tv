// Traduce teclas locales a acciones normalizadas (sección 7.3).

import type { Action } from '../../services/api'

const KEYMAP: Record<string, Action> = {
  ArrowUp: 'up',
  ArrowDown: 'down',
  ArrowLeft: 'left',
  ArrowRight: 'right',
  Enter: 'select',
  Escape: 'back',
  Backspace: 'back',
  ' ': 'play_pause',
  '+': 'vol_up',
  '-': 'vol_down',
}

export function listenKeyboard(onAction: (action: Action) => void): () => void {
  const handler = (e: KeyboardEvent) => {
    const target = e.target as HTMLElement
    if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') return
    const action = KEYMAP[e.key]
    if (!action) return
    e.preventDefault()
    onAction(action)
  }
  window.addEventListener('keydown', handler)
  return () => window.removeEventListener('keydown', handler)
}
