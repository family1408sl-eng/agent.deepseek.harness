"""Read-only acceptance check. Run this from the generated checkout on each target host."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit


def repository_id(value: str) -> str:
    if value.startswith("git@") and ":" in value:
        host, path = value[4:].split(":", 1)
        return host.lower() + "/" + path.rstrip("/").removesuffix(".git")
    parsed = urlsplit(value)
    if parsed.hostname:
        return parsed.hostname.lower() + (f":{parsed.port}" if parsed.port else "") + parsed.path.rstrip("/").removesuffix(".git")
    return value.rstrip("/").removesuffix(".git")


def check_repository(root: Path, expected: str) -> None:
    remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=root, capture_output=True,
                            encoding="utf-8", timeout=10)
    if remote.returncode or repository_id(remote.stdout.strip()) != repository_id(expected):
        raise ValueError("the target checkout origin does not match the approved repository")


def check(root: Path, agent_id: str, expected_role: str | None, native: bool, repository: str | None = None) -> None:
    guidance = (root / "AGENTS.md").read_text(encoding="utf-8-sig")
    brief = (root / "PROJECT_BRIEF.md").read_text(encoding="utf-8-sig")
    if guidance.splitlines()[0] != f"# {agent_id}" or "PROJECT_BRIEF.md" not in guidance:
        raise ValueError("AGENTS.md must identify the agent and point to PROJECT_BRIEF.md")
    role = expected_role or guidance.partition("## Назначение\n")[2].strip().split("\n\n", 1)[0]
    if not role or role not in guidance or role not in brief:
        raise ValueError("the requested role must be present in both instructions and brief")
    checkout = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=root, encoding="utf-8").strip()
    if Path(checkout).resolve() != root.resolve():
        raise ValueError("this is not the intended repository root")
    if repository:
        check_repository(root, repository)
    if native:
        cli = shutil.which("codex")
        if not cli:
            raise ValueError("Codex CLI is unavailable on this host")
        result = subprocess.run([cli, "debug", "prompt-input"], cwd=root, capture_output=True,
                                encoding="utf-8", timeout=45, check=True)
        items = json.loads(result.stdout)
        if isinstance(items, dict):
            items = items.get("input") or items.get("items") or []
        seen = set()
        for item in items:
            if item.get("role") != "user":
                continue
            content = item.get("content", [])
            message = content if isinstance(content, str) else "\n".join(
                block.get("text", "") for block in content if isinstance(block, dict))
            message = message.replace("\r\n", "\n")
            if "<INSTRUCTIONS>" in message and f"# {agent_id}" in message.splitlines():
                seen.add("agent")
                if role in message:
                    seen.add("role")
                if "PROJECT_BRIEF.md" in message:
                    seen.add("brief")
                if role in message and "PROJECT_BRIEF.md" in message:
                    break
        else:
            raise ValueError("Codex startup instructions missing: " + ", ".join(sorted({"agent", "role", "brief"} - seen)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--expected-role", help="The role from the approved plan")
    parser.add_argument("--native", action="store_true", help="Inspect the Codex CLI input without a model turn")
    parser.add_argument("--repository", help="Expected origin of the approved checkout")
    args = parser.parse_args()
    try:
        check(Path(__file__).resolve().parents[1], args.agent_id, args.expected_role, args.native, args.repository)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Startup check failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified on this host: checkout, agent {args.agent_id}, role, project brief"
          + (", native Codex instructions" if args.native else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
