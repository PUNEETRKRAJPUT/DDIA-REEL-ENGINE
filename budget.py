"""Conservative local reservation and response ledger in integer microdollars."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

TOTAL_CAP = 5_000_000
REEL_CAP = 1_000_000
REQUEST_CAP = 500_000


class BudgetError(RuntimeError):
    pass


class Budget:
    def __init__(self, path, *, total=TOTAL_CAP, per_reel=REEL_CAP,
                 per_call=REQUEST_CAP, existing=False):
        if not (type(total) is type(per_reel) is type(per_call) is int
                and 0 < per_call <= per_reel <= total <= TOTAL_CAP
                and per_reel <= REEL_CAP and per_call <= REQUEST_CAP):
            raise ValueError("Invalid pilot caps in integer microdollars")
        self.path = Path(path).resolve()
        self.existing = existing
        if not existing:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.total, self.per_reel, self.per_call = total, per_reel, per_call
        with closing(self.connect()) as connection, connection:
            if existing:
                connection.execute("SELECT request_id, reel_id, maximum, actual FROM reservations LIMIT 0")
            else:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS reservations (
                        request_id TEXT PRIMARY KEY, reel_id TEXT NOT NULL,
                        maximum INTEGER NOT NULL CHECK(maximum > 0), actual INTEGER CHECK(actual >= 0)
                    )
                """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS authoring_results (
                    request_id TEXT PRIMARY KEY REFERENCES reservations(request_id),
                    kind TEXT NOT NULL CHECK(kind IN ('response', 'not_sent')),
                    payload TEXT
                )
            """)

    def connect(self):
        database = self.path.as_uri() + "?mode=rw" if self.existing else str(self.path)
        connection = sqlite3.connect(database, uri=self.existing, timeout=10, isolation_level="IMMEDIATE")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def reserve(self, request_id, reel_id, maximum, *, require_known=False):
        if not request_id or not reel_id or type(maximum) is not int or not 0 < maximum <= self.per_call:
            raise BudgetError("Invalid request or per-call cap exceeded")
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if connection.execute("SELECT 1 FROM reservations WHERE request_id=?", (request_id,)).fetchone():
                raise BudgetError("Duplicate request ID; use cached output or investigate prior attempt")
            if require_known and connection.execute(
                "SELECT 1 FROM reservations WHERE actual IS NULL LIMIT 1"
            ).fetchone():
                raise BudgetError("A prior request is in flight or unresolved; reconcile it before spending")
            total = connection.execute(
                "SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations"
            ).fetchone()[0]
            reel = connection.execute(
                "SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations WHERE reel_id=?",
                (reel_id,),
            ).fetchone()[0]
            overrun = connection.execute("SELECT 1 FROM reservations WHERE actual > maximum LIMIT 1").fetchone()
            if overrun or total + maximum > self.total or reel + maximum > self.per_reel:
                raise BudgetError("Budget exceeded or prior reservation overrun; stop all calls")
            connection.execute("INSERT INTO reservations VALUES (?,?,?,NULL)", (request_id, reel_id, maximum))

    def settle(self, request_id, actual, *, response=None, not_sent=False):
        if type(actual) is not int or actual < 0:
            raise ValueError("Expected nonnegative integer microdollars")
        if not_sent and (actual != 0 or response is not None):
            raise ValueError("An unsent request has zero usage and no response")
        payload = json.dumps(response, ensure_ascii=False, allow_nan=False) if response is not None else None
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT maximum,actual FROM reservations WHERE request_id=?", (request_id,)
            ).fetchone()
            if not row or row[1] is not None:
                raise BudgetError("Unknown or already settled reservation")
            connection.execute("UPDATE reservations SET actual=? WHERE request_id=?", (actual, request_id))
            if actual <= row[0] and (not_sent or payload is not None):
                kind = "not_sent" if not_sent else "response"
                connection.execute("INSERT INTO authoring_results VALUES (?,?,?)", (request_id, kind, payload))
        if actual > row[0]:
            raise BudgetError("Actual usage exceeded reservation; all future calls blocked")

    def result(self, request_id):
        with closing(self.connect()) as connection:
            row = connection.execute("""
                SELECT r.maximum,r.actual,a.kind,a.payload
                FROM reservations r LEFT JOIN authoring_results a USING(request_id)
                WHERE r.request_id=?
            """, (request_id,)).fetchone()
        if row is None:
            return None
        maximum, actual, kind, payload = row
        if actual is None or actual > maximum or kind is None:
            raise BudgetError("Request exists without a reusable result; investigate the ledger")
        return kind, json.loads(payload) if payload is not None else None, actual

    def spent_or_reserved(self):
        with closing(self.connect()) as connection:
            return connection.execute(
                "SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations"
            ).fetchone()[0]
