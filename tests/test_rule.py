import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


def test_rule_matches_hand_count():
    with connect("mm_analyst") as c:
        rows = c.execute(rule.QUARTERS, PARAMS).fetchall()
    assert [r[1:] for r in rows] == [(1, 2, 0, 3), (0, 2, 1, 3), (0, 2, 1, 3), (3, 0, 0, 3)]


def test_edge_case_tie_and_missing_month():
    """Synthetic TEST series, rolled back: Jan tie, Feb one price only, Mar market 1 cheaper."""
    with psycopg.connect(dbname=DB) as c:
        c.execute("INSERT INTO commodity VALUES (999999,'TEST barley','test')")
        for market, day, price in [(467, "2025-01-15", 10), (3660, "2025-01-15", 10),
                                   (467, "2025-02-15", 9), (467, "2025-03-15", 8), (3660, "2025-03-15", 9)]:
            c.execute("""INSERT INTO observation (obs_date, market_id, commodity_id, unit, price_type,
                currency, price_flag, price, is_test)
                VALUES (%s,%s,999999,'100 KG','Retail','ETB','actual',%s,true)""", [day, market, price])
        p = {**PARAMS, "commodity": "TEST barley", "end": date(2025, 6, 1)}
        rows = c.execute(rule.QUARTERS, p).fetchall()
        assert [r[1:] for r in rows] == [(1, 0, 1, 2), (0, 0, 0, 0)]
        assert len(c.execute(q.EXCLUDED, p).fetchall()) == 4
        c.rollback()
