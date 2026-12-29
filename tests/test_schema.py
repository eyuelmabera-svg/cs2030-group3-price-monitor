import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


def test_one_open_case_and_queue_order():
    with connect("mm_reviewer") as c:
        first, new1 = review.file_case(c, obs(c, month="2025-03-15"), "normal", "TEST: check")
        again, new2 = review.file_case(c, obs(c, month="2025-03-15"), "high", "TEST: again")
        high, _ = review.file_case(c, obs(c, month="2025-04-15"), "high", "TEST: urgent")
        queue = [r[0] for r in c.execute(review.QUEUE).fetchall()]
    assert (new1, new2, again) == (True, False, first)
    assert queue[0] == high and queue.index(high) < queue.index(first)
