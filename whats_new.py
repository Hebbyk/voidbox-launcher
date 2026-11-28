"""
whats_new.py - which patch notes to show. The notes live inside the app (changelog.py), not in the installer or the
GitHub release text. They pop up once, the first time a newer version starts, and can be reopened from Settings.
"""
import i18n
import instances
from changelog import NOTES

LAST_SEEN_KEY = "last_seen_version"
MAX_SHOWN = 3


def _tuple(v: str) -> tuple:
    out = []
    for part in str(v).split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out)


def _gt(a: str, b: str) -> bool:
    x, y = _tuple(a), _tuple(b)
    n = max(len(x), len(y))
    return x + (0,) * (n - len(x)) > y + (0,) * (n - len(y))


def versions_to_show(current: str) -> list[str]:
    """Versions with notes newer than the one last shown, up to and including the running one, newest first.
    A brand-new install (no launcher data yet) sees nothing; an existing player who updated from a build that
    didn't record the last version sees just the current one."""
    last = i18n._read_config().get(LAST_SEEN_KEY)
    if not last:
        if not instances._registry_path().exists():
            return []
        return [current] if current in NOTES else []
    found = [v for v in NOTES if _gt(v, last) and not _gt(v, current)]
    found.sort(key=_tuple, reverse=True)
    return found[:MAX_SHOWN]


def mark_seen(version: str) -> None:
    cfg = i18n._read_config()
    if cfg.get(LAST_SEEN_KEY) != version:
        cfg[LAST_SEEN_KEY] = version
        i18n._write_config(cfg)


def notes_for(version: str, lang: str) -> list[str]:
    entry = NOTES.get(version) or {}
    return list(entry.get(lang) or entry.get("en") or [])
