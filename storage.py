"""
storage.py - where the launcher keeps its data, how big things are, moving an instance to another drive, and
cleaning up rollback snapshots.

Moving an instance: the files are copied to the new place and checked (file count + total size) BEFORE the registry
is pointed at them, and the old copy is deleted last. If anything fails or you cancel, the instance stays exactly
where it was and the half-made copy is removed. On the same drive the folder is simply renamed (instant).
Shared game files (shared\\) and Java (runtime\\) stay where they are - they're small compared to instances.
"""
import json
import os
import shutil
from pathlib import Path

import atomicio
import core
import i18n
import instances

CFG_KEY = "instances_dir"
ROLLBACK_DIRS = ("rollback", "rollback_pack", ".update_tmp", ".vc_tmp", ".pu_tmp")   # snapshots + leftovers
WORLD_BACKUPS_DIR = "world_backups"


class StorageError(Exception):
    pass


class Cancelled(StorageError):
    pass


# ---------------------------------------------------------------------------
# Where things live
# ---------------------------------------------------------------------------

def data_root() -> Path:
    return core.get_shared_cache_dir().parent


def default_instances_dir() -> Path:
    return data_root() / "instances"


def _cfg() -> dict:
    return i18n._read_config()


def new_instances_dir() -> Path:
    """Where NEW instances (and imported packs) are created. Defaults to the data folder; changed by the player."""
    p = _cfg().get(CFG_KEY)
    if isinstance(p, str) and p.strip():
        path = Path(p)
        try:
            path.mkdir(parents=True, exist_ok=True)
            return path
        except OSError:
            pass                                   # drive unplugged etc.: fall back rather than fail to create
    return default_instances_dir()


def set_new_instances_dir(path) -> Path:
    path = Path(path)
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".voidbox_write_test"
        probe.write_text("ok")
        probe.unlink()
    except OSError as e:
        raise StorageError(f"Can't write to that folder: {e}")
    cfg = _cfg()
    cfg[CFG_KEY] = str(path)
    i18n._write_config(cfg)
    return path


# ---------------------------------------------------------------------------
# Sizes
# ---------------------------------------------------------------------------

def dir_size(path, cancel=None) -> int:
    """Total bytes of regular files under path (symlinks/junctions are not followed)."""
    total, stack = 0, [str(path)]
    while stack:
        if cancel and cancel():
            raise Cancelled()
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            total += e.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def _instance_breakdown(root: Path) -> dict:
    """Sizes of the parts of one instance that matter for freeing space."""
    out = {"total": 0, "saves": 0, "mods": 0, "world_backups": 0, "rollbacks": 0}
    if not root.is_dir():
        return out
    try:
        children = list(os.scandir(root))
    except OSError:
        return out
    for e in children:
        try:
            if not e.is_dir(follow_symlinks=False):
                out["total"] += e.stat().st_size
                continue
        except OSError:
            continue
        if e.name == "minecraft":
            try:
                for m in os.scandir(e.path):
                    try:
                        size = dir_size(m.path) if m.is_dir(follow_symlinks=False) else m.stat().st_size
                    except OSError:
                        continue
                    out["total"] += size
                    if m.name == "saves":
                        out["saves"] += size
                    elif m.name == "mods":
                        out["mods"] += size
            except OSError:
                pass
            continue
        size = dir_size(e.path)
        out["total"] += size
        if e.name == WORLD_BACKUPS_DIR:
            out["world_backups"] += size
        elif e.name in ROLLBACK_DIRS:
            out["rollbacks"] += size
    return out


def scan(progress=None) -> dict:
    """{"root", "drive": (total, used, free), "instances": [...biggest first], "shared", "runtime", "orphans": [...]}.
    Slow on a big library - call from a background thread. progress(text) is called per instance."""
    say = progress or (lambda _t: None)
    root = data_root()
    registry = instances.list_instances()
    rows = []
    for inst in registry:
        say(inst.name)
        p = Path(inst.path)
        b = _instance_breakdown(p)
        b.update({"name": inst.name, "path": str(p), "exists": p.is_dir()})
        rows.append(b)
    rows.sort(key=lambda r: r["total"], reverse=True)
    say("shared")
    shared = dir_size(root / "shared")
    runtime = dir_size(root / "runtime")
    known = {os.path.normcase(os.path.abspath(r["path"])) for r in rows}
    orphans = []
    for base in {default_instances_dir(), new_instances_dir()}:
        if base.is_dir():
            for e in os.scandir(base):
                if e.is_dir() and os.path.normcase(os.path.abspath(e.path)) not in known:
                    orphans.append({"path": e.path, "total": dir_size(e.path)})
    try:
        du = shutil.disk_usage(root if root.exists() else root.parent)
        drive = (du.total, du.used, du.free)
    except OSError:
        drive = (0, 0, 0)
    return {"root": str(root), "drive": drive, "instances": rows, "shared": shared, "runtime": runtime,
            "orphans": orphans}


def drive_free(path) -> int:
    p = Path(path)
    while not p.exists() and p.parent != p:
        p = p.parent
    return shutil.disk_usage(p).free


# ---------------------------------------------------------------------------
# Moving an instance
# ---------------------------------------------------------------------------

def _same_volume(a: Path, b: Path) -> bool:
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return False


def _inside(child: Path, parent: Path) -> bool:
    c, p = os.path.normcase(os.path.abspath(child)), os.path.normcase(os.path.abspath(parent))
    return c == p or c.startswith(p + os.sep)


def _check_not_in_use(src: Path):
    """Renaming the folder away and back fails on Windows while the game (or anything) has files in it open."""
    probe = src.with_name(src.name + ".voidbox-move-check")
    try:
        os.rename(src, probe)
    except OSError:
        raise StorageError("The instance is in use - close the game (and anything else using its files) and try again.")
    try:
        os.rename(probe, src)
    except OSError as e:
        raise StorageError(f"Couldn't put the folder back after the check ({e}). It is now called {probe}.")


def _copy_tree(src: Path, dest: Path, on_progress, cancel):
    files = []
    for dirpath, dirnames, filenames in os.walk(src):
        for fn in filenames:
            fp = Path(dirpath) / fn
            try:
                files.append((fp, fp.stat().st_size))
            except OSError:
                pass
    total = sum(s for _, s in files)
    free = drive_free(dest.parent)
    if free < total * 1.02:
        raise StorageError(f"Not enough free space on the target drive: need about {total / 1e9:,.1f} GB, "
                           f"have {free / 1e9:,.1f} GB.")
    done = 0
    dest.mkdir(parents=True, exist_ok=False)
    for dirpath, dirnames, _ in os.walk(src):
        (dest / Path(dirpath).relative_to(src)).mkdir(parents=True, exist_ok=True)
    for fp, _size in files:
        out = dest / fp.relative_to(src)
        with open(fp, "rb") as a, open(out, "wb") as b:
            while chunk := a.read(8 << 20):
                if cancel and cancel():
                    raise Cancelled()
                b.write(chunk)
                done += len(chunk)
                if on_progress:
                    on_progress(done, total)
        shutil.copystat(fp, out)
    return len(files), total


def _count(path: Path):
    n = size = 0
    for dirpath, _d, filenames in os.walk(path):
        for fn in filenames:
            try:
                size += (Path(dirpath) / fn).stat().st_size
                n += 1
            except OSError:
                pass
    return n, size


def move_instance(name: str, dest_base, on_progress=None, cancel=None):
    """Moves the instance's folder to dest_base\\<same folder name>. Returns (Instance, leftovers) where leftovers
    is a list of old files that couldn't be deleted (kept on disk, the instance already works from the new place)."""
    inst = instances.get(name)
    if inst is None:
        raise StorageError(f"No instance named '{name}'")
    src = Path(inst.path)
    if not src.is_dir():
        raise StorageError(f"The instance folder doesn't exist: {src}")
    dest_base = Path(dest_base)
    dest = dest_base / src.name
    if _inside(dest, src) or _inside(src, dest):
        raise StorageError("The new place can't be inside the instance's own folder (or the other way round).")
    if os.path.normcase(os.path.abspath(dest)) == os.path.normcase(os.path.abspath(src)):
        raise StorageError("The instance is already there.")
    if dest.exists():
        raise StorageError(f"There is already a folder {dest}. Pick another place or rename that folder.")
    dest_base.mkdir(parents=True, exist_ok=True)

    _check_not_in_use(src)
    leftovers: list[str] = []
    if _same_volume(src, dest_base):
        os.replace(src, dest)                                   # same drive: instant, nothing to verify
    else:
        n_src = None
        try:
            n_src = _copy_tree(src, dest, on_progress, cancel)
            n_dst = _count(dest)
            if n_dst != n_src:
                raise StorageError(f"The copy doesn't match the original ({n_dst[0]} files / {n_dst[1]} bytes vs "
                                   f"{n_src[0]} / {n_src[1]}). Nothing was changed.")
        except BaseException:
            shutil.rmtree(dest, ignore_errors=True)             # instance stays where it was
            raise
    # point the registry at the new place BEFORE deleting anything
    icon = inst.icon_path
    if icon and _inside(Path(icon), src):
        icon = str(dest / Path(icon).relative_to(src))
    inst.path, inst.icon_path = str(dest), icon
    try:
        instances.save(inst)
    except BaseException:
        if not src.exists():                                    # renamed case: put it back
            os.replace(dest, src)
        raise
    if src.exists():
        def _on_exc(function, path, exc):
            if function is os.unlink:
                leftovers.append(path)
        shutil.rmtree(src, onexc=_on_exc)
    return inst, leftovers


# ---------------------------------------------------------------------------
# Freeing space
# ---------------------------------------------------------------------------

def clean_snapshots(name: str):
    """Deletes the instance's rollback snapshots (Change version / Update modpack undo data) and leftover temp
    folders. World backups are NOT touched. Returns (bytes freed, failed paths)."""
    inst = instances.get(name)
    if inst is None:
        raise StorageError(f"No instance named '{name}'")
    root, freed, failures = Path(inst.path), 0, []
    for d in ROLLBACK_DIRS:
        p = root / d
        if p.is_dir():
            freed += dir_size(p)
            shutil.rmtree(p, onexc=lambda f, path, exc: failures.append(path) if f is os.unlink else None)
    return freed, failures
