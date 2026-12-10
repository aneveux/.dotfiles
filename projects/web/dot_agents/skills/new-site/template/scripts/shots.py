"""Screenshots of the site at 1280 and 375 px, in light and dark, with the installed Google Chrome.

Usage:
    mise run shots                         # home page
    mise run shots -- / /about/            # given paths
    mise run shots -- --base-url http://127.0.0.1:1313 /about/   # against `mise run dev`

Without --base-url, the site is built (drafts included) into a temporary directory and served
locally. Shots land in /tmp/opencode/__SLUG__-shots as <path>-<width>-<scheme>.png, with reduced
motion unless --motion is given.
"""

from __future__ import annotations

import argparse
import functools
import subprocess
import sys
import tempfile
import threading
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = Path("/tmp/opencode/__SLUG__-shots")
LOCALE = tomllib.loads((ROOT / "hugo.toml").read_text(encoding="utf-8"))["defaultContentLanguage"]
VIEWPORTS = {1280: 900, 375: 812}
SCHEMES = ("light", "dark")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


@contextmanager
def served_build() -> Iterator[str]:
    with tempfile.TemporaryDirectory(prefix="__SLUG__-shots-") as public:
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=public))
        base_url = f"http://127.0.0.1:{server.server_address[1]}"
        command = ["hugo", "build", "--buildDrafts", "--destination", public, "--baseURL", f"{base_url}/"]
        subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield base_url
        finally:
            server.shutdown()


def slug(path: str) -> str:
    return path.strip("/").replace("/", "-") or "home"


def shoot(base_url: str, paths: list[str], motion: bool) -> list[Path]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    shots = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            for width, height in VIEWPORTS.items():
                for scheme in SCHEMES:
                    context = browser.new_context(
                        viewport={"width": width, "height": height},
                        color_scheme=scheme,
                        reduced_motion="no-preference" if motion else "reduce",
                        locale=LOCALE,
                    )
                    page = context.new_page()
                    for path in paths:
                        page.goto(f"{base_url}{path}", wait_until="networkidle")
                        target = OUTPUT / f"{slug(path)}-{width}-{scheme}.png"
                        page.screenshot(path=target, full_page=True)
                        shots.append(target)
                    context.close()
        finally:
            browser.close()
    return shots


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*", default=["/"], help="site paths, e.g. / /about/")
    parser.add_argument("--base-url", help="use a running server instead of building the site")
    parser.add_argument("--motion", action="store_true", help="keep animations (default: reduced motion)")
    args = parser.parse_args()
    paths = [path if path.startswith("/") else f"/{path}" for path in args.paths]
    if args.base_url:
        shots = shoot(args.base_url.rstrip("/"), paths, args.motion)
    else:
        with served_build() as base_url:
            shots = shoot(base_url, paths, args.motion)
    for shot in shots:
        print(shot)
    return 0


if __name__ == "__main__":
    sys.exit(main())
