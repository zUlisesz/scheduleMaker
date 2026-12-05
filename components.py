"""Componentes declarativos de la UI. Los colores salen de ThemeCtx."""
import flet as ft

import logic
from model import CATALOG, DAY_SHORT, FIRST_HOUR, LAST_HOUR, Section
from theme import GAP, ROW_H, SIDEBAR_W, ThemeCtx, section_colors, shadow


def bind(fn, *args):
    """Closure sin parámetros: Flet pasa el evento a cualquier lambda con
    parámetros (incluso con valores por defecto), así que no se usa `lambda x=x:`."""
    def handler():
        return fn(*args)
    return handler


def label_of(s: Section) -> str:
    return f"{s.materia} (sec {s.seccion}, NRC {s.nrc})"


def round_shape(r=14):
    return ft.RoundedRectangleBorder(radius=r)


# sidebar
@ft.component
def NavButton(text: str, icon: ft.IconData, active: bool, on_click):
    p = ft.use_context(ThemeCtx)
    fg = p.on_accent if active else p.ink
    return ft.Container(
        on_click=on_click,
        ink=True,
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        bgcolor=p.accent if active else None,
        shadow=shadow(p, 24, 8, 0.28) if active else None,
        content=ft.Row(
            spacing=10,
            controls=[
                ft.Icon(icon, size=20, color=p.on_accent if active else p.muted),
                ft.Text(text, weight=ft.FontWeight.W_600, color=fg),
            ],
        ),
    )


@ft.component
def Suggestions(query: str, on_pick_materia, on_pick_nrc):
    p = ft.use_context(ThemeCtx)
    hits = logic.search(CATALOG, query)
    rows = []
    if logic.normalize(query).isdigit():
        for s in hits[:6]:
            rows.append(
                ft.ListTile(
                    dense=True,
                    leading=ft.Icon(ft.Icons.TAG, size=18, color=p.accent),
                    title=ft.Text(
                        value = f"{s.nrc} · {s.materia}", 
                        size=13, 
                        weight=ft.FontWeight.W_600,
                        max_lines=1, 
                        color=p.ink
                    ),
                    subtitle=ft.Text(
                        value = f"Sec {s.seccion} · {s.profesor.title()}", 
                        size=11,
                        max_lines=1, 
                        color=p.muted
                    ),
                    on_click=bind(on_pick_nrc, s),
                )
            )
    else:
        counts: dict[str, int] = {}
        order: list[Section] = []
        for s in hits:
            if s.clave not in counts:
                counts[s.clave] = 0
                order.append(s)
            counts[s.clave] += 1
        for s in order[:6]:
            rows.append(
                ft.ListTile(
                    dense=True,
                    leading=ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=18, color=p.accent),
                    title=ft.Text(
                        value =s.materia, 
                        size=13, 
                        weight=ft.FontWeight.W_600, 
                        max_lines=1, 
                        color=p.ink
                    ),
                    subtitle=ft.Text(
                        value = f"{s.clave} · {counts[s.clave]} secciones", 
                        size=11, 
                        color=p.muted
                    ),
                    on_click=bind(on_pick_materia, s),
                )
            )
    if not rows:
        rows = [ft.Container(padding=14, content=ft.Text("Sin coincidencias", size=12, color=p.muted))]
    return ft.Container(
        bgcolor=p.cell if p.dark else p.surface,
        border_radius=18,
        shadow=shadow(p, 30, 10, 0.16),
        padding=ft.Padding.symmetric(vertical=6),
        content=ft.Column(spacing=0, controls=rows),
    )


@ft.component
def ScheduleBar(schedules, schedule_id, on_switch, on_new, on_rename, on_delete):
    """Selector de horario guardado + nuevo / renombrar / eliminar."""
    p = ft.use_context(ThemeCtx)

    def icon_btn(icon, tip, handler, disabled=False):
        return ft.IconButton(
            icon=icon, 
            icon_size=18, 
            tooltip=tip, 
            on_click=handler, 
            disabled=disabled,
            icon_color=p.accent, 
            width=34, height=34, 
            padding=0,
        )

    return ft.Column(
        spacing=6,
        controls=[
            ft.Text("HORARIO", size=11, weight=ft.FontWeight.W_700, color=p.muted),
            ft.Row(
                spacing=2,
                controls=[
                    ft.Dropdown(
                        expand=True,
                        dense=True,
                        value=str(schedule_id),
                        options=[ft.DropdownOption(key=str(i), text=n) for i, n in schedules],
                        on_select=lambda e: on_switch(int(e.control.value)),
                        filled=True,
                        fill_color=p.cell,
                        bgcolor=p.surface,
                        color=p.ink,
                        text_size=14,
                        border=ft.OutlineInputBorder(border_radius=16, side=ft.BorderSide(0, ft.Colors.TRANSPARENT)),
                        content_padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    ),
                    icon_btn(ft.Icons.ADD_ROUNDED, "Nuevo horario", on_new),
                    icon_btn(ft.Icons.EDIT_ROUNDED, "Renombrar", on_rename),
                    icon_btn(ft.Icons.DELETE_OUTLINE_ROUNDED, "Eliminar", on_delete, len(schedules) <= 1),
                ],
            ),
        ],
    )


@ft.component
def Sidebar(view, set_view, query, set_query, suggest_open, set_suggest_open, selected,
            on_pick, on_clear, dark, on_toggle_dark, schedule_bar):
    p = ft.use_context(ThemeCtx)
    hours = sum(s.hours for s in selected)

    def stat(value, label):
        return ft.Column(
            spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(str(value), size=26, weight=ft.FontWeight.W_800, color=p.accent),
                ft.Text(label, size=11, color=p.muted),
            ],
        )

    return ft.Container(
        width=SIDEBAR_W,
        bgcolor=p.surface,
        border_radius=28,
        padding=22,
        shadow=shadow(p, 44, 16, 0.18),
        content=ft.Column(
            spacing=16,
            controls=[
                ft.Row(
                    spacing=12,
                    controls=[
                        ft.Container(
                            width=44, height=44, border_radius=14, bgcolor=p.accent,
                            alignment=ft.Alignment.CENTER, shadow=shadow(p, 20, 6, 0.3),
                            content=ft.Icon(ft.Icons.CALENDAR_MONTH_ROUNDED, color=p.on_accent),
                        ),
                        ft.Column(
                            spacing=0, expand=True,
                            controls=[
                                ft.Text("Horarios", size=20, weight=ft.FontWeight.W_800, color=p.ink),
                                ft.Text("Primavera 2027 · CU2", size=12, color=p.muted),
                            ],
                        ),
                        ft.IconButton(
                            icon=ft.Icons.LIGHT_MODE_ROUNDED if dark else ft.Icons.DARK_MODE_ROUNDED,
                            icon_color=p.accent, tooltip="Cambiar tema", on_click=on_toggle_dark,
                        ),
                    ],
                ),
                schedule_bar,
                ft.TextField(
                    value=query,
                    hint_text="Buscar materia o NRC…",
                    prefix_icon=ft.Icons.SEARCH_ROUNDED,
                    border=ft.OutlineInputBorder(border_radius=18, side=ft.BorderSide(0, ft.Colors.TRANSPARENT)),
                    filled=True,
                    bgcolor=p.cell,
                    color=p.ink,
                    hint_style=ft.TextStyle(color=p.muted),
                    content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
                    on_change=lambda e: (set_query(e.control.value), set_suggest_open(True)),
                    on_submit=lambda e: (set_suggest_open(False), set_view("list")),
                    suffix=ft.IconButton(
                        icon=ft.Icons.CLOSE_ROUNDED, icon_size=18, icon_color=p.muted,
                        visible=bool(query),
                        on_click=lambda: (set_query(""), set_suggest_open(False)),
                    ),
                ),
                Suggestions(
                    query,
                    on_pick_materia=lambda s: on_pick(s.materia),
                    on_pick_nrc=lambda s: on_pick(s.nrc),
                ) if (suggest_open and query.strip()) else ft.Container(height=0),
                ft.Column(
                    spacing=6,
                    controls=[
                        NavButton("Mi horario", ft.Icons.GRID_VIEW_ROUNDED, view == "grid", lambda: set_view("grid")),
                        NavButton("Materias disponibles", ft.Icons.LIST_ALT_ROUNDED, view == "list", lambda: set_view("list")),
                    ],
                ),
                ft.Container(expand=True),
                ft.Container(
                    border_radius=20, bgcolor=p.cell, padding=16,
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                                controls=[stat(len(selected), "materias"), stat(hours, "horas/sem")],
                            ),
                            ft.OutlinedButton(
                                content="Limpiar horario",
                                icon=ft.Icons.DELETE_SWEEP_ROUNDED,
                                disabled=not selected,
                                on_click=on_clear,
                                style=ft.ButtonStyle(color=p.accent, shape=round_shape()),
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )


# grilla 
@ft.component
def Block(section: Section, hours: int, on_remove):
    p = ft.use_context(ThemeCtx)
    bg, fg = section_colors(section.clave, p)
    return ft.Container(
        height=hours * ROW_H + (hours - 1) * GAP,
        bgcolor=bg,
        border_radius=14,
        padding=ft.Padding.only(left=10, top=6, right=2, bottom=6),
        shadow=shadow(p, 16, 5, 0.14),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        tooltip=f"{label_of(section)}\n{section.profesor.title()}\n{section.describe()}",
        content=ft.Column(
            spacing=1,
            controls=[
                ft.Row(
                    spacing=0,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Text(
                            section.materia, 
                            size=12, weight=ft.FontWeight.W_700, color=fg,
                            max_lines=2 if hours > 1 else 1, 
                            overflow=ft.TextOverflow.ELLIPSIS, 
                            expand=True
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CLOSE_ROUNDED, icon_size=14, icon_color=fg,
                            width=26, height=26, padding=0, tooltip="Quitar", on_click=on_remove,
                        ),
                    ],
                ),
                ft.Text(f"Sec {section.seccion} · NRC {section.nrc}", size=10, color=fg, opacity=0.85),
                ft.Text(
                    value= section.profesor.title(), 
                    size=10, color=fg, opacity=0.7,
                    max_lines=1, 
                    overflow=ft.TextOverflow.ELLIPSIS, visible=hours > 1
                ),
            ],
        ),
    )


@ft.component
def ScheduleGrid(selected, on_remove, on_pick_slot):
    p = ft.use_context(ThemeCtx)
    occ = logic.occupancy(selected)

    def day_column(d: int):
        items, h = [], FIRST_HOUR
        while h <= LAST_HOUR:
            s = occ.get((d, h))
            if s is None:
                items.append(
                    ft.Container(
                        height=ROW_H, bgcolor=p.cell, border_radius=14, ink=True,
                        tooltip="Ver materias disponibles a esta hora",
                        on_click=bind(on_pick_slot, d, h),
                    )
                )
                h += 1
            else:
                n = 0
                while h + n <= LAST_HOUR and occ.get((d, h + n)) is s:
                    n += 1
                items.append(Block(s, n, bind(on_remove, s.nrc)))
                h += n
        return ft.Column(spacing=GAP, expand=True, controls=items)

    header = ft.Row(
        spacing=GAP,
        controls=[ft.Container(width=54)] + [
            ft.Container(
                expand=True, 
                alignment=ft.Alignment.CENTER, 
                padding=ft.Padding.symmetric(vertical=8),
                content=ft.Text(n, weight=ft.FontWeight.W_700, color=p.ink),
            )
            for n in DAY_SHORT
        ],
    )
    times = ft.Column(
        spacing=GAP, width=54,
        controls=[
            ft.Container(
                height=ROW_H, 
                alignment=ft.Alignment.TOP_RIGHT, 
                padding=ft.Padding.only(right=8, top=4),
                content=ft.Text(f"{h:02d}:00", size=11, color=p.muted),
            )
            for h in range(FIRST_HOUR, LAST_HOUR + 1)
        ],
    )
    return ft.Container(
        expand=True, bgcolor=p.surface, border_radius=28, padding=22,
        shadow=shadow(p, 44, 16, 0.18),
        content=ft.Column(
            spacing=4,
            controls=[
                header,
                ft.Column(
                    expand=True, scroll=ft.ScrollMode.AUTO,
                    controls=[ft.Row(
                        spacing=GAP, vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[times] + [day_column(d) for d in range(6)],
                    )],
                ),
            ],
        ),
    )


# lista de las secciones
@ft.component
def SectionCard(section: Section, selected, on_add, on_remove, on_replace):
    p = ft.use_context(ThemeCtx)
    bg, fg = section_colors(section.clave, p)
    chosen = any(s.nrc == section.nrc for s in selected)
    chk = logic.can_add(selected, section)
    outline = dict(style=ft.ButtonStyle(color=p.accent, shape=round_shape()))
    blocked = ft.OutlinedButton(content="Empalme", icon=ft.Icons.BLOCK_ROUNDED, disabled=True)
    note = None

    if chosen:
        note = ("Agregada a tu horario", p.accent)
        action = ft.OutlinedButton(
            content="Quitar", 
            icon=ft.Icons.REMOVE_CIRCLE_OUTLINE_ROUNDED,
            on_click=bind(on_remove, section.nrc), **outline,
        )
    elif chk.ok:
        action = ft.FilledButton(
            content="Agregar", icon=ft.Icons.ADD_ROUNDED, on_click=bind(on_add, section),
            style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent, shape=round_shape()),
        )
    elif chk.status == logic.DUPLICATE_SUBJECT:
        _, rep = logic.replace_subject(selected, section)
        if rep.ok:
            note = (f"Ya tienes esta materia (sec {chk.conflict.seccion})", p.muted)
            action = ft.OutlinedButton(
                content="Cambiar", icon=ft.Icons.SWAP_HORIZ_ROUNDED,
                on_click=bind(on_replace, section), **outline,
            )
        else:
            note = (f"Ya tienes esta materia; cambiar chocaría con {rep.conflict.materia}", p.danger)
            action = blocked
    else:
        note = (f"Choca con {chk.conflict.materia}", p.danger)
        action = blocked

    return ft.Container(
        bgcolor=p.surface if not p.dark else p.cell,
        border_radius=22,
        padding=18,
        shadow=shadow(p, 30, 10, 0.14),
        border=ft.Border.all(2, p.accent) if chosen else None,
        content=ft.Row(
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(width=8, height=64, border_radius=8, bgcolor=fg, opacity=0.8),
                ft.Column(
                    expand=True, spacing=4,
                    controls=[
                        ft.Text(section.materia, size=15, weight=ft.FontWeight.W_700, color=p.ink),
                        ft.Text(
                            value= f"{section.clave} · Sec {section.seccion} · NRC {section.nrc} · {section.profesor.title()}",
                            size=12, color=p.muted,
                        ),
                        ft.Row(
                            spacing=6, wrap=True,
                            controls=[
                                ft.Container(
                                    bgcolor=bg, border_radius=10,
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                                    content=ft.Text(part, size=11, color=fg, weight=ft.FontWeight.W_600),
                                )
                                for part in section.describe().split(" · ")
                            ],
                        ),
                        ft.Text(note[0], size=11, color=note[1], weight=ft.FontWeight.W_600)
                        if note else ft.Container(height=0),
                    ],
                ),
                action,
            ],
        ),
    )


@ft.component
def SectionList(query, slot, selected, on_add, on_remove, on_replace, on_clear_slot):
    p = ft.use_context(ThemeCtx)
    results = logic.search(CATALOG, query)
    if slot is not None:
        results = [s for s in results if slot in s.slots]
    groups: dict[str, list[Section]] = {}
    for s in results:
        groups.setdefault(s.clave, []).append(s)

    controls: list[ft.Control] = []
    for clave, secs in groups.items():
        controls.append(ft.Text(f"{secs[0].materia}  ·  {clave}", size=13, weight=ft.FontWeight.W_700, color=p.muted))
        controls += [SectionCard(s, selected, on_add, on_remove, on_replace) for s in secs]
    if not controls:
        controls = [
            ft.Container(
                padding=40, 
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    value= "No hay secciones que coincidan.", 
                    color=p.muted
                )
            )
        ]

    head = ft.Row(
        controls=[
            ft.Text("Materias disponibles", size=20, weight=ft.FontWeight.W_800, color=p.ink),
            ft.Text(f"{len(results)} secciones", color=p.muted, size=12),
            ft.Container(expand=True),
            ft.Chip(
                label=ft.Text(f"{DAY_SHORT[slot[0]]} {slot[1]:02d}:00", color=p.ink),
                leading=ft.Icon(ft.Icons.SCHEDULE_ROUNDED, size=16, color=p.accent),
                delete_icon=ft.Icon(ft.Icons.CLOSE_ROUNDED, size=16, color=p.muted),
                bgcolor=p.cell,
                on_delete=on_clear_slot,
            ) if slot else ft.Container(),
        ],
    )
    return ft.Container(
        expand=True, bgcolor=p.surface, border_radius=28, padding=22,
        shadow=shadow(p, 44, 16, 0.18),
        content=ft.Column(
            spacing=14,
            controls=[head, 
                ft.ListView(
                    expand=True, spacing=12,
                    padding=ft.Padding.only(bottom=12, 
                    right=6), 
                    controls=controls
                )
            ],
        ),
    )


# diálogos de horarios, -> Nuevo, renombrar, eliminar
@ft.component
def ScheduleDialog(kind, current_name, on_submit, on_cancel):
    """kind: None | 'new' | 'rename' | 'delete'. on_submit(texto) puede lanzar ValueError."""
    p = ft.use_context(ThemeCtx)
    text, set_text = ft.use_state("")
    error, set_error = ft.use_state(None)
    # reinicia el formulario cada vez que cambia el tipo de diálogo
    ft.use_effect(
        lambda: (set_text(current_name if kind == "rename" else ""), set_error(None)),
        [kind],
    )

    def submit():
        try:
            on_submit(text)
        except ValueError as e:
            set_error(str(e))

    dialog = None
    if kind in ("new", "rename"):
        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=p.surface,
            shape=round_shape(24),
            title=ft.Text("Nuevo horario" if kind == "new" else "Renombrar horario",
                          weight=ft.FontWeight.W_800, color=p.ink),
            content=ft.TextField(
                value=text, 
                autofocus=True, width=320, hint_text="Nombre del horario",
                error=error, 
                error_style=ft.TextStyle(color=p.danger), 
                color=p.ink, bgcolor=p.cell, filled=True,
                border=ft.OutlineInputBorder(
                    border_radius=16, 
                    side=ft.BorderSide(0, ft.Colors.TRANSPARENT)
                ),
                on_change=lambda e: (set_text(e.control.value), set_error(None)),
                on_submit=submit,
            ),
            actions=[
                ft.TextButton(content="Cancelar", on_click=on_cancel, style=ft.ButtonStyle(color=p.muted)),
                ft.FilledButton(
                    content="Guardar" if kind == "rename" else "Crear", 
                    on_click=submit,
                    style=ft.ButtonStyle(
                        bgcolor=p.accent, 
                        color=p.on_accent, shape=round_shape()
                    )
                ),
            ],
        )
    elif kind == "delete":
        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=p.surface,
            shape=round_shape(24),
            title=ft.Text("Eliminar horario", weight=ft.FontWeight.W_800, color=p.ink),
            content=ft.Text(
                value = f"¿Eliminar «{current_name}»? Esta acción no se puede deshacer.", 
                color=p.ink
            ),
            actions=[
                ft.TextButton(
                    content="Cancelar", 
                    on_click=on_cancel, 
                    style=ft.ButtonStyle(color=p.muted)
                ),
                ft.FilledButton(
                    content="Eliminar", 
                    on_click=submit,
                    style=ft.ButtonStyle(
                        bgcolor=p.danger, 
                        color=p.surface, 
                        shape=round_shape()
                    )
                ),
            ],
        )
    ft.use_dialog(dialog)
    return ft.Container(visible=False)
