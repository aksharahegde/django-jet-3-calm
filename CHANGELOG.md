# Changelog

All notable changes to django-jet-calm will be documented in this file.

## [Unreleased]

## [5.5.7] - 2026-12-31

### Changed
- Updated build dependency resolutions: `glob` to ^15.0.14 and `minimatch` to 11.0.31

### Fixed
- Rebuilding the frontend no longer reverts the Portuguese Select2 "Remover item" correction

## [5.5.6] - 2026-12-15

### Performance
- Change-form previous/next links now find the neighbouring record with a single keyset query instead of loading every primary key in the changelist (~30x faster at 200k rows). Orderings the keyset query can't express (expressions, relations, random, nullable columns) still use the full scan.

### Fixed
- `jet.VERSION` was still `5.5.4`; it now matches the package version (affects static asset `?v=` cache busting).

## [5.5.5] - 2026-12-15

### Security
- Updated Django to 5.2.20 and DOMPurify to 3.5.0
- Updated dependency resolutions for `qs`, `glob`, and `decode-uri-component`
- Replaced `gulp-concat-css` to remove vulnerable `url-regex` from the build dependency tree

### Changed
- Rebuilt the frontend bundle with updated dependencies
- Pinned Python 3.13 in the autofix workflow

## [5.5.4] - 2026-10-26

### Changed
- Upgraded npm and Python dependencies

### Fixed
- Portuguese Select2 translation: "Remover iten" → "Remover item"

## [5.5.3] - 2026-10-14

### Security
- Pinned brace-expansion to 1.1.21 via yarn resolutions (fixes CVE-2026-102277, quadratic-time expansion DoS)
- Upgraded DOMPurify to 3.4.16

### Changed
- Upgraded shell-quote to 1.12.0 and source-map-js to 1.2.2
- Upgraded Django to 5.2.17 (dev requirements)

## [5.5.2] - 2026-09-11

### Security
- Upgraded browserslist to 4.28.9 (fixes GHSA-73wf-gq98-2v4g / CVE-2026-73088, prototype-pollution crash via untrusted stats file)
- Pinned decode-uri-component to 0.5.0 via yarn resolutions (fixes GHSA-vcc3-ghjq-m6fr / CVE-2026-45822, ReDoS)

### Changed
- Upgraded baseline-browser-mapping to 2.11.0

## [5.5.1] - 2026-08-10

### Security
- Escape user preference theme in JSON API response (CodeQL reflected XSS fix)
- Upgraded DOMPurify to 3.4.13
- Upgraded PostCSS to 8.5.23

## [5.5.0] - 2026-08-01

### Added
- Modern admin UX suite: command-palette navigation, user preferences panel, saved changelist filters, sidebar pinning, dark themes, and dashboard modules (model stats, external embeds)

### Security
- Validate user preference themes against `JET_THEMES` whitelist (CodeQL reflected XSS fix)
- Upgraded DOMPurify to 3.4.12
- Upgraded shell-quote to 1.10.0
- Upgraded PostCSS to 8.5.18
- Pinned brace-expansion to 1.1.16
- Upgraded immutable to 5.1.9
- Resolved elliptic advisory via `@mapped/elliptic` yarn resolution

### Fixed
- Gulp `locales` task ignores `.venv`, `venv`, and `node_modules` for `compilemessages`

### Changed
- Rebuilt frontend bundle (`bundle.min.js`)

## [5.4.7] - 2026-07-09

### Security
- Upgraded DOMPurify to 3.4.11 to address XSS bypass vulnerabilities
- Upgraded Django to 5.2.16 to address CVE-2026-48588, CVE-2026-53877, and CVE-2026-53878

### Changed
- Rebuilt frontend bundle (`bundle.min.js`)

## [5.4.6] - 2026-07-02

### Added
- Backend coverage gate in CI with a 75% threshold (`backend-coverage` workflow).
- Expanded tests for filter and utility helpers.

### Changed
- Configured pytest coverage defaults in `pyproject.toml` (production code only; tests omitted).

## [5.4.5] - 2026-06-26

### Changed
- Upgraded backend Python dependency constraints across package metadata and requirements.
- Bumped Django from 5.2.14 to 5.2.15.
- Aligned and pinned `six` and `django-rangefilter` declarations in backend dependency manifests.

## [5.4.4] - 2026-06-12

### Fixed
- Restored test suite compatibility with Django 5.2 admin APIs (#68)

### Changed
- Bumped `shell-quote` to 1.8.4 (#67)

## [5.4.3] - 2026-05-23

### Security
- Hardened jQuery UI timepicker against XSS (CodeQL alerts, #66)
- Upgraded Django to 5.2.14 to address CVE-2026-5766 (GHSA-w26r-rmm8-9c29)
- Pinned transitive `qs` to 6.15.2 to address CVE-2026-8723 (GHSA-q8mj-m7cp-5q26)

### Changed
- Rebuilt frontend bundle (`bundle.min.js`)
- Bumped PostCSS, DOMPurify, and js-cookie dependencies

## [5.3.14] - 2026-04-11

### Security
- Upgraded Django to 5.2.13 to address security vulnerabilities
- Fixed related popup URL encoding with `encodeURIComponent` to prevent XSS vulnerabilities (#58)

### Changed
- Updated PostCSS configuration (#57)

## [5.3.13] - Previous Release

See git history for details.
