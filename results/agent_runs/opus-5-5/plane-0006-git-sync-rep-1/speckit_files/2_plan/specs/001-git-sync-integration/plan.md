# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-integration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects Plane workspaces (and individual members) to GitHub (github.com App, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed), links repositories to projects, ingests signed webhooks, attaches branches/PRs/commits to work items whose identifiers they mention, drives per-link state automation, keeps one summary comment per PR, offers *Create branch* / *Open draft PR*, records a redacted sync log, and migrates the legacy GitHub integration.

Technical approach: Django models in the `db` app, a provider-independent domain package `plane/git_sync/` (outbound HTTP client, GitHub/GitLab providers, reference parser, identity mapping, automation, comment renderer, redaction, crypto), session API in `plane/app`, public API in `plane/api`, signed webhook ingress that stores and enqueues to Celery, and React Router + MobX UI in `apps/web` (plus instance config in `apps/admin`). Security-critical decisions from the spec are implemented as single choke points: one outbound client with an address policy and origin-bound credentials (R2), write-only encrypted credentials (R3), all Git data scoped to the receiving connection (R4), link-scoped reference resolution (R7), provider-verified identity only (R9), and an owner-only `usable_by` manager for personal connections (R19). See [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`; TypeScript (strict) + React for `apps/web` and `apps/admin`, Node ≥ 22.22

**Primary Dependencies**: Django, djangorestframework, Celery 5.5 + django-celery-beat, django-redis, requests 2.33 (through `plane/utils/url_security.py` pinned-IP transport), cryptography (Fernet/MultiFernet, HKDF), PyJWT (GitHub App RS256 JWT), drf-spectacular; frontend MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/services`, `@plane/types`. **No new third-party dependencies.**

**Storage**: PostgreSQL (new tables in [data-model.md](./data-model.md)); Redis (rate-limit buckets, comment debounce, identity/installation-token caches — tokens encrypted); RabbitMQ/Celery broker for delivery processing

**Testing**: pytest (`unit`, `contract` markers) in the `docker-compose-test.yml` stack; vitest for `packages/services`; `pnpm check` (oxlint, oxfmt, tsc); `pnpm --filter=@plane/i18n sync:check`; `makemigrations --check`

**Target Platform**: Linux containers — Plane Cloud (multi-tenant) and self-managed Plane (Docker/Kubernetes), `IS_SELF_MANAGED` distinguishes address policy defaults

**Project Type**: Web application (Django API + Celery workers + React web/admin apps in a pnpm/turbo monorepo)

**Performance Goals**: webhook ack < 1 s; reference visible on item p50 ≤ 5 s, p95 ≤ 30 s (SC-002); summary comment edits batched within 5 s; ≤ 50 outbound calls/s per connection

**Constraints**: credentials never readable after save (SC-004); zero requests to forbidden addresses including via redirects/DNS changes (SC-005); zero cross-tenant effects (SC-006); idempotent processing (SC-003); Test-connection excerpt ≤ 2 KB; repository browser cap 5,000; sync log and deliveries retained 30 days; ingress body ≤ 10 MB

**Scale/Scope**: 214 legacy workspaces to migrate; monorepos linked to ≥ 4 projects; PRs referencing 50+ items; 2 providers × 2 hosting modes; ~13 new tables, ~25 endpoints, ~6 new web screens/sections

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The gates below are therefore taken from the repository's binding project instructions (`AGENTS.md`) and the spec's security requirements. Decision recorded: treat these as the constitution for this feature until one is ratified.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Use existing languages/frameworks/structure; `workspace:*` / `catalog:` imports (AGENTS.md) | ✅ Django/DRF/Celery + React/MobX; no new deps | ✅ R1, R17 — paths match existing layout |
| G2 | TypeScript strict, typed files; MobX stores in `apps/web/store`; primitives from `@makeplane/propel`, composites from `@plane/blocks` (AGENTS.md) | ✅ | ✅ R17 |
| G3 | All features require unit tests with the package's framework (AGENTS.md) | ✅ pytest / vitest planned | ✅ R20, quickstart §1 |
| G4 | Migrations via `makemigrations`, lockfile committed, never hand-edited (AGENTS.md) | ✅ single `db` app migration | ✅ data-model.md |
| G5 | Translations: `en` source of truth, all locales same keys, `sync:check` (AGENTS.md) | ✅ new `git-sync` namespace | ✅ R17 |
| G6 | New `.py/.ts/.tsx` files carry `COPYRIGHT.txt` header; PRs target `preview` (AGENTS.md) | ✅ noted for implementation | ✅ |
| G7 | Error handling: try/except with proper types, logged appropriately; no secrets in logs (AGENTS.md + FR-004/FR-048) | ✅ | ✅ R3, R13, R14 |
| G8 | Security requirements in spec (FR-004, FR-006/007, FR-012, FR-016/020/034, FR-028–FR-031, FR-042) each have one enforcement point and tests | ✅ | ✅ R2–R4, R7, R9, R10, R14, R19; contracts/outbound-http.md |
| G9 | Backend deps via uv only (AGENTS.md) | ✅ none added | ✅ |

No violations → Complexity Tracking left empty.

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
│   ├── webhook-ingress.md
│   ├── public-api.md
│   └── outbound-http.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/git_sync.py                 # all Git Sync models (data-model.md)
│   │   ├── models/__init__.py                 # export new models
│   │   ├── models/user.py                     # BotTypeEnum.GIT_SYNC
│   │   └── migrations/0126_git_sync.py        # generated; migrations_lockfile.txt updated
│   ├── git_sync/                              # domain package (no models)
│   │   ├── __init__.py
│   │   ├── crypto.py                          # MultiFernet/HKDF, raising, SecretValue wrapper (R3)
│   │   ├── address_policy.py                  # GitSyncAddressPolicy (R2)
│   │   ├── http.py                            # git_sync_request: policy, redirects, origin-bound creds, CA bundle, rate limit, log (R2, R13, R14)
│   │   ├── redaction.py                       # headers/URL/body redaction (R14)
│   │   ├── rate_limit.py                      # Redis token bucket (R13)
│   │   ├── providers/
│   │   │   ├── base.py                        # Provider interface: test, list_repos, get_repo, create_branch, create_draft_pr, upsert_comment, register_hook, verify_commit, get_account
│   │   │   ├── github.py                      # github.com + GHES (App JWT, installation tokens, OAuth)
│   │   │   └── gitlab.py                      # gitlab.com + self-managed (PAT/group/OAuth)
│   │   ├── ingress.py                         # signature/token verification, scope_key, delivery id (R5)
│   │   ├── events.py                          # normalize provider payloads → GitEvent dataclasses
│   │   ├── processor.py                       # route → upsert objects → references → automation → comment enqueue (R5, R8)
│   │   ├── references.py                      # identifier + closing keyword parsing, link-scoped resolution (R7)
│   │   ├── identity.py                        # provider-verified identity mapping + acting permission (R9)
│   │   ├── automation.py                      # state mapping, completed/cancelled guard, ledger, activity (R11)
│   │   ├── comment.py                         # PR summary rendering + debounce (R12)
│   │   ├── bot.py                             # get_or_create_git_sync_bot (R10)
│   │   ├── connections.py                     # create/test/reauthorize/remove, usable_by helpers, OAuth state (R6, R19)
│   │   ├── development.py                     # build `development` read model with visibility checks
│   │   └── legacy.py                          # legacy GitHub migration (R16)
│   ├── app/
│   │   ├── views/git_sync/{__init__,settings,connection,oauth,link,development,sync_log,ingress}.py
│   │   ├── serializers/git_sync.py            # allow-list serializers, credential status only
│   │   └── urls/git_sync.py                   # included from app/urls/__init__.py
│   ├── api/
│   │   ├── views/git_sync.py                  # public links + development expand
│   │   ├── serializers/ (issue serializer `development` field)
│   │   └── urls/git_sync.py
│   ├── bgtasks/
│   │   ├── git_sync_task.py                   # process_delivery, render_pr_comment, refresh_comments_for_issue, requeue_stuck_deliveries, cleanup_sync_log, purge_unlinked_repositories, migrate_legacy
│   │   └── issue_activities_task.py           # hook: enqueue comment refresh on state/title/priority/assignee change
│   ├── db/management/commands/migrate_legacy_github_sync.py
│   ├── celery.py                              # beat: requeue (5 min), cleanup (daily), purge (daily)
│   ├── settings/common.py                     # GIT_SYNC_* settings (R2, R3, R15)
│   ├── utils/ip_address.py                    # resolve_and_validate(is_blocked=…) hook
│   ├── utils/url_security.py                  # _request_to_ip(verify=…) hook
│   ├── utils/instance_config_variables/core.py# GIT_SYNC instance config keys
│   ├── templates/git_sync/pr_comment.md
│   └── tests/
│       ├── unit/git_sync/                     # policy, http redirects, redaction, crypto, references, identity, automation, comment, ingress signatures, legacy
│       ├── contract/app/git_sync/             # permissions, secret non-disclosure, links, development, actions, sync log, ingress
│       └── contract/api/test_git_sync.py      # public API
apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx (+ log/page.tsx)
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx
├── app/(all)/settings/profile/[profileTabId]/   # new "connections" tab
├── components/git-sync/                       # connection-form, test-results, repository-browser, link-form, state-mapping, development-panel, create-branch-modal, draft-pr-modal, sync-log-table, legacy-banner
├── components/issues/issue-detail/sidebar-sections.tsx   # Development section
├── components/integration/github/             # read-only legacy banner
├── store/git-sync/{connection,link,development,sync-log}.store.ts (+ root store registration)
└── hooks/store/use-git-sync.ts
apps/admin/app/(all)/(dashboard)/git-sync/     # instance config: GitHub App, OAuth clients, outbound allow-list
packages/
├── types/src/git-sync.ts
├── services/src/git-sync/                     # services + vitest
└── i18n/src/locales/<lang>/git-sync.json
```

**Structure Decision**: Web application inside the existing monorepo. Backend follows the existing split (`db` models, `app` session API, `api` public API, `bgtasks` Celery) plus one domain package `apps/api/plane/git_sync/` for provider and processing logic; frontend follows `apps/web` routes/components/store conventions and shared `packages/types`, `packages/services`, `packages/i18n`.

## Phase 0: Research — complete

[research.md](./research.md) resolves all open points (R1–R20). Key decisions:

- **R2** outbound policy layered on the existing pinned-IP client; always block loopback/link-local/metadata/Plane services; private ranges blocked on Cloud, allowed on self-managed with optional allow-list; manual redirects with origin-bound credentials.
- **R3** raising MultiFernet crypto, write-only credentials, secrets shown once.
- **R4** Git data scoped per connection — no cross-workspace storage sharing.
- **R5/R6** signed ingress, scoped de-duplication, verified GitHub App installation claims.
- **R7/R9** link-scoped reference resolution; provider-verified identity only.
- **R10/R11** memberless bot; automation via ledger + existing activity pipeline.
- **R15** workspace setting as the feature flag (no flag service in repo).

## Phase 1: Design — complete

- [data-model.md](./data-model.md) — entities, constraints, state machine, `development` read model.
- [contracts/app-api.md](./contracts/app-api.md), [contracts/webhook-ingress.md](./contracts/webhook-ingress.md), [contracts/public-api.md](./contracts/public-api.md), [contracts/outbound-http.md](./contracts/outbound-http.md).
- [quickstart.md](./quickstart.md) — automated checks and scenario checklist S1–S20 mapped to spec stories/FRs.

### Delivery order (input for `/speckit-tasks`)

1. Foundations: models + migration, crypto, address policy, `git_sync_request`, redaction, rate limit, bot (blocks everything).
2. US1 connections (GitLab first — simplest auth — then GHES, then github.com App install).
3. US2 links + repository browser.
4. US3 ingress, processing, references, Development panel (web + public API).
5. US4 automation + identity.
6. US5 summary comment.
7. US6 actions; US7 personal connections; US8 sync log UI/replay; US9 legacy migration.

### Post-design Constitution Check

Re-evaluated after Phase 1 — all gates G1–G9 still pass (see table above). No new dependencies, no new Django app, no violations.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
