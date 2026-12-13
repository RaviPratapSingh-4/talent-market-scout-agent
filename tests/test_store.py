import contextlib

import app.store as store_mod
from app.nodes.intake import intake
from app.nodes.save_prefs import save_prefs

def open_store(monkeypatch, path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PREFS_DB", str(path))
    stack = contextlib.ExitStack()
    return store_mod._build(stack), stack

def test_preferences_survive_a_restart(monkeypatch, tmp_path):
    db = tmp_path / "prefs.sqlite"
    s1, st1 = open_store(monkeypatch, db)
    save_prefs({"user_id": "u", "explicit": {"currency": "INR"}}, store=s1)
    st1.close()                                                    # "process exits"
    s2, st2 = open_store(monkeypatch, db)
    out = intake({"user_id": "u", "request": {"role": "Data Analyst", "location": "Pune"}}, store=s2)
    assert out["request"]["currency"] == "INR" and out["explicit"] == {}
    assert any("saved preference: currency" in n for n in out["run_notes"])
    st2.close()

def test_only_stated_prefs_are_saved_and_users_are_separate(monkeypatch, tmp_path):
    s, st = open_store(monkeypatch, tmp_path / "p.sqlite")
    save_prefs({"user_id": "a", "explicit": {}}, store=s)          # nothing stated -> nothing saved
    assert s.get(("user_prefs", "a"), "profile") is None
    save_prefs({"user_id": "a", "explicit": {"remote": "remote"}}, store=s)
    assert s.get(("user_prefs", "b"), "profile") is None
    st.close()

def test_bad_database_url_falls_back_to_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody:x@127.0.0.1:1/none")
    monkeypatch.setenv("PREFS_DB", str(tmp_path / "f.sqlite"))
    with contextlib.ExitStack() as st:
        store_mod._build(st)
        assert store_mod.BACKEND == "sqlite"
