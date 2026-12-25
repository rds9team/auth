"""認証パネルの合言葉の保存と取得。

合言葉は custom_id などクライアントに届く場所には入れず、DB にだけ持つ。
"""

import sqlite3
from contextlib import closing


def init_panel_table(db_path: str) -> None:
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS panel_passphrases (
                message_id INTEGER PRIMARY KEY,
                passphrase TEXT NOT NULL
            )
        """)


def save_passphrase(db_path: str, message_id: int, passphrase: str) -> None:
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO panel_passphrases (message_id, passphrase) VALUES (?, ?)",
            (message_id, passphrase),
        )


def get_passphrase(db_path: str, message_id: int) -> str | None:
    with closing(sqlite3.connect(db_path)) as conn:
        row = conn.execute(
            "SELECT passphrase FROM panel_passphrases WHERE message_id = ?",
            (message_id,),
        ).fetchone()
    return row[0] if row else None
