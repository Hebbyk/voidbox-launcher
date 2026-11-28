"""
updater.py - downloads a new Voidbox Launcher release in the background and installs it without the wizard.

Flow (see gui.py): the launcher finds a newer GitHub release -> download() fetches the MSI into the temp folder and
checks it against the SHA-256 GitHub publishes for the file -> the banner says it's ready -> apply() starts a small
hidden PowerShell helper and the launcher exits. The helper waits until the launcher process has ended (the
installer can't replace files that are in use), runs  msiexec /i <msi> /passive  (a small progress bar, no
questions), and starts the new launcher again (unless the player was just closing it).
Downloads without a published hash are never installed this way - the old "Update now" wizard path stays for those.
"""
import os
import subprocess
import tempfile
from pathlib import Path

import core
import i18n

CFG_KEY = "auto_update_on_close"


class UpdateError(Exception):
    pass


def auto_install_enabled() -> bool:
    return bool(i18n._read_config().get(CFG_KEY, False))


def set_auto_install(on: bool) -> None:
    cfg = i18n._read_config()
    cfg[CFG_KEY] = bool(on)
    i18n._write_config(cfg)


def update_dir() -> Path:
    return Path(tempfile.gettempdir()) / "VoidboxLauncher-update"


def download(rel: dict, on_progress=None) -> Path:
    """Downloads the release's MSI (resumes nothing, but an already-complete verified file is reused). Needs the
    SHA-256 from GitHub; raises UpdateError without it."""
    if not rel.get("sha256"):
        raise UpdateError("GitHub published no hash for this installer, so it isn't installed automatically.")
    dest = update_dir() / rel["name"]
    core.download_file(rel["url"], dest, sha256=rel["sha256"], expected_size=rel.get("size"), on_progress=on_progress)
    return dest


def _ps(s) -> str:
    """A PowerShell single-quoted string literal."""
    return "'" + str(s).replace("'", "''") + "'"


def build_script(msi, exe, pid: int, log, relaunch: bool) -> str:
    return "\n".join([
        "$ErrorActionPreference = 'Continue'",
        f"$log = {_ps(log)}",
        f"$msi = {_ps(msi)}",
        f"$exe = {_ps(exe)}",
        f"$procId = {int(pid)}",
        "function Log($m) { try { Add-Content -Path $log -Value (\"{0}  {1}\" -f (Get-Date -Format s), $m) } catch {} }",
        "try {",
        "  Log \"waiting for the launcher (pid $procId) to close\"",
        "  try { Wait-Process -Id $procId -Timeout 90 -ErrorAction Stop } catch { Log \"wait: $_\" }",
        "  Start-Sleep -Milliseconds 800",
        "  Log \"installing $msi\"",
        "  $p = Start-Process -FilePath 'msiexec.exe' -ArgumentList \"/i `\"$msi`\" /passive /norestart\" -Wait -PassThru",
        "  Log \"msiexec finished, exit code $($p.ExitCode)\"",
        "} catch { Log \"error: $_\" }",
        ("if (Test-Path -LiteralPath $exe) { Start-Process -FilePath $exe; Log 'launcher started again' } "
         "else { Log \"launcher not found at $exe\" }") if relaunch else "Log 'done (launcher not restarted)'",
        "",
    ])


def log_path() -> Path:
    return i18n.config_path().parent / "logs" / "update.log"


def apply(msi, exe=None, relaunch: bool = True) -> Path:
    """Starts the hidden installer helper and returns. The caller must exit the launcher right after."""
    msi = Path(msi)
    if not msi.is_file():
        raise UpdateError(f"The downloaded installer is gone: {msi}")
    import sys
    exe = exe or sys.executable
    lp = log_path()
    lp.parent.mkdir(parents=True, exist_ok=True)
    script = update_dir() / "apply_update.ps1"
    script.write_text(build_script(msi, exe, os.getpid(), lp, relaunch), encoding="utf-8-sig")  # BOM: PowerShell reads UTF-8
    flags = 0x00000008 | 0x08000000 | 0x00000200       # DETACHED_PROCESS | CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                          "-File", str(script)], creationflags=flags, close_fds=True)
    except OSError as e:
        raise UpdateError(f"Couldn't start the installer helper: {e}")
    return script
