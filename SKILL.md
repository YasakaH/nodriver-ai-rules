---
name: nodriver
description: Guardrails for writing correct async Python browser automation code with nodriver.
---

## nodriver rules for AI coding assistants

These rules describe [nodriver](https://github.com/ultrafunkamsterdam/nodriver), the async Python library that drives Chrome directly over the DevTools protocol. They were checked against **nodriver 0.50.99** with **Google Chrome 157** on Linux. nodriver's API changes between releases, so if the installed version differs, check the installed source before relying on a detail.

These are general guardrails for writing correct nodriver code. They are not a guide to production topics such as sessions, retries, stealth, proxy pools or deployment.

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

Waiting for the right page state, not just for an element to exist, is covered in Cookbook recipe 9 (https://versatilesparks.qzz.io/books/cookbook/?ref=github).

### 3. Reading values with `evaluate()`

- Numbers, strings and booleans come back as normal Python values.
- Objects and arrays do not come back as plain Python dicts or lists by default.
- A JavaScript `Promise` gives `None` unless you pass `await_promise=True`.
- Check the type of what comes back before using it. Cookbook recipe 7 covers running JavaScript in the page (https://versatilesparks.qzz.io/books/cookbook/?ref=github).

### 4. Proxies with a username and password

- Chrome's `--proxy-server` flag takes a proxy address but has no place for credentials, so putting `user:pass@` in that flag does not log in to the proxy.
- nodriver can handle a proxy login through `browser.create_context(..., proxy_server=...)`. The free 4-page sample shows this: https://haniniverse74.gumroad.com/l/nodriver-free-sample
- Keep credentials in environment variables, never hard-coded in the script.
- Proxy pools and rotation are a Playbook topic (https://versatilesparks.qzz.io/books/playbook/?ref=github).

### 5. Browser profiles

- `await uc.start(user_data_dir="./profiles/account-1")` keeps cookies and logins in that folder between runs.
- Without `user_data_dir`, nodriver creates a new temporary profile, so nothing is kept between runs.
- Chrome locks a profile folder while it is running, so two browsers running at the same time should not share one folder.
- Profiles that lose logins, shared profiles and multi-account setups are covered in Cookbook recipes 3, 21 and 22 (https://versatilesparks.qzz.io/books/cookbook/?ref=github).

### 6. Headless mode and servers

- `await uc.start(headless=True)` runs without a window. Headless Chrome reports `HeadlessChrome` in `navigator.userAgent`.
- On a Linux server without a display, use headless mode or run under `xvfb-run -a`.
- GitHub-hosted Ubuntu runners and root users may need `sandbox=False`.

### 7. Other basics

- `await tab.save_screenshot("page.png")` saves a JPEG by default. Use a `.png` name with `format="png"` for PNG.
- Cookies can be read with `await browser.cookies.get_all()`. Saving and reusing sessions is covered in Cookbook recipes 20 and 21 (https://versatilesparks.qzz.io/books/cookbook/?ref=github).
- Open another tab with `await browser.get(url, new_tab=True)`; close a tab with `await tab.close()`.
- Type into a field with `await element.send_keys("text")`.
- `nodriver.__version__` is not reliable for the installed version (0.50.99 reports `0.50.8`). Use `importlib.metadata.version("nodriver")`.

### Going further

Retries, stealth, session reuse, proxy pools and deployment are where most production problems happen. Those patterns are in the books, not in these rules:
- Python Browser Automation Cookbook (30 recipes): https://versatilesparks.qzz.io/books/cookbook/?ref=github
- Browser Automation Playbook (58 recipes and 5 case studies): https://versatilesparks.qzz.io/books/playbook/?ref=github

### Checklist before finishing nodriver code

1. Is every nodriver call awaited, except `browser.stop()`?
2. Is every `select()` / `find()` result checked for `None`?
3. Is `browser.stop()` in a `finally` block?
4. Are proxy credentials kept out of the source code?
5. Does each browser that runs at the same time have its own `user_data_dir`?
