from enum import StrEnum


class Action(StrEnum):
    """Conjunto fijo de acciones normalizadas (sección 7.1).

    Teclado, mando y celular se traducen siempre a una de estas acciones;
    el backend nunca acepta teclas arbitrarias desde un cliente.
    """

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    SELECT = "select"
    BACK = "back"
    HOME = "home"
    PLAY_PAUSE = "play_pause"
    VOL_UP = "vol_up"
    VOL_DOWN = "vol_down"
