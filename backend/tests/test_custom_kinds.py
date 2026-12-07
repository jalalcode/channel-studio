from app.services import kinds
from app.services.script_parser import parse_script
from tests.test_api import data

RECIPE = {
    "name": "وصفة", "desc": "المكونات ثم الخطوات", "icon": "chef-hat", "accent": "#7bc043",
    "scenes": [
        {"screen": "", "said": "{title} في {n} خطوات", "share": 10},
        {"screen": "المكونات", "said": "تحتاج: ... و...", "share": 40},
        {"screen": "الطريقة", "said": "أولًا... ثم...", "share": 40},
        {"screen": "", "said": "{cta}", "share": 10},
    ],
    "designer": "checklist للمكونات",
}


def test_sanitize_drops_bad_entries_and_clamps():
    out = kinds.sanitize_custom([
        RECIPE,
        {"name": "", "scenes": RECIPE["scenes"]},                       # no name
        {"name": "قصير", "scenes": RECIPE["scenes"][:1]},                # one scene only
        "junk",
        {"name": "x" * 50, "id": "c_bad id", "icon": "nope", "accent": "red",
         "scenes": [{"said": "أ", "share": 500}, {"said": "ب", "share": "?"}, {"said": ""}]},
    ])
    assert len(out) == 2
    recipe, other = out
    assert recipe["id"].startswith("c_") and recipe["accent"] == "#7BC043" and recipe["icon"] == "chef-hat"
    assert recipe["auto"] == {"icons": True, "stats": True}
    assert len(other["name"]) == 24 and other["icon"] == "sparkles" and other["accent"] == "#E8744F"
    assert [s["share"] for s in other["scenes"]] == [100.0, 10.0]
    assert other["id"] != recipe["id"]
    assert kinds.sanitize_custom("nope") == []


def test_sanitize_keeps_ids_and_unique():
    a = kinds.sanitize_custom([{**RECIPE, "id": "c_abc"}, {**RECIPE, "id": "c_abc"}])
    assert a[0]["id"] == "c_abc" and a[1]["id"] != "c_abc"


def test_theme_from_accent_is_dark_and_tinted():
    t = kinds.theme_from_accent("#7BC043")
    assert t["accent"] == "#7BC043"
    for key in ("bg-1", "bg-2", "bg-3", "paper"):
        assert t[key].startswith("#") and len(t[key]) == 7
    assert int(t["bg-1"][1:3], 16) < 60 and int(t["paper"][1:3], 16) > 200


def test_custom_kind_end_to_end(client):
    assert data(client.patch("/api/studio", json={"kinds": [RECIPE]}))["success"]
    try:
        _use_recipe(client)
    finally:
        data(client.patch("/api/studio", json={"kinds": []}))


def _use_recipe(client):
    edit = data(client.get("/api/studio/kinds"))["data"]
    kid = edit["custom"][0]["id"]
    assert "explainer" in edit["builtin"] and edit["builtin"]["explainer"]["scenes"][0]["share"] >= 1

    meta = data(client.get("/api/meta"))["data"]
    mine = next(k for k in meta["kinds"] if k["id"] == kid)
    assert mine["custom"] and mine["name"] == "وصفة" and "<path" in mine["icon_svg"]

    v = data(client.post("/api/videos", json={"title": "كبسة دجاج", "kind": kid}))["data"]
    assert v["kind"] == kid
    v = data(client.post(f"/api/videos/{v['id']}/template"))["data"]
    assert "كبسة دجاج في" in v["script"] and "على الشاشة: المكونات" in v["script"]
    assert len(parse_script(v["script"])) == 4
    assert kinds.theme(kid)["accent"] == "#7BC043"

    # deleting the template sends its videos back to the default kind
    data(client.patch("/api/studio", json={"kinds": []}))
    assert kinds.valid(kid) == kinds.DEFAULT
    assert all(k["id"] != kid for k in data(client.get("/api/meta"))["data"]["kinds"])


def test_merge_import_renames_and_new_ids():
    mine = kinds.sanitize_custom([{**RECIPE, "id": "c_mine"}])
    file = kinds.export_file(mine)
    assert file["type"] == kinds.EXPORT_TYPE and "id" not in file["kinds"][0]
    merged, added, skipped = kinds.merge_import(mine, file)
    assert added == ["وصفة (2)"] and skipped == 0
    assert len({c["id"] for c in merged}) == 2 and merged[0]["id"] == "c_mine"
    # bare list, single kind, junk
    assert kinds.merge_import([], [RECIPE, "x", {"name": "a"}])[1:] == (["وصفة"], 2)
    assert kinds.merge_import([], RECIPE)[1] == ["وصفة"]
    assert kinds.merge_import([], {"hello": 1})[1] == []
    full = kinds.sanitize_custom([{**RECIPE, "name": f"ق{i}"} for i in range(kinds.MAX_CUSTOM)])
    assert kinds.merge_import(full, RECIPE)[1:] == ([], 1)


def test_export_import_api(client):
    assert data(client.patch("/api/studio", json={"kinds": [RECIPE]}))["success"]
    try:
        r = client.get("/api/studio/kinds/export")
        assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
        file = r.json()
        assert [k["name"] for k in file["kinds"]] == ["وصفة"]
        kid = data(client.get("/api/studio/kinds"))["data"]["custom"][0]["id"]
        assert client.get(f"/api/studio/kinds/export?ids={kid}").json()["kinds"][0]["icon"] == "chef-hat"
        assert client.get("/api/studio/kinds/export?ids=c_none").status_code == 404

        res = data(client.post("/api/studio/kinds/import", json=file))
        assert res["success"] and res["data"]["added"] == ["وصفة (2)"]
        names = [k["name"] for k in data(client.get("/api/meta"))["data"]["kinds"]]
        assert "وصفة" in names and "وصفة (2)" in names

        bad = client.post("/api/studio/kinds/import", json={"nope": 1})
        assert bad.status_code == 400 and not bad.json()["success"]
    finally:
        data(client.patch("/api/studio", json={"kinds": []}))
