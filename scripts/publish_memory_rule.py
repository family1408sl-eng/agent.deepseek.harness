from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys


AGENT_ID = "agent.deepseek.harness"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
GATEWAY_PATH = os.environ.get("AGENT_WIKI_ROOT") or (r"C:\Dropbox\Codex\agent.wiki" if os.name == "nt" else "")
AGENT_WIKI_ROOT = Path(GATEWAY_PATH) if GATEWAY_PATH else None


def main(argv: list[str] | None = None) -> int:
    if AGENT_WIKI_ROOT is None or not AGENT_WIKI_ROOT.is_absolute():
        print("Configure AGENT_WIKI_ROOT with the absolute path to the authorized gateway on this host.", file=sys.stderr)
        return 2
    central_helper = AGENT_WIKI_ROOT / "scripts" / "publish_memory_rule.py"
    if not central_helper.exists():
        print(f"central memory publisher not found: {central_helper}", file=sys.stderr)
        return 2
    command = [
        sys.executable,
        str(central_helper),
        "--profile",
        AGENT_ID,
        "--project-root",
        str(PROJECT_ROOT),
        "--agent-wiki-root",
        str(AGENT_WIKI_ROOT),
        *(argv if argv is not None else sys.argv[1:]),
    ]
    completed = subprocess.run(command, cwd=str(PROJECT_ROOT))
    return int(completed.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
