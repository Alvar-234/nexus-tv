// Gestor de foco espacial (sección 9).
//
// Los elementos navegables llevan el atributo `data-focusable`; las filas,
// `data-row="<id>"`. Con cada flecha se busca el vecino más cercano en esa
// dirección y, al cambiar de fila, se recupera la última posición de la fila.

export type Direction = 'up' | 'down' | 'left' | 'right'

const lastInRow = new Map<string, HTMLElement>()
let current: HTMLElement | null = null

function focusables(): HTMLElement[] {
  return Array.from(document.querySelectorAll<HTMLElement>('[data-focusable]')).filter(
    (el) => !el.hasAttribute('disabled') && el.offsetParent !== null,
  )
}

function rowOf(el: HTMLElement): string | undefined {
  return el.closest<HTMLElement>('[data-row]')?.dataset.row
}

function center(r: DOMRect) {
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 }
}

export function focusElement(el: HTMLElement | null | undefined): void {
  if (!el) return
  current = el
  el.focus({ preventScroll: true })
  el.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'smooth' })
  const row = rowOf(el)
  if (row) lastInRow.set(row, el)
}

/** Enfoca el primer elemento navegable (o el último recordado de una fila). */
export function focusFirst(row?: string): void {
  const remembered = row ? lastInRow.get(row) : undefined
  if (remembered && document.contains(remembered)) return focusElement(remembered)
  const items = focusables()
  focusElement(row ? items.find((el) => rowOf(el) === row) ?? items[0] : items[0])
}

export function move(dir: Direction): void {
  if (!current || !document.contains(current)) {
    focusFirst()
    return
  }

  const from = center(current.getBoundingClientRect())
  const vertical = dir === 'up' || dir === 'down'
  let best: HTMLElement | null = null
  let bestScore = Infinity

  for (const el of focusables()) {
    if (el === current) continue
    const to = center(el.getBoundingClientRect())
    const dx = to.x - from.x
    const dy = to.y - from.y
    const primary = vertical ? (dir === 'down' ? dy : -dy) : dir === 'right' ? dx : -dx
    if (primary <= 1) continue // no está en esa dirección
    const secondary = Math.abs(vertical ? dx : dy)
    const score = primary + secondary * 2
    if (score < bestScore) {
      bestScore = score
      best = el
    }
  }

  if (!best) return

  // Al cambiar de fila se vuelve a la última tarjeta visitada en esa fila.
  const targetRow = rowOf(best)
  if (vertical && targetRow && targetRow !== rowOf(current)) {
    const remembered = lastInRow.get(targetRow)
    if (remembered && document.contains(remembered)) best = remembered
  }
  focusElement(best)
}

export function activate(): void {
  current?.click()
}

/** Sincroniza el estado cuando el foco cambia por otros medios (clic, tab). */
document.addEventListener('focusin', (e) => {
  const el = e.target as HTMLElement
  if (el?.hasAttribute?.('data-focusable')) {
    current = el
    const row = rowOf(el)
    if (row) lastInRow.set(row, el)
  }
})
