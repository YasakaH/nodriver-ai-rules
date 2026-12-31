"""
Checks the nodriver behaviour described in the rule files, using a local test page.

  pip install nodriver
  python tests/test_rules_claims.py

Runs headless. Uses only the Python standard library besides nodriver.
"""
import asyncio
import base64
import http.server
import importlib.metadata as md
import json
import os
import socket
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

import nodriver as uc

ROOT = Path(__file__).resolve().parent.parent
# GitHub-hosted Ubuntu runners block Chrome's sandbox, so turn it off there.
SANDBOX = not (os.environ.get("GITHUB_ACTIONS") == "true" or (hasattr(os, "geteuid") and os.geteuid() == 0))
RESULTS = []


async def start_browser(**kwargs):
    """Start Chrome, retrying if a busy CI runner fails the first launch."""
    for attempt in range(1, 6):
        try:
            return await uc.start(**kwargs)
        except Exception:
            if attempt == 5:
                raise
            await asyncio.sleep(3)

PAGE = b"""<html><head><title>Rules test</title></head><body>
<h1 id="x">Hello</h1><input id="i">
<script>document.cookie = "seen=yes; path=/";</script>
</body></html>"""


class PageHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name + (f"  ({detail})" if detail else ""))


# --- a tiny HTTP proxy that requires Basic auth -------------------------------
PROXY_AUTH = "Basic " + base64.b64encode(b"u1:p1").decode()
proxy_hits = {"ok": 0, "denied": 0}


def proxy_loop(server):
    while True:
        client, _ = server.accept()
        threading.Thread(target=proxy_client, args=(client,), daemon=True).start()


def proxy_client(client):
    upstream = None
    try:
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = client.recv(65536)
            if not chunk:
                return
            data += chunk
        head = data.decode("latin1")
        if PROXY_AUTH not in head:
            proxy_hits["denied"] += 1
            client.sendall(
                b"HTTP/1.1 407 Proxy Authentication Required\r\n"
                b"Proxy-Authenticate: Basic realm=test\r\nContent-Length: 0\r\n\r\n"
            )
            return
        proxy_hits["ok"] += 1
        first, rest = head.split("\r\n", 1)
        method, url, _ = first.split()
        parts = urlsplit(url)
        upstream = socket.create_connection((parts.hostname, parts.port or 80))
        path = parts.path + ("?" + parts.query if parts.query else "")
        upstream.sendall(f"{method} {path} HTTP/1.1\r\n{rest}".encode("latin1"))
        while True:
            chunk = upstream.recv(65536)
            if not chunk:
                break
            client.sendall(chunk)
    except OSError:
        pass
    finally:
        client.close()
        if upstream:
            upstream.close()


def start_servers():
    site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), PageHandler)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    proxy = socket.socket()
    proxy.bind(("127.0.0.1", 0))
    proxy.listen(50)
    threading.Thread(target=proxy_loop, args=(proxy,), daemon=True).start()
    return site.server_address[1], proxy.getsockname()[1]


async def run(site_port, proxy_port):
    url = f"http://127.0.0.1:{site_port}/"
    profile = tempfile.mkdtemp(prefix="ndrules_profile_")

    browser = await start_browser(headless=True, sandbox=SANDBOX, user_data_dir=profile)
    try:
        tab = await browser.get(url)
        await tab.sleep(1)

        # 1. async
        pending = tab.evaluate("1")
        check("calling without await returns a coroutine", asyncio.iscoroutine(pending))
        pending.close()

        # 2. select / find return None
        missing = await tab.select("#does-not-exist", timeout=2)
        check("select() returns None for a missing element", missing is None, repr(missing))
        found = await tab.select("#x", timeout=5)
        check("select() returns the element when it exists", found is not None and found.text == "Hello")
        check("find() returns None for missing text", await tab.find("no such text", timeout=1) is None)
        check("select_all() returns [] when nothing matches", await tab.select_all(".nope", timeout=1) == [])

        field = await tab.select("#i")
        await field.send_keys("abc")
        check("send_keys() types into an input", await tab.evaluate("document.getElementById('i').value") == "abc")

        # 3. evaluate
        check("evaluate() returns strings directly", await tab.evaluate("document.title") == "Rules test")
        parsed = json.loads(await tab.evaluate("JSON.stringify({a: 1, b: [2]})"))
        check("JSON.stringify + json.loads gives a dict", parsed == {"a": 1, "b": [2]}, repr(parsed))
        check("a Promise gives None without await_promise", await tab.evaluate("Promise.resolve(5)") is None)
        check("await_promise=True resolves a Promise", await tab.evaluate("Promise.resolve(5)", await_promise=True) == 5)

        shot = Path(tempfile.mkdtemp()) / "shot.png"
        await tab.save_screenshot(str(shot), format="png")
        check("save_screenshot() writes a PNG", shot.exists() and shot.read_bytes()[:4] == b"\x89PNG")

        names = [c.name for c in await browser.cookies.get_all()]
        check("cookies.get_all() sees the page cookie", "seen" in names, repr(names))

        # 4. proxy auth through create_context
        before = proxy_hits["ok"]
        ptab = await browser.create_context(url, proxy_server=f"http://u1:p1@127.0.0.1:{proxy_port}")
        await ptab.sleep(2)
        title = await ptab.evaluate("document.title")
        check(
            "create_context() logs in to a proxy with username and password",
            title == "Rules test" and proxy_hits["ok"] > before,
            f"title={title!r}, authenticated requests={proxy_hits['ok'] - before}",
        )
    finally:
        browser.stop()
    await asyncio.sleep(2)

    # 5. profile kept between runs
    browser = await start_browser(headless=True, sandbox=SANDBOX, user_data_dir=profile)
    try:
        tab = await browser.get(url)
        await tab.sleep(1)
        names = [c.name for c in await browser.cookies.get_all()]
        check("user_data_dir keeps cookies after a restart", "seen" in names, repr(names))
    finally:
        browser.stop()
    await asyncio.sleep(2)

    temp_dirs = []
    for _ in range(2):
        browser = await start_browser(headless=True, sandbox=SANDBOX)
        temp_dirs.append(browser.config.user_data_dir)
        browser.stop()
        await asyncio.sleep(2)
    check(
        "without user_data_dir each start gets a new temporary profile",
        temp_dirs[0] != temp_dirs[1] and all("uc_" in Path(d).name for d in temp_dirs),
        ", ".join(Path(d).name for d in temp_dirs),
    )


def check_rule_files():
    files = [
        "AGENTS.md",
        "CLAUDE.md",
        "SKILL.md",
        ".cursor/rules/nodriver.mdc",
        ".github/copilot-instructions.md",
        "README.md",
    ]
    for f in files:
        text = (ROOT / f).read_text(encoding="utf-8")
        check(f"{f} exists and mentions select() returning None", "None" in text and "select()" in text)
        check(f"{f} does not use the banned word", "exper" + "t" not in text.lower())


def main():
    print("nodriver", md.version("nodriver"))
    check_rule_files()
    site_port, proxy_port = start_servers()
    uc.loop().run_until_complete(run(site_port, proxy_port))
    failed = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
