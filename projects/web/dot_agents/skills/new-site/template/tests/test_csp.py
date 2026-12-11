"""The CSP in vps/nginx-security.conf matches what the built pages load (AGENTS.md, Contract).

A directive the policy doesn't set falls back as CSP Level 3 says (script-src-elem to script-src to
default-src, img-src to default-src...), so a policy with default-src only is read right. A failure
names what to add: the sha256 of an inline script, an origin, or the class to use instead of a
style attribute.
"""

from __future__ import annotations

import base64
import hashlib
import re
from collections.abc import Iterator
from urllib.parse import urlsplit

import pytest
from bs4 import BeautifulSoup, Tag

from conftest import ROOT, SITE_ORIGIN, THIRD_PARTY_DIRECTIVES, THIRD_PARTY_ORIGINS, Build

NGINX = ROOT / "vps" / "nginx-security.conf"
EXECUTABLE_TYPES = {"", "text/javascript", "application/javascript", "module"}
# Inline scripts the CSP governs: the executable ones, import maps and speculation rules.
HASHED_TYPES = EXECUTABLE_TYPES | {"importmap", "speculationrules"}
SHA256_TOKEN = re.compile(r"'sha256-[A-Za-z0-9+/=]+'")
FALLBACKS = {
    "script-src-elem": ("script-src", "default-src"),
    "script-src-attr": ("script-src", "default-src"),
    "style-src-elem": ("style-src", "default-src"),
    "style-src-attr": ("style-src", "default-src"),
    "frame-src": ("child-src", "default-src"),
    "worker-src": ("child-src", "script-src", "default-src"),
}
# The directive that governs what an element of the markup loads, by element (and `as` for a
# preload). Scripts have tests of their own below.
LOADED_BY = {
    "img": "img-src",
    "picture source": "img-src",
    "video poster": "img-src",
    "link icon": "img-src",
    "video": "media-src",
    "audio": "media-src",
    "media source": "media-src",
    "track": "media-src",
    "iframe": "frame-src",
    "object": "object-src",
    "embed": "object-src",
    "link stylesheet": "style-src-elem",
    "link manifest": "manifest-src",
    "preload font": "font-src",
    "preload style": "style-src-elem",
    "preload image": "img-src",
    "preload fetch": "connect-src",
}

Policy = dict[str, list[str]]


def _policies() -> list[str]:
    text = NGINX.read_text(encoding="utf-8")
    return re.findall(r'add_header\s+Content-Security-Policy\s+"([^"]+)"', text)


def _directives(policy: str) -> Policy:
    directives = {}
    for part in policy.split(";"):
        tokens = part.split()
        if tokens:
            directives[tokens[0].lower()] = tokens[1:]
    return directives


def _sources(csp: Policy, directive: str) -> list[str]:
    """The source list that governs a directive, through its fallbacks; [] when none is set."""
    for name in (directive, *FALLBACKS.get(directive, ("default-src",))):
        if name in csp:
            return csp[name]
    return []


def _hash(body: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode() + "'"


def _origin(url: str) -> str | None:
    """The origin of an absolute or protocol-relative URL, None for a same-origin one."""
    if not url.startswith(("http://", "https://", "//")):
        return None
    parts = urlsplit(url if not url.startswith("//") else f"https:{url}")
    origin = f"{parts.scheme}://{parts.netloc}"
    return None if origin == SITE_ORIGIN else origin


def _matches(source: str, origin: str) -> bool:
    """Whether a source expression (a host, a scheme, *, with or without a wildcard) allows an origin."""
    scheme, _, host = origin.partition("://")
    if source == "*":
        return scheme in ("http", "https")
    if source.startswith("'"):
        return False
    if source.endswith(":") and "/" not in source:
        return source[:-1] == scheme
    expected, _, pattern = source.partition("://") if "://" in source else (scheme, "", source)
    pattern = pattern.split("/", 1)[0]
    if expected != scheme:
        return False
    if pattern.startswith("*."):
        return host.endswith(pattern[1:])
    return pattern == host


def _allows(sources: list[str], origin: str | None) -> bool:
    """Whether a source list allows a URL of an origin, None being the site's own."""
    if origin is None:
        return "'self'" in sources or any(_matches(source, SITE_ORIGIN) for source in sources)
    return any(_matches(source, origin) for source in sources)


def _allows_inline(sources: list[str]) -> bool:
    # A hash or a nonce in the list turns 'unsafe-inline' off.
    hashed = any(source.startswith(("'sha", "'nonce-")) for source in sources)
    return "'unsafe-inline'" in sources and not hashed


@pytest.fixture(scope="module")
def csp() -> Policy:
    policies = _policies()
    assert policies, f"no Content-Security-Policy header in {NGINX}"
    return _directives(policies[0])


def _scripts(build: Build, types: set[str]) -> list[tuple[str, Tag]]:
    return [
        (build.url(page), tag)
        for page in build.pages()
        for tag in build.soup(page).find_all("script")
        if tag.get("type", "").lower() in types
    ]


def _loaded(soup: BeautifulSoup) -> Iterator[tuple[str, str, str]]:
    """Every URL the markup loads, scripts aside: (URL, directive that governs it, tag)."""

    def found(tag: Tag, attribute: str, kind: str) -> Iterator[tuple[str, str, str]]:
        value = tag.get(attribute, "")
        urls = (
            [part.split()[0] for part in value.split(",") if part.strip()]
            if "srcset" in attribute
            else [value]
        )
        for url in filter(None, urls):
            yield url, LOADED_BY[kind], f"<{tag.name} {attribute}={value}>"

    for tag in soup.find_all(
        ["img", "video", "audio", "track", "iframe", "embed", "object", "source", "link"]
    ):
        parent = tag.parent.name if tag.parent else ""
        if tag.name == "img":
            yield from found(tag, "src", "img")
            yield from found(tag, "srcset", "img")
        elif tag.name == "source":
            kind = "picture source" if parent == "picture" else "media source"
            yield from found(tag, "src", kind)
            yield from found(tag, "srcset", kind)
        elif tag.name == "video":
            yield from found(tag, "src", "video")
            yield from found(tag, "poster", "video poster")
        elif tag.name == "object":
            yield from found(tag, "data", "object")
        elif tag.name != "link":
            yield from found(tag, "src", tag.name)
        else:
            rels = set(tag.get("rel", []))
            if "stylesheet" in rels:
                yield from found(tag, "href", "link stylesheet")
            elif rels & {"icon", "apple-touch-icon", "mask-icon"}:
                yield from found(tag, "href", "link icon")
            elif "manifest" in rels:
                yield from found(tag, "href", "link manifest")
            elif "preload" in rels and f"preload {tag.get('as', '')}" in LOADED_BY:
                yield from found(tag, "href", f"preload {tag['as']}")


def test_every_location_sends_the_same_policy() -> None:
    assert len(set(_policies())) == 1, "the CSP differs between blocks of nginx-security.conf"


def test_script_src_allows_self_without_unsafe_inline(csp: Policy) -> None:
    for directive in ("script-src", *(["script-src-elem"] if "script-src-elem" in csp else [])):
        sources = _sources(csp, directive)
        assert "'self'" in sources, f"{directive} lacks 'self': the site's own scripts would be blocked"
        assert "'unsafe-inline'" not in sources, (
            f"{directive} has 'unsafe-inline': allow inline scripts by hash"
        )


def test_inline_scripts_are_allowed_by_their_hash(build: Build, csp: Policy) -> None:
    allowed = _sources(csp, "script-src-elem")
    missing = set()
    for url, tag in _scripts(build, HASHED_TYPES):
        if tag.get("src"):
            continue
        digest = _hash(tag.string or "")
        speculation = (
            tag.get("type", "").lower() == "speculationrules" and "'inline-speculation-rules'" in allowed
        )
        if digest not in allowed and not speculation:
            missing.add(f"{url}: add {digest} to script-src")
    assert not missing, "\n".join(sorted(missing))


def test_every_script_hash_matches_an_inline_script(site: Build, csp: Policy) -> None:
    # On the production build: a hash that only a variant build needs belongs to that variant's check.
    built = {_hash(tag.string or "") for _, tag in _scripts(site, HASHED_TYPES) if not tag.get("src")}
    listed = " ".join(csp.get("script-src", []) + csp.get("script-src-elem", []))
    unused = sorted({token for token in SHA256_TOKEN.findall(listed) if token not in built})
    assert not unused, f"no inline script has these hashes any more, remove them: {unused}"


def test_external_scripts_are_allowed_by_their_origin(build: Build, csp: Policy) -> None:
    allowed = _sources(csp, "script-src-elem")
    missing = set()
    for url, tag in _scripts(build, EXECUTABLE_TYPES):
        source = tag.get("src")
        if source and not _allows(allowed, _origin(source)):
            missing.add(f"{url}: script-src does not allow {_origin(source) or "'self'"} ({source})")
    assert not missing, "\n".join(sorted(missing))


def test_third_party_origins_are_allowed_by_the_directives_that_load_them(csp: Policy) -> None:
    problems = []
    for origin in THIRD_PARTY_ORIGINS:
        directives = THIRD_PARTY_DIRECTIVES.get(origin)
        if not directives:
            problems.append(
                f"{origin}: name the directives that load it in THIRD_PARTY_DIRECTIVES (conftest.py)"
            )
        problems.extend(
            f"{origin}: not allowed by {directive}"
            for directive in directives or ()
            if not _allows(_sources(csp, directive), origin)
        )
    assert not problems, "\n".join(problems)


def test_what_the_markup_loads_is_allowed_by_its_directive(build: Build, csp: Policy) -> None:
    problems = set()
    for page in build.pages():
        for url, directive, tag in _loaded(build.soup(page)):
            if url.startswith("data:"):
                allowed = "data:" in _sources(csp, directive)
            else:
                allowed = _allows(_sources(csp, directive), _origin(url))
            if not allowed:
                problems.add(f"{build.url(page)}: {directive} does not allow {tag}")
    assert not problems, "\n".join(sorted(problems))


def test_no_inline_style_unless_style_src_allows_it(build: Build, csp: Policy) -> None:
    attributes = _sources(csp, "style-src-attr")
    elements = _sources(csp, "style-src-elem")
    problems = set()
    for page in build.pages():
        soup = build.soup(page)
        for tag in soup.find_all(style=True):
            hashed = "'unsafe-hashes'" in attributes and _hash(tag["style"]) in attributes
            if not (_allows_inline(attributes) or hashed):
                problems.add(
                    f"{build.url(page)}: <{tag.name} style={tag['style']}>: style-src blocks it, use a class"
                )
        for tag in soup.find_all("style"):
            if not (_allows_inline(elements) or _hash(tag.string or "") in elements):
                problems.add(f"{build.url(page)}: a <style> element: move it to the stylesheet")
    assert not problems, "\n".join(sorted(problems))
