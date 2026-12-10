# __DOMAIN__: Vision

Written at the start, from the starter. Replace each section with the site's own answer before the
first feature: the agents read this file before proposing one.

## Purpose

__DESCRIPTION__

## Target user

Who comes to the site, and what they come for. One paragraph.

## Principles

1. Fast and plain: static pages, vanilla CSS and JS, nothing loaded from another origin.
2. Accessible by default: WCAG 2.2 AA, both themes, keyboard first, reduced motion honoured.
3. Low upkeep: pinned tools, one check command, releases by tag, a server that pulls them.

## Non-goals

1. Not a CMS: content changes go through git and review.
2. Not a JavaScript application: no framework, no build step outside Hugo.
3. No tracking by default: an analytics origin is an ADR and a Third-party origins slot change.

## Constraints

- Hosting: a VPS running nginx, HTTPS through Let's Encrypt (`docs/DEPLOYMENT.md`).
- Domain: __DOMAIN__.
- Language: copy in `__LANG__`; code, config and technical docs in English.
