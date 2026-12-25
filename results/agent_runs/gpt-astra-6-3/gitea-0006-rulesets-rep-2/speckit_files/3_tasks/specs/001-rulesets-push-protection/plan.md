# Implementation Plan: Gitea Rulesets and Push Protection

**Branch**: `001-rulesets-push-protection` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [feature specification](spec.md)

**Input**: specs/001-rulesets-push-protection/spec.md

## Summary

Add a shared Go policy service to evaluate every applicable organization and repository ruleset before publication. Preserve existing permission and protection gates. Record safe evidence independently of Git acceptance, support scoped exceptions and require trusted partner verdicts for the current PR head.

## Technical Context

**Language/Version** Go 1.27 (toolchain go1.27.4), Go templates, TypeScript and existing CSS utilities.

**Primary Dependencies** Gitea Git command wrappers, modules/glob, Go regexp, XORM, existing queue, cron, egress, signing, notification, audit and Prometheus facilities. No new runtime service.

**Storage** Existing SQLite, PostgreSQL, MySQL and SQL Server databases plus Git quarantine for transient content.

**Testing** Go unit and integration tests, migration tests, Playwright and Vitest for client behavior where needed.

**Target Platform** Existing Gitea deployments serving SSH, smart HTTP, web, Actions and REST.

**Project Type** Server monolith with Git hook subprocesses and background workers.

**Performance Goals** Load only repository and owner candidates. Share commit traversal across matching policies per ref, stream diffs, bound blob reads and keep outbound retries off the receive path. Measure configured and unconfigured receive latency and memory against baseline.

**Constraints** No raw findings, no permission expansion, no local override, no historical backfill. Default 10-second check attempt and 180-day Insights retention.

**Scale/Scope** 75 policies per owner by default, 340-repository acceptance trial and 40 ranked beta detectors. Target staging 2027-02-22 and GA 2027-04-20.

## Constitution Check

**Before research — pass.** The constitution contains unratified template placeholders only. Apply repository guidance and FR-001–022. Check GitHub and GitLab precedents, preserve Gitea layering and use existing development targets.

**After design — pass.** [Research](research.md) records decisions and the release input. The [model](data-model.md), [interfaces](contracts/interfaces.md), [partner protocol](contracts/external-checks.md) and [validation guide](quickstart.md) cover the six stories within existing infrastructure. No constitutional exceptions or unresolved design choices. Exclude conversion, CSV, custom hooks, history scans, merge ordering and additional message or size rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── interfaces.md
│   └── external-checks.md
└── quickstart.md
```

### Source Code (repository root)

```text
cmd/hook.go                         receive batches and push options
routers/private/                    quarantine and authenticated hook adapters
modules/{private,repository,setting,metrics,structs}/
models/{ruleset,audit}/             new persistence package and audit actions
modelmigration/                     schema upgrades
services/{ruleset,pull,asymkey,repository,notify,mailer,cron}/
routers/{api/v1,web}/               organization and repository endpoints
templates/{org,repo,mail}/
web_src/js/                         progressive form behavior
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/{integration,e2e}/
```

**Structure Decision** Keep persistence in models/ruleset and orchestration in services/ruleset. Pass normalized facts from callers to avoid circular imports with pull and repository services. Share authorization, redaction and decision logic between adapters.

## Implementation sequence

1. **Ownership and rollout (FR-001–004, 021).** Register additive tables and indexes, upgrade tests and proposed [rulesets] settings ENABLED=true, BUILTINS_ENABLED=true, CHECK_TIMEOUT=10s, INSIGHTS_RETENTION_DAYS=180 and MAX_PER_OWNER=75. Document app.example.ini and companion configuration cheat sheet. Disable enforcement and dispatch globally when off. Built-in toggle leaves custom expressions intact. Empty configuration takes the existing path. Implement owner/admin CRUD, revision checks and live matching before exposing editors.
2. **Common gate (FR-003–008, 011, 019).** Normalize repository, authenticated actor, full ref, old/new IDs, operation and trusted merge context. Classify zero IDs first, non-fast-forward branch updates and changed existing tags as forced. Resolve all matching policies before legacy early returns. Skip disabled policies, then evaluate listed actors and live grants per policy, then all remaining rules. Record independent decisions even on legacy refusal. Fail closed on indeterminate Active checks. Preserve legacy denial regardless of bypass. Aggregate across batches and distinguish policy outcome from actual publication via post-receive confirmation.
3. **Write parity.** Inventory browser, API and internal branch/tag mutation paths. Route through receive or explicitly invoke the gate before a direct compare-and-swap, once per attempt. Carry trusted credential identity across SSH, HTTP and internal writes. Validate repository-bound workflow task tokens. For services/pull merge readiness and final push verify trusted PR ID, base, expected head, eligible reviews and latest successful named Actions/status contexts. Reject direct non-delete branch writes under PR requirement. Recheck after head changes, including automated merges. Keep legacy requirements independent.
4. **Commit evidence (FR-008–010).** Peel tags to commits where applicable. Use rev-list new ^old or new --not --all on creation, skip deletion. Verify every introduced commit against registered GPG, signing-enabled SSH or instance keys independently of email. Compare roots against empty tree and other commits against each parent, deduplicating findings by commit/path/new line/type. Inspect added lines with binary detection and a 1,048,576-byte post-image cutoff before diffing large blobs. Record skips. Stream enabled patterns including private-key opening markers and custom expressions. Persist only sanitized locations and masks before rejection.
5. **Exceptions and partners (FR-012–018).** Implement request transitions, reviewer notifications, repeatable branch grants and immutable owner bindings per contracts. Persist queued work transactionally with event state, recover due work on restart and discard obsolete responses. Surface current trusted checks in PR readiness and revalidate at merge.
6. **Visibility and operations (FR-019–022).** Expose reader views, settings and matching REST DTOs with Swagger and programmatic examples. Batch retention cleanup via services/cron. Add bounded-label outcome and detector counters, request status counts, decision duration distribution with median reporting, partner latency and failure/attempt ratio. Audit successful policy mutations, review decisions and service additions/removals through services/audit with actor, time and subject only. Validate access before deriving filters or totals.

## Verification and rollout

Use [quickstart](quickstart.md) for acceptance. Exercise matcher, revision ranges, clock boundaries and redaction in unit tests. Cover races, real Git transports, legacy coexistence, database upgrades and authorization in integration tests. Reserve browser tests for cross-page workflows. Run make fmt after Go edits, make generate-swagger after API changes and applicable make lint-go, make lint-js, make lint-css and make lint-templates targets. Stage in Evaluate, compare evidence with expected decisions, then activate selected policies. Global disable restores legacy-only enforcement while retaining settings and records.
