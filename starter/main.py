"""
Small nodriver starter.

  pip install nodriver
  python starter/main.py                 # opens https://example.com
  HEADLESS=1 python starter/main.py      # no window
  TARGET_URL=https://example.com python starter/main.py

Shows: async start, checking select() for None, reading the page title,
a screenshot, and closing the browser in finally.
"""
import os

import nodriver as uc

URL = os.environ.get("TARGET_URL", "https://example.com")
HEADLESS = os.environ.get("HEADLESS", "0") == "1"


async def main():
    browser = await uc.start(headless=HEADLESS)
    try:
        tab = await browser.get(URL)
        await tab.sleep(1)  # give the page a moment to finish loading

        paragraph = await tab.select("p", timeout=10)
        if paragraph is None:
            print("No <p> found on", URL)
        else:
            print("Paragraph:", paragraph.text)

        # select() returns None instead of raising when nothing matches.
        missing = await tab.select("#does-not-exist", timeout=2)
        print("Missing element gives:", missing)

        print("Title:", await tab.evaluate("document.title"))

        shot = await tab.save_screenshot("starter.png", format="png")
        print("Screenshot:", shot)
    finally:
        browser.stop()


if __name__ == "__main__":
    uc.loop().run_until_complete(main())
