"""Tokens de diseño: paletas clara/oscura, colores por materia y sombras."""
from __future__ import annotations

import zlib
from dataclasses import dataclass

import flet as ft

ROW_H, GAP, SIDEBAR_W = 58, 6, 330


@dataclass(frozen=True)
class Palette:
    dark: bool
    bg: str
    surface: str
    cell: str
    ink: str
    muted: str
    accent: str
    on_accent: str
    danger: str
    shadow_strength: float


LIGHT = Palette(False, "#EEF0F6", "#FFFFFF", "#F3F4F9", "#1E1B4B", "#6B7280",
                "#4F46E5", "#FFFFFF", "#B91C1C", 1.0)
DARK = Palette(True, "#0F1020", "#1A1B2E", "#242640", "#E8E9F5", "#9A9DB8",
               "#818CF8", "#11122A", "#F87171", 2.6)

ThemeCtx = ft.create_context(LIGHT)

# (bg claro, texto claro, bg oscuro, texto oscuro)
SECTION_COLORS = [
    ("#E0E7FF", "#3730A3", "#2E3070", "#C7D2FE"), ("#FCE7F3", "#9D174D", "#5C1F40", "#FBCFE8"),
    ("#DCFCE7", "#166534", "#1D4D33", "#BBF7D0"), ("#FEF3C7", "#92400E", "#55401A", "#FDE68A"),
    ("#E0F2FE", "#075985", "#1B4560", "#BAE6FD"), ("#FFE4E6", "#9F1239", "#5E1F2B", "#FECDD3"),
    ("#EDE9FE", "#5B21B6", "#3F2A73", "#DDD6FE"), ("#CCFBF1", "#115E59", "#1B4F4A", "#99F6E4"),
    ("#FFEDD5", "#9A3412", "#59301A", "#FED7AA"), ("#ECFCCB", "#3F6212", "#3B4D1B", "#D9F99D"),
    ("#F3E8FF", "#6B21A8", "#4A2570", "#E9D5FF"), ("#CFFAFE", "#155E75", "#1B4A58", "#A5F3FC"),
]


def section_colors(clave: str, p: Palette) -> tuple[str, str]:
    # índice estable: sumar catálogos nuevos no recolorea las materias existentes
    lb, lf, db, df = SECTION_COLORS[zlib.crc32(clave.encode()) % len(SECTION_COLORS)]
    return (db, df) if p.dark else (lb, lf)


def shadow(p: Palette, blur: float = 36, y: float = 12, opacity: float = 0.16) -> ft.BoxShadow:
    return ft.BoxShadow(
        blur_radius=blur,
        spread_radius=0,
        color=ft.Colors.with_opacity(min(opacity * p.shadow_strength, 0.8), ft.Colors.BLACK),
        offset=ft.Offset(0, y),
    )
