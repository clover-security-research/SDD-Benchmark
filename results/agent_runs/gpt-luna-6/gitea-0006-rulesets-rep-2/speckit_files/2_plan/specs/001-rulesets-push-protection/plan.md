# Implementation Plan: Organization Rulesets and Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add organization and repository rulesets that are evaluated cumulatively with existing branch protection, support an observe-only Evaluate mode, and enforce matching ref and pull-request requirements. Add receive-time secret scanning, delegated bypass requests, external checks, queryable Rule Insights, and instance defaults. Extend Gitea's existing Go/XORM model and service layers; evaluate ref updates through the private pre-receive hook before refs move; expose management through versioned REST APIs and server-rendered settings pages.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4), TypeScript, Vue 3, Go HTML templates

**Primary Dependencies**: Gitea's chi routers, XORM, existing Git command wrappers, `modules/glob`, `modules/secret`, and existing notification and mail services

**Storage**: Existing relational databases supported by Gitea (SQLite, MySQL, PostgreSQL, MSSQL); additive XORM models for rulesets, requests, checks, and evaluations

**Testing**: Go unit and integration tests, frontend Vitest for any interactive TypeScript, and Playwright e2e for user-critical UI flows

**Target Platform**: Gitea server and Git HTTP/SSH receive hooks on supported server platforms

**Project Type**: Go web service with a TypeScript/Vue and Go-template frontend

**Performance Goals**: No numeric latency goal is given in the spec. Keep scans limited to new textual diff lines, and bound external-check calls by the configured timeout.

**Constraints**: Enforce before ref updates; combine all matching rulesets with current branch protection; fail closed for active required checks and secret findings; never store or display raw matched credentials; encrypt check secrets at rest; preserve existing behavior when no ruleset applies.

**Scale/Scope**: Organization and repository policy management, receive-time evaluation for multi-ref pushes, pull-request readiness, bypass workflows, external checks, retention-limited insights, and instance-wide defaults.

## Constitution Check

The checked-in constitution contains only the Spec Kit template placeholders and no ratified project principles or gates. No constitutional violation can be identified from it. The design follows the repository's documented dependency direction (`routers → services → models → modules`) and existing Go, XORM, API, and frontend conventions. **Gate: PASS**, using repository guidance as the applicable standard.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── rulesets-api.md
    ├── external-check.md
    └── receive-hook.md
```

### Source Code (repository)

```text
models/ruleset/                 # ruleset, bypass request, check, and evaluation persistence
models/db/                      # register new XORM models for table synchronization
modules/setting/                # instance defaults and limits
services/ruleset/               # target matching, cumulative evaluation, scans, checks, retention
services/uinotification/       # notifications for bypass request decisions
routers/private/                # pre-receive and pull-request enforcement integration
routers/api/v1/org/             # organization ruleset and Rule Insights endpoints
routers/api/v1/repo/            # repository ruleset, check, bypass, and Rule Insights endpoints
routers/web/org/setting/        # organization ruleset pages
routers/web/repo/setting/       # repository ruleset and Rule Insights pages
templates/org/settings/         # organization ruleset templates
templates/repo/settings/        # repository ruleset and insights templates
web_src/js/features/            # small interactive settings/insights behaviors where needed
modules/structs/                # API request and response types
routers/api/v1/swagger/         # Swagger registration for new API types
```

**Structure Decision**: Use the existing Gitea layered monolith. Keep persistence and policy logic separate from routers, reuse the private pre-receive boundary for ref enforcement, and add a dedicated ruleset domain rather than extending repository-only `ProtectedBranch` records, which select one priority rule and cannot represent cumulative organization policies.

## Complexity Tracking

No constitution gate violations require justification.

## Design Decisions

- Evaluate every applicable organization and repository ruleset, then combine restrictions; a bypass skips only its own ruleset. Keep legacy branch protection in the same acceptance decision.
- Reuse `modules/glob` for ref and repository include/exclude patterns. Store flexible rule and actor configuration as JSON while keeping ownership, target scope, status, and query/retention fields indexed.
- Perform push protection in the pre-receive flow using quarantine-aware Git diffs, so rejected pushes do not move refs. Scan new text additions only, and skip binary and oversized files as the spec requires.
- Run configured external checks as bounded HTTP requests against the proposed ref and commit from the receive evaluation; only a valid explicit success satisfies a required check. Persist the result against the commit. Evaluate-mode failures are recorded without blocking.
- Enable the 120 built-in secret patterns and the ruleset feature by default. Leave repositories without an applicable ruleset unchanged; default Rule Insights retention to 180 days, external-check timeout to 5 seconds (maximum 30), and owner ruleset limit to 100.
- Encrypt external-check shared secrets with Gitea's existing secret encryption, redact them from all read surfaces, cap response previews to the spec's 4 KB test and 1 KB evaluation limits, and use the configured timeout.
- Keep Rule Insights in queryable evaluation records with indexes for repository, organization, actor, ruleset, outcome, ref, and time. Use the existing audit log for configuration and decision audit events; expire insight records at the configured retention period.
- Use repository and organization API paths consistent with Gitea's GitHub-compatible API convention. Use existing repository/org settings routes and server-rendered templates; add Vue/TypeScript only for interactions that need it.

After design, the gates still pass: the architecture uses established layers and libraries, preserves backwards behavior when no ruleset applies, and introduces no new external dependency. No constitutional criteria are available beyond repository guidance.
