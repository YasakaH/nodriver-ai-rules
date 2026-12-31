# nodriver AI rules

Ready-to-drop instruction files that help AI coding assistants write correct [nodriver](https://github.com/ultrafunkamsterdam/nodriver) code. Assistants often mix nodriver up with Selenium or Playwright, forget `await`, or assume `select()` raises when an element is missing. These files spell out the nodriver way.

Unofficial community project. Not affiliated with the nodriver project.

## What is inside

| File | For |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Any agent that reads `AGENTS.md` (Codex, Cursor, and others) |
| [`.cursor/rules/nodriver.mdc`](.cursor/rules/nodriver.mdc) | Cursor project rules |
| [`CLAUDE.md`](CLAUDE.md) | Claude Code |
| [`.github/copilot-instructions.md`](.github/copilot-instructions.md) | GitHub Copilot |
| [`SKILL.md`](SKILL.md) | Tools that load Agent Skills |
| [`starter/main.py`](starter/main.py) | A small, tested nodriver starter script |
| [`tests/test_rules_claims.py`](tests/test_rules_claims.py) | Checks that the behaviour described in the rules is real |

The rules are general guardrails:

- async basics: what to await, and closing the browser with browser.stop() in finally
- tab.select() and tab.find() returning None when nothing matches
- checking what tab.evaluate() returns
- knowing that a proxy login is not handled by the --proxy-server flag
- knowing that browser profiles are kept in user_data_dir and locked while in use
- headless mode, screenshots and cookies

They point to the books for the deeper patterns: retries, stealth, session reuse, proxy pools and deployment.

## Use it

Copy the file for your tool into the root of your project. For example, for Cursor:

```bash
mkdir -p .cursor/rules
curl -o .cursor/rules/nodriver.mdc https://raw.githubusercontent.com/YasakaH/nodriver-ai-rules/main/.cursor/rules/nodriver.mdc
```

Or use this repository as a template ("Use this template" on GitHub) to start a new project that already contains the rules and the starter script.

Starter script:

```bash
pip install nodriver
python starter/main.py
HEADLESS=1 python starter/main.py
```

## Tested with

The rules were checked against **nodriver 0.50.99** and **Google Chrome 157** on Linux, with the test script in this repository:

```bash
pip install nodriver
python tests/test_rules_claims.py
```

The test starts a local web page and a local proxy that asks for a username and password, then checks each claim in a headless browser. nodriver changes between releases, so re-run the test if you use a different version.

## Learn more

- Free 4-page sample: https://haniniverse74.gumroad.com/l/nodriver-free-sample
- Python Browser Automation Cookbook: https://versatilesparks.qzz.io/books/cookbook/
- Browser Automation Playbook: https://versatilesparks.qzz.io/books/playbook/

## License

MIT
