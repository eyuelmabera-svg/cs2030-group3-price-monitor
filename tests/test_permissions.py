import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


@pytest.mark.parametrize("role,sql", [
    ("mm_analyst", "INSERT INTO review_case (obs_id,priority,reason) VALUES (1,'high','x')"),
    ("mm_analyst", "UPDATE review_case SET status='resolved'"),
    ("mm_reviewer", "UPDATE observation SET price=1"),
    ("mm_reviewer", "DELETE FROM observation"),
    ("mm_reviewer", "UPDATE case_audit SET reviewer='x'"),
    ("mm_reviewer", "DELETE FROM case_audit"),
    ("mm_reviewer", "INSERT INTO case_audit (case_id,reviewer,audited_at,decision,reason) VALUES (1,'x',now(),'Keep','x')"),
])
def test_permissions_denied(role, sql):
    with connect(role) as c, pytest.raises(psycopg.errors.InsufficientPrivilege):
        c.execute(sql)
