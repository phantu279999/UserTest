from playwright.sync_api import sync_playwright

with sync_playwright() as runtime:
    print(runtime.chromium.executable_path)
