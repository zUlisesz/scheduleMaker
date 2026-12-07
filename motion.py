"""
motion.py — Comportamiento de animación SIN ESTILO para Flet 1.1.3 declarativo.

Cópialo junto al código de la app (`import motion as mo`). No contiene colores,
radios, sombras ni tipografías: solo tiempos, curvas, hooks y envoltorios que
añaden movimiento a cualquier control que les pases. El aspecto lo pone tu
componente; este módulo solo decide CUÁNDO y CÓMO se mueve.

    import motion as mo

    mo.anim(mo.Dur.BASE, mo.Curve.ENTER)        # -> ft.Animation
    shown = mo.use_mounted(delay=0.1)           # False al montar, True después
    hovered, on_hover = mo.use_hover()          # estado de hover listo para on_hover
    mo.Enter(tarjeta, delay=mo.stagger_delay(i))
    mo.Presence(visible, panel)                 # anima la salida antes de desmontar

Requisitos: flet==1.1.3 con `@ft.component` + hooks.
"""

from __future__ import annotations

import asyncio
import math

import flet as ft

__all__ = [
    "use_interaction",
    "Curve", "Dur", "anim", "ms", "set_speed", "reduced", "stagger_ms", "stagger_delay",
    "is_hover", "use_mounted", "use_hover", "use_press", "use_interval", "use_presence",
    "use_sequence", "use_shake", "use_count_up",
    "Enter", "Presence", "Swap", "Digits", "FlipCard", "Pulse",
]

# =========================================================================== #
# Tiempos y curvas
# =========================================================================== #
_C = ft.AnimationCurve


class Curve:
    """Curvas con intención. Elige por QUÉ se mueve algo, no por cómo se llama la curva."""

    ENTER = _C.EASE_OUT_CUBIC                      # llega y frena: entradas, apariciones
    EXIT = _C.EASE_IN_CUBIC                        # arranca y se va: salidas
    MOVE = _C.EASE_IN_OUT_CUBIC_EMPHASIZED         # de A a B dentro de pantalla: indicadores, paneles
    SPRING = _C.EASE_OUT_BACK                      # se pasa un poco y vuelve: hover, toggles, pops
    ELASTIC = _C.ELASTIC_OUT                       # muelle visible: agujas, likes (úsalo poco)
    BOUNCE = _C.BOUNCE_OUT                         # rebote físico: objetos que caen (úsalo poco)
    LINEAR = _C.LINEAR                             # bucles continuos: rotación, órbitas encadenadas
    BREATHE = _C.EASE_IN_OUT_SINE                  # ambiente: halos, fondos que derivan
    STANDARD = _C.EASE_IN_OUT                      # cambios de color/decoración neutros


class Dur:
    """Duraciones en ms. Más grande o más lejos = más tiempo; salir = más rápido que entrar."""

    INSTANT = 100     # feedback de presión
    FAST = 180        # hover, cambios de color pequeños
    QUICK = 250       # iconos, chips, toggles
    BASE = 350        # componentes medianos: tarjetas, botones con estado
    MEDIUM = 450      # paneles, acordeones, indicadores que viajan
    SLOW = 600        # superficies grandes, drawers, carruseles
    LONG = 900        # hero, intros, cambios de escena
    AMBIENT = 5000    # fondos vivos, derivas lentas


_SPEED = 1.0


def set_speed(factor: float) -> None:
    """Multiplica TODAS las duraciones de `anim()`/`ms()`. 0 = movimiento reducido."""
    global _SPEED
    _SPEED = max(0.0, float(factor))


def reduced() -> bool:
    """True si el usuario pidió movimiento reducido: apaga bucles y efectos de ambiente."""
    return _SPEED == 0


def ms(value: int) -> int:
    """Duración escalada por `set_speed` (0 si el movimiento está reducido)."""
    return int(round(value * _SPEED))


def anim(duration: int = Dur.BASE, curve: ft.AnimationCurve = Curve.ENTER) -> ft.Animation:
    """Atajo de `ft.Animation(ms, curve)` que respeta `set_speed`."""
    return ft.Animation(ms(duration), curve)


def stagger_ms(i: int, base: int = Dur.BASE, step: int = 60, max_items: int = 8) -> int:
    """Duración escalonada por índice (cascada sin temporizadores). Se satura en `max_items`."""
    return base + min(i, max_items) * step


def stagger_delay(i: int, step: float = 0.06, max_items: int = 8) -> float:
    """Retardo en segundos para `Enter(delay=...)`/`use_mounted`. Se satura en `max_items`."""
    return min(i, max_items) * step


def is_hover(e) -> bool:
    """`on_hover` entrega `e.data` como bool o como texto según la plataforma."""
    return e.data in (True, "true")


# =========================================================================== #
# Hooks
# =========================================================================== #
def use_mounted(delay: float = 0.0) -> bool:
    """
    False en el primer render y True tras `delay` s.

    Un control recién montado NO anima su valor inicial: móntalo en el estado
    "antes" y pasa al estado "después" cuando este hook devuelva True.
    """
    shown, set_shown = ft.use_state(False)

    async def show():
        await asyncio.sleep(0.03 + delay)
        set_shown(True)

    ft.use_effect(show, [])
    return shown


def use_hover():
    """
    Devuelve `(hovered, on_hover)` para `ft.Container(on_hover=on_hover)`.

    ⚠ No sirve para `ft.GestureDetector.on_hover` (allí el evento trae
    posiciones, no un booleano): con GestureDetector usa `use_interaction()`.
    """
    hovered, set_hovered = ft.use_state(False)
    return hovered, (lambda e: set_hovered(is_hover(e)))


def use_interaction():
    """
    Hover + press para un `ft.GestureDetector`. Devuelve `(hovered, pressed, handlers)`:

        hovered, pressed, gd = mo.use_interaction()
        ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, on_tap=lambda _: accion(),
                           content=..., **gd)
    """
    hovered, set_hovered = ft.use_state(False)
    pressed, set_pressed = ft.use_state(False)

    def leave():
        set_hovered(False)
        set_pressed(False)

    handlers = dict(
        on_enter=lambda: set_hovered(True),
        on_exit=leave,
        on_tap_down=lambda: set_pressed(True),
        on_tap_up=lambda: set_pressed(False),
        on_tap_cancel=lambda: set_pressed(False),
    )
    return hovered, pressed, handlers


def use_press():
    """
    Devuelve `(pressed, handlers)`. `handlers` se expande en un `ft.GestureDetector`:

        pressed, press = mo.use_press()
        ft.GestureDetector(content=..., **press)
    """
    pressed, set_pressed = ft.use_state(False)
    handlers = dict(
        on_tap_down=lambda: set_pressed(True),
        on_tap_up=lambda: set_pressed(False),
        on_tap_cancel=lambda: set_pressed(False),
        on_exit=lambda: set_pressed(False),
    )
    return pressed, handlers


def use_interval(interval_ms: int, active: bool = True) -> int:
    """Contador que sube cada `interval_ms` mientras `active`. Se cancela al desmontar."""
    tick, set_tick = ft.use_state(0)

    async def loop():
        while active:
            await asyncio.sleep(interval_ms / 1000)
            set_tick(lambda t: t + 1)

    ft.use_effect(loop, [interval_ms, active])
    return tick


def use_presence(visible: bool, exit_ms: int = Dur.QUICK):
    """
    Mantiene montado un control mientras anima su SALIDA.

    Devuelve `(mounted, shown)`: renderiza solo si `mounted` y deriva el
    aspecto de `shown`. Al pasar `visible` a False, `shown` cae primero y el
    control se desmonta `exit_ms` después.
    """
    mounted, set_mounted = ft.use_state(visible)
    shown, set_shown = ft.use_state(False)

    async def sync():
        if visible:
            set_mounted(True)
            await asyncio.sleep(0.03)
            set_shown(True)
        else:
            set_shown(False)
            await asyncio.sleep(ms(exit_ms) / 1000)
            set_mounted(False)

    ft.use_effect(sync, [visible])
    return mounted, shown


def use_sequence(durations_ms: list[int], playing: bool, loop: bool = False):
    """
    Secuenciador por tiempo. Devuelve `(step, set_step)`.

    El paso k dura `durations_ms[k]`; mientras `playing`, avanza solo. Guarda
    los keyframes como datos y deja que el render lea `KEYFRAMES[step]`.
    Es más robusto que contar `on_animation_end` cuando animan varias
    propiedades a la vez.
    """
    step, set_step = ft.use_state(0)

    async def advance():
        if not playing:
            return
        await asyncio.sleep(ms(durations_ms[step]) / 1000)
        if step < len(durations_ms) - 1:
            set_step(step + 1)
        elif loop:
            set_step(0)

    ft.use_effect(advance, [step, playing])
    return step, set_step


_SHAKE = [-0.06, 0.05, -0.04, 0.03, -0.015, 0.0]


def use_shake(trigger: int, amplitude: float = 1.0, step_ms: int = 55) -> float:
    """
    Desplazamiento X (en fracción del ancho) para un "no" de error.

    Incrementa `trigger` para sacudir. Úsalo así:
        dx = mo.use_shake(errores)
        ft.Container(offset=ft.Offset(dx, 0), animate_offset=mo.anim(55, mo.Curve.STANDARD), ...)
    """
    k, set_k = ft.use_state(len(_SHAKE) - 1)

    async def run():
        if not trigger or reduced():
            return
        for i in range(len(_SHAKE)):
            set_k(i)
            await asyncio.sleep(step_ms / 1000)

    ft.use_effect(run, [trigger])
    return _SHAKE[k] * amplitude


def use_count_up(target: float, duration_ms: int = Dur.LONG, steps: int = 24) -> float:
    """Valor que viaja hasta `target` con ease-out (contadores, KPIs). Interpola desde el valor actual."""
    value, set_value = ft.use_state(0.0 if not reduced() else float(target))
    current = ft.use_ref(0.0)

    async def run():
        start = current.current
        if reduced():
            current.current = float(target)
            set_value(float(target))
            return
        for i in range(1, steps + 1):
            t = i / steps
            eased = 1 - (1 - t) ** 3
            v = start + (target - start) * eased
            current.current = v
            set_value(v)
            await asyncio.sleep(duration_ms / steps / 1000)

    ft.use_effect(run, [target])
    return value


# =========================================================================== #
# Envoltorios de comportamiento (aceptan cualquier contenido)
# =========================================================================== #
@ft.component
def Enter(
    content: ft.Control,
    delay: float = 0.0,
    dx: float = 0.0,
    dy: float = 0.08,
    from_scale: float | None = None,
    duration: int = Dur.SLOW,
    curve: ft.AnimationCurve = Curve.MOVE,
    expand=None,
    col=None,
):
    """
    Entrada al montar: fundido + desplazamiento corto (y escala opcional).

    `dx`, `dy` en fracción del propio tamaño (0.08 = 8 %). Para listas:
    `Enter(item, delay=mo.stagger_delay(i), key=id)`.
    """
    shown = use_mounted(delay)
    kw = {}
    if from_scale is not None:
        kw = dict(scale=1 if shown else from_scale, animate_scale=anim(duration, Curve.SPRING))
    return ft.Container(
        content=content,
        expand=expand,
        col=col,
        opacity=1 if shown else 0,
        offset=ft.Offset(0, 0) if shown else ft.Offset(dx, dy),
        animate_opacity=anim(int(duration * 0.8), Curve.ENTER),
        animate_offset=anim(duration, curve),
        **kw,
    )


@ft.component
def Presence(
    visible: bool,
    content: ft.Control,
    dx: float = 0.0,
    dy: float = 0.06,
    from_scale: float | None = 0.97,
    enter_ms: int = Dur.BASE,
    exit_ms: int = Dur.QUICK,
    on_exited=None,
    expand=None,
    left=None, top=None, right=None, bottom=None,
):
    """
    Aparece cuando `visible` pasa a True y anima la SALIDA antes de desmontarse.

    Sirve para popovers, banners, paneles y cualquier cosa condicional:
    `mo.Presence(abierto, mi_panel)` en lugar de `mi_panel if abierto else None`.
    """
    mounted, shown = use_presence(visible, exit_ms)
    notified = ft.use_ref(False)

    async def notify():
        if not mounted and not visible and on_exited and not notified.current:
            notified.current = True
            on_exited()
        if visible:
            notified.current = False

    ft.use_effect(notify, [mounted, visible])
    if not mounted:
        return ft.Container(width=0, height=0, left=left, top=top, right=right, bottom=bottom)
    duration = enter_ms if shown else exit_ms
    curve_move = Curve.MOVE if shown else Curve.EXIT
    kw = {}
    if from_scale is not None:
        kw = dict(scale=1 if shown else from_scale, animate_scale=anim(duration, curve_move))
    return ft.Container(
        content=content,
        expand=expand,
        left=left, top=top, right=right, bottom=bottom,
        opacity=1 if shown else 0,
        offset=ft.Offset(0, 0) if shown else ft.Offset(dx, dy),
        animate_opacity=anim(duration, Curve.ENTER if shown else Curve.EXIT),
        animate_offset=anim(duration, curve_move),
        ignore_interactions=not shown,
        **kw,
    )


def Swap(
    content: ft.Control,
    key: str,
    transition: ft.AnimatedSwitcherTransition = ft.AnimatedSwitcherTransition.FADE,
    duration: int = Dur.MEDIUM,
    curve: ft.AnimationCurve = Curve.MOVE,
    **kw,
) -> ft.AnimatedSwitcher:
    """
    Cambia un control por otro con transición. `key` DEBE cambiar con el
    contenido: sin key distinta el reconciliador reutiliza el control y no hay
    transición. La salida dura ~40 % de la entrada.
    """
    content.key = key
    return ft.AnimatedSwitcher(
        content,
        transition=transition,
        duration=ms(duration),
        reverse_duration=ms(int(duration * 0.4)),
        switch_in_curve=curve,
        switch_out_curve=Curve.EXIT,
        **kw,
    )


@ft.component
def Digits(
    text: str,
    make,
    transition: ft.AnimatedSwitcherTransition = ft.AnimatedSwitcherTransition.SCALE,
    duration: int = Dur.MEDIUM,
    spacing: float = 0,
):
    """
    Número/texto que anima SOLO los caracteres que cambian.

    `make(ch)` construye el control de un carácter con TU estilo:
        mo.Digits(f"{valor:,}", lambda ch: ft.Text(ch, size=34, weight=ft.FontWeight.W_800))
    """
    return ft.Row(
        [
            Swap(make(ch), key=f"{i}-{ch}", transition=transition, duration=duration, curve=Curve.SPRING)
            for i, ch in enumerate(text)
        ],
        spacing=spacing,
        tight=True,
    )


@ft.component
def FlipCard(front: ft.Control, back: ft.Control, width: float, height: float,
             flipped: bool | None = None, on_flip=None):
    """
    Giro de tarjeta: se cierra a una línea, cambia de cara y se abre con rebote.

    Se anima el ANCHO (animate_size): en Flet 1.1.3 `ft.Scale(scale_x=…)` no
    se interpola. Controlado (`flipped` + `on_flip`) o autónomo (clic interno).
    """
    own, set_own = ft.use_state(False)
    face = own if flipped is None else flipped
    shown_face, set_shown_face = ft.use_state(face)
    phase, set_phase = ft.use_state("idle")   # idle | closing | opening

    async def sequence():
        if phase == "idle" and face != shown_face:
            set_phase("closing")
        elif phase == "closing":
            await asyncio.sleep(ms(220) / 1000)
            set_shown_face(face)
            set_phase("opening")
        elif phase == "opening":
            await asyncio.sleep(ms(380) / 1000)
            set_phase("idle")

    ft.use_effect(sequence, [phase, face])

    def click():
        if phase != "idle":
            return
        if flipped is None:
            set_own(lambda f: not f)
        if on_flip:
            on_flip(not face)

    closing = phase == "closing"
    return ft.Container(
        width=width, height=height, alignment=ft.Alignment.CENTER,
        content=ft.Container(
            width=max(2, width * 0.02) if closing else width,
            height=height * 1.04 if closing else height,
            animate_size=anim(220, Curve.EXIT) if closing else anim(380, Curve.SPRING),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            on_click=click,
            content=ft.Container(
                expand=True,
                opacity=0 if closing else 1,
                animate_opacity=anim(110),
                content=back if shown_face else front,
            ),
        ),
    )


@ft.component
def Pulse(content: ft.Control, active: bool = True, scale_to: float = 1.08,
          period_ms: int = 1200, fade: bool = False):
    """
    Respiración infinita (halo, indicador "en vivo", llamada a la acción).

    El bucle es TEMPORIZADO (use_effect async con el mismo periodo que la
    animación), no encadenado con `on_animation_end`: si un evento se pierde,
    un bucle por eventos se queda congelado en un extremo (p. ej. opacidad 0).
    """
    big, set_big = ft.use_state(False)
    run = active and not reduced()

    async def loop():
        if not run:
            set_big(False)
            return
        await asyncio.sleep(0.05)
        while True:
            set_big(lambda b: not b)
            await asyncio.sleep(period_ms / 1000)

    ft.use_effect(loop, [run, period_ms])

    inner = content
    if fade:
        inner = ft.Container(content=content, opacity=0.0 if (big and run) else 1.0,
                             animate_opacity=anim(period_ms, Curve.BREATHE))
    return ft.Container(
        content=inner,
        scale=scale_to if (big and run) else 1.0,
        animate_scale=anim(period_ms, Curve.BREATHE),
    )


# Utilidad de trigonometría para menús radiales / órbitas (sin estilo).
def polar(cx: float, cy: float, r: float, angle_rad: float, size: float = 0.0) -> tuple[float, float]:
    """(left, top) de un hijo de `size` px centrado en el punto polar (r, ángulo) alrededor de (cx, cy)."""
    return cx + r * math.cos(angle_rad) - size / 2, cy + r * math.sin(angle_rad) - size / 2
