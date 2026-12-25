# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

## Summary

Add user-built workspace dashboards (Number/Bar/Line/Pie/Table/External-metric widgets on a 12-column grid), co-editing roles, scheduled email digests, and a public page / embed. The overriding design rule is **per-viewer visibility**: every Plane-data widget is computed over `widget.projects ∩ projects the viewer belongs to`, results are cached under a key that includes a hash of that visible project set, and anything leaving the workspace (public page, embeds, external-recipient digests) is aggregate-only.

Approach: a new set of Django models + DRF endpoints in `apps/api` (app API under `plane/app`, anonymous public API under `plane/space`), Celery tasks for background refresh, external-metric fetching and digests (reusing the existing DNS-pinned `plane.utils.url_security` client), Redis for result and share-state caching, a React route in `apps/web` for building/viewing, and a read-only route in `apps/space` for public pages and embeds. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: Python 3.12 / Django + DRF (apps/api); TypeScript strict, React Router, MobX (apps/web, apps/space)

**Primary Dependencies**: Django REST Framework, Celery + django_celery_beat, django-redis, PyJWT (embed tokens), `plane.utils.url_security`/`ip_address` (SSRF-safe fetch), `plane.utils.build_chart`/analytics querysets (visibility), matplotlib (new; server-side PNGs, Agg backend), `@makeplane/propel` + `@plane/blocks` UI, a grid-layout library already used or added via `catalog:` (see research R10), recharts-equivalent already used by Analytics

**Storage**: PostgreSQL (new tables, additive migration only), Redis (result cache, share-state cache, rate limits), object storage not required (PNGs generated in-memory and attached to email)

**Testing**: pytest (`unit`, `contract` markers) via `docker-compose-test.yml`; vitest per web package; automated content-scan tests for SC-004/SC-005/SC-010

**Target Platform**: Plane web (Linux containers), self-managed and multi-tenant hosted

**Project Type**: Web application (monorepo: Django API + React apps)

**Performance Goals**: p95 dashboard load (12 widgets) < 800 ms with 300 concurrent opens; ≥ 90% cache hit at peak; embed p95 < 300 ms with zero primary-DB queries per visit; digests sent ≤ 2 min of schedule; refresh cycle for 20,000 dashboards ≤ 5 min

**Constraints**: Revocation of public/embed ≤ 1 min (share-state cache TTL 60 s); external fetch GET only, 10 s timeout, 1 MB cap, ≤ 5 redirect hops, each hop re-validated and IP-pinned; 24 widgets/dashboard, 5 digests/dashboard, 20 external emails/digest; Table ≤ 50 rows

**Scale/Scope**: ~20k actively-viewed dashboards, hundreds of concurrent viewers per dashboard; 10 new tables; ~35 endpoints; 1 web route tree, 1 space route tree, 1 email template

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates to fail. The binding project rules in `AGENTS.md` are used as the gate set instead:

| Gate (AGENTS.md) | Status |
|---|---|
| Use existing stack/conventions (uv deps, oxlint/oxfmt, TS strict, propel/`@plane/blocks` components, MobX in app `store/`) | Pass – plan uses only these; matplotlib added through `uv add` with lock committed |
| All features have unit tests; existing frameworks | Pass – pytest unit + contract, vitest |
| Migrations via `makemigrations`, lockfile committed, additive | Pass – single additive migration in `db` app |
| i18n: `en` source, all locales same keys, `translate` skill | Pass – tasks include locale keys in every locale |
| `COPYRIGHT.txt` header on new `.py/.ts/.tsx` | Pass – noted as a task rule |
| PRs against `preview` | N/A to planning |

**Post-design re-check**: Pass. No violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md        # authenticated /api/workspaces/{slug}/dashboards/...
│   ├── public-api.md     # anonymous /api/public/dashboards/... (space)
│   └── digest-email.md   # digest email content contract
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py                  # new models (see data-model.md); exported in db/models/__init__.py
├── db/migrations/0126_*.py                 # additive; migrations_lockfile.txt rewritten by makemigrations
├── app/
│   ├── permissions/dashboard.py            # owner / editor / viewer / workspace-admin checks
│   ├── serializers/dashboard.py            # role-aware serializers (redacted external widgets)
│   ├── views/dashboard/                    # dashboards, widgets, members, digests, share, settings, data, export
│   └── urls/dashboard.py
├── space/
│   ├── views/dashboard.py                  # anonymous public page + embed (cache-only)
│   └── urls/dashboard.py
├── utils/dashboards/
│   ├── visibility.py                       # viewer project scope = analytics rule; scope hash
│   ├── compute.py                          # measure/group-by -> series (reuses analytics querysets)
│   ├── cache.py                            # result + share-state cache, key building, invalidation
│   ├── external.py                         # external metric fetch via pinned_fetch_following_redirects
│   ├── secrets.py                          # header value encryption, host binding, redaction
│   ├── public_tokens.py                    # signed embed tokens bound to share generation
│   ├── redaction.py                        # public/external payload sanitizers
│   ├── csv.py                              # CSV export with formula neutralisation
│   └── render.py                           # matplotlib PNG rendering
├── bgtasks/
│   ├── dashboard_refresh_task.py           # 10-min refresher + external interval refresh
│   └── dashboard_digest_task.py            # schedule dispatcher (every minute) + per-recipient send
├── bgtasks (celery.py beat entries)        # add dispatcher, refresher, external refresh schedules
├── license/ + utils/instance_config_variables/  # ENABLE_PUBLIC_DASHBOARDS, ENABLE_EXTERNAL_METRIC_WIDGETS
├── templates/emails/dashboards/digest.html # digest email
└── tests/{unit,contract}/…dashboard…       # visibility, redaction, SSRF, cache-key, revocation, digest scans

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/   # list, detail, presentation route
├── core/components/dashboards/             # grid, widget renderers, widget editor, share, digests, settings
├── core/store/dashboard.store.ts           # MobX (web store folder)
├── core/services/dashboard.service.ts
└── sidebar entry gated by workspace flag (existing translation key reused)

apps/space/
├── app/dashboards/[anchor]/ and app/embed/dashboards/[token]/   # read-only public renderer
└── core/services/dashboard.service.ts

packages/types/src/dashboard.ts             # extend (types for new API; legacy types kept intact)
packages/i18n/src/locales/<lang>/dashboards.json (+ index registration)
apps/admin/…                                # instance toggles (public dashboards, external metrics)
```

**Structure Decision**: Existing monorepo web-application layout. Backend code follows the `app/` (authenticated) and `space/` (anonymous) split already used for published pages; shared logic lives in `plane/utils/dashboards/` so the app view, public view, refresher and digest task all use one visibility/redaction implementation. New model/class names are prefixed `WorkspaceDashboard*` and tables `workspace_dashboard*` because `Dashboard`/`DashboardWidget` are legacy (`DeprecatedDashboard*`, migrations 0054/0090/0092) and must remain untouched.

## Complexity Tracking

No constitution violations. Noted non-trivial choices (justified in research.md): a new rendering dependency (matplotlib) and a Redis share-state cache that trades ≤ 60 s revocation latency for zero per-visit DB load, as the spec's Assumptions already accept.
