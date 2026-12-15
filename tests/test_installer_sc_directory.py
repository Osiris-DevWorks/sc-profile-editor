"""installer.iss saves the Star Citizen profiles folder picked in Setup.

It used to write it from a ``CurFinished`` procedure, which is not an Inno
Setup event, so the write never ran. Text checks on the [Code] section.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = (ROOT / "src" / "utils" / "settings.py").read_text(encoding="utf-8")


def _code():
    text = (ROOT / "installer.iss").read_text(encoding="utf-8")
    code = text.split("[Code]", 1)[1]
    return re.sub(r"//[^\n]*", "", code)


def test_no_fake_event_procedures():
    code = _code()
    assert not re.search(r"procedure\s+CurFinished", code, re.IGNORECASE)


def test_written_at_post_install():
    code = _code()
    step = code.split("procedure CurStepChanged", 1)[1].split("end;\n\n", 1)[0]
    assert "ssPostInstall" in step and "SaveSCDirectoryChoice" in step


def test_silent_runs_keep_the_users_folder():
    code = _code()
    save = code.split("procedure SaveSCDirectoryChoice", 1)[1].split("\nend;", 1)[0]
    assert save.index("WizardSilent()") < save.index("RegWriteStringValue")


def test_registry_location_matches_app_settings():
    code = _code()
    assert 'QSettings("SC Tools", "Star Citizen Profile Viewer")' in SETTINGS
    assert "SettingsRegPath = 'Software\\SC Tools\\Star Citizen Profile Viewer';" in code
    assert '"sc_profiles_directory"' in SETTINGS
    assert "SCDirValueName = 'sc_profiles_directory';" in code
