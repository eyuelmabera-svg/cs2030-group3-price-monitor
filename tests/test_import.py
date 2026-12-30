import shutil, threading
from datetime import date
import psycopg, pytest
from app import importer, queries as q, review, rule
from conftest import DB, PARAMS, connect, obs


def test_duplicate_and_invalid_rows_are_rejected(tmp_path):
    shutil.copytree("data", tmp_path, dirs_exist_ok=True)
    f = tmp_path / "wfp_food_prices_eth.csv"
    lines = f.read_text(encoding="utf-8-sig").splitlines()
    invalid = lines[1].split(",")
    invalid[0], invalid[-2] = "2026-10-15", "-5"
    f.write_text("\n".join(lines + [lines[1], ",".join(invalid)]) + "\n")
    with connect("mm_importer") as c:
        result = importer.run(c, tmp_path)
    assert [r[1] for r in result["reasons"]] == ["duplicate row in file", "price is not positive"]


def test_second_import_preserves_data_and_history():
    with connect() as c:
        case, _ = review.file_case(c, obs(c, month="2025-02-15"), "normal", "TEST: before re-import")
        before = c.execute("SELECT count(*), sum(price), max(obs_id) FROM observation").fetchone()
        history = c.execute(review.STATUS).fetchall()
    with connect("mm_importer") as c:
        result = importer.run(c)
    assert (result["loaded"], result["already_present"], result["rejected"]) == (0, 66125, 0)
    with connect() as c:
        assert c.execute("SELECT count(*), sum(price), max(obs_id) FROM observation").fetchone() == before
        assert c.execute(review.STATUS).fetchall() == history
