import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


def test_concurrent_resolution():
    with connect("mm_reviewer") as a, connect("mm_reviewer") as b:
        case, _ = review.file_case(a, obs(a, month="2025-05-15"), "high", "TEST: concurrency")
        result = {}
        with a.transaction():
            assert review.resolve_case(a, case, "Keep", "TEST: first")
            t = threading.Thread(target=lambda: result.update(b=review.resolve_case(b, case, "Follow up", "TEST: second")))
            t.start()
            t.join(1)
            assert t.is_alive(), "second resolver should be blocked by the row lock"
        t.join(5)
        assert result == {"b": False}
        assert a.execute("SELECT count(*), min(decision) FROM case_audit WHERE case_id=%s",
                         [case]).fetchone() == (1, "Keep")


def test_failure_after_write_rolls_back():
    with connect() as c:
        case, _ = review.file_case(c, obs(c, month="2025-06-15"), "normal", "TEST: rollback")
        with pytest.raises(psycopg.errors.DivisionByZero):
            with c.transaction():
                review.resolve_case(c, case, "Keep", "TEST: will fail")
                assert c.execute("SELECT count(*) FROM case_audit WHERE case_id=%s", [case]).fetchone()[0] == 1
                c.execute("SELECT 1/0")
        assert c.execute("SELECT status FROM review_case WHERE case_id=%s", [case]).fetchone()[0] == "open"
        assert c.execute("SELECT count(*) FROM case_audit WHERE case_id=%s", [case]).fetchone()[0] == 0


def test_direct_sql_resolution_is_audited():
    with connect() as c:
        case, _ = review.file_case(c, obs(c, month="2025-07-15"), "normal", "TEST: outside app")
        c.execute("UPDATE review_case SET status='resolved', decision='Keep', decision_reason='TEST' WHERE case_id=%s", [case])
        assert c.execute("SELECT count(*) FROM case_audit WHERE case_id=%s", [case]).fetchone()[0] == 1
