"""Visit the live dashboard so Streamlit Community Cloud keeps it running.

Streamlit puts an app to sleep after 12 hours without a visitor, and the next
visitor then has to wake it and wait. The workflow in
.github/workflows/keep_awake.yml runs this script every few hours. It opens the
dashboard in a headless browser, presses the wake-up button if the app is
asleep, and waits until the Overview page has loaded.
"""

import re
import sys
import time

from playwright.sync_api import sync_playwright

URL = "https://novartis-equity-research.streamlit.app"
LOADED_TEXT = "Base-case DCF fair value"
WAIT_SECONDS = 300


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=90_000)

        wake_button = page.get_by_role("button", name=re.compile("get this app back up", re.I))
        app = page.frame_locator("iframe[title='streamlitApp']")
        woken = False
        deadline = time.time() + WAIT_SECONDS

        while time.time() < deadline:
            if not woken and wake_button.count() and wake_button.first.is_visible():
                print("The app was asleep. Pressing the wake-up button.")
                wake_button.first.click()
                woken = True
            if app.get_by_text(LOADED_TEXT).count():
                print("The dashboard is up." + (" It was woken by this run." if woken else ""))
                browser.close()
                return 0
            page.wait_for_timeout(5_000)

        page.screenshot(path="keep_awake_failure.png", full_page=True)
        browser.close()
    print(f"The dashboard did not load within {WAIT_SECONDS} seconds.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
