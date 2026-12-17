import os
import pytest


@pytest.fixture
def page():
    path = os.getenv("USERTEST_CHROMIUM")
    if not path:
        pytest.skip("Set USERTEST_CHROMIUM for browser integration")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=path)
        p = browser.new_context(viewport={"width": 1400, "height": 900}).new_page()
        p.set_default_timeout(6000)
        yield p
        browser.close()
