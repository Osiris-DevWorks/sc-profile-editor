"""Check GitHub Releases for a newer SC Profile Editor installer.

Ported from Smart Citizen's ``src/utils/app_updater.py``. Hits the public
``/releases/latest`` endpoint (no auth), reads ``tag_name``, ``html_url``,
``body`` and the Setup.exe asset from the JSON payload, and compares the tag
with the running version from ``VERSION.TXT``. The check and the installer
download both run on ``QThread`` workers so the UI never blocks on the
network.

GitHub allows 60 unauthenticated requests an hour per IP; the app checks once
per launch plus whenever the user clicks Check for Updates, far under that.

The pure helpers (``parse_version``, ``is_newer``, ``pick_installer_asset``,
``download_progress_message``) have no Qt dependency so they are unit tested
directly.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal

from utils.version import get_version

logger = logging.getLogger(__name__)

GITHUB_API_URL = (
    "https://api.github.com/repos/Osiris-DevWorks/sc-profile-editor/releases/latest"
)
RELEASES_PAGE_URL = "https://github.com/Osiris-DevWorks/sc-profile-editor/releases/latest"
REQUEST_TIMEOUT_SECONDS = 10
DOWNLOAD_CHUNK_BYTES = 256 * 1024

# Release-asset name of the Windows installer, e.g.
# SCProfileEditor-v0.11.0-Setup.exe (installer.iss OutputBaseFilename).
# Anchored full match so any other asset (zips, checksums) is never picked.
_INSTALLER_ASSET_RE = re.compile(r"scprofileeditor-v?.+-setup\.exe", re.IGNORECASE)
# The only place an installer is downloaded from: this repo's release assets.
# An asset URL anywhere else is ignored, so a tampered payload can't point
# the updater at another host.
RELEASE_DOWNLOAD_PREFIX = (
    "https://github.com/Osiris-DevWorks/sc-profile-editor/releases/download/"
)

# Switches for the downloaded installer. /SILENT shows only a progress bar,
# /SUPPRESSMSGBOXES answers installer.iss's "already installed" box with its
# default (upgrade), /AUTOUPDATE=1 makes installer.iss relaunch the app when
# it finishes (the normal launch checkbox is skipped on silent runs).
INSTALLER_ARGS = "/SILENT /NORESTART /SUPPRESSMSGBOXES /AUTOUPDATE=1"


def _user_agent() -> str:
    return f"SCProfileEditor/{get_version()}"


def parse_version(s: str) -> Optional[tuple[int, int, int]]:
    """Parse ``major.minor[.patch]`` (optionally ``v``-prefixed) into a tuple.

    Returns ``None`` when the input can't be parsed, which callers treat as
    "can't compare" rather than "equal", so a malformed tag never prompts.
    """
    if not s:
        return None
    s = s.strip().lstrip("vV")
    parts = s.split(".")
    if len(parts) < 2:
        return None
    try:
        nums = [int(p) for p in parts[:3]]
    except ValueError:
        return None
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def is_newer(latest: str, current: str) -> bool:
    """True only if *latest* is strictly newer than *current*.

    Unparseable input on either side returns False, so the app never prompts
    on garbage.
    """
    lt = parse_version(latest)
    ct = parse_version(current)
    if lt is None or ct is None:
        return False
    return lt > ct


def pick_installer_asset(assets) -> Optional[tuple[str, int, str]]:
    """Return ``(download_url, size_bytes, sha256_hex)`` of the Setup.exe, or None.

    *assets* is the ``assets`` array of a GitHub release payload. Only an
    asset served from this repo's release downloads counts. ``sha256_hex`` is
    GitHub's ``digest`` for the asset (``"sha256:<hex>"``), or "" when the
    release predates GitHub publishing digests. A release without the
    installer (or with malformed entries) returns None, and the caller falls
    back to opening the release page.
    """
    if not assets:
        return None
    for asset in assets:
        try:
            name = (asset.get("name") or "").strip()
            url = (asset.get("browser_download_url") or "").strip()
            size = int(asset.get("size") or 0)
            digest = (asset.get("digest") or "").strip()
        except (AttributeError, TypeError, ValueError):
            continue
        if not (url.startswith(RELEASE_DOWNLOAD_PREFIX)
                and _INSTALLER_ASSET_RE.fullmatch(name)):
            continue
        sha256 = ""
        if digest.lower().startswith("sha256:"):
            candidate = digest[7:].strip().lower()
            if re.fullmatch(r"[0-9a-f]{64}", candidate):
                sha256 = candidate
        return (url, size, sha256)
    return None


def can_self_install() -> bool:
    """True when this is an installed (PyInstaller) build on Windows.

    Running from source there is no installed copy for the Setup.exe to
    replace, so the update prompt offers the release page instead.
    """
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def download_progress_message(done: int, total: int) -> str:
    """Byte progress for the progress dialog, e.g. '42.5 / 118.3 MB'."""
    mb = 1024 * 1024
    if total > 0:
        return f"{done / mb:.1f} / {total / mb:.1f} MB"
    return f"{done / mb:.1f} MB"


class AppUpdateCheckWorker(QThread):
    """Ask GitHub Releases for the latest SC Profile Editor version.

    Emits one of ``update_available`` / ``up_to_date`` / ``check_error``, then
    always ``check_finished`` so the owner can clean up.
    """

    # (latest_version, release_page_url, body, asset_url, asset_size_bytes,
    # asset_sha256). asset_url is "" (size 0) when the release has no
    # installer asset; asset_sha256 is "" when GitHub gave no digest.
    update_available = pyqtSignal(str, str, str, str, int, str)
    up_to_date = pyqtSignal(str)        # (current_version)
    check_error = pyqtSignal(str)       # (error_message)
    check_finished = pyqtSignal()

    def __init__(self, parent=None, api_url: str = GITHUB_API_URL):
        super().__init__(parent)
        self._api_url = api_url

    def run(self) -> None:
        try:
            self._check()
        finally:
            self.check_finished.emit()

    def _check(self) -> None:
        current = get_version()
        try:
            req = urllib.request.Request(
                self._api_url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": _user_agent(),
                },
            )
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                payload = json.load(resp)
        except Exception as e:
            msg = f"{type(e).__name__}: {e}"
            logger.warning(f"App update check failed: {msg}")
            self.check_error.emit(msg)
            return

        if not isinstance(payload, dict):
            self.check_error.emit("Unexpected release payload")
            return

        tag = (payload.get("tag_name") or "").strip()
        url = (payload.get("html_url") or "").strip() or RELEASES_PAGE_URL
        body = (payload.get("body") or "").strip()
        if not tag:
            self.check_error.emit("Release payload missing tag_name")
            return

        if is_newer(tag, current):
            latest = tag.lstrip("vV")
            asset = pick_installer_asset(payload.get("assets"))
            asset_url, asset_size, asset_sha256 = asset if asset else ("", 0, "")
            logger.info(
                f"App update available: {latest} (current {current}, "
                f"installer asset: {'yes' if asset_url else 'no'})"
            )
            self.update_available.emit(
                latest, url, body, asset_url, asset_size, asset_sha256
            )
        else:
            logger.info(f"App is up to date at {current}")
            self.up_to_date.emit(current)


class AppUpdateDownloadWorker(QThread):
    """Download the release installer to a temp folder, with progress.

    Streams the Setup.exe to ``%TEMP%\\SCProfileEditor-Update\\`` through a
    ``.part`` file that is renamed only once complete, so a half download can
    never be run. Emits ``progress(done, total, message)``, then one of
    ``download_finished(path)`` / ``download_error(message)``, then always
    ``download_done``. Cancel with ``requestInterruption()``.
    """

    progress = pyqtSignal(int, int, str)   # (done_bytes, total_bytes, message)
    download_finished = pyqtSignal(str)    # (installer_path)
    download_error = pyqtSignal(str)       # (error_message)
    download_done = pyqtSignal()

    def __init__(self, url: str, expected_size: int = 0, parent=None,
                 dest_dir: Optional[Path] = None, expected_sha256: str = ""):
        super().__init__(parent)
        self._url = url
        self._expected_size = expected_size
        self._expected_sha256 = (expected_sha256 or "").lower()
        self._dest_dir = dest_dir

    def run(self) -> None:
        part = None
        try:
            dest_dir = self._dest_dir or (
                Path(tempfile.gettempdir()) / "SCProfileEditor-Update"
            )
            dest_dir.mkdir(parents=True, exist_ok=True)
            name = Path(urllib.parse.urlsplit(self._url).path).name
            if not name.lower().endswith(".exe"):
                name = "SCProfileEditor-Setup.exe"
            target = dest_dir / name
            part = target.with_name(target.name + ".part")

            req = urllib.request.Request(
                self._url,
                headers={
                    "Accept": "application/octet-stream",
                    "User-Agent": _user_agent(),
                },
            )
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                if total <= 0:
                    total = self._expected_size
                done = 0
                hasher = hashlib.sha256()
                with open(part, "wb") as fh:
                    while True:
                        if self.isInterruptionRequested():
                            raise InterruptedError("Download cancelled")
                        chunk = resp.read(DOWNLOAD_CHUNK_BYTES)
                        if not chunk:
                            break
                        fh.write(chunk)
                        hasher.update(chunk)
                        done += len(chunk)
                        self.progress.emit(
                            done, total, download_progress_message(done, total)
                        )
            if self.isInterruptionRequested():
                raise InterruptedError("Download cancelled")
            if self._expected_sha256 and hasher.hexdigest() != self._expected_sha256:
                raise ValueError(
                    "Downloaded installer does not match the release's SHA-256 "
                    "checksum; it was deleted"
                )
            part.replace(target)
            logger.info(f"Update installer downloaded to {target}")
            self.download_finished.emit(str(target))
        except Exception as e:
            if part is not None:
                try:
                    part.unlink(missing_ok=True)
                except OSError:
                    pass
            msg = f"{type(e).__name__}: {e}"
            logger.warning(f"Update installer download failed: {msg}")
            self.download_error.emit(msg)
        finally:
            self.download_done.emit()


def launch_installer(installer_path: str) -> bool:
    """Start the downloaded installer silently. True if it started.

    Uses ShellExecuteW so Windows honors the installer's manifest (and would
    raise UAC if it ever needed it). Returns False on any launch failure.
    """
    if sys.platform != "win32":
        logger.error("Installer launch is only supported on Windows")
        return False
    try:
        import ctypes

        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "open", installer_path, INSTALLER_ARGS, None, 1
        )
    except Exception as e:  # pragma: no cover - Windows only
        logger.error(f"Update installer launch raised {type(e).__name__}: {e}")
        return False
    if ret <= 32:
        logger.error(
            f"Update installer launch failed or was declined "
            f"(ShellExecuteW returned {ret}) for {installer_path}"
        )
        return False
    logger.info(f"Update installer launched: {installer_path}")
    return True
