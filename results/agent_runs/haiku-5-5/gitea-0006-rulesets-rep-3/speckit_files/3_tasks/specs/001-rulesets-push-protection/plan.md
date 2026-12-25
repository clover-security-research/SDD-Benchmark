# Implementation Plan: Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add organization and repository rulesets to Gitea. A ruleset has an enforcement mode (Active, Evaluate,
Disabled), targets (repositories and refs), rules and a bypass list. The rules are: restrict deletion, block
force push, restrict creation, require pull request, require status checks, require verified signatures, and push
protection. Each evaluation is recorded in Rule Insights.

The technical approach (research R1–R13):

- One evaluator (`services/rulesets`) runs from the existing pre-receive hook. Git pushes, web editor commits,
  contents API commits and pull request merges all reach that hook, so all four are evaluated the same way and
  rejections happen before the ref moves.
- Organization rulesets are stored once and matched to repositories at evaluation time, not copied.
- Push protection scans added lines of new commits with a curated built-in pattern set (`modules/secretscan`).
- Signature rule recognizes signers by registered key, not by commit email. This fixes the root cause of the pilot's
  false blocks in `services/asymkey/commit.go`.
- Bypass requests, approvals (24 h windows), and expiry (7 days) are tied to branch and time, not commits.
- External checks run asynchronously on the queue, sign requests like webhooks, and use a new egress policy that
  reaches private networks by default. Operators restrict them with `EGRESS_MODE = strict`.
- Insights are written synchronously and kept 180 days.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); TypeScript 6.0 with Vue 3.5 for interactive UI only

**Primary Dependencies**: Existing in-repo packages: XORM (`models/`), chi router (`routers/`), `modules/queue`,
`modules/secret` (AES encryption), `modules/egress` and `modules/proxy` (outbound HTTP), `services/mailer` and
`services/notify`, `services/audit`, `services/cron`. No new third-party dependency is planned. The secret pattern
set is in-house (research R4).

**Storage**: Relational database (SQLite, MySQL, PostgreSQL, MSSQL, through XORM). New tables are created by
migration 370 in `modelmigration/v30`. Repository data on disk is unchanged.

**Testing**: `go test` unit tests (`make test-backend`), integration tests with real pushes (`make test-integration`),
migration tests (`docs/testing.md`), Vitest for Vue components (`make test-frontend`), Playwright e2e for the main
repository flows (`GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`).

**Target Platform**: Linux server, the same platforms Gitea supports today (Linux, macOS, Windows, BSD).

**Project Type**: Web service (Gitea) with git hooks and a web UI.

**Performance Goals**:

- Push evaluation adds no measurable time when no ruleset targets the ref (FR-042).
- Insights visible within 10 s of push completion (SC-005).
- Secret scan of a 1,000-commit push in under 10 s on typical hardware (planning target, checked in a benchmark test).
- External check default timeout 10 s, with 3 retries (FR-028, FR-030).

**Constraints**:

- Pre-receive must not call external services (R8).
- Secret values never stored unencrypted and never shown outside the pusher's blocked push page (FR-015).
- Repository admins cannot weaken organization rulesets (FR-007).
- Insights entries kept 180 days by default; retention is an operator setting (FR-035).
- Egress for external checks follows `[security] EGRESS_MODE` and the standard proxy (FR-028).

**Scale/Scope**: Owners with up to 300+ repositories (SC-001), one organization ruleset shared by all of them.
Insights tables grow by one row per evaluation per ruleset, pruned after 180 days.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles, sections and governance are
placeholders. No project principles are defined, so there are no gates to evaluate and no violations to record.
The repository's own rules (`AGENTS.md`, `docs/`) were applied instead:

- Dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`). New code follows it:
  `modules/secretscan` and `modules/egress` additions depend on nothing above them; `services/rulesets` depends on
  `models`; routers call services.
- No new Go dependency (`go.mod` unchanged), so no `make tidy` is expected beyond the normal check.
- Configuration options update `custom/conf/app.example.ini` and the cheat sheet (`docs/development.md`).
- Database change through a migration in `modelmigration/` with a migration test (`docs/development.md`).
- API changes regenerate Swagger (`make generate-swagger`).

**Result**: PASS (no defined gates). Re-check after Phase 1: unchanged, because the constitution is still undefined.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── spec.md                  # Feature specification (from /speckit-specify)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── rest-api.md          # REST routes for rulesets, insights, bypass requests, external checks
│   └── push-and-external-check.md   # Push rejection text, bypass push option, external check protocol
├── checklists/
│   └── requirements.md      # From /speckit-specify
└── tasks.md                 # Not created by this step (/speckit-tasks)
```

### Source Code (repository root)

Paths are real directories in this repository. New files are marked `(new)`.

```text
models/
├── git/
│   ├── ruleset.go                 (new) Ruleset, targets, rules, bypass actors
│   ├── ruleset_evaluation.go      (new) evaluations and findings
│   ├── ruleset_bypass_request.go  (new) bypass requests and state transitions
│   ├── protected_branch.go        (unchanged) branch protection still applies
│   └── commit_status.go           (unchanged) `ruleset/<name>` statuses use it
├── repo/
│   └── external_check.go          (new) external check configuration
└── asymkey/                       (unchanged)

modules/
├── secretscan/                    (new) curated patterns, masking, line scanning
├── egress/
│   └── policies.go                NewRulesetCheckPolicy (added)
├── setting/
│   └── rulesets.go                (new) [rulesets] options
└── secret/                        (unchanged) AES encryption for secrets

services/
├── rulesets/                      (new)
│   ├── evaluate.go                evaluator: applicable rulesets, rule checks, outcome
│   ├── targets.go                 glob matching for repository and ref targets
│   ├── signatures.go              key-first signature recognition (calls services/asymkey)
│   ├── bypass.go                  bypass actors, requests, approvals, expiry
│   ├── external_check.go          queue job, retries, signing, status recording
│   ├── insights.go                writing and reading evaluations, retention
│   └── notify.go                  reviewer notifications (notify + mailer)
├── asymkey/
│   └── commit_by_key.go           (new) key-first verification for rules
├── repository/files/              (unchanged) pushes through the normal hook
├── pull/merge.go                  calls rule checks on merge preview (FR-011)
├── webhook/deliver.go             HMAC helper moved to a shared location (R8)
└── audit/event.go                 new ruleset and bypass event types

routers/
├── private/
│   ├── hook_pre_receive.go        calls services/rulesets before branch protection, and records findings
│   └── hook_post_receive.go       queues external checks after accepted pushes
├── api/v1/
│   ├── repo/rulesets.go           (new) repository ruleset, insights, bypass requests
│   ├── repo/external_checks.go    (new)
│   └── org/rulesets.go            (new) organization rulesets and insights
└── web/
    ├── repo/setting/rulesets.go   (new) repository rulesets page
    ├── repo/rules_insights.go     (new) repository Rule Insights and blocked push page
    └── org/rulesets.go            (new) organization rulesets and organization insights

templates/
├── repo/settings/rulesets/       (new) list, edit, external checks
├── repo/rules/                    (new) insights, blocked push page, bypass request
├── org/settings/rulesets/        (new)
└── mail/rulesets/                (new) reviewer request notification

web_src/js/components/
└── RuleEditor.vue                 (new) only interactive piece: rule and target editor

modelmigration/
├── migrations.go                  registers migration 370
└── v30/                           (new) creates the rulesets tables

tests/
├── integration/rulesets_push_test.go    (new) real pushes through pre-receive
├── integration/api_rulesets_test.go     (new) REST routes and permissions
└── e2e/rulesets.test.ts                 (new) one flow through the UI
```

**Structure Decision**: Follows the existing split: models for persistence, services for logic, routers for HTTP
and hooks, templates and a single Vue component for UI. The evaluator sits in `services/rulesets` rather than
inside `routers/private`, so the API, the web UI and the hook share one implementation.

## Phasing

The phases below order the work. The detailed list goes in `tasks.md`.

1. **Foundation**: tables and migration 370, configuration, `services/rulesets` with target matching and the outcome
   model. Unit tests for target matching and the outcome matrix.
2. **P1 stories**: ruleset management (org and repository, inherited view, mode default); push-time rules in pre-receive
   (block force push, restrict deletion and creation, require pull request, require verified signatures with the new
   key-first verifier); push protection with `modules/secretscan`; Insights recording and the blocked push page.
3. **P2 stories**: bypass actors (including Gitea Actions), bypass requests with notifications and approvals; external
   checks with the new egress policy, queue, retries and Test connection; required status checks on merge.
4. **P3 story and hardening**: Insights org view and filters, retention, audit events, API parity check, Swagger.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution is undefined, so nothing is recorded here. Two decisions add weight and are
recorded in the research rather than as violations:

| Decision | Why | Simpler alternative rejected because |
| --- | --- | --- |
| Key-first signature verifier separate from the display verifier (R5) | FR-012 requires key-based recognition without touching how commits display as verified today | Changing the shared verifier would alter commit pages and the branch-protection path for existing repositories (FR-042) |
| New egress policy for external checks (R9) | FR-028 requires private-network reach with no instance setting | The webhook policy blocks private hosts unless listed, which breaks the requirement |

## Open Items for Review

These are planning decisions the spec left to planning. They are recorded so a reviewer can reverse them:

- **Secret pattern count**: about 40 curated patterns (spec Assumptions). The exact list is set in the tasks phase.
- **External check success rule**: a check passes only on a 2xx response whose body is exactly `success` (contracts). The spec does not state the body rule.
- **Security review**: the external check policy (R9) lets operators restrict destinations with `EGRESS_MODE = strict`. Security review must confirm the default (lax, private networks reachable) before release.
- **Signed-commit recognition**: the new verifier accepts keys registered on the instance regardless of commit email. Review whether a key registered to one account may sign for another user's commits.
