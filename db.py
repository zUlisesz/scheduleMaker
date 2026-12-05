"""Persistencia SQLite: horarios con nombre y preferencias."""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

DEFAULT_DB = Path(__file__).with_name("horarios.db")
MAX_NAME = 40

SCHEMA = """
CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS schedule_sections (
    schedule_id INTEGER NOT NULL REFERENCES schedules(id) ON DELETE CASCADE,
    nrc TEXT NOT NULL,
    PRIMARY KEY (schedule_id, nrc)
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def clean_name(name: str) -> str:
    name = " ".join(name.split())
    if not name:
        raise ValueError("Escribe un nombre para el horario.")
    if len(name) > MAX_NAME:
        raise ValueError(f"El nombre admite máximo {MAX_NAME} caracteres.")
    return name


class Store:
    def __init__(self, path: str | Path = DEFAULT_DB):
        self._lock = threading.RLock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)
        self._db.commit()

    # horarios
    def list_schedules(self) -> list[tuple[int, str]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, name FROM schedules ORDER BY name COLLATE NOCASE"
            ).fetchall()
        return [(r[0], r[1]) for r in rows]

    def create(self, name: str) -> int:
        name = clean_name(name)
        with self._lock:
            try:
                with self._db:
                    cur = self._db.execute("INSERT INTO schedules(name) VALUES (?)", (name,))
            except sqlite3.IntegrityError:
                raise ValueError(f"Ya existe un horario llamado «{name}».") from None
            return cur.lastrowid

    def rename(self, schedule_id: int, name: str) -> None:
        name = clean_name(name)
        with self._lock:
            try:
                with self._db:
                    self._db.execute(
                        "UPDATE schedules SET name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (name, schedule_id),
                    )
            except sqlite3.IntegrityError:
                raise ValueError(f"Ya existe un horario llamado «{name}».") from None

    def delete(self, schedule_id: int) -> None:
        with self._lock, self._db:
            self._db.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))

    # secciones de un horario
    def load_nrcs(self, schedule_id: int) -> list[str]:
        with self._lock:
            rows = self._db.execute(
                "SELECT nrc FROM schedule_sections WHERE schedule_id = ? ORDER BY rowid",
                (schedule_id,),
            ).fetchall()
        return [r[0] for r in rows]

    def save_nrcs(self, schedule_id: int, nrcs: list[str]) -> None:
        with self._lock, self._db:
            self._db.execute("DELETE FROM schedule_sections WHERE schedule_id = ?", (schedule_id,))
            self._db.executemany(
                "INSERT INTO schedule_sections(schedule_id, nrc) VALUES (?, ?)",
                [(schedule_id, n) for n in dict.fromkeys(nrcs)],
            )
            self._db.execute(
                "UPDATE schedules SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (schedule_id,),
            )

    # preferencias
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def close(self) -> None:
        with self._lock:
            self._db.close()
