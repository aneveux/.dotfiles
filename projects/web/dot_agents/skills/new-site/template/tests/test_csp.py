"""The CSP in vps/nginx-security.conf matches what the built pages load (AGENTS.md, Contract)."""

from __future__ import annotations

import base64
import hashlib
import re
from urllib.parse import urlsplit

import pytest

from conftest import ROOT, Build

NGINX = ROOT / "vps" / "nginx-security.conf"
EXECUTABLE_TYPES = {"", "text/javascript", "application/javascript", "module"}
SHA256_TOKEN = re.compile(r"'sha256-[A-Za-z0-9+/=]+'")


def _policies() -> list[str]:
    text = NGINX.read_text(encoding="utf-8")
    return re.findall(r'add_header\s+Content-Security-Policy\s+"([^"]+)"', text)


def _directives(policy: str) -> dict[str, list[str]]:
    directives = {}
    for part in policy.split(";"):
        tokens = part.split()
        if tokens:
            directives[tokens[0]] = tokens[1:]
    return directives


def _hash(body: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode() + "'"


@pytest.fixture(scope="module")
def csp() -> dict[str, list[str]]:
    policies = _policies()
    assert policies, f"no Content-Security-Policy header in {NGINX}"
    return _directives(policies[0])


def _scripts(site: Build) -> list[tuple[str, object]]:
    return [
        (site.url(page), tag)
        for page in site.pages()
        for tag in site.soup(page).find_all("script")
        if tag.get("type", "").lower() in EXECUTABLE_TYPES
    ]


def test_every_location_sends_the_same_policy() -> None:
    assert len(set(_policies())) == 1, "the CSP differs between blocks of nginx-security.conf"


def test_script_src_has_no_unsafe_inline(csp: dict[str, list[str]]) -> None:
    assert "'unsafe-inline'" not in csp.get("script-src", [])


def test_inline_scripts_are_allowed_by_their_hash(build: Build, csp: dict[str, list[str]]) -> None:
    allowed = set(csp.get("script-src", []))
    missing = set()
    for url, tag in _scripts(build):
        if tag.get("src"):
            continue
        digest = _hash(tag.string or "")
        if digest not in allowed:
            missing.add(f"{url}: add {digest} to script-src")
    assert not missing, "\n".join(sorted(missing))


def test_every_script_hash_matches_an_inline_script(site: Build, csp: dict[str, list[str]]) -> None:
    # On the production build: a hash that only a variant build needs belongs to that variant's check.
    built = {_hash(tag.string or "") for _, tag in _scripts(site) if not tag.get("src")}
    unused = [
        token for token in SHA256_TOKEN.findall(" ".join(csp.get("script-src", []))) if token not in built
    ]
    assert not unused, f"no inline script has these hashes any more, remove them: {unused}"


def test_external_scripts_are_allowed_by_origin(build: Build, csp: dict[str, list[str]]) -> None:
    allowed = set(csp.get("script-src", []))
    missing = set()
    for url, tag in _scripts(build):
        source = tag.get("src", "")
        if source.startswith("https://"):
            origin = "https://" + urlsplit(source).netloc
            if origin not in allowed:
                missing.add(f"{url}: {origin} is not in script-src")
    assert not missing, "\n".join(sorted(missing))
