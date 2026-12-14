"""Run the installed Harness Web with a disposable, local-only navigator profile."""
import argparse
import json
import os
from pathlib import Path
from queue import Queue
import shutil
import subprocess
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

PLUGIN = Path(__file__).resolve().parent
ROOT = PLUGIN.parents[1]
RUNTIME = ROOT / "workspace/runtime/agent.navigator"
APP = Path(os.environ["LOCALAPPDATA"]) / "Programs/DeepSeek Harness"
CLI = APP / "resources/runtime/cli/bin/dsh.cmd"
ENTRY = APP / "resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js"
PILOT = [("agent.openai.api", "DeepSeek Harness"), ("agent.wiki", "Архитектор")]


def read_json(file):
    return json.loads(file.read_text(encoding="utf-8"))


def demo_bindings(home):
    data = read_json(home / "storages/workspace.json")
    rows = []
    for label, title in PILOT:
        path = home / "projects" / label
        (wid, ws), = [(wid, w) for wid, w in data["tables"]["workspaces"].items()
                      if Path(w["path"]) == path]
        matches = []
        for sid in ws["sessionIds"]:
            cache = home / "storages/session_projcache/sessions" / (sid + ".json")
            if not cache.exists():
                continue
            r = read_json(cache)["record"]["rows"]
            if r.get("title", {}).get("val") == title and sid not in data["global"]["archivedSessionIds"]:
                matches.append(sid)
        sid, = matches
        rows.append(dict(label=label, path=str(path), workspaceId=wid, sessionId=sid, title=title))
    return rows


def stage(home, seed):
    dest = home / "profiles/web/node_modules/agent.navigator"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ["package.json", "index.js"]:
        shutil.copyfile(PLUGIN / name, dest / name)
    if seed:
        paths = [home / "projects" / label for label, _ in PILOT]
        for p in paths:
            p.mkdir(parents=True, exist_ok=True)
        script = (PLUGIN / "test/seed.js").read_text(encoding="utf-8")
        script = script.replace("/*TEST_FOLDERS*/[]", json.dumps(list(map(str, paths))))
    else:
        script = (PLUGIN / "client.js").read_text(encoding="utf-8")
        script = script.replace("/*LOCAL_BINDINGS*/[]", json.dumps(demo_bindings(home)))
    (dest / "client.js").write_text(script, encoding="utf-8")


def serve(home, pw, mode):
    seed = mode == "seed"
    stage(home, seed)
    # Match the bundled dsh.cmd launcher but own the server handle, not a cmd.exe wrapper.
    args = [str(APP / "DeepSeek Harness.exe"), "--expose-internals", str(ENTRY),
            "web", "--patch", str(PLUGIN / "overlay.yml"),
            "--no-open", "--host", "127.0.0.1", "--port", "0"]
    proc = subprocess.Popen(args, env=dict(os.environ, DSH_HOME=str(home), ELECTRON_RUN_AS_NODE="1"),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    urls = Queue()

    def read_stdout():
        for line in proc.stdout:
            if line.startswith("dsh web: http"):
                urls.put(line.split("dsh web: ")[1].strip())
        urls.put(None)

    Thread(target=read_stdout, daemon=True).start()
    try:
        url = urls.get(timeout=35)
        if not url or urlsplit(url).hostname != "127.0.0.1":
            raise RuntimeError("Harness Web не запустился на локальном адресе")
        browser = pw.chromium.launch(channel="chrome", headless=mode != "show", args=["--lang=ru-RU"])
        try:
            page = browser.new_page(viewport={"width": 1270, "height": 770}, locale="ru-RU",
                                    color_scheme="light", device_scale_factor=1.25)
            page.set_default_timeout(12000)
            page.goto(url, wait_until="domcontentloaded")
            if seed:
                page.wait_for_selector("html[data-navigator-test=ready]", state="attached")
                for _ in range(40):
                    try:
                        if len(demo_bindings(home)) == len(PILOT):
                            break
                    except (ValueError, OSError, KeyError):
                        pass
                    page.wait_for_timeout(250)
                else:
                    raise RuntimeError("Harness не сохранил тестовые сеансы")
            else:
                panel = page.locator(".an-tree")
                expect(panel.locator(".an-session:enabled")).to_have_count(2, timeout=15000)
                dismiss_welcome(page)
                if mode == "test":
                    checks(page, panel, home)
                else:
                    panel.get_by_text("Архитектор", exact=True).click()
                    page.mouse.move(950, 630)
                    expect(panel.locator("[aria-current=page]")).to_have_text("Архитектор")
                    page.wait_for_timeout(500)
                    page.screenshot(path=str(RUNTIME / "preview.png"))
                    page.wait_for_event("close", timeout=0)
        finally:
            browser.close()
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=10)


def dismiss_welcome(page):
    page.wait_for_timeout(800)
    notice = page.get_by_role("button", name="Продолжить", exact=True)
    if notice.count():
        notice.click()
        page.wait_for_timeout(500)
    if page.get_by_text("Добавить ключ API", exact=True).count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)


def checks(page, panel, home):
    def shot(name):
        page.mouse.move(950, 630)
        page.wait_for_timeout(400)
        page.screenshot(path=str(RUNTIME / (name + ".png")))
        panel.screenshot(path=str(RUNTIME / (name + "-panel.png")))

    def session_ids():
        rows = read_json(home / "storages/workspace.json")["tables"]["workspaces"]
        return {sid for w in rows.values() for sid in w["sessionIds"]}

    def choose(label, title, name):
        panel.get_by_text(title, exact=True).click()
        expect(panel.locator("[aria-current=page]")).to_have_text(title)
        expect(page.locator("body")).to_contain_text(label)
        shot(name)
        # The selected folder is also visible in Harness's own composer.
        assert page.locator("body").inner_text().splitlines().count(label) == 2

    before = session_ids()
    choose(*PILOT[1], "wiki")
    choose(*PILOT[0], "api")
    assert session_ids() == before
    group = panel.get_by_text("Инфраструктура")
    group.click()
    shot("folded")
    expect(panel.locator(".an-session")).to_have_count(0)
    page.reload()
    panel.wait_for()
    dismiss_welcome(page)
    expect(panel.locator(".an-session")).to_have_count(0)
    search = panel.locator("input")
    search.fill("архит")
    expect(panel.locator(".an-session")).to_have_count(1)
    search.press("Enter")
    expect(panel.locator("[aria-current=page]")).to_have_text("Архитектор")
    search.press("Escape")
    group.click()
    project = panel.get_by_text("agent.openai.api", exact=True)
    project.click()
    expect(panel.locator(".an-session")).to_have_count(1)
    project.click()
    panel.get_by_text("Все рабочие области").click()
    expect(page.get_by_text("Рабочие пространства", exact=True).first).to_be_visible()
    page.locator(".an-back button").click()
    expect(panel).to_be_visible()
    print("PASS: folders, selection, session IDs, search, fold, reload, native, return")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    opts = parser.parse_args()
    home = RUNTIME / ("checks" if opts.test else "preview")
    home.mkdir(parents=True, exist_ok=True)
    if not home.resolve().is_relative_to(ROOT.resolve()):
        raise RuntimeError("Профиль должен оставаться внутри проекта")
    with sync_playwright() as pw:
        if not (home / "storages/workspace.json").exists():
            subprocess.run([str(CLI), "web", "--help"], env=dict(os.environ, DSH_HOME=str(home)),
                           check=True, capture_output=True, timeout=30)
            serve(home, pw, "seed")
        serve(home, pw, "test" if opts.test else "show")
