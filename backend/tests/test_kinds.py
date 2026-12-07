import sqlite3

from sqlalchemy import create_engine, inspect

from app.services import kinds, storyboard
from app.services.script_parser import parse_script
from tests.test_api import data


def test_every_kind_has_a_parsable_starter_script():
    for k in kinds.KINDS:
        script = kinds.starter_script(k, "أفضل تطبيقات المونتاج", 45, "تابعني")
        scenes = parse_script(script)
        assert len(scenes) == len(kinds.KINDS[k]["scenes"])
        assert scenes[-1].narration == "تابعني"
        assert abs(sum(s.planned for s in scenes) - 45) < 1
        assert all(s.onscreen for s in scenes)
    assert "٣ أشياء" in kinds.starter_script("tips", "س", 45, "ت")


def test_kind_theme_and_unknown_kind():
    assert kinds.valid("nope") == kinds.DEFAULT
    assert kinds.theme("story")["accent"] == kinds.KINDS["story"]["theme"]["accent"]
    assert kinds.theme("story", "#123456")["accent"] == "#123456"


def test_automatic_design_follows_kind():
    scenes = parse_script("مشهد 1: عندي فكرة رائعة عن الوقت والمال كل يوم")
    with_icons = storyboard.automatic(scenes)
    without = storyboard.automatic(scenes, icons_on=False, stats_on=False)
    assert any(b["type"] == "icon" for b in with_icons[0]["beats"])
    assert all(b["type"] == "title" for b in without[0]["beats"])


def test_kind_on_videos(client):
    v = data(client.post("/api/videos", json={"title": "قصتي مع البرمجة", "kind": "story"}))["data"]
    assert v["kind"] == "story"
    v = data(client.post(f"/api/videos/{v['id']}/template"))["data"]
    assert "وفجأة" in v["script"]
    v = data(client.patch(f"/api/videos/{v['id']}", json={"kind": "bogus"}))["data"]
    assert v["kind"] == kinds.DEFAULT
    meta = data(client.get("/api/meta"))["data"]
    assert {k["id"] for k in meta["kinds"]} == set(kinds.KINDS)


def test_old_database_gets_the_kind_column(tmp_path, monkeypatch):
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE video (id VARCHAR PRIMARY KEY, title VARCHAR NOT NULL)")
    con.execute("INSERT INTO video VALUES ('a1', 'قديم')")
    con.commit()
    con.close()

    from app.core import db as dbmod

    monkeypatch.setattr(dbmod, "engine", create_engine(f"sqlite:///{db}"))
    dbmod._add_missing_columns()
    cols = {c["name"] for c in inspect(dbmod.engine).get_columns("video")}
    assert {"kind", "format"} <= cols
    assert sqlite3.connect(db).execute("SELECT kind FROM video").fetchone()[0] == "explainer"
