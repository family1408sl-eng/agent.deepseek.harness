"""Install the two verified navigator bindings in the local Desktop profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from datetime import datetime

SRC = Path(__file__).resolve().parent
PRIVATE = SRC.parents[1] / "workspace/private_artifacts/navigator"
HOME = Path.home() / ".dsh"
PROFILE = HOME / "profiles/desktop"
PATCH = PROFILE / "cordis.patch.yml"
PACKAGE = PROFILE / "node_modules/agent.navigator"
CLI = Path(os.environ["LOCALAPPDATA"]) / "Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
FILES = ("index.js", "client.js", "package.json")


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bindings():
    saved = read(PRIVATE / "baseline-2026-12-14.json")
    data = read(HOME / "storages/workspace.json")
    scopes = data["tables"]["workspaces"]
    global_state = data["global"]
    rows, history = [], {}
    for entry in saved["projects"]:
        if not entry["pilot"]:
            continue
        h = entry["harness"]
        wid, sid = h["workspaceId"], h["sessionId"]
        path = Path(entry["path"]).resolve(strict=True)
        check(wid in global_state["workspaceIds"] and path.is_dir(), "Missing workspace")
        check([k for k,w in scopes.items() if Path(w["path"]).resolve() == path] == [wid],
              "Workspace path mismatch")
        check([k for k,w in scopes.items() if sid in w["sessionIds"]] == [wid],
              "Ambiguous session")
        check(sid not in global_state["archivedSessionIds"], "Session archived")
        cache = HOME / "storages/session_projcache/sessions" / (sid + ".json")
        meta = read(cache)["record"]["rows"]
        check(meta["title"]["val"] == h["title"], "Recheck renamed session")
        check(Path(meta["workingDirectory"]["val"]).resolve(strict=True) == path, "Session cwd mismatch")
        file, = (HOME / "sessions").glob("*/" + sid + "/session.v4.jsonl.zstd")
        check(file.stat().st_size > 0, "Missing history")
        history[sid] = sha(file.read_bytes())
        rows.append(dict(label=entry["label"], path=str(path), title=h["title"],
                         workspaceId=wid, sessionId=sid))
    check([row["label"] for row in rows] == ["agent.openai.api", "agent.wiki"], "Pilot changed")
    return rows, {"history": history, "sessions": {k:w["sessionIds"] for k,w in scopes.items()}}


def build(rows):
    files = {name:(SRC / name).read_bytes() for name in FILES}
    marker = b"/*LOCAL_BINDINGS*/[]"
    check(files["client.js"].count(marker) == 1, "Expected one template")
    files["client.js"] = files["client.js"].replace(marker, json.dumps(rows).encode("ascii"))
    return files


def write_package(dest, files):
    dest.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (dest / name).write_bytes(content)


def validate(old, new, files):
    # The desktop profile is Electron-only. Compose the same bundles in a temporary CLI profile.
    with tempfile.TemporaryDirectory() as folder:
        profile = Path(folder) / "profiles/nav-check"
        dest = profile / "node_modules/agent.navigator"
        write_package(dest, files)
        for name in ("package.json", "cordis.yml", "pnpm-workspace.yaml"):
            shutil.copyfile(PROFILE / name, profile / name)
        subprocess.run(["node", "--check", str(dest / "client.js")], check=True, capture_output=True)
        def dump(raw):
            (profile / PATCH.name).write_bytes(raw)
            return subprocess.run([str(CLI), "--profile", "nav-check", "--dump-config"],
                                  env=dict(os.environ, DSH_HOME=folder), check=True,
                                  capture_output=True, timeout=25).stdout.splitlines()
        before, after = dump(old), dump(new)
        extra = [line for line in after if b"agent-navigator" in line or b"agent.navigator" in line]
        check(len(extra) == 2 and [line for line in after if line not in extra] == before,
              "Unexpected profile delta")


def replace_patch(expected, data):
    with tempfile.NamedTemporaryFile(dir=PROFILE, delete=False) as f:
        f.write(data)
        tmp = Path(f.name)
    try:
        check(PATCH.read_bytes() == expected, "Profile changed during installation")
        os.replace(tmp, PATCH)
    finally:
        tmp.unlink(missing_ok=True)


def run(mode):
    old = PATCH.read_bytes()
    if mode == "rollback":
        backup = sorted(PRIVATE.glob("desktop-*/manifest.json"))[-1]
        receipt = read(backup)
        original = (backup.parent / PATCH.name).read_bytes()
        check(sha(old) == receipt["after"] and sha(original) == receipt["before"], "Profile has changed")
        replace_patch(old, original)
        print("Original profile restored. Package remains inactive.")
        return
    rows, state = bindings()
    files = build(rows)
    print("Bindings:", " / ".join(row["label"] + " -> " + row["title"] for row in rows))
    if mode == "verify":
        receipt = read(sorted(PRIVATE.glob("desktop-*/manifest.json"))[-1])
        check(all((PACKAGE / name).read_bytes() == content for name,content in files.items()), "Package mismatch")
        check(old.count(b"agent-navigator") == 1 and old.count(b"agent.navigator") == 1, "Overlay missing")
        print("Profile byte match:", sha(old) == receipt["after"])
        print("Session IDs unchanged:", state["sessions"] == receipt["sessions"])
        print("History byte match:", {r["label"]:state["history"][r["sessionId"]] ==
              receipt["history"][r["sessionId"]] for r in rows})
        return
    check(not PACKAGE.exists() and b"agent-navigator" not in old and b"agent.navigator" not in old,
          "Existing install found")
    new = old + (b"" if old.endswith(b"\n") else b"\n") + (SRC / "overlay.yml").read_bytes()
    validate(old, new, files)
    print("Profile check passed. Only the navigator entry is new.")
    if mode == "install":
        backup = PRIVATE / datetime.now().strftime("desktop-%Y%m%d-%H%M%S")
        backup.mkdir(exist_ok=False)
        (backup / PATCH.name).write_bytes(old)
        receipt = dict(state, before=sha(old), after=sha(new))
        (backup / "manifest.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
        check((backup / PATCH.name).read_bytes() == old, "Backup failed")
        write_package(PACKAGE, files)
        replace_patch(old, new)
        print("Installed. Backup:", backup)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "install", "verify", "rollback"])
    run(parser.parse_args().mode)
