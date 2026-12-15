"""Tests for the in-app updater (ported from smart-citizen's #211 updater).

The pure helpers are tested directly. The check and download workers run
synchronously (``run()`` on the test thread) against ``file://`` URLs, so
nothing touches the network. ``installer.iss`` is read as text to pin the
pieces the silent auto-update path depends on.
"""
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from utils import app_updater  # noqa: E402
from utils.app_updater import (  # noqa: E402
    AppUpdateCheckWorker,
    AppUpdateDownloadWorker,
    download_progress_message,
    is_newer,
    parse_version,
    pick_installer_asset,
)


class TestParseVersion:
    @pytest.mark.parametrize("text,expected", [
        ("0.11.0", (0, 11, 0)),
        ("v0.11.0", (0, 11, 0)),
        ("V1.2.3", (1, 2, 3)),
        ("  0.12.0  ", (0, 12, 0)),
        ("0.12", (0, 12, 0)),
        ("1.2.3.4", (1, 2, 3)),
        ("v100.200.300", (100, 200, 300)),
    ])
    def test_parses(self, text, expected):
        assert parse_version(text) == expected

    @pytest.mark.parametrize("text", ["", "0", "garbage", "0.9.3-rc1"])
    def test_unparseable(self, text):
        assert parse_version(text) is None


class TestIsNewer:
    def test_newer(self):
        assert is_newer("v0.12.0", "0.11.0")
        assert is_newer("0.11.1", "0.11.0")
        assert is_newer("1.0.0", "0.99.99")
        assert is_newer("0.10.0", "0.9.9")  # numeric, not string, compare

    def test_not_newer(self):
        assert not is_newer("v0.11.0", "0.11.0")
        assert not is_newer("0.10.2", "0.11.0")

    def test_garbage_fails_safe(self):
        assert not is_newer("garbage", "0.11.0")
        assert not is_newer("0.12.0", "garbage")
        assert not is_newer("", "")


DL = "https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/"


def _asset(name, url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/dl", size=1000):
    return {"name": name, "browser_download_url": url, "size": size}


class TestPickInstallerAsset:
    def test_real_release_asset_name(self):
        # The name the v0.11.0 release actually carries.
        assets = [_asset("SCProfileEditor-v0.11.0-Setup.exe", size=55_000_000)]
        assert pick_installer_asset(assets) == (DL + "dl", 55_000_000, "")

    def test_none_and_empty(self):
        assert pick_installer_asset(None) is None
        assert pick_installer_asset([]) is None

    def test_among_other_assets(self):
        assets = [
            _asset("SCProfileEditor-v0.12.0.zip", url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/zip"),
            _asset("checksums.txt", url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/txt"),
            _asset("SCProfileEditor-v0.12.0-Setup.exe", url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/exe"),
        ]
        assert pick_installer_asset(assets) == (DL + "exe", 1000, "")

    def test_case_insensitive(self):
        assert pick_installer_asset([_asset("scprofileeditor-v0.12.0-setup.EXE")])

    @pytest.mark.parametrize("name", [
        "SCProfileEditor-v0.12.0-Setup.exe.sig",
        "not-SCProfileEditor-v0.12.0-Setup.exe",
        "SmartCitizen-3.0.0-Setup.exe",
        "SCProfileEditor-v0.12.0.exe",
    ])
    def test_rejects_look_alikes(self, name):
        assert pick_installer_asset([_asset(name)]) is None

    def test_malformed_entries_skipped(self):
        assets = [
            None,
            "just-a-string",
            {"name": "SCProfileEditor-v0.12.0-Setup.exe",
             "browser_download_url": "https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/bad", "size": "nope"},
            _asset("SCProfileEditor-v0.12.0-Setup.exe", url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/good"),
        ]
        assert pick_installer_asset(assets) == (DL + "good", 1000, "")

    @pytest.mark.parametrize("url", [
        "https://example.com/SCProfileEditor-v0.12.0-Setup.exe",
        "http://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/x.exe",
        "https://github.com/someone-else/sc-profile-editor/releases/download/v0.12.0/x.exe",
    ])
    def test_rejects_other_hosts(self, url):
        assert pick_installer_asset([_asset("SCProfileEditor-v0.12.0-Setup.exe", url=url)]) is None

    def test_reads_sha256_digest(self):
        a = _asset("SCProfileEditor-v0.12.0-Setup.exe")
        a["digest"] = "sha256:" + "AB" * 32
        assert pick_installer_asset([a])[2] == "ab" * 32

    @pytest.mark.parametrize("digest", ["", "md5:abc", "sha256:xyz", None])
    def test_unusable_digest_is_empty(self, digest):
        a = _asset("SCProfileEditor-v0.12.0-Setup.exe")
        a["digest"] = digest
        assert pick_installer_asset([a])[2] == ""

    def test_missing_url_and_size(self):
        assert pick_installer_asset([{"name": "SCProfileEditor-v1.0.0-Setup.exe"}]) is None
        only_url = {"name": "SCProfileEditor-v1.0.0-Setup.exe",
                    "browser_download_url": "https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/exe"}
        assert pick_installer_asset([only_url]) == (DL + "exe", 0, "")


def test_progress_message():
    mb = 1024 * 1024
    assert download_progress_message(42 * mb, 100 * mb) == "42.0 / 100.0 MB"
    assert download_progress_message(5 * mb, 0) == "5.0 MB"


def test_can_self_install_needs_frozen_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert app_updater.can_self_install() is False
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert app_updater.can_self_install() is True
    monkeypatch.setattr(sys, "platform", "linux")
    assert app_updater.can_self_install() is False


# ── Workers, run synchronously against file:// URLs ─────────────────────────

def _run_check(tmp_path, payload, current="0.11.0", monkeypatch=None):
    path = tmp_path / "latest.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload))
    monkeypatch.setattr(app_updater, "get_version", lambda: current)
    worker = AppUpdateCheckWorker(api_url=path.as_uri())
    got = {"available": None, "up_to_date": None, "error": None, "finished": 0}
    worker.update_available.connect(lambda *a: got.__setitem__("available", a))
    worker.up_to_date.connect(lambda v: got.__setitem__("up_to_date", v))
    worker.check_error.connect(lambda m: got.__setitem__("error", m))
    worker.check_finished.connect(lambda: got.__setitem__("finished", got["finished"] + 1))
    worker.run()
    return got


class TestCheckWorker:
    def test_update_available(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, {
            "tag_name": "v0.12.0",
            "html_url": "https://github.com/x/releases/tag/v0.12.0",
            "body": "## Notes",
            "assets": [_asset("SCProfileEditor-v0.12.0-Setup.exe",
                              url="https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/v0.12.0/setup.exe", size=99)],
        }, monkeypatch=monkeypatch)
        assert got["available"] == ("0.12.0", "https://github.com/x/releases/tag/v0.12.0",
                                    "## Notes", DL + "setup.exe", 99, "")
        assert got["up_to_date"] is None and got["error"] is None
        assert got["finished"] == 1

    def test_update_without_installer_asset(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, {"tag_name": "v0.12.0", "html_url": "u"},
                         monkeypatch=monkeypatch)
        assert got["available"] == ("0.12.0", "u", "", "", 0, "")

    def test_up_to_date(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, {"tag_name": "v0.11.0"}, monkeypatch=monkeypatch)
        assert got["up_to_date"] == "0.11.0"
        assert got["available"] is None and got["finished"] == 1

    def test_older_release_is_up_to_date(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, {"tag_name": "v0.11.0"}, current="0.12.0",
                         monkeypatch=monkeypatch)
        assert got["up_to_date"] == "0.12.0"

    def test_missing_tag_is_error(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, {"html_url": "u"}, monkeypatch=monkeypatch)
        assert "tag_name" in got["error"] and got["finished"] == 1

    def test_bad_json_is_error(self, tmp_path, monkeypatch):
        got = _run_check(tmp_path, "not json", monkeypatch=monkeypatch)
        assert got["error"] and got["finished"] == 1

    def test_unreachable_is_error(self, tmp_path, monkeypatch):
        monkeypatch.setattr(app_updater, "get_version", lambda: "0.11.0")
        worker = AppUpdateCheckWorker(api_url=(tmp_path / "missing.json").as_uri())
        errors, finished = [], []
        worker.check_error.connect(errors.append)
        worker.check_finished.connect(lambda: finished.append(1))
        worker.run()
        assert errors and finished == [1]


class TestDownloadWorker:
    def _run(self, url, dest):
        worker = AppUpdateDownloadWorker(url, 0, dest_dir=dest)
        got = {"progress": [], "path": None, "error": None, "done": 0}
        worker.progress.connect(lambda d, t, m: got["progress"].append((d, t)))
        worker.download_finished.connect(lambda p: got.__setitem__("path", p))
        worker.download_error.connect(lambda m: got.__setitem__("error", m))
        worker.download_done.connect(lambda: got.__setitem__("done", got["done"] + 1))
        worker.run()
        return got

    def test_downloads_whole_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(app_updater, "DOWNLOAD_CHUNK_BYTES", 1024)
        src = tmp_path / "src" / "SCProfileEditor-v0.12.0-Setup.exe"
        src.parent.mkdir()
        data = os.urandom(5000)
        src.write_bytes(data)
        dest = tmp_path / "dest"
        got = self._run(src.as_uri(), dest)
        assert got["error"] is None and got["done"] == 1
        out = Path(got["path"])
        assert out.name == "SCProfileEditor-v0.12.0-Setup.exe"
        assert out.read_bytes() == data
        assert not list(dest.glob("*.part"))
        assert got["progress"][-1][0] == 5000
        assert len(got["progress"]) == 5

    def test_checksum_match_and_mismatch(self, tmp_path):
        import hashlib
        src = tmp_path / "SCProfileEditor-v0.12.0-Setup.exe"
        src.write_bytes(b"installer bytes")
        good = hashlib.sha256(b"installer bytes").hexdigest()
        ok = AppUpdateDownloadWorker(src.as_uri(), 0, dest_dir=tmp_path / "a",
                                     expected_sha256=good.upper())
        paths = []
        ok.download_finished.connect(paths.append)
        ok.run()
        assert paths and Path(paths[0]).read_bytes() == b"installer bytes"

        bad = AppUpdateDownloadWorker(src.as_uri(), 0, dest_dir=tmp_path / "b",
                                      expected_sha256="0" * 64)
        errors, done = [], []
        bad.download_error.connect(errors.append)
        bad.download_finished.connect(done.append)
        bad.run()
        assert errors and "SHA-256" in errors[0] and not done
        assert not list((tmp_path / "b").glob("*"))

    def test_failure_leaves_no_part_file(self, tmp_path):
        dest = tmp_path / "dest"
        got = self._run((tmp_path / "nope-Setup.exe").as_uri(), dest)
        assert got["error"] and got["path"] is None and got["done"] == 1
        assert not list(dest.glob("*"))

    def test_cancel_leaves_no_file(self, tmp_path, monkeypatch):
        src = tmp_path / "SCProfileEditor-v0.12.0-Setup.exe"
        src.write_bytes(b"x" * 4096)
        dest = tmp_path / "dest"
        worker = AppUpdateDownloadWorker(src.as_uri(), 0, dest_dir=dest)
        monkeypatch.setattr(worker, "isInterruptionRequested", lambda: True)
        errors = []
        worker.download_error.connect(errors.append)
        worker.run()
        assert errors and "cancel" in errors[0].lower()
        assert not list(dest.glob("*"))


# ── installer.iss: what the silent auto-update depends on ───────────────────

def _code_section():
    text = (Path(ROOT) / "installer.iss").read_text(encoding="utf-8")
    return text, text.split("[Code]", 1)[1]


def test_installer_args_match_installer():
    assert "/SUPPRESSMSGBOXES" in app_updater.INSTALLER_ARGS
    assert "/AUTOUPDATE=1" in app_updater.INSTALLER_ARGS
    text, code = _code_section()
    assert "{param:AUTOUPDATE|0}" in code


def test_no_plain_msgbox_in_installer_code():
    """/SUPPRESSMSGBOXES answers only SuppressibleMsgBox; a plain MsgBox on the
    upgrade path would stall the silent update on a box nobody sees."""
    _, code = _code_section()
    code = re.sub(r"//[^\n]*|\{[^}]*\}|'[^']*'", "", code)
    assert not re.search(r"(?<![A-Za-z_])MsgBox\s*\(", code, re.IGNORECASE)


def test_installer_relaunches_after_auto_update():
    text, _ = _code_section()
    run = text.split("[Run]", 1)[1].split("[Code]", 1)[0]
    relaunch = [ln for ln in run.splitlines() if "Check: IsAutoUpdate" in ln]
    assert len(relaunch) == 1
    assert "skipifsilent" not in relaunch[0]
    assert "{#MyAppExeName}" in relaunch[0]


def test_release_asset_name_matches_picker():
    text, _ = _code_section()
    m = re.search(r"OutputBaseFilename=(\S+)", text)
    name = m.group(1).replace("{#MyAppVersion}", "0.12.0") + ".exe"
    assert pick_installer_asset([_asset(name)]) is not None


def test_installer_waits_on_the_apps_mutex():
    main_src = (Path(ROOT) / "src" / "main.py").read_text(encoding="utf-8")
    m = re.search(r'RUNNING_MUTEX_NAME = "([^"]+)"', main_src)
    assert m
    _, code = _code_section()
    assert f"CheckForMutexes('{m.group(1)}')" in code
    setup = code.split("function InitializeSetup", 1)[1]
    assert "WaitForAppToClose();" in setup.split("SuppressibleMsgBox", 1)[0]


def test_auto_install_needs_a_checksum():
    mw = (Path(ROOT) / "src" / "gui" / "main_window.py").read_text(encoding="utf-8")
    assert "can_auto_update = bool(asset_url) and bool(asset_sha256) and can_self_install()" in mw
