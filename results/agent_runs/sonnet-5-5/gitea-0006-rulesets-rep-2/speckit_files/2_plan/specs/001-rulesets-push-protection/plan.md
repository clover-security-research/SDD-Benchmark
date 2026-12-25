# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add owner- and repository-scoped rulesets that are evaluated on every ref update next to existing branch protection. Evaluation runs in the existing pre-receive hook path (`routers/private/hook_pre_receive.go`) and in the web-editor, contents-API and PR-merge paths through one shared service (`services/ruleset`). The service resolves applicable rulesets, applies bypass (actor, then approved request), runs rules (deletion, force push, creation, PR, status checks, signatures, secret scan), records one evaluation per ruleset, and returns a rejection message. Bypass requests, external checks, Insights, settings and operator options are built on new models, REST endpoints, web pages and Gitea config/audit/metrics facilities. Everything is inert until the first ruleset exists (FR-028).

## Technical Context

**Language/Version**: Go (version from `go.mod`), TypeScript and Vue 3 for the frontend, Go HTML templates

**Primary Dependencies**: xorm (models), chi router, existing `modules/git` and `gitcmd`, `models/asymkey` (signature verification), `modules/secret` (secret encryption), `modules/proxy` and the webhook HTTP client pattern (outbound HTTP), `services/audit`, `services/mailer`, `services/notify`, `modules/metrics`, `modules/queue`, `services/cron`

**Storage**: Gitea database (SQLite, MySQL, PostgreSQL, MSSQL) through a new migration in `modelmigration/v1_27`. No new storage backend.

**Testing**: `go test` unit tests (pattern matcher, secret scanner, evaluation, SSRF guard); integration tests in `tests/integration` (push via hook, API, bypass flow, org/repo permissions); Vitest for TS helpers; one Playwright e2e for the ruleset editor and blocked-push page

**Target Platform**: Gitea server on Linux, macOS and Windows; all supported databases

**Project Type**: Web application (Go backend with server-rendered templates and a TS/Vue frontend), single repository

**Performance Goals**: ≤ 1 s added to a push of up to 20 commits (SC-007); Insights visible within 1 min (SC-005)

**Constraints**: Evaluation bounded by commit count, per-file size (1 MB) and total scanned bytes, with a clear rejection when exceeded; external checks never block the push; no secret values outside the blocked-push page

**Scale/Scope**: 75 rulesets per owner (configurable), 180-day Insights retention, orgs with 50+ repositories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template and defines no principles, so there are no constitution gates. The repository's `AGENTS.md` and `docs/guidelines-*.md` act as the governing rules, and the design is checked against them instead:

| Rule | Status |
|---|---|
| Follow existing structure (models → services → routers → templates) | Pass |
| Config options documented, migrations in `modelmigration/v1_27` | Pass |
| Fewest, fastest tests; unit tests for isolated logic | Pass |
| No code for theoretical edge cases | Pass; the spec lists only realistic cases |
| `make generate-swagger` after API changes; `tw-*` CSS; only `locale_en-US.json` edited | Pass (tasks must include these) |

Post-design re-check: pass. No complexity violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── hook-and-check-protocols.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v1_27/
└── v343.go                         # new tables (next number after v342)

models/ruleset/                     # new package
├── ruleset.go                      # Ruleset, targets, rules (JSON column), bypass actors/reviewers
├── bypass_request.go
├── evaluation.go                   # Evaluation + per-rule details, purge
├── external_check.go               # encrypted secret
└── *_test.go

modules/setting/ruleset.go          # [ruleset] section
modules/ruleset/                    # pure logic, no DB
├── pattern.go                      # ref/repo glob + ~DEFAULT_BRANCH / ~ALL
├── secretscan/                     # built-in patterns (40), scanner, redaction
└── *_test.go

services/ruleset/
├── resolve.go                      # rulesets applicable to (repo, ref)
├── evaluate.go                     # entry point used by all ref-update paths
├── rules.go                        # one function per rule type
├── bypass.go                       # actor match + approved-request match
├── request.go                      # request/approve/deny/expire, notifications
├── signature.go                    # key-based verification wrapper over asymkey
├── externalcheck/                  # signer, deliver with retry, SSRF-safe client
├── insights.go, cron.go            # filters, retention, request expiry
└── metrics.go, audit.go

routers/private/hook_pre_receive.go # call services/ruleset for branches, tags, deletes
routers/private/hook_post_receive.go# trigger external checks after accepted push
services/repository/files/          # web editor / contents API call evaluate
services/pull/merge.go              # evaluate on merge; pull.go/commit_status.go for check statuses
routers/api/v1/{org,repo}/ruleset*.go, routers/api/v1/repo/ruleset_insights.go
routers/web/org/setting/ruleset.go, routers/web/repo/setting/ruleset.go
routers/web/repo/ruleset_insights.go, routers/web/repo/blocked_push.go
templates/org/settings/rulesets*.tmpl, templates/repo/settings/rulesets*.tmpl,
templates/repo/ruleset/insights.tmpl, blocked_push.tmpl
web_src/js/features/ruleset-*.ts, web_src/js/components/Ruleset*.vue
options/locale/locale_en-US.json
custom/conf/app.example.ini, docs (user-facing guide)
tests/integration/ruleset_*_test.go, tests/e2e/ruleset.test.e2e.ts
```

**Structure Decision**: Keep Gitea's layered layout. Pure logic (patterns, scanner) goes in `modules/ruleset`, persistence in `models/ruleset`, orchestration in `services/ruleset`, and thin handlers in `routers`. A single `services/ruleset.Evaluate` entry point keeps hook, web-editor, API and merge paths identical (spec edge case 1).

## Complexity Tracking

No constitution violations. The two largest pieces of scope are called out so tasks can be split: the secret scanner (40 patterns plus redaction) and the external-check SSRF-safe client.
