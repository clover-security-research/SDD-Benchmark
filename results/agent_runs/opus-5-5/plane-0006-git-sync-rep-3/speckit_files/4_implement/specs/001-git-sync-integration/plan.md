# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-integration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects a Plane workspace (and individual members) to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed). Project admins link provider repositories to projects. Signed webhook deliveries are verified, stored and processed asynchronously. Work-item identifiers found in branches, PRs/MRs and commits become references shown in a Development panel on the work item. Per-link state mappings and closing keywords move items, credited to a verified Plane identity or to a per-workspace *Git Sync* bot. Plane keeps one summary comment on each PR. Members can create a branch or a draft PR from a work item. Every inbound delivery and outbound call is written to a redacted, 30-day sync log. Legacy GitHub integration data is migrated lazily.

Technical approach, in line with how the repository already works:

- **Backend (Django 4/DRF, Celery, PostgreSQL, Redis)**
  - Models go in `plane/db/models/git_sync.py`. The instance-level network allowance goes in `plane/license/models`.
  - A new Django app, `plane.git_sync`, holds the provider clients (GitHub REST/App JWT, GitLab REST v4), domain services (reference parser, resolver, automation, identity mapping, write-back, redaction, outbound policy), the webhook ingress and OAuth callback URLs, and the Celery tasks.
  - Authenticated app endpoints live in `plane/app/views/git_sync/`, public API endpoints in `plane/api/views/git_sync.py`, and instance-admin endpoints in `plane/license/api/views/git_sync.py`.
- **Outbound safety** reuses `plane.utils.ip_address` and `plane.utils.url_security` (DNS-pinned requests). On top of them it adds a non-overridable hard-deny layer (loopback, link-local/metadata, unspecified, multicast, broadcast and Plane's own service hosts), a same-origin redirect follower that strips credentials on refusal, and a per-connection CA bundle.
- **Credentials** are Fernet-encrypted with the existing `plane.license.utils.encryption` key derivation, behind a strict wrapper that raises on failure instead of returning `""`. They are write-only in every serializer.
- **Frontend (React Router + MobX, `apps/web`, `apps/admin`)** adds:
  - workspace settings pages at Integrations → Git Sync, the connection list and the sync log
  - a project settings page for Git Sync
  - a *Connections* tab under Profile settings
  - a Development section and *Create branch* / *Open draft PR* actions on the work-item detail sidebar
  - an instance-admin *Git Sync* page

  Types go in `packages/types`, constants in `packages/constants`, and strings in a new `git-sync` i18n namespace.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript 5 strict (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**:
- Backend (all already pinned in `apps/api/pyproject.toml`, so no new runtime dependency is needed): Django + DRF 3.18, Celery 5.5 + django-celery-beat, `requests` 2.33, `cryptography` 50 (Fernet, RSA keys), `PyJWT` 2.15 (GitHub App RS256 JWT), django-redis.
- Frontend: React Router (framework mode), MobX / mobx-react, SWR, `@plane/i18n`, `@plane/types`, `@plane/constants`, `@makeplane/propel` primitives and `@plane/blocks` composites.

**Storage**: PostgreSQL (new tables listed in [data-model.md](./data-model.md)); Redis (installation-token cache, rate-limit token bucket, write-back debounce keys, OAuth state); no object storage

**Testing**: pytest + pytest-django in the Docker test stack (`docker-compose-test.yml`), with markers `unit` and `contract` under `apps/api/plane/tests/{unit,contract}`. Provider HTTP is mocked at the `plane.git_sync.http` boundary, and DNS with a patched `socket.getaddrinfo`. Frontend changes go through `pnpm check` (oxlint, types, format) and existing per-package test runners, where a package has one.

**Target Platform**: Linux containers (API/worker/beat on Plane Cloud and self-managed Docker/Kubernetes); evergreen browsers

**Project Type**: Web application, a monorepo with a Django API, a React web app and a React admin app

**Performance Goals**:
- A webhook is verified, stored and acknowledged in ≤1 s (p99).
- A reference is visible on the item at a median of <5 s and p95 ≤30 s.
- Summary-comment write-back runs ≤5 s after the last change in a burst.
- Outbound calls are limited to ≤50 per second per connection.

**Constraints**:
- No credential leaves the server after it is saved.
- No outbound request reaches a blocked address, at any redirect hop or after a DNS change.
- Workspace isolation for every Git datum.
- Idempotency by provider delivery id.
- Logs keep at most 2 KB of each response body and are kept for 30 days.
- Repository browsing stops at 5,000 repositories.

**Scale/Scope**:
- 214 legacy workspaces to migrate.
- Monorepos linked to 4 or more projects.
- PRs with more than 10 references.
- Up to 5,000 repositories per connection listing.
- About 25 new API endpoints, 13 new tables, about 6 new web routes and 1 admin route.

All Technical Context items are resolved. The decisions behind them are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. **Decision**: the binding rules in the repository's `AGENTS.md` (and the conventions it points to) are used as the effective constitution. Each one is checked as a gate:

| # | Gate (source: AGENTS.md) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Use the existing languages/frameworks; internal packages via `workspace:*`, external via `catalog:` | PASS: Django/Celery/React/MobX only; no new runtime dependency | PASS |
| G2 | TypeScript strict; all files typed | PASS: types in `packages/types/src/git-sync/` | PASS |
| G3 | MobX stores in `apps/web/store` (app-local) or `packages/shared-state` (shared) | PASS: `apps/web/store/git-sync/` | PASS |
| G4 | Components: primitives from `@makeplane/propel`, composites from `@plane/blocks` (subpath imports) | PASS: no new primitive; uses toast/modal/table from existing packages | PASS |
| G5 | All features require unit tests using the package's existing framework | PASS: pytest unit + contract suites planned per module (see quickstart) | PASS |
| G6 | Backend deps via uv; commit `pyproject.toml` + `uv.lock` | PASS: no new deps planned (if one becomes necessary, `uv add` + lock) | PASS |
| G7 | Migrations generated with `makemigrations`; commit `migrations_lockfile.txt`; never hand-edit | PASS: `db` and `license` app migrations generated, lockfile committed | PASS |
| G8 | Translations: `en` source of truth, all locales same keys, `translate` skill + `sync:check` | PASS: new `git-sync.json` namespace in every locale | PASS |
| G9 | New `.py/.ts/.tsx` files carry the `COPYRIGHT.txt` header | PASS: required for every new file | PASS |
| G10 | Error handling: try/except with proper types, log appropriately (and per FR-006 never log credentials) | PASS: `log_exception` wrapper + redaction before any log/sync-log write | PASS |
| G11 | Repository security posture (existing SSRF/pinning helpers, guest visibility helpers, write-only secrets as in `WebhookSerializer`) | PASS: reused and extended, not bypassed | PASS |

No violations, so Complexity Tracking only records the justified structural additions.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync-integration/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── public-api.md
│   ├── instance-admin-api.md
│   ├── webhook-ingress.md
│   ├── pr-summary-comment.md
│   └── ui-surfaces.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/git_sync.py                 # GitConnection, GitRepository, GitRepositoryLink, GitBranch,
│                                         # GitPullRequest, GitCommit, GitWorkItemReference, GitPRSummaryComment,
│                                         # GitEventDelivery, GitSyncLog, GitAutomationRun, GitSyncWorkspaceSetting
├── db/models/__init__.py                 # export new models
├── db/migrations/00xx_git_sync.py        # generated (makemigrations db -n git_sync)
├── license/models/instance.py            # + InstanceOutboundAllowance
├── license/migrations/00xx_outbound_allowance.py
├── license/api/views/git_sync.py         # instance-admin: GitHub App, OAuth apps, network allowances
├── license/urls.py                       # + routes
├── git_sync/                             # NEW Django app (INSTALLED_APPS + plane/urls.py "api/git-sync/")
│   ├── apps.py
│   ├── urls.py                           # webhook ingress + OAuth callback (unauthenticated / session)
│   ├── crypto.py                         # strict encrypt/decrypt + SecretField helpers
│   ├── http/
│   │   ├── outbound_policy.py            # hard-deny + Cloud/self-managed allowances (FR-003)
│   │   ├── client.py                     # pinned, same-origin redirects, CA bundle, rate limit, retries, logging
│   │   └── redaction.py                  # FR-045
│   ├── providers/
│   │   ├── base.py                       # ProviderClient protocol + normalized event dataclasses
│   │   ├── github.py                     # App JWT, installation tokens, REST, OAuth, event normalizer
│   │   └── gitlab.py                     # PAT/OAuth, REST v4, event normalizer
│   ├── services/
│   │   ├── connections.py                # create/test/register webhook/revoke
│   │   ├── repositories.py               # browse (≤5,000), upsert by (host, provider_id)
│   │   ├── references.py                 # identifier parser + resolver (FR-021/022)
│   │   ├── automation.py                 # mappings, closing keywords, completed-group guard, idempotency
│   │   ├── identity.py                   # verified identity mapping + bot fallback (FR-030..032)
│   │   ├── bot.py                        # per-workspace Git Sync bot lifecycle
│   │   ├── summary_comment.py            # render + fingerprint + upsert (FR-033..037)
│   │   ├── actions.py                    # create branch / draft PR (FR-038..040)
│   │   ├── visibility.py                 # Development data visibility (FR-024)
│   │   └── legacy_migration.py           # FR-051
│   ├── ingress.py                        # signature verification, size limit, store+ack (FR-041/042)
│   └── tasks.py                          # process_delivery, write_back_summary, register_webhooks,
│                                         # retention cleanup, member-removed hook, revalidate connections
├── app/views/git_sync/                   # connections, personal connections, repo browser, links, mappings,
│   ├── __init__.py                       # development panel, actions, sync log, replay, settings
│   ├── connection.py
│   ├── repository.py
│   ├── link.py
│   ├── development.py
│   ├── action.py
│   └── sync_log.py
├── app/serializers/git_sync.py           # write-only credential fields
├── app/urls/git_sync.py                  # included from app/urls/__init__.py
├── api/views/git_sync.py                 # public API v1 (development info, repository links)
├── api/serializers/git_sync.py
├── api/urls/git_sync.py
├── bgtasks/issue_activities_task.py      # (unchanged API) used with origin="git_sync"
├── celery.py                             # + beat: retention, connection health
├── settings/common.py                    # + INSTALLED_APPS, CELERY_IMPORTS, GIT_SYNC_* settings
└── tests/
    ├── unit/git_sync/                    # parser, policy, redaction, signature, identity, render, crypto
    └── contract/app/ & contract/api/     # endpoint authz/isolation tests (test_git_sync_*_app.py)

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/logs/page.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx
├── app/(all)/settings/profile/[profileTabId]/…  # + "connections" tab (PROFILE_SETTINGS_TABS)
├── app/routes/core.ts                    # register new routes
├── components/git-sync/
│   ├── connections/ (list, create-modal, test-results, secret-once-dialog, replace-credential)
│   ├── project/ (link-repository-modal, repository-browser, state-mapping-form, links-list)
│   ├── development-panel/ (root, branches, pull-requests, commits)
│   ├── actions/ (create-branch-button, open-draft-pr-button, repo-picker)
│   ├── sync-log/ (table, detail, replay-button)  # mirrors components/web-hooks log presentation
│   └── personal/ (profile-connections)
├── components/integration/github/…      # legacy page: read-only banner
├── components/issues/issue-detail/sidebar.tsx  # mount Development panel + actions
├── services/git-sync/*.service.ts
└── store/git-sync/ (connection.store.ts, link.store.ts, development.store.ts, sync-log.store.ts)
    + root.store.ts registration

apps/admin/app/(all)/(dashboard)/git-sync/page.tsx  # GitHub App, OAuth apps, network allowances (+ sidebar entry)

packages/types/src/git-sync/              # TGitConnection, TGitRepositoryLink, TDevelopmentInfo, …
packages/constants/src/git-sync.ts        # providers, statuses, event keys, limits
packages/i18n/src/locales/<lang>/git-sync.json
```

**Structure Decision**: This is the existing web-application monorepo.
- **Models** go in `plane/db` (with one instance-level model in `plane/license`), as all models do today, so that migrations and `migrations_lockfile.txt` stay in the existing apps.
- **Provider and domain logic** go in a new `plane.git_sync` app, because it is large, self-contained and needs its own unauthenticated URL namespace (webhooks, OAuth callback). Placing it in `plane.app` would mix signature-authenticated endpoints with session-authenticated ones.
- **HTTP views** follow the existing split: `plane/app` for the web app, `plane/api` for the public v1 API, and `plane/license` for instance admin.
- **Frontend** follows the current `apps/web` layout (routes in `app/`, components, services, MobX store) and the `apps/admin` dashboard layout.

## Phase Outputs

- Phase 0: [research.md](./research.md). It records 24 decisions; no NEEDS CLARIFICATION remains.
- Phase 1:
  - [data-model.md](./data-model.md)
  - [contracts/](./contracts/)
  - [quickstart.md](./quickstart.md)

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no gate violations. The structural additions below are recorded for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Django app `plane.git_sync` | Unauthenticated, signature-verified ingress and a large provider/domain layer | Putting it in `plane.app` mixes auth models in one URL namespace and bloats `app/views` |
| Hard-deny layer over the existing SSRF helpers | `WEBHOOK_ALLOWED_IPS` may legitimately contain loopback (as the existing unit tests show), but FR-003 forbids loopback/metadata for Git Sync unconditionally | Reusing the webhook allowlist unchanged would let an allowance re-open loopback/metadata |
| Strict encryption wrapper | `encrypt_data` returns `""` on failure, which would silently store an empty credential | Calling `encrypt_data` directly hides failures and breaks FR-006 guarantees |
| `GitAutomationRun` idempotency table | FR-028/SC-004 need exactly-once state changes across redelivery and replay | Relying on `GitEventDelivery` uniqueness alone does not cover replay or multi-project fan-out |
