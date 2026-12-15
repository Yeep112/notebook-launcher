"""v1.3.0：Yeep Hub 卡片的即時數據、「用 Notebook Launcher 打開（…）」（照 Yeep Hub docs/integration.md 的檔案格式；這個 launcher 不用 yeep-core）。"""
import json
import os
import time

import pytest


@pytest.fixture
def yeep(launcher, tmp_path, monkeypatch):
    monkeypatch.setenv("YEEP_MSG_DIR", str(tmp_path / "inbox"))
    monkeypatch.setenv("YEEPHUB_STATUS_DIR", str(tmp_path / "status"))
    monkeypatch.setattr(launcher, "DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(launcher, "log_text", lambda kind, text: None)
    os.makedirs(tmp_path / "data")
    return launcher


def _send(tmp_path, ctx, kind="open", t=None, to="notebook", name="0001.json"):
    box = tmp_path / "inbox" / "notebook"
    box.mkdir(parents=True, exist_ok=True)
    msg = {"yeepmsg": 1, "id": name[:4], "from": "yeephub", "to": to, "kind": kind, "t": t or time.time(),
           "context": ctx, "text": "x"}
    (box / name).write_text(json.dumps(msg), encoding="utf-8")


def _file(tmp_path, name):
    p = tmp_path / "files" / name
    p.parent.mkdir(exist_ok=True)
    p.write_text("x", encoding="utf-8")
    return str(p)


def test_tests_never_touch_real_yeep(launcher, monkeypatch, tmp_path):
    monkeypatch.delenv("YEEP_MSG_DIR", raising=False)
    monkeypatch.delenv("YEEPHUB_STATUS_DIR", raising=False)
    monkeypatch.setenv("LAUNCHER_DATA_DIR", str(tmp_path))
    assert launcher.yeep_dir("inbox") == os.path.join(str(tmp_path), "Yeep", "inbox")
    assert launcher.yeep_dir("status") == os.path.join(str(tmp_path), "Yeep", "status")


def test_status_card(yeep, tmp_path):
    p = _file(tmp_path, "P038_RT.ipynb")
    yeep.remember_file(p)
    out = yeep.write_hub_status(p, now=1000.0)
    data = json.loads(open(out, encoding="utf-8").read())
    assert data["items"][0] == {"label": "最近打開", "value": "P038_RT.ipynb"}
    assert data["context"] == {"notebook": "P038_RT", "sample": "P038"}
    assert str(tmp_path / "files") not in json.dumps(data, ensure_ascii=False)      # 卡片上沒有完整路徑
    weird = _file(tmp_path, "a..b.ipynb")
    data = json.loads(open(yeep.write_hub_status(weird), encoding="utf-8").read())
    assert "context" not in data                                                     # 不安全的名字不放


def test_open_from_message_only_recent(yeep, tmp_path):
    p1, p2 = _file(tmp_path, "P038_RT.ipynb"), _file(tmp_path, "Q101.ipynb")
    yeep.remember_file(p1)
    yeep.remember_file(p2)
    assert yeep.recent_files()[0] == p2
    _send(tmp_path, {"notebook": "p038_rt"}, name="0001.json")
    _send(tmp_path, {"notebook": "../../Windows/x"}, name="0002.json")                # 不安全：丟掉
    _send(tmp_path, {"notebook": "P038_RT"}, t=time.time() - 8 * 86400, name="0003.json")   # 過期：丟掉
    _send(tmp_path, {"notebook": "P038_RT"}, to="other", name="0004.json")             # 不是給我的
    hit, said = yeep.file_from_messages()
    assert hit == p1 and "P038_RT.ipynb" in said
    assert os.listdir(tmp_path / "inbox" / "notebook") == []                             # 拿了就刪
    log = [json.loads(x) for x in (tmp_path / "inbox" / "_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["id"] for e in log] == ["0001", "0002"] and all(e["event"] == "taken" for e in log)
    said_apps = json.loads((tmp_path / "inbox" / "_apps" / "notebook.json").read_text(encoding="utf-8"))
    assert said_apps["msg"] == 1 and said_apps["version"] == yeep.VERSION
    _send(tmp_path, {"notebook": "Z999"}, name="0005.json")
    hit, said = yeep.file_from_messages()
    assert hit is None and "沒有" in said                                           # 找不到：說，不亂開
    assert yeep.file_from_messages() == (None, "")


def test_missing_recent_file_is_dropped(yeep, tmp_path):
    p = _file(tmp_path, "P038_RT.ipynb")
    yeep.remember_file(p)
    os.remove(p)
    assert yeep.recent_files() == []


def test_sample_matches_recent_notebook(yeep, tmp_path):
    a, b = _file(tmp_path, "P038_fit.ipynb"), _file(tmp_path, "P038_old.ipynb")
    yeep.remember_file(b)
    yeep.remember_file(a)
    _send(tmp_path, {"sample": "p038"})                           # 從 LowTempAnalysis 的樣品編號：最近的那本
    assert yeep.file_from_messages()[0] == a
    assert yeep.ACCEPTS == ("notebook", "sample")
