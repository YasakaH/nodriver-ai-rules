---
name: nodriver
description: Write correct async Python browser automation code with nodriver (missing elements, proxies with login, profiles).
---

## nodriver rules for AI coding assistants

These rules describe [nodriver](https://github.com/ultrafunkamsterdam/nodriver), the async Python library that drives Chrome directly over the DevTools protocol. They were checked against **nodriver 0.50.99** with **Google Chrome 157** on Linux. nodriver's API changes between releases, so if the installed version differs, check the installed source before relying on a detail.

### 1. Everything that talks to the browser is async

- `uc.start()`, `browser.get()`, `tab.select()`, `tab.find()`, `tab.evaluate()`, `element.click()`, `element.send_keys()` and `tab.save_screenshot()` are coroutine functions. Always `await` them.
- Calling one without `await` gives a coroutine object, not a result, and Python prints `RuntimeWarning: coroutine ... was never awaited`.
- `browser.stop()` is a normal (sync) method. Call it without `await`, inside `finally`, so Chrome closes even when the script fails.
- Put the work in `async def main()` and run it with `uc.loop().run_until_complete(main())`. Plain `asyncio.run(main())` also worked in testing on 0.50.99.
- Do not mix nodriver with Selenium or Playwright calls. There is no `driver`, no `webdriver.Chrome()` and no `page.goto()`.

```python
import nodriver as uc

async def main():
    browser = await uc.start(headless=True)
    try:
        tab = await browser.get("https://example.com")
        print(await tab.evaluate("document.title"))
    finally:
        browser.stop()

if __name__ == "__main__":
    uc.loop().run_until_complete(main())
```

### 2. `select()` and `find()` return `None` when nothing matches

- `await tab.select(selector, timeout=10)` waits up to `timeout` seconds for a CSS selector. If nothing appears, it **returns `None`**. It does not raise, even though its docstring mentions a timeout exception.
- `await tab.find(text, timeout=10)` searches by visible text and also returns `None` when nothing matches.
- `await tab.select_all(selector)` returns a list, which is empty when nothing matches.
- Always check the result before using it, otherwise the next line fails with `AttributeError: 'NoneType' object has no attribute 'click'`.

```python
button = await tab.select("#submit", timeout=5)
if button is None:
    raise RuntimeError("#submit did not appear")
await button.click()
```

### 3. Reading values with `evaluate()`

- Numbers, strings and booleans come back as normal Python values.
- By default, objects and arrays come back in a nested serialized form, not as a dict or list. With `return_by_value=True`, objects and arrays came back as a `RemoteObject` in testing.
- The reliable way to get a dict or list is to stringify in JavaScript and parse in Python:

```python
import json
data = json.loads(await tab.evaluate("JSON.stringify({title: document.title, links: document.links.length})"))
```

- A JavaScript `Promise` gives `None` unless you pass `await_promise=True`.

### 4. Proxies with a username and password

- Chrome's `--proxy-server` flag takes a proxy address but has no place for credentials, so `browser_args=["--proxy-server=http://user:pass@host:port"]` does not log in to the proxy.
- Use `browser.create_context()`, which starts a local forwarder that handles the login:

```python
browser = await uc.start(headless=True)
tab = await browser.create_context(
    "https://example.com",
    proxy_server="http://USERNAME:PASSWORD@PROXY_HOST:PORT",
)
```

- The documented formats are `http://USERNAME:PASSWORD@SERVER:PORT` and `socks://USERNAME:PASSWORD@SERVER:PORT`.
- `create_context()` returns a tab. Use that tab for pages that should go through the proxy.
- Keep credentials in environment variables, never hard-coded in the script.

### 5. Browser profiles

- `await uc.start(user_data_dir="./profiles/account-1")` keeps cookies and logins in that folder between runs.
- Without `user_data_dir`, nodriver creates a new temporary profile (a folder named `uc_...` in the temp directory), so nothing is kept between runs.
- Chrome locks a profile folder while it is running. Two browsers running at the same time must not share one `user_data_dir`. Give each concurrent browser its own folder.
- After a crash, a leftover `SingletonLock` in the profile folder can stop the next start. Remove it only when no Chrome process is still using that folder.

### 6. Headless mode and servers

- `await uc.start(headless=True)` runs without a window. Headless Chrome reports `HeadlessChrome` in `navigator.userAgent`.
- On a Linux server without a display, use headless mode or run under `xvfb-run -a`.
- Running Chrome as root may need `sandbox=False`. A normal user usually does not.

### 7. Other basics

- `await tab.save_screenshot("page.png")` saves a JPEG by default. Use a `.png` name with `format="png"` for PNG.
- Cookies: `await browser.cookies.get_all()`, `await browser.cookies.save("session.dat")`, `await browser.cookies.load("session.dat")`.
- Open another tab with `await browser.get(url, new_tab=True)`; close a tab with `await tab.close()`.
- Type into a field with `await element.send_keys("text")`.
- `nodriver.__version__` is not reliable for the installed version (0.50.99 reports `0.50.8`). Use `importlib.metadata.version("nodriver")`.

### Checklist before finishing nodriver code

1. Is every nodriver call awaited, except `browser.stop()`?
2. Is every `select()` / `find()` result checked for `None`?
3. Is `browser.stop()` in a `finally` block?
4. Are proxy credentials passed through `create_context()` and read from the environment?
5. Does each browser that runs at the same time have its own `user_data_dir`?
