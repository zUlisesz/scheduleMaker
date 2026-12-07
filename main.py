"""Armador de horarios · Flet 1.0.3 (declarativo)."""
import flet as ft

import logic
import motion as mo
from components import (CatalogDialog, ScheduleBar, ScheduleDialog, ScheduleGrid, SectionList,
                        Sidebar, bind, round_shape)
from db import Store
from model import Catalog, Section, load_catalog
from theme import DARK, LIGHT, ThemeCtx

STORE = Store()


# arranque desde la base de datos
def boot_schedules() -> list[tuple[int, str]]:
    if not STORE.list_schedules():
        STORE.create("Horario 1")
    return STORE.list_schedules()


def boot_active(schedules) -> int:
    ids = [i for i, _ in schedules]
    saved = STORE.get_setting("active_schedule")
    return int(saved) if saved and int(saved) in ids else ids[0]


def boot_catalog() -> Catalog:
    # el CSV original se importa una sola vez como catálogo inicial
    STORE.seed_catalog("Primavera 2027 CU2", "csv", load_catalog)
    return Catalog.from_sections(STORE.load_sections())


def load_selected(schedule_id: int, catalog: Catalog) -> list[Section]:
    by_nrc = catalog.by_nrc
    return [by_nrc[n] for n in STORE.load_nrcs(schedule_id) if n in by_nrc]


def notify(msg: str, p):
    ft.context.page.show_dialog(
        ft.SnackBar(
            content=ft.Text(msg, color=p.bg),
            bgcolor=p.ink,
            behavior=ft.SnackBarBehavior.FLOATING,
            shape=round_shape(16),
            duration=3500,
        )
    )


def reason_text(chk) -> str:
    if chk.status == logic.DUPLICATE_SUBJECT:
        return f"Ya tienes {chk.conflict.materia} (sec {chk.conflict.seccion})."
    if chk.status == logic.OVERLAP:
        return f"Empalme con {chk.conflict.materia}."
    return "Esa sección ya está en tu horario."


# componente principal 
@ft.component
def App():
    schedules, set_schedules = ft.use_state(boot_schedules)
    schedule_id, set_schedule_id = ft.use_state(lambda: boot_active(schedules))
    catalog, set_catalog = ft.use_state(boot_catalog)
    selected, set_selected = ft.use_state(lambda: load_selected(schedule_id, catalog))
    catalogs, set_catalogs = ft.use_state(STORE.list_catalogs)
    catalog_open, set_catalog_open = ft.use_state(False)
    dark, set_dark = ft.use_state(lambda: STORE.get_setting("dark", "0") == "1")
    view, set_view = ft.use_state("grid")
    query, set_query = ft.use_state("")
    suggest_open, set_suggest_open = ft.use_state(False)
    slot, set_slot = ft.use_state(None)
    dialog, set_dialog = ft.use_state(None)

    pal = DARK if dark else LIGHT
    ft.use_effect(
        lambda: setattr(ft.context.page, "theme_mode", ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT)
        or setattr(ft.context.page, "bgcolor", pal.bg),
        [dark],
    )

    # horario actual
    def commit(new: list[Section]):
        set_selected(new)
        # los NRC que hoy no están en el catálogo (p. ej. catálogo quitado) se conservan
        hidden = [n for n in STORE.load_nrcs(schedule_id) if n not in catalog.by_nrc]
        STORE.save_nrcs(schedule_id, [*hidden, *(s.nrc for s in new)])

    def add(section: Section):
        chk = logic.can_add(selected, section)
        commit(logic.add(selected, section)) if chk.ok else notify(reason_text(chk), pal)

    def remove(nrc: str):
        commit(logic.remove(selected, nrc))

    def replace(section: Section):
        new, chk = logic.replace_subject(selected, section)
        commit(new) if chk.ok else notify(reason_text(chk), pal)

    def clear():
        commit([])

    # varios horarios
    def switch(sid: int):
        STORE.set_setting("active_schedule", str(sid))
        set_schedule_id(sid)
        set_selected(load_selected(sid, catalog))
        set_slot(None)

    def submit_dialog(text: str):
        if dialog == "new":
            sid = STORE.create(text)
            set_schedules(STORE.list_schedules())
            switch(sid)
        elif dialog == "rename":
            STORE.rename(schedule_id, text)
            set_schedules(STORE.list_schedules())
        elif dialog == "delete":
            STORE.delete(schedule_id)
            remaining = STORE.list_schedules()
            set_schedules(remaining)
            switch(remaining[0][0])
        set_dialog(None)

    # catálogos
    def refresh_catalog():
        new = Catalog.from_sections(STORE.load_sections())
        set_catalog(new)
        set_catalogs(STORE.list_catalogs())
        set_selected(load_selected(schedule_id, new))

    def import_catalog(sections, name: str, source: str) -> str:
        res = STORE.add_catalog(name, f"pdf:{source}", sections)
        refresh_catalog()
        return f"{res.new} nuevas · {res.updated} actualizadas · {res.unchanged} sin cambios"

    def delete_catalog(cid: int):
        STORE.delete_catalog(cid)
        refresh_catalog()

    def toggle_dark():
        STORE.set_setting("dark", "0" if dark else "1")
        set_dark(not dark)

    # navegación y búsqueda
    def pick_query(text: str):
        set_query(text)
        set_suggest_open(False)
        set_slot(None)
        set_view("list")

    def pick_slot(d: int, h: int):
        set_slot((d, h))
        set_view("list")

    def go(v: str):
        if v == "grid":
            set_slot(None)
        set_view(v)

    current_name = next((n for i, n in schedules if i == schedule_id), "")

    # el árbol se construye dentro del callback para heredar ThemeCtx
    def body():
        content = (
            ScheduleGrid(selected, remove, pick_slot, catalog.hours_range)
            if view == "grid"
            else SectionList(query, slot, selected, add, remove, replace, lambda: set_slot(None), catalog)
        )
        schedule_bar = ScheduleBar(
            schedules, schedule_id, switch,
            bind(set_dialog, "new"), bind(set_dialog, "rename"), bind(set_dialog, "delete"),
        )
        return ft.Row(
            expand=True,
            spacing=24,
            controls=[
                Sidebar(view, go, query, set_query, suggest_open, set_suggest_open, selected,
                        pick_query, clear, dark, toggle_dark, schedule_bar, catalog,
                        bind(set_catalog_open, True)),
                mo.Swap(ft.Container(content, expand=True), key=view, expand=True,
                        transition=ft.AnimatedSwitcherTransition.FADE, duration=mo.Dur.BASE),
                ScheduleDialog(dialog, current_name, submit_dialog, bind(set_dialog, None)),
                CatalogDialog(catalog_open, catalogs, bind(set_catalog_open, False),
                              import_catalog, delete_catalog),
            ],
        )

    return ThemeCtx(pal, body)


def main(page: ft.Page) -> None:
    page.title = "Armador de horarios"
    page.padding = 24
    page.window.width = 1360
    page.window.height = 900
    page.window.alignment = ft.Alignment.CENTER
    page.theme = ft.Theme(color_scheme_seed=LIGHT.accent)
    page.dark_theme = ft.Theme(color_scheme_seed=DARK.accent)
    page.bgcolor = DARK.bg if STORE.get_setting("dark", "0") == "1" else LIGHT.bg
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
