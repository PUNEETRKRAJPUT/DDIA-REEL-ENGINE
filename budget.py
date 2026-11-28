"""Conservative local reservation ledger. No network calls; caps are integer microdollars."""
import sqlite3
from contextlib import closing
from pathlib import Path

class BudgetError(RuntimeError):
    pass

class Budget:
    def __init__(self, path, *, total=5_000_000, per_reel=1_000_000, per_call=500_000):
        if not (type(total) is type(per_reel) is type(per_call) is int and 0 < per_call <= per_reel <= total <= 5_000_000):
            raise ValueError('Pilot caps must be positive integer microdollars, at most $5 total')
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.total, self.per_reel, self.per_call = total, per_reel, per_call
        with closing(self.connect()) as c, c:
            c.execute('CREATE TABLE IF NOT EXISTS reservations (request_id TEXT PRIMARY KEY, reel_id TEXT NOT NULL, maximum INTEGER NOT NULL, actual INTEGER CHECK(actual >= 0), CHECK(maximum > 0))')

    def connect(self):
        return sqlite3.connect(self.path, timeout=10, isolation_level='IMMEDIATE')

    def reserve(self, request_id, reel_id, maximum):
        if not request_id or not reel_id or type(maximum) is not int or not 0 < maximum <= self.per_call:
            raise BudgetError('Invalid request or per-call cap exceeded')
        with closing(self.connect()) as c, c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT 1 FROM reservations WHERE request_id=?', (request_id,)).fetchone():
                raise BudgetError('Duplicate request ID; use cached output or investigate prior attempt')
            total = c.execute('SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations').fetchone()[0]
            reel = c.execute('SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations WHERE reel_id=?', (reel_id,)).fetchone()[0]
            overrun = c.execute('SELECT 1 FROM reservations WHERE actual > maximum LIMIT 1').fetchone()
            if overrun or total + maximum > self.total or reel + maximum > self.per_reel:
                raise BudgetError('Budget exceeded or prior reservation overrun; stop all calls')
            c.execute('INSERT INTO reservations VALUES (?,?,?,NULL)', (request_id,reel_id,maximum))

    def settle(self, request_id, actual):
        # Only settle with trustworthy final billing/usage; never assume errors cost zero.
        if type(actual) is not int or actual < 0:
            raise ValueError('Expected nonnegative integer microdollars')
        with closing(self.connect()) as c, c:
            c.execute('BEGIN IMMEDIATE')
            row = c.execute('SELECT maximum,actual FROM reservations WHERE request_id=?', (request_id,)).fetchone()
            if not row or row[1] is not None:
                raise BudgetError('Unknown or already settled reservation')
            c.execute('UPDATE reservations SET actual=? WHERE request_id=?', (actual,request_id))
        if actual > row[0]:
            raise BudgetError('Actual usage exceeded reservation; all future calls blocked')

    def spent_or_reserved(self):
        with closing(self.connect()) as c:
            return c.execute('SELECT COALESCE(SUM(COALESCE(actual,maximum)),0) FROM reservations').fetchone()[0]
