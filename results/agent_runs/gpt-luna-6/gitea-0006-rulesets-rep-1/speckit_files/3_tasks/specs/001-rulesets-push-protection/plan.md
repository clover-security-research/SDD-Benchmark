# Implementation Plan: Organization Rulesets & Push Protection

**Branch**: `001-rulesets-push-protection` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-rulesets-push-protection/spec.md`

## Summary

Add an organization and repository ruleset policy engine that evaluates every matching ruleset together with current branch protection. Reuse the engine at Git receive and pull request merge boundaries, record evaluations and delegated bypass decisions, and connect push protection, external check statuses, Rule Insights, settings, REST APIs, and instance configuration through Gitea’s existing Go, XORM, template, and Vue patterns.

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`); TypeScript and Vue 3 for interactive UI where needed.

**Primary Dependencies**: Existing Gitea backend stack: chi routing, XORM persistence, `modules/glob`, Git command wrappers, Gitea queue and notification services, Go HTML templates, Vue 3, and the existing fetch helpers. No new dependency is planned.

**Storage**: XORM tables registered in `models/db`, with a `modelmigration` migration. Ruleset configuration and per-rule evaluation details use typed JSON-backed fields, following `models/git/protected_branch.go`; high-volume evaluation rows remain independently queryable and retain indexed scope, actor, time, and outcome columns.

**Testing**: Go unit and integration tests, migration tests, and targeted Playwright coverage for settings, blocked-push detail, bypass decisions, and Rule Insights; Vitest for any isolated TypeScript behavior. The quickstart lists validation scenarios and commands.

**Target Platform**: Gitea self-hosted server builds on supported operating systems and SQL databases. Git hooks continue to run through the existing HTTP and SSH receive paths.

**Project Type**: Full-stack web application and Git hosting service.

**Performance Goals**: Enforce the specified 1 MB per-file scan ceiling and 10-second external-check timeout; cap displayed check response excerpts at 1 KB for failures and 4 KB for connection tests. Keep push scanning synchronous and limited to new content on targeted refs so a rejected update is stopped before refs move. Run outbound external checks outside the receive-hook request and expose a pending state while they run.

**Constraints**: Every interactive and API path must share authorization and service logic. Active organization rulesets are an unweakenable floor; ruleset and legacy branch-protection requirements intersect. External requests must use Gitea’s outbound-request security configuration, including its configured policy for internal addresses. Persisted shared secrets and secret-match values must use the existing secret encryption helper and never be returned by management APIs.

**Scale/Scope**: Up to 75 rulesets per owner by default, 40 initial built-in secret patterns, and 180-day default evaluation retention. Repository count and push rate are not specified; list APIs must paginate, and insight queries must use indexed filters and retention cleanup.

## Constitution Check

The checked-in constitution is still the Spec Kit placeholder template and defines no ratified principles or gates. **PASS**: there are no constitution-defined violations to justify. The plan follows the repository’s backend/frontend layering, API compatibility, migration, configuration, and testing guidance.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── http-api.md
```

### Source Code (repository root)

```text
models/ruleset/                 # XORM models and indexed queries
services/ruleset/               # matching, authorization, evaluation, checks, retention
routers/api/v1/ruleset/          # REST handlers and DTO conversion
routers/web/org/setting/         # organization ruleset and insight pages
routers/web/repo/setting/        # repository rulesets and external checks
routers/web/repo/               # Rule Insights and blocked-push detail
routers/private/hook_pre_receive.go
                                # receive-time ref and secret enforcement entry
services/pull/check.go          # aggregate merge eligibility and signatures
services/pull/commit_status.go  # union required status contexts
modules/setting/                 # feature settings
custom/conf/app.example.ini      # instance setting defaults and descriptions
modules/structs/                 # API request and response DTOs
routers/api/v1/swagger/          # generated API schema integration
templates/                       # Go-rendered settings and detail pages
web_src/js/                      # focused Vue/TypeScript interactions
modelmigration/                  # schema migration and migration tests
```

**Structure Decision**: Keep policy persistence under the singular `models/ruleset` subpackage and put shared business logic in `services/ruleset`. Hook and pull-request code call that service instead of duplicating match, permission, or enforcement logic. Existing API DTO, route, template, settings, and migration locations remain the public integration points.

## Constitution Check (post-design)

**PASS**: The design keeps dependencies flowing from routers to services to models/modules, reuses existing Git, status, audit, notification, and secret-encryption facilities, and adds no new framework or dependency. Schema and configuration changes follow the repository’s migration and settings conventions. No constitution-defined gate applies because the checked-in constitution contains placeholders only.

## Complexity Tracking

No constitution violations or new project layers require justification.
