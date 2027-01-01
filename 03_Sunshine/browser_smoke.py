"""Functional smoke test for a built Sunshine UI, using only a mocked localhost API.

Requirements: Python 3, Playwright Python, and Chromium. Pass the production
web UI output directory from npm run build; no native Sunshine host is needed.
"""
import argparse
import functools
import http.server
import json
from pathlib import Path
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

WARNING = "[2026-12-30 12:00:00.000]: Warning: Encoder report\nDevice not ready\nRetry scheduled"
INFO = "[2026-12-30 12:00:01.000]: Info: Device ready"
ERROR = "[2026-12-30 12:00:02.000]: Error: Connection lost"
LOGS = "\n".join([WARNING, INFO, ERROR])


class FixtureHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        fixtures = {
            "/api/configLocale": {"locale": "en"},
            "/api/config": {"platform": "linux", "gamepad_driver": "none"},
            "/api/permissions": {"permissions": []},
            "/api/clients/list": {"status": True, "named_certs": []},
        }
        if path == "/api/logs":
            body = LOGS.encode("utf-8")
            content_type = "text/plain; charset=utf-8"
        elif path in fixtures:
            body = json.dumps(fixtures[path]).encode("utf-8")
            content_type = "application/json"
        elif path.startswith("/api/"):
            self.send_error(404)
            return
        else:
            # The native server normally returns the SPA index for this route.
            if path == "/troubleshooting":
                self.path = "/index.html"
            super().do_GET()
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web-root", required=True, type=Path)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--screenshot", default="sunshine-ui-warning-filter.png", type=Path)
    args = parser.parse_args()
    if not (args.web_root / "index.html").is_file():
        parser.error("web-root must contain a production index.html")
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(FixtureHandler, directory=str(args.web_root.resolve())),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=args.chromium, headless=True, args=["--no-sandbox"]
            )
            try:
                context = browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    color_scheme="light", permissions=["clipboard-read", "clipboard-write"],
                )
                # Keep the fixture entirely local: block analytics or remote requests.
                context.route("**/*", lambda route:
                    route.continue_() if route.request.url.startswith(origin + "/")
                    else route.abort())
                page = context.new_page()
                page.goto(origin + "/troubleshooting")
                entries = page.locator("pre [data-entry-index]")
                expect(entries).to_have_count(3)
                page.locator("#log-filter").fill("device")
                expect(entries).to_have_count(2)
                expect(page.locator("pre .log-line-warning")).to_contain_text("Retry scheduled")
                page.locator("#log-level").select_option("warning")
                expect(entries).to_have_count(1)
                expect(entries.first).to_have_text(WARNING)
                page.locator('button[title="Copy Logs"]').click()
                assert page.evaluate("navigator.clipboard.readText()") == WARNING
                args.screenshot.parent.mkdir(parents=True, exist_ok=True)
                page.locator("div.card").filter(has=page.locator("#logs")).screenshot(
                    path=str(args.screenshot))
                page.locator("#log-level").select_option("error")
                expect(entries).to_have_count(0)
                page.locator("#log-filter").fill("")
                expect(entries).to_have_count(1)
                expect(entries.first).to_have_text(ERROR)
                page.locator("#log-level").select_option("")
                expect(entries).to_have_count(3)
                print("PASS: production Chromium UI renders 3 complete records; text + severity filtering, warning continuation, exact clipboard text, empty intersection, and clearing filters all verified.")
                print("Screenshot: ", args.screenshot)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
