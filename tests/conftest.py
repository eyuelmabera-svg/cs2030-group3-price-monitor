"""Run as a superuser. Uses its own database, market_test."""
import os, shutil, subprocess, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review

DB = "market_test"
PARAMS = dict(commodity="Barley", unit="100 KG", price_type="Retail", currency="ETB",
              flags=["actual"], market1="Abomsa", market2="Negele",
              start=date(2025, 1, 1), end=date(2025, 12, 1), threshold=10, area="Oromia")

def connect(role=None):
    c = psycopg.connect(dbname=DB, autocommit=True)
    if role:
        c.execute(psycopg.sql.SQL("SET ROLE {}").format(psycopg.sql.Identifier(role)))
    return c

@pytest.fixture(scope="session", autouse=True)
def database():
    subprocess.run(["dropdb", "--if-exists", "--force", DB], check=True)
    subprocess.run(["createdb", DB], check=True)
    for f in ("01_schema", "02_triggers_views", "03_roles"):
        subprocess.run(["psql", "-q", "-v", "ON_ERROR_STOP=1", "-d", DB, "-f", f"sql/{f}.sql"], check=True)
    with connect("mm_importer") as c:
        assert importer.run(c)["loaded"] == 66125

def obs(c, market="Abomsa", month="2025-01-15"):
    return c.execute("""SELECT obs_id FROM v_observation WHERE market=%s AND commodity='Barley'
        AND price_type='Retail' AND obs_date=%s""", [market, month]).fetchone()[0]
