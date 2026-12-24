"""Runs a whole conversation under a copy of OrcaSlicer 2.5.4's plugin permission rules.

    python3.12 tests/audit_check.py [path/to/src] [path/to/claude]

Mirrors src/slic3r/plugin/PluginAuditManager.cpp for what this plugin does: the audited events,
the data folder as the only free area, grants matched verbatim, and "an operation that was granted
covers what the standard library does inside it". Without a claude path a stand-in program is
started, as a real process. Prints the violations and exits 1 when there are any.
"""
import os
import re
import sys
import threading
import time
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "src").resolve()
sys.path[:0] = [str(SRC), str(Path(__file__).parent)]
import fake_orca  # noqa: E402

ROOT = os.path.realpath(fake_orca._storage)
STDLIB = os.path.realpath(os.path.dirname(os.__file__))
BIN = Path(ROOT).parent / (Path(ROOT).name + "_bin")
FAKE = """#!%s
import json, sys
if sys.argv[1:3] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty"})); sys.exit()
prompt = sys.stdin.read()
print(json.dumps({"type": "system", "subtype": "init", "apiKeySource": "none", "session_id": "s"}))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                  "result": "echo " + prompt[:20] + (" again" if "--continue" in sys.argv else ""), "session_id": "s"}))
""" % sys.executable

FS_ONE = {"os.listdir", "os.scandir", "os.walk", "os.chmod", "os.truncate", "os.utime", "os.mkdir", "os.remove",
          "os.rmdir", "shutil.rmtree", "tempfile.mkstemp", "tempfile.mkdtemp", "pathlib.Path.glob",
          "pathlib.Path.rglob", "glob.glob"}
FS_TWO = {"os.rename", "os.link", "os.symlink", "shutil.copyfile", "shutil.move"}
PROCESS = {"subprocess.Popen": (1, 0), "os.system": (0,), "os.posix_spawn": (1, 0), "_posixsubprocess.fork_exec": (0,),
           "os.fork": (), "os.exec": (0,)}
NETWORK = re.compile(r"^(socket\.|http\.client\.|urllib\.Request)")
ROOT_OPS = {"subprocess.Popen", "shutil.rmtree", "os.walk", "tempfile.mkstemp", "tempfile.mkdtemp", "glob.glob"}

active, violations, roots = False, [], []


def stdlib_file(name):
    return name.startswith("<frozen ") or (os.path.realpath(name).startswith(STDLIB) and "-packages" not in name)


def inside(path, root):
    path = os.path.realpath(os.fsdecode(path))
    return path == root or path.startswith(root + os.sep)


def covered():
    frame = sys._getframe(2)
    while frame:
        if any(frame is r for r in roots):
            return True
        if not stdlib_file(frame.f_code.co_filename):
            return False
        frame = frame.f_back
    return False


def judge(event, args):
    if event == "_thread.start_new_thread":
        return None if fake_orca.orca.permissions.get("threading") else "thread"
    if event == "open" or event in FS_ONE or event in FS_TWO:
        paths = [a for a in args[:2 if event in FS_TWO else 1] if isinstance(a, (str, bytes, os.PathLike))]
        if covered():
            return None
        if not paths:
            return "no path (a file descriptor): cannot be requested in advance"
        reading = event in ("os.listdir", "os.scandir") or (
            event == "open" and args[1] and not set(str(args[1])) & set("wax+"))
        if all(inside(p, ROOT) or (reading and (inside(p, str(SRC)) or inside(p, STDLIB))) for p in paths):
            return None
        return f"outside the data folder: {paths}"
    if event in PROCESS:
        if covered():
            return None
        target = next((str(args[i]) for i in PROCESS[event] if args[i] is not None), "")
        return None if target in fake_orca.orca.permissions.get("process", []) else f"not granted: {target}"
    if NETWORK.match(event):
        return None if covered() else "network"
    return None


busy = threading.local()


def hook(event, args):
    if not active or getattr(busy, "on", False):
        return
    busy.on = True
    try:
        reason = judge(event, args)
        if reason is None and event in ROOT_OPS and not (event == "shutil.rmtree"):
            roots.append(sys._getframe(1))
    finally:
        busy.on = False
    if reason:
        violations.append(f"{event}: {reason}")
        raise PermissionError(f"{event} {reason}")


def main():
    global active
    if len(sys.argv) > 2:
        claude = sys.argv[2]
    else:
        BIN.mkdir()
        claude = str(BIN / "claude")
        Path(claude).write_text(FAKE)
        os.chmod(claude, 0o755)
    os.environ["PATH"] = os.path.dirname(claude) + os.pathsep + os.environ["PATH"]
    import orca_ai_assistant as plugin
    plugin.CLAUDE_PATH = claude
    [c for k, c in fake_orca.orca.registered if k == "package"][0]().register_capabilities()
    page = plugin.AssistantPage()
    png = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgAAIAAAUAAXpeqz8AAAAA"
           "SUVORK5CYII=")

    def ask(message, until):
        n = len(page.posted)
        page.on_message(message)
        end = time.time() + 45
        while time.time() < end and not any(until(m) for m in page.posted[n:]):
            time.sleep(0.05)
        return [m for m in page.posted[n:] if m["type"] in ("init", "assistant", "error")]

    sys.addaudithook(hook)
    active = True
    done = lambda m: m == {"type": "busy", "value": False}  # noqa: E731
    replies = ask({"type": "hello"}, lambda m: m["type"] == "init")
    if len(sys.argv) > 2:
        plugin.HUB.settings.model, plugin.HUB.settings.effort = "haiku", "low"
    replies += ask({"type": "send", "text": "Say only: one", "photos": [{"data": png, "thumb": png}]}, done)
    replies += ask({"type": "send", "text": "Say only: two"}, done)
    page.on_message({"type": "save_settings", "model": "haiku", "effort": "low", "web_search": False})
    page.on_message({"type": "reset"})
    replies += ask({"type": "send", "text": "Say only: three"}, done)
    version = next(Path(ROOT).rglob(".version")) if not violations else None
    if version:
        Path(version).write_text("old")  # an updated Wiki replaces the old copy
    replies += ask({"type": "send", "text": "Say only: four"}, done)
    active = False
    for r in replies:
        print("reply:", r["type"], str(r.get("text") or r.get("cc"))[:150].replace("\n", " "))
    left = [p.name for p in Path(ROOT).rglob("run/*")]
    print("violations:", *violations, sep="\n  ")
    answers = [r["text"] for r in replies if r["type"] == "assistant"]
    ok = not violations and len(answers) == 4 and not left
    print("OK" if ok else f"FAILED (answers={len(answers)}, left={left})")
    sys.exit(0 if ok else 1)


main()
