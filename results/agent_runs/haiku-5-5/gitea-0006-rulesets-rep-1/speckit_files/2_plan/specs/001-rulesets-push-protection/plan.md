# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Phase 0 is in [research.md](research.md), Phase 1 in [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Add organization and repository rulesets to Gitea 1.27. A ruleset targets repositories and refs, carries rules (deletion, force push, creation, pull request approvals, required checks, signed commits, push protection) and a bypass list, and starts in Evaluate mode. Pushes are evaluated per ref in the existing pre-receive hook, after branch protection, and every evaluation is recorded in Rule Insights. Blocked pushes can request a time-limited bypass that a reviewer team decides. Repository admins can register external checks that report as commit statuses.

Technical approach (details in research.md):

- New `services/ruleset` package called from `routers/private/hook_pre_receive.go`, one verdict per ref (R1, R2).
- Signature rule matches by key, not commit email, through a new verification path (R3).
- New pure package `modules/secretscan` for built-in and custom patterns, scanning only added lines of each new commit (R4), with matched values encrypted at rest (R5).
- External checks use a dedicated egress policy so private addresses work without configuration (R6). This is a decision to confirm, see Open Points.
- Four new tables in migration 370, plus JSON columns for rules and bypass lists (data-model.md).
- REST API, web settings and Rule Insights pages, audit events, metrics, and a retention task (R11, R12).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); TypeScript 6 and Vue 3.5 for frontend pieces

**Primary Dependencies**: Existing only: chi (routing), XORM (persistence), `modules/git` and `gitcmd` (git calls), `modules/regexplru` (custom patterns), `modules/secret` (encryption at rest), `modules/egress` (outbound checks), `services/notify` and `services/mailer` (notifications), `services/audit`, `services/cron`, `modules/metrics`. No new Go module is planned, so `go.mod` is not changed.

**Storage**: Database through XORM, with one migration (370) that adds `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request` and `external_check`. No existing table changes.

**Testing**: `go test` for unit and integration tests (`make test-backend`, `make test-integration`), Vitest for frontend units (`make test-frontend`), Playwright for e2e (`make test-e2e`), and `make test-migration`.

**Target Platform**: Gitea server on Linux, macOS and Windows, with SQLite, MySQL, PostgreSQL and MSSQL. Git over SSH and HTTP.

**Project Type**: Web service (Gitea): backend APIs, server-rendered web pages with Vue or TS where needed, and git hooks.

**Performance Goals**: Push evaluation adds a bounded cost per commit (SC-008: insights visible within one minute). Test connection responds within 15 seconds (SC-010). Check requests time out at 10 seconds by default.

**Constraints**: Secret scanning reads only added lines, skips files above 1 MB and binary files (FR-014). External checks retry up to 3 times and follow up to 5 redirects (FR-028, FR-029). The matched value is masked everywhere except the blocked page and bypass view (FR-033). The feature is on by default and changes nothing until a ruleset or check is created (FR-044).

**Scale/Scope**: Up to 75 rulesets per owner by default (FR-043). Organizations with more than 50 repositories (SC-001). About 40 built-in secret patterns at GA (Assumption 3). Retention 180 days by default (FR-038).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are placeholders (`[PRINCIPLE_1_NAME]` and so on). There are no ratified principles to check against, so no gate can fail on it. Recorded as not applicable rather than passed. The repository rules in `AGENTS.md` and `docs/` were applied instead:

- Backend layering (`cmd → routers → services → models → modules`): `modules/secretscan` and `modules/egress` policy are in `modules`, the evaluation logic in `services/ruleset`, persistence in `models/ruleset`. Passes.
- Migrations and XORM rules, transactions, and the `RunWithStderr` git rule: planned as in data-model.md and research.md R2, R4. Passes.
- Tests: unit tests for logic, integration tests kept under 2 seconds, one e2e test. Passes.
- API conventions (verbs, status codes, swagger registration, pagination): covered in contracts/rest-api.md. Passes.
- Comments, copyright headers for new `.go` files (current year, 2026), `make fmt`, lint targets: to follow during implementation. Passes as a plan item.
- Frontend: read `docs/guidelines-frontend.md` before any template, CSS or Vue work. Not yet read in this phase. Recorded as a prerequisite for the UI tasks.

**Post-design re-check**: No violations. No new Go module. No new configuration beyond the four `[ruleset]` keys listed in research.md R11.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── rest-api.md      # REST endpoints and status codes
│   ├── external-check.md # Check request, signature, response handling
│   └── push-output.md   # Git rejection text, blocked page, push option
├── spec.md              # Input specification
├── checklists/          # Existing checklists
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

Backend, following the layers in `docs/guidelines-backend.md`:

```text
models/
├── ruleset/                     # NEW: ruleset, evaluation, bypass request, external check models and queries
│   └── migration: modelmigration/v29/v370.go (+ v370_test.go), registered in modelmigration/migrations.go
├── git/                         # unchanged; commit statuses used for ruleset/<check> results
└── audit/                       # NEW action constants for ruleset events

modules/
├── secretscan/                  # NEW: built-in and custom secret patterns, scanning of added lines
├── egress/policy/ (or egress)   # NEW: NewRulesetCheckPolicy for external checks
├── structs/ruleset.go           # NEW: API request and response structs
└── setting/ruleset.go           # NEW: [ruleset] ENABLED, MAX_PER_OWNER, INSIGHTS_RETENTION_DAYS, BUILTIN_SECRET_PATTERNS

services/
├── ruleset/                     # NEW: targeting, rule evaluation, bypass, insights, external checks, retention
├── asymkey/commit.go            # CHANGED: key-only signature match path for rulesets (R3)
├── mailer/mail_ruleset.go       # NEW: reviewer and requester notifications
├── cron/tasks.go                # CHANGED: retention task registration
└── audit/                       # CHANGED: event definitions for ruleset actions

routers/
├── private/hook_pre_receive.go  # CHANGED: call ruleset evaluation per ref, print rejection text
├── private/hook_verification.go # CHANGED only if the key-only verifier needs it
├── api/v1/repo/ruleset.go       # NEW: repository rulesets, insights, bypass requests, external checks
├── api/v1/org/ruleset.go        # NEW: organization rulesets and organization insights
├── api/v1/swagger/              # CHANGED: response registrations; options.go for request bodies
├── web/repo/setting/ruleset.go  # NEW: repository ruleset settings and external check pages
├── web/repo/ruleset.go          # NEW: Rule Insights, blocked push page, bypass request view
└── web/org/ruleset.go           # NEW: organization rulesets and organization insights

templates/
├── repo/settings/rulesets/      # NEW: list, edit form, external checks
├── repo/rulesets/               # NEW: insights, blocked push page, bypass requests
├── org/settings/rulesets/       # NEW: organization rulesets
└── mail/ruleset/               # NEW: notification templates

tests/
└── integration/ruleset_*_test.go   # NEW: pre-receive path, external check retry, bypass window
```

Frontend (Vue or TS only where a template is not enough, read `docs/guidelines-frontend.md` first):

```text
web_src/js/features/ruleset/     # NEW: small behaviour for the rule editor and insights filters
web_src/css/                     # CHANGED only if a new style is needed; prefer tw-* utilities
```

**Structure Decision**: Single Gitea codebase, backend-led. Business logic lives in `services/ruleset` and is called from the existing pre-receive router, the API, and the web pages. Persistence sits in `models/ruleset`, pure logic (patterns, targeting) in `modules`, so most behaviour can be unit tested without a database. No new top-level package and no new service process.

## Open Points

These are decisions made for this plan that a human should confirm. None blocks starting implementation.

1. **Egress for external checks (R6).** FR-027 requires private addresses without instance configuration, but the standard lax egress policy rejects restricted targets without an IP allow entry. The plan adds a dedicated policy for check URLs. This relaxes the private-address restriction for this feature only. Product owner to confirm.
2. **Evaluate-mode and pull request merge checks.** The plan follows the spec: Insights only, no pull request status for Evaluate-mode results (Assumption 4). No change.
3. **Anonymous access to the decrypted value (contracts/push-output.md).** The plan shows the masked value only to anonymous visitors. The spec leaves this open between FR-033 and FR-039. Confirm.
4. **Push option name for bypass reasons (contracts/push-output.md).** `ruleset-bypass-reason` is a name chosen here; the spec does not fix it.
5. **Upstream prior art.** `gh` is not installed in this environment, so existing upstream issues and pull requests were not searched. Search before merge (AGENTS.md rule).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations to justify. The constitution is unfilled, so there is nothing to violate. The new `services/ruleset` package and the dedicated egress policy are the main additions. They are justified in research.md: rulesets have to stack with branch protection (R1), and FR-027 cannot be met with the standard policy (R6).

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | - | - |
