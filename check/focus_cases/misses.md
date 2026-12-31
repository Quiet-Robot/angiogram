# Changes PR 11 misses, on the public tuning projects

Place = position of each edited file in the full ranking, from 0. None = the file has no definitions, so it could not be listed.

| Project | Task | Edited files | Place |
|---|---|---|---|
| flask | Accept `AsyncIterable` for responses | src/flask/typing.py | None |
| flask | Correct the error handler typing | src/flask/typing.py | None |
| flask | Widen the response typing | src/flask/typing.py | None |
| zod | add Tajik (`tg`) locale | packages/zod/src/v4/locales/index.ts | None |
| caddy | treat an empty request path as / | modules/caddyhttp/server.go | 19 |
| caddy | Reject same-line arguments for block-only directives | modules/caddyhttp/intercept/intercept.go, modules/caddyhttp/requestbody/caddyfile.go, modules/caddyhttp/templates/caddyfile.go, modules/caddyhttp/timeouts/caddyfile.go | 22, 44, 42, 45 |
| caddy | Fix http3 unregistered network | modules/caddyhttp/app.go | 21 |
| django | Fixed  -- Handled a missing package in DJANGO_SETTINGS_MODULE. | django/conf/__init__.py | 24 |
| django | Skipped test_unaccent_with_conforming_strings_off on PostgreSQL 19+. | django/db/backends/postgresql/features.py | 20 |
| django | Fixed  -- Added comment documenting Field.template_name. | django/forms/fields.py | 110 |
| requests | Drop support for Python 3.9 | setup.py | None |
| requests | Migrate build system to PEP 517 | setup.py | None |
| requests | Add support for Python 3.14 and drop support for Python 3.8 | setup.py | None |
| requests | add trove classifier for 3.13 | setup.py | None |
| requests | upgrade to pytest-httpbin 2.1.0 final | setup.py | None |
| requests | upgrade to pytest-httpbin 2.1.0rc1 | setup.py | None |
| requests | added handling for chardet and charset_normalizer imports | src/requests/packages.py | None |
| requests | every chardet package maps to requests.packages.chardet.* package respectively | src/requests/packages.py | None |
| tokio | avoid sharing CURRENT_PARKER while in use | tokio/src/runtime/park.rs | 25 |
| tokio | handle transient windows thread spawn errors | tokio/src/runtime/blocking/pool.rs | 26 |
| tokio | register waiters before each notify_one run | benches/sync_notify.rs | 30 |
| vue | skip reactive proxy writes for unchanged props in updateProps | packages/runtime-core/src/componentProps.ts | 14 |
| vue | apply select values and track reactive styles | packages/runtime-core/src/hydration.ts | 31 |
| vue | iterate raw array in ssrRenderList | packages/server-renderer/src/helpers/ssrRenderList.ts | 22 |
| vue | preserve spread keys when jsxDEV receives an undefined key | packages/vue/jsx-runtime/index.js | 23 |
