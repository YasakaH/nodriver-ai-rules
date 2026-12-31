"""
Small nodriver starter.

  pip install nodriver
  python starter/main.py                 # opens https://example.com
  HEADLESS=1 python starter/main.py      # no window
  TARGET_URL=https://example.com python starter/main.py

Shows: async start, a profile folder that is kept between runs,
checking select() for None, reading values with evaluate(), a screenshot,
and closing the browser in finally.
"""
import json
import os
from pathlib import Path

import nodriver as uc

URL = os.environ.get("TARGET_URL", "https://example.com")
HEADLESS = os.environ.get("HEADLESS", "0") == "1"
PROFILE = Path(__file__).resolve().parent / "profiles" / "default"


async def main():
    PROFILE.mkdir(parents=True, exist_ok=True)
    browser = await uc.start(user_data_dir=str(PROFILE), headless=HEADLESS)
    try:
        tab = await browser.get(URL)

        paragraph = await tab.select("p", timeout=10)
        if paragraph is None:
            print("No <p> found on", URL)
        else:
            print("Paragraph:", paragraph.text)

        # select() returns None instead of raising when nothing matches.
        missing = await tab.select("#does-not-exist", timeout=2)
        print("Missing element gives:", missing)

        info = json.loads(
            await tab.evaluate(
                "JSON.stringify({title: document.title, url: location.href})"
            )
        )
        print("Page:", info)

        shot = await tab.save_screenshot("starter.png", format="png")
        print("Screenshot:", shot)
    finally:
        browser.stop()


if __name__ == "__main__":
    uc.loop().run_until_complete(main())
