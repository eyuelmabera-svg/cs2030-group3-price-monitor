import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


def test_changes_skip_gaps_and_history_has_every_month():
    p = {**PARAMS, "flags": ["actual"], "start": date(2000, 1, 1)}
    with connect() as c:
        assert len(c.execute(q.HISTORY, p).fetchall()) == 312
        for r in c.execute(q.CHANGES, p).fetchall():
            assert (r[2].year - r[0].year) * 12 + r[2].month - r[0].month == 1


def test_coverage_keeps_zero_markets():
    with connect() as c:
        rows = c.execute(q.COVERAGE, PARAMS).fetchall()
    assert any(r[1] == 0 for r in rows) and ("Negele", 12) in [r[:2] for r in rows]
