"""Componentes declarativos de la UI. Los colores salen de ThemeCtx."""
import asyncio

import flet as ft

import logic
import motion as mo
from model import DAY_SHORT, Catalog, Section
from pdf_import import parse_pdf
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
    hovered, on_hover = mo.use_hover()
    return ft.Container(
        on_click=on_click,
        on_hover=on_hover,
        ink=True,
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        bgcolor=p.accent if active else (ft.Colors.with_opacity(0.5, p.cell) if hovered else None),
        shadow=shadow(p, 24, 8, 0.28) if active else None,
        scale=1.02 if hovered else 1.0,
        animate=mo.anim(mo.Dur.FAST, mo.Curve.STANDARD),
        animate_scale=mo.anim(mo.Dur.FAST, mo.Curve.SPRING),
        content=ft.Row(
            spacing=10,
            controls=[
                ft.Icon(icon, size=20, color=p.on_accent if active else p.muted),
                ft.Text(text, weight=ft.FontWeight.W_600, color=fg),
            ],
        ),
    )


@ft.component
def Suggestions(query: str, catalog: Catalog, on_pick_materia, on_pick_nrc):
    p = ft.use_context(ThemeCtx)
    hits = logic.search(catalog.sections, query)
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
        rows: list[ft.Control]= [ft.Container(padding=14, content=ft.Text("Sin coincidencias", size=12, color=p.muted))]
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
            on_pick, on_clear, dark, on_toggle_dark, schedule_bar, catalog, on_catalogs):
    p = ft.use_context(ThemeCtx)
    hours = sum(s.hours for s in selected)

    def stat(value, label):
        return ft.Column(
            spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                mo.Digits(
                    str(value),
                    lambda ch: ft.Text(ch, size=26, weight=ft.FontWeight.W_800, color=p.accent),
                ),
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
                                ft.Text(
                                    f"{len(catalog.sections)} secciones · {len(catalog.keys)} materias",
                                    size=12, color=p.muted,
                                ),
                            ],
                        ),
                        ft.IconButton(
                            icon=mo.Swap(
                                ft.Icon(
                                    ft.Icons.LIGHT_MODE_ROUNDED if dark else ft.Icons.DARK_MODE_ROUNDED,
                                    color=p.accent,
                                ),
                                key="light" if dark else "dark",
                                transition=ft.AnimatedSwitcherTransition.ROTATION,
                                duration=mo.Dur.MEDIUM,
                            ),
                            tooltip="Cambiar tema", on_click=on_toggle_dark,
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
                mo.Presence(
                    bool(suggest_open and query.strip()),
                    Suggestions(
                        query,
                        catalog,
                        on_pick_materia=lambda s: on_pick(s.materia),
                        on_pick_nrc=lambda s: on_pick(s.nrc),
                    ),
                    dy=-0.04, from_scale=None,
                ),
                ft.Column(
                    spacing=6,
                    controls=[
                        NavButton("Mi horario", ft.Icons.GRID_VIEW_ROUNDED, view == "grid", lambda: set_view("grid")),
                        NavButton("Materias disponibles", ft.Icons.LIST_ALT_ROUNDED, view == "list", lambda: set_view("list")),
                        NavButton("Catálogos (PDF)", ft.Icons.UPLOAD_FILE_ROUNDED, False, on_catalogs),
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
def Block(section: Section, hours: int, on_remove, index: int = 0):
    p = ft.use_context(ThemeCtx)
    bg, fg = section_colors(section.clave, p)
    hovered, on_hover = mo.use_hover()
    leaving, set_leaving = ft.use_state(False)

    async def remove():
        # la salida se anima antes de quitar el bloque del estado
        set_leaving(True)
        await asyncio.sleep(mo.ms(mo.Dur.QUICK) / 1000)
        on_remove()

    return mo.Enter(ft.Container(
        height=hours * ROW_H + (hours - 1) * GAP,
        bgcolor=bg,
        border_radius=14,
        padding=ft.Padding.only(left=10, top=6, right=2, bottom=6),
        shadow=shadow(p, 24, 9, 0.2) if hovered and not leaving else shadow(p, 16, 5, 0.14),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        on_hover=on_hover,
        scale=0.9 if leaving else (1.03 if hovered else 1.0),
        opacity=0 if leaving else 1,
        animate=mo.anim(mo.Dur.FAST, mo.Curve.STANDARD),
        animate_scale=mo.anim(mo.Dur.QUICK, mo.Curve.EXIT if leaving else mo.Curve.SPRING),
        animate_opacity=mo.anim(mo.Dur.QUICK, mo.Curve.EXIT),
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
                            width=26, height=26, padding=0, tooltip="Quitar", on_click=remove,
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
    ), delay=mo.stagger_delay(index), dy=0.05, from_scale=0.95, duration=mo.Dur.MEDIUM)


@ft.component
def ScheduleGrid(selected, on_remove, on_pick_slot, hours_range):
    p = ft.use_context(ThemeCtx)
    occ = logic.occupancy(selected)
    FIRST_HOUR, LAST_HOUR = hours_range
    order = {s.nrc: i for i, s in enumerate(selected)}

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
                items.append(Block(s, n, bind(on_remove, s.nrc), order[s.nrc], key=f"{s.nrc}-{d}"))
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
def SectionCard(section: Section, selected, on_add, on_remove, on_replace, index: int = 0):
    p = ft.use_context(ThemeCtx)
    hovered, on_hover = mo.use_hover()
    pokes, set_pokes = ft.use_state(0)
    dx = mo.use_shake(pokes)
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

    blocked_card = action is blocked
    return mo.Enter(ft.Container(
        bgcolor=p.surface if not p.dark else p.cell,
        border_radius=22,
        padding=18,
        shadow=shadow(p, 40, 14, 0.2) if hovered else shadow(p, 30, 10, 0.14),
        border=ft.Border.all(2, p.accent) if chosen else None,
        on_hover=on_hover,
        # tocar una tarjeta bloqueada la sacude: «no se puede»
        on_click=(lambda: set_pokes(pokes + 1)) if blocked_card else None,
        scale=1.012 if hovered else 1.0,
        offset=ft.Offset(dx, 0),
        animate=mo.anim(mo.Dur.FAST, mo.Curve.STANDARD),
        animate_scale=mo.anim(mo.Dur.FAST, mo.Curve.SPRING),
        animate_offset=mo.anim(55, mo.Curve.STANDARD),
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
    ), delay=mo.stagger_delay(index), dy=0.05)


@ft.component
def SectionList(query, slot, selected, on_add, on_remove, on_replace, on_clear_slot, catalog):
    p = ft.use_context(ThemeCtx)
    results = logic.search(catalog.sections, query)
    if slot is not None:
        results = [s for s in results if slot in s.slots]
    groups: dict[str, list[Section]] = {}
    for s in results:
        groups.setdefault(s.clave, []).append(s)

    controls: list[ft.Control] = []
    for clave, secs in groups.items():
        controls.append(ft.Text(f"{secs[0].materia}  ·  {clave}", size=13, weight=ft.FontWeight.W_700, color=p.muted))
        for s in secs:
            controls.append(SectionCard(s, selected, on_add, on_remove, on_replace, len(controls), key=s.nrc))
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


# catálogos: lista, importar PDF (suma al catálogo actual) y quitar
@ft.component
def CatalogDialog(open_, catalogs, on_close, on_import, on_delete):
    """on_import(sections, nombre, origen) -> texto de resultado; puede lanzar ValueError."""
    p = ft.use_context(ThemeCtx)
    preview, set_preview = ft.use_state(None)   # ParseResult del PDF elegido
    source, set_source = ft.use_state("")
    name, set_name = ft.use_state("")
    error, set_error = ft.use_state(None)
    result, set_result = ft.use_state(None)
    busy, set_busy = ft.use_state(False)
    confirm, set_confirm = ft.use_state(None)   # id de catálogo pendiente de borrar
    picker = ft.use_ref(None)

    ft.use_effect(
        lambda: (set_preview(None), set_error(None), set_result(None), set_confirm(None), set_busy(False)),
        [open_],
    )

    async def choose():
        set_error(None)
        set_result(None)
        set_busy(True)
        try:
            if picker.current is None:
                picker.current = ft.FilePicker()
            files = await picker.current.pick_files(
                dialog_title="Elige el PDF de programación académica",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["pdf", "PDF"],
            )
            if not files:
                return
            if not files[0].path:
                raise ValueError("No se pudo obtener la ruta del archivo.")
            parsed = await asyncio.to_thread(parse_pdf, files[0].path)
            set_source(files[0].name)
            set_name(parsed.suggested_name)
            set_preview(parsed)
        except ValueError as e:
            set_error(str(e))
        finally:
            set_busy(False)

    def do_import():
        try:
            set_result(on_import(preview.sections, name, source))
            set_preview(None)
            set_error(None)
        except ValueError as e:
            set_error(str(e))

    def catalog_row(cid, cname, date, count):
        if confirm == cid:
            return ft.Row(
                spacing=6,
                controls=[
                    ft.Text(f"¿Quitar «{cname}»?", color=p.ink, size=13, expand=True),
                    ft.TextButton(content="No", on_click=lambda: set_confirm(None),
                                  style=ft.ButtonStyle(color=p.muted)),
                    ft.TextButton(content="Quitar", on_click=lambda: (on_delete(cid), set_confirm(None)),
                                  style=ft.ButtonStyle(color=p.danger)),
                ],
            )
        return ft.Row(
            spacing=10,
            controls=[
                ft.Icon(ft.Icons.FOLDER_COPY_ROUNDED, size=18, color=p.accent),
                ft.Column(
                    spacing=0, expand=True,
                    controls=[
                        ft.Text(cname, size=13, weight=ft.FontWeight.W_700, color=p.ink, max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(f"{count} secciones · {date[:10]}", size=11, color=p.muted),
                    ],
                ),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE_ROUNDED, icon_size=18, icon_color=p.muted,
                              tooltip="Quitar catálogo", on_click=lambda: set_confirm(cid)),
            ],
        )

    if preview is not None:
        materias = len({s.clave for s in preview.sections})
        step = mo.Enter(
            ft.Container(
                bgcolor=p.cell, border_radius=18, padding=14,
                content=ft.Column(
                    spacing=10, tight=True,
                    controls=[
                        ft.Text(f"{source}: {len(preview.sections)} secciones · {materias} materias",
                                size=13, weight=ft.FontWeight.W_700, color=p.ink),
                        *[ft.Text(w, size=11, color=p.danger) for w in preview.warnings[:3]],
                        ft.Text(f"+{len(preview.warnings) - 3} advertencias más", size=11, color=p.muted)
                        if len(preview.warnings) > 3 else ft.Container(height=0),
                        ft.TextField(
                            value=name, label="Nombre del catálogo", color=p.ink, dense=True,
                            bgcolor=p.surface, filled=True,
                            border=ft.OutlineInputBorder(border_radius=14, side=ft.BorderSide(0, ft.Colors.TRANSPARENT)),
                            on_change=lambda e: (set_name(e.control.value), set_error(None)),
                            on_submit=do_import,
                        ),
                        ft.Text("Se suma a lo ya cargado; si un NRC se repite, esta versión lo reemplaza.",
                                size=11, color=p.muted),
                    ],
                ),
            ),
            key=source, dy=0.04, duration=mo.Dur.MEDIUM,
        )
    else:
        step = mo.Pulse(
            ft.FilledButton(
                content="Leyendo PDF…" if busy else "Sumar PDF…",
                icon=ft.Icons.UPLOAD_FILE_ROUNDED, disabled=busy, on_click=choose,
                style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent, shape=round_shape()),
            ),
            active=busy, scale_to=1.04, period_ms=700,
        )

    dialog = None
    if open_:
        dialog = ft.AlertDialog(
            modal=True, bgcolor=p.surface, shape=round_shape(24),
            title=ft.Text("Catálogos de horarios", weight=ft.FontWeight.W_800, color=p.ink),
            content=ft.Container(
                width=440,
                content=ft.Column(
                    spacing=12, tight=True, scroll=ft.ScrollMode.AUTO,
                    controls=[
                        *[catalog_row(*c) for c in catalogs],
                        ft.Text("No hay catálogos: suma un PDF para empezar.", size=12, color=p.muted)
                        if not catalogs else ft.Container(height=0),
                        ft.Divider(height=1, color=p.cell),
                        step,
                        ft.Text(error, size=12, color=p.danger, weight=ft.FontWeight.W_600)
                        if error else ft.Container(height=0),
                        ft.Text(result, size=12, color=p.accent, weight=ft.FontWeight.W_700)
                        if result else ft.Container(height=0),
                    ],
                ),
            ),
            actions=[
                ft.TextButton(content="Cancelar PDF", on_click=lambda: set_preview(None),
                              style=ft.ButtonStyle(color=p.muted), visible=preview is not None),
                ft.FilledButton(content="Sumar al catálogo", on_click=do_import,
                                visible=preview is not None,
                                style=ft.ButtonStyle(bgcolor=p.accent, color=p.on_accent, shape=round_shape())),
                ft.TextButton(content="Cerrar", on_click=on_close, style=ft.ButtonStyle(color=p.muted)),
            ],
        )
    ft.use_dialog(dialog)
    return ft.Container(visible=False)
