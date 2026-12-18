"""Async SQLite database layer for users, orders, deposits, and live settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import aiosqlite


@dataclass
class UserRecord:
    user_id: int
    username: str
    full_name: str
    lang: str
    balance: float
    total_spent: float
    is_banned: bool
    created_at: str


@dataclass
class OrderRecord:
    id: int
    user_id: int
    provider: str
    provider_order_id: str
    service_code: str
    service_name: str
    country_code: str
    country_name: str
    phone_number: str
    price: float
    status: str  # pending | received | cancelled | expired
    sms_code: Optional[str]
    sms_text: Optional[str]
    created_at: str


@dataclass
class DepositRecord:
    id: int
    user_id: int
    amount: float
    proof_text: str
    proof_file_id: Optional[str]
    status: str  # pending | approved | rejected
    created_at: str


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._create_tables()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected.")
        return self._conn

    async def _create_tables(self) -> None:
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL DEFAULT '',
                full_name TEXT NOT NULL DEFAULT '',
                lang TEXT NOT NULL DEFAULT 'ar',
                balance REAL NOT NULL DEFAULT 0.0,
                total_spent REAL NOT NULL DEFAULT 0.0,
                is_banned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                provider TEXT NOT NULL,
                provider_order_id TEXT NOT NULL,
                service_code TEXT NOT NULL,
                service_name TEXT NOT NULL,
                country_code TEXT NOT NULL,
                country_name TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                sms_code TEXT,
                sms_text TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS deposits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                proof_text TEXT NOT NULL DEFAULT '',
                proof_file_id TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        await self.conn.commit()

    def _row_to_user(self, row: aiosqlite.Row) -> UserRecord:
        return UserRecord(
            user_id=row["user_id"],
            username=row["username"],
            full_name=row["full_name"],
            lang=row["lang"],
            balance=float(row["balance"]),
            total_spent=float(row["total_spent"]),
            is_banned=bool(row["is_banned"]),
            created_at=row["created_at"],
        )

    def _row_to_order(self, row: aiosqlite.Row) -> OrderRecord:
        return OrderRecord(
            id=row["id"],
            user_id=row["user_id"],
            provider=row["provider"],
            provider_order_id=row["provider_order_id"],
            service_code=row["service_code"],
            service_name=row["service_name"],
            country_code=row["country_code"],
            country_name=row["country_name"],
            phone_number=row["phone_number"],
            price=float(row["price"]),
            status=row["status"],
            sms_code=row["sms_code"],
            sms_text=row["sms_text"],
            created_at=row["created_at"],
        )

    def _row_to_deposit(self, row: aiosqlite.Row) -> DepositRecord:
        return DepositRecord(
            id=row["id"],
            user_id=row["user_id"],
            amount=float(row["amount"]),
            proof_text=row["proof_text"],
            proof_file_id=row["proof_file_id"],
            status=row["status"],
            created_at=row["created_at"],
        )

    # ---------- Settings ----------

    async def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        async with self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ) as cur:
            row = await cur.fetchone()
            return str(row["value"]) if row else default

    async def set_setting(self, key: str, value: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        await self.conn.commit()

    async def set_many_settings(self, values: dict[str, str]) -> None:
        await self.conn.executemany(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            list(values.items()),
        )
        await self.conn.commit()

    async def get_all_settings(self) -> dict[str, str]:
        async with self.conn.execute("SELECT key, value FROM settings") as cur:
            rows = await cur.fetchall()
            return {str(r["key"]): str(r["value"]) for r in rows}

    # ---------- Users ----------

    async def upsert_user(
        self,
        user_id: int,
        username: str,
        full_name: str,
        default_lang: str = "ar",
    ) -> UserRecord:
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, full_name, lang)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
            """,
            (user_id, username or "", full_name or "", default_lang),
        )
        await self.conn.commit()
        user = await self.get_user(user_id)
        assert user is not None
        return user

    async def get_user(self, user_id: int) -> Optional[UserRecord]:
        async with self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_user(row) if row else None

    async def get_user_by_username(self, username: str) -> Optional[UserRecord]:
        cleaned = username.lstrip("@").strip().lower()
        async with self.conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = ?", (cleaned,)
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_user(row) if row else None

    async def list_users(
        self, limit: int = 100, query: str = ""
    ) -> list[UserRecord]:
        q = query.strip().lstrip("@").lower()
        if q:
            like = f"%{q}%"
            async with self.conn.execute(
                """
                SELECT * FROM users
                WHERE CAST(user_id AS TEXT) LIKE ?
                   OR LOWER(username) LIKE ?
                   OR LOWER(full_name) LIKE ?
                ORDER BY created_at DESC LIMIT ?
                """,
                (like, like, like, limit),
            ) as cur:
                rows = await cur.fetchall()
        else:
            async with self.conn.execute(
                "SELECT * FROM users ORDER BY created_at DESC LIMIT ?", (limit,)
            ) as cur:
                rows = await cur.fetchall()
        return [self._row_to_user(r) for r in rows]

    async def set_user_banned(self, user_id: int, banned: bool) -> None:
        await self.conn.execute(
            "UPDATE users SET is_banned = ? WHERE user_id = ?",
            (1 if banned else 0, user_id),
        )
        await self.conn.commit()

    async def set_user_lang(self, user_id: int, lang: str) -> None:
        await self.conn.execute(
            "UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id)
        )
        await self.conn.commit()

    async def get_all_user_ids(self) -> list[int]:
        async with self.conn.execute(
            "SELECT user_id FROM users WHERE is_banned = 0"
        ) as cur:
            rows = await cur.fetchall()
            return [int(r["user_id"]) for r in rows]

    async def deduct_balance(self, user_id: int, amount: float) -> bool:
        """Atomically deduct balance only if sufficient funds exist."""
        cur = await self.conn.execute(
            """
            UPDATE users
            SET balance = ROUND(balance - ?, 4),
                total_spent = ROUND(total_spent + ?, 4)
            WHERE user_id = ? AND balance >= ? AND is_banned = 0
            """,
            (amount, amount, user_id, amount),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def credit_balance(
        self, user_id: int, amount: float, *, is_refund: bool = False
    ) -> Optional[float]:
        """Add funds (or refund) to a user's balance and return the new balance."""
        if is_refund:
            await self.conn.execute(
                """
                UPDATE users
                SET balance = ROUND(balance + ?, 4),
                    total_spent = MAX(0.0, ROUND(total_spent - ?, 4))
                WHERE user_id = ?
                """,
                (amount, amount, user_id),
            )
        else:
            await self.conn.execute(
                """
                UPDATE users
                SET balance = ROUND(balance + ?, 4)
                WHERE user_id = ?
                """,
                (amount, user_id),
            )
        await self.conn.commit()
        user = await self.get_user(user_id)
        return user.balance if user else None

    async def adjust_balance(self, user_id: int, delta: float) -> Optional[float]:
        """Admin balance adjustment (positive or negative, clamped at 0)."""
        await self.conn.execute(
            """
            UPDATE users
            SET balance = MAX(0.0, ROUND(balance + ?, 4))
            WHERE user_id = ?
            """,
            (delta, user_id),
        )
        await self.conn.commit()
        user = await self.get_user(user_id)
        return user.balance if user else None

    # ---------- Orders ----------

    async def create_order(
        self,
        *,
        user_id: int,
        provider: str,
        provider_order_id: str,
        service_code: str,
        service_name: str,
        country_code: str,
        country_name: str,
        phone_number: str,
        price: float,
    ) -> OrderRecord:
        cur = await self.conn.execute(
            """
            INSERT INTO orders (
                user_id, provider, provider_order_id, service_code,
                service_name, country_code, country_name, phone_number, price
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                provider,
                provider_order_id,
                service_code,
                service_name,
                country_code,
                country_name,
                phone_number,
                price,
            ),
        )
        await self.conn.commit()
        order = await self.get_order(cur.lastrowid)
        assert order is not None
        return order

    async def get_order(self, order_id: int) -> Optional[OrderRecord]:
        async with self.conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_order(row) if row else None

    async def get_user_orders(
        self, user_id: int, limit: int = 10
    ) -> list[OrderRecord]:
        async with self.conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_order(r) for r in rows]

    async def list_orders(self, limit: int = 100) -> list[OrderRecord]:
        async with self.conn.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_order(r) for r in rows]

    async def count_user_orders(self, user_id: int) -> int:
        async with self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM orders WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return int(row["cnt"]) if row else 0

    async def mark_order_received(
        self, order_id: int, sms_code: str, sms_text: str
    ) -> bool:
        cur = await self.conn.execute(
            """
            UPDATE orders
            SET status = 'received', sms_code = ?, sms_text = ?
            WHERE id = ? AND status = 'pending'
            """,
            (sms_code, sms_text, order_id),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    async def mark_order_cancelled(self, order_id: int, status: str = "cancelled") -> bool:
        """Atomically transition a pending order to cancelled/expired."""
        cur = await self.conn.execute(
            """
            UPDATE orders
            SET status = ?
            WHERE id = ? AND status = 'pending'
            """,
            (status, order_id),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    # ---------- Deposits ----------

    async def create_deposit(
        self, user_id: int, amount: float, proof_text: str, proof_file_id: Optional[str]
    ) -> DepositRecord:
        cur = await self.conn.execute(
            """
            INSERT INTO deposits (user_id, amount, proof_text, proof_file_id)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, amount, proof_text, proof_file_id),
        )
        await self.conn.commit()
        dep = await self.get_deposit(cur.lastrowid)
        assert dep is not None
        return dep

    async def get_deposit(self, deposit_id: int) -> Optional[DepositRecord]:
        async with self.conn.execute(
            "SELECT * FROM deposits WHERE id = ?", (deposit_id,)
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_deposit(row) if row else None

    async def get_pending_deposits(self, limit: int = 10) -> list[DepositRecord]:
        async with self.conn.execute(
            "SELECT * FROM deposits WHERE status = 'pending' ORDER BY id ASC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_deposit(r) for r in rows]

    async def list_deposits(self, limit: int = 100) -> list[DepositRecord]:
        async with self.conn.execute(
            "SELECT * FROM deposits ORDER BY id DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_deposit(r) for r in rows]

    async def resolve_deposit(self, deposit_id: int, approve: bool) -> Optional[DepositRecord]:
        """Atomically approve or reject a pending deposit."""
        new_status = "approved" if approve else "rejected"
        cur = await self.conn.execute(
            "UPDATE deposits SET status = ? WHERE id = ? AND status = 'pending'",
            (new_status, deposit_id),
        )
        await self.conn.commit()
        if cur.rowcount == 0:
            return None
        dep = await self.get_deposit(deposit_id)
        if dep and approve:
            await self.credit_balance(dep.user_id, dep.amount, is_refund=False)
        return dep

    async def get_stats(self) -> dict[str, float | int]:
        async with self.conn.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(balance),0) AS b FROM users"
        ) as cur:
            u = await cur.fetchone()
        async with self.conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status='received' THEN 1 ELSE 0 END) AS completed,
                COALESCE(SUM(CASE WHEN status='received' THEN price ELSE 0 END), 0) AS revenue
            FROM orders
            """
        ) as cur:
            o = await cur.fetchone()
        async with self.conn.execute(
            "SELECT COUNT(*) AS c FROM deposits WHERE status='pending'"
        ) as cur:
            d = await cur.fetchone()

        return {
            "users": int(u["c"]),
            "total_user_balances": float(u["b"]),
            "total_orders": int(o["total"]),
            "completed_orders": int(o["completed"] or 0),
            "revenue": float(o["revenue"] or 0.0),
            "pending_deposits": int(d["c"]),
        }
