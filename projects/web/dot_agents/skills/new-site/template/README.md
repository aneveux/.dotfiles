# __SITE_NAME__

__DESCRIPTION__

Source of [__DOMAIN__](https://__DOMAIN__/): a static site built with Hugo, served from a VPS
that pulls each release from GitHub.

## Requirements

- [mise](https://mise.jdx.dev), which installs every other pinned tool (Hugo, Python, uv and the
  linters);
- Google Chrome, for the screenshots.

## Getting started

```bash
mise install     # tools pinned in mise.toml
uv sync          # dependencies of the site checks (mise run shots adds Playwright)
mise run dev     # http://127.0.0.1:1313, drafts included
```

## Commands

| Command | Does |
| --- | --- |
| `mise run dev` | Serve the site with drafts |
| `mise run build` | Production build into `public/`, failing on any warning |
| `mise run test` | Site checks on their own build |
| `mise run lint` | Every linter |
| `mise run check` | Everything CI runs: lint, tests, build, links |
| `mise run shots -- / /about/` | Screenshots at 1280 and 375 px, light and dark |
| `mise run clean` | Remove the build output and Hugo's cache |

## Publishing

Push a `vX.Y.Z` tag on a commit of the default branch: GitHub Actions checks and builds the site
and publishes the release with it, and the server deploys it within 15 minutes. `https://__DOMAIN__/version.txt` shows the live release.
Details in `docs/DEPLOYMENT.md`.
