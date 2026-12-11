---
title: Unlisted fixture
build:
  list: never
sitemap:
  disable: true
params:
  robots: noindex
---

Test page of the fixtures build (tests/conftest.py), never published: an unlisted page, reachable
by its URL only. It stays out of every list and of the sitemap, and its robots meta says noindex
(docs/ARCHITECTURE.md, Content).
