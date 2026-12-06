"""Durable integer-microdollar accounting. Unknown settlements stay reserved."""
from contextlib import contextmanager
import sqlite3
from pathlib import Path

class Ledger:
    def __init__(self, path, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError('invalid budget limit')
        self.path = Path(path)
        with self._transaction() as db:
            db.execute('CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER NOT NULL, halted INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, reserved INTEGER NOT NULL, actual INTEGER CHECK(actual>=0))')
            db.execute('INSERT OR IGNORE INTO budget VALUES (1,?,0)', (limit,))
            if db.execute('SELECT cap FROM budget').fetchone()[0] != limit:
                raise ValueError('existing ledger has a different cap')
    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
    def reserve(self, key, maximum):
        if not isinstance(key,str) or not key or type(maximum) is not int or maximum < 0:
            raise ValueError('invalid reservation')
        with self._transaction() as db:
            cap, halted = db.execute('SELECT cap,halted FROM budget').fetchone()
            total = db.execute('SELECT COALESCE(SUM(COALESCE(actual,reserved)),0) FROM calls').fetchone()[0]
            if halted or total + maximum > cap:
                raise ValueError('budget exhausted or halted')
            try:
                db.execute('INSERT INTO calls VALUES (?,?,NULL)', (key,maximum))
            except sqlite3.IntegrityError as e:
                raise ValueError('duplicate call ID') from e
    def settle(self, key, actual):
        if not isinstance(key, str) or not key:
            raise ValueError('invalid call ID')
        if type(actual) is not int or actual < 0:
            raise ValueError('invalid actual charge')
        with self._transaction() as db:
            row = db.execute('SELECT reserved,actual FROM calls WHERE id=?',(key,)).fetchone()
            if row is None or row[1] is not None:
                raise ValueError('unknown or settled call')
            db.execute('UPDATE calls SET actual=? WHERE id=?',(actual,key))
            cap = db.execute('SELECT cap FROM budget').fetchone()[0]
            total = db.execute('SELECT COALESCE(SUM(COALESCE(actual,reserved)),0) FROM calls').fetchone()[0]
            over = actual > row[0] or total > cap
            if over: db.execute('UPDATE budget SET halted=1')
        if over: raise ValueError('overrun recorded; ledger halted')
    def snapshot(self):
        with self._transaction() as db:
            cap, halted = db.execute('SELECT cap,halted FROM budget').fetchone()
            spent,pending,count = db.execute('SELECT COALESCE(SUM(actual),0),COALESCE(SUM(CASE WHEN actual IS NULL THEN reserved ELSE 0 END),0),COUNT(CASE WHEN actual IS NULL THEN 1 END) FROM calls').fetchone()
            return dict(cap=cap,spent=spent,pending=pending,unsettled=count,halted=bool(halted))
