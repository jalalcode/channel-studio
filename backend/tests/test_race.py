"""Bar chart race videos: data parsing, flags, timing and the pipeline without a voice."""
import time

import pytest

from app.services import race, texts


def data(r):
    return r.json()


def test_wide_data_with_settings_and_flags():
    r = race.parse("""العنوان: أكبر الاقتصادات
الوصف: الناتج المحلي
المصدر: البنك الدولي
الأعمدة: 8
الختام: هل بلدك هنا؟ | تابعني
البيانات:
الاسم,2000,2010,2020
الولايات المتحدة,"10,250",15000,21000
الصين,1200,6000,14700
Germany,1950,3400,3900
Atlantis,1,2,3
""")
    assert r.errors == []
    assert (r.title, r.source, r.bars) == ("أكبر الاقتصادات", "البنك الدولي", 8)
    assert r.outro == ["هل بلدك هنا؟", "تابعني"]
    assert r.periods == ["2000", "2010", "2020"]
    assert [i.flag for i in r.items] == ["us", "cn", "de", ""]
    assert r.items[0].values == [10250, 15000, 21000]
    assert r.items[3].color.startswith("#")  # no flag: a palette colour


def test_tabs_arabic_digits_and_gaps():
    r = race.parse("البيانات:\nالاسم\t٢٠٠٠\t2001\t2002\t2003\nالمغرب\t١٠\t\t30\t\nمصر\t\t5\t6\t7\n")
    assert r.errors == []
    assert r.items[0].values == [10, 20, 30, 30]  # gap interpolated, the end holds the last value
    assert r.items[1].values == [0, 5, 6, 7]  # before its first value an item is not shown


def test_long_data_is_pivoted():
    r = race.parse("البيانات:\nالاسم,السنة,القيمة\nفرنسا,2001,5\nإسبانيا,2001,3\nفرنسا,2000,4\nإسبانيا,2000,6\n")
    assert r.errors == [] and r.periods == ["2000", "2001"]
    assert {i.name: i.values for i in r.items} == {"فرنسا": [4, 5], "إسبانيا": [6, 3]}


def test_explicit_flag_column():
    r = race.parse("البيانات:\nالاسم,العلم,2000,2001\nبلاد الشام,sy,1,2\nفريق,xx,3,4\n")
    assert [i.flag for i in r.items] == ["sy", ""]


def test_errors_explain_what_is_missing():
    assert "لا توجد بيانات" in race.parse("العنوان: شيء").errors[0]
    assert any("فترتين" in e for e in race.parse("البيانات:\nالاسم,2000\nأ,1\nب,2\n").errors)


def test_timing_fits_the_channel_length():
    r = race.parse(texts.race_template({}, "عنوان"))
    assert r.errors == [] and len(r.periods) == 5
    spp = race.seconds_per_period(r, 45)
    assert spp == 3.0  # (45 - 4) / 4 = 10.25 -> capped at 3 s a period
    r.seconds = 1.5
    assert race.seconds_per_period(r, 45) == 1.5
    st = race.story(r, 45, "#fff", {"bold": "", "medium": ""})
    assert st["mode"] == "race" and st["duration"] == pytest.approx(race.INTRO + 1.5 * 4 + race.OUTRO)
    assert st["items"][0]["flag"].endswith("/fr.svg")


def _motion_ready() -> bool:
    from app.motion.render import available

    return available()[0]


def wait_job(client, vid, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        v = data(client.get(f"/api/videos/{vid}"))["data"]
        if v["job"]["status"] != "running":
            return v
        time.sleep(0.3)
    raise AssertionError("job did not finish")


@pytest.mark.skipif(not _motion_ready(), reason="Chromium for Playwright is not installed")
def test_race_pipeline_needs_no_voice(client):
    v = data(client.post("/api/videos", json={"title": "أكثر الدول زيارة", "kind": "race"}))["data"]
    vid = v["id"]
    v = data(client.post(f"/api/videos/{vid}/template"))["data"]
    assert v["race"]["items"] == 14 and v["race"]["problems"] == []
    short = v["script"].replace("الاسم,2000,2005,2010,2015,2020", "الاسم,2000,2005").replace("الأعمدة: 10", "الأعمدة: 6")
    data(client.patch(f"/api/videos/{vid}", json={"script": short + "\nالثواني لكل فترة: 1"}))
    client.post(f"/api/videos/{vid}/advance")
    client.patch(f"/api/videos/{vid}", json={"checks": [True, True, True]})
    client.post(f"/api/videos/{vid}/advance")
    assert data(client.post(f"/api/videos/{vid}/voice"))["error"] == "no_voice"
    assert data(client.post(f"/api/videos/{vid}/advance"))["data"]["stage"] == 4  # no audio needed
    data(client.post(f"/api/videos/{vid}/render"))
    v = wait_job(client, vid)
    assert v["job"]["status"] == "done", v["job"]
    assert v["video_duration"] == pytest.approx(race.INTRO + 1 + race.OUTRO, abs=0.3)
    assert "تحقق من الأرقام" in v["job"]["message"]  # sample data is flagged
