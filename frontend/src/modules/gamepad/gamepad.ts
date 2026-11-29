// Mando de Xbox o compatible mediante la Gamepad API (dentro del launcher).
// Fuera del launcher, el backend lee el mando con Python (v0.3).

import type { Action } from '../../services/api'

// Índices del "standard mapping" de la Gamepad API.
const BUTTONS: Record<number, Action> = {
  0: 'select', // A
  1: 'back', // B
  12: 'up',
  13: 'down',
  14: 'left',
  15: 'right',
}
const VIEW = 8
const MENU = 9
const AXIS_THRESHOLD = 0.6
const REPEAT_MS = 180

export function listenGamepad(onAction: (action: Action) => void): () => void {
  const pressed = new Set<number>()
  let lastAxisAt = 0
  let frame = 0

  const poll = (now: number) => {
    for (const pad of navigator.getGamepads()) {
      if (!pad) continue

      // View + Menu = volver al inicio.
      if (pad.buttons[VIEW]?.pressed && pad.buttons[MENU]?.pressed) {
        if (!pressed.has(-1)) onAction('home')
        pressed.add(-1)
      } else {
        pressed.delete(-1)
      }

      for (const [index, action] of Object.entries(BUTTONS)) {
        const i = Number(index)
        const isDown = pad.buttons[i]?.pressed ?? false
        if (isDown && !pressed.has(i)) onAction(action)
        if (isDown) pressed.add(i)
        else pressed.delete(i)
      }

      // Stick izquierdo con repetición.
      const [x = 0, y = 0] = pad.axes
      if (now - lastAxisAt > REPEAT_MS) {
        const axisAction: Action | null =
          y < -AXIS_THRESHOLD ? 'up' : y > AXIS_THRESHOLD ? 'down'
            : x < -AXIS_THRESHOLD ? 'left' : x > AXIS_THRESHOLD ? 'right' : null
        if (axisAction) {
          onAction(axisAction)
          lastAxisAt = now
        }
      }
    }
    frame = requestAnimationFrame(poll)
  }

  frame = requestAnimationFrame(poll)
  return () => cancelAnimationFrame(frame)
}
