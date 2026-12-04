import sqlite3
import time
from typing import Any


def _iso_from_epoch(epoch_seconds: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(epoch_seconds))


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(time.time())))


class TokenStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def save_refresh_token(
        self,
        user_id: int,
        token_jti: str,
        token_hash: str,
        expires_in_seconds: int,
        user_agent: str | None = None,
        ip_address: str | None = None,
        conn: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        expires_at = _iso_from_epoch(int(time.time()) + max(1, int(expires_in_seconds)))
        query = """
            INSERT INTO refresh_tokens (
                user_id, token_jti, token_hash, user_agent, ip_address, expires_at, revoked_at
            )
            VALUES (?, ?, ?, ?, ?, ?, NULL)
        """
        params = (int(user_id), token_jti, token_hash, user_agent, ip_address, expires_at)

        if conn is not None:
            cur = conn.execute(query, params)
            row = conn.execute("SELECT * FROM refresh_tokens WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

        with self._connect() as own_conn:
            cur = own_conn.execute(query, params)
            row = own_conn.execute("SELECT * FROM refresh_tokens WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def get_active_token_by_jti(self, token_jti: str, conn: sqlite3.Connection | None = None) -> dict[str, Any] | None:
        query = """
            SELECT *
            FROM refresh_tokens
            WHERE token_jti = ?
              AND revoked_at IS NULL
              AND expires_at > ?
            LIMIT 1
        """
        now_str = _now_iso()
        if conn is not None:
            row = conn.execute(query, (token_jti, now_str)).fetchone()
            return dict(row) if row else None

        with self._connect() as own_conn:
            row = own_conn.execute(query, (token_jti, now_str)).fetchone()
            return dict(row) if row else None

    def revoke_token_by_jti(self, token_jti: str, conn: sqlite3.Connection | None = None) -> bool:
        query = """
            UPDATE refresh_tokens
            SET revoked_at = COALESCE(revoked_at, ?)
            WHERE token_jti = ?
              AND revoked_at IS NULL
        """
        now_str = _now_iso()
        if conn is not None:
            cur = conn.execute(query, (now_str, token_jti))
            return cur.rowcount > 0

        with self._connect() as own_conn:
            cur = own_conn.execute(query, (now_str, token_jti))
            return cur.rowcount > 0

    def revoke_all_user_tokens(self, user_id: int, conn: sqlite3.Connection | None = None) -> int:
        query = """
            UPDATE refresh_tokens
            SET revoked_at = COALESCE(revoked_at, ?)
            WHERE user_id = ?
              AND revoked_at IS NULL
        """
        now_str = _now_iso()
        if conn is not None:
            cur = conn.execute(query, (now_str, int(user_id)))
            return cur.rowcount

        with self._connect() as own_conn:
            cur = own_conn.execute(query, (now_str, int(user_id)))
            return cur.rowcount

    def cleanup_expired_or_revoked(self, conn: sqlite3.Connection | None = None) -> int:
        query = """
            DELETE FROM refresh_tokens
            WHERE revoked_at IS NOT NULL
               OR expires_at <= ?
        """
        now_str = _now_iso()
        if conn is not None:
            cur = conn.execute(query, (now_str,))
            return cur.rowcount

        with self._connect() as own_conn:
            cur = own_conn.execute(query, (now_str,))
            return cur.rowcount
