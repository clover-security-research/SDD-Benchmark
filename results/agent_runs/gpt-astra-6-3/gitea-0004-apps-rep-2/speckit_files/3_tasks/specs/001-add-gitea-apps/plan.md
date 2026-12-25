# Implementation Plan: Gitea Apps

**Branch**: `001-add-gitea-apps` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Gitea Apps](spec.md)

**Input**: `specs/001-add-gitea-apps/spec.md`

## Summary

Ship instance-local Apps in 1.29. Separate the developer's registration, the customer's installation and the actor's credential. Route all protected operations through one authorization service and preserve the acting identity on published work.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4), Go templates, TypeScript and CSS.  
**Primary Dependencies**: Existing XORM, jwt/v5, OAuth2, Gitea routers, webhook queue, avatar storage and Prometheus collector. No new runtime service.  
**Storage**: SQLite, PostgreSQL, MySQL and SQL Server via XORM, configured object storage for normalized logos.  
**Testing**: Go unit, migration and integration tests, Vitest for interactive logic and Playwright for owner journeys.  
**Target Platform**: Existing Gitea server, web UI, REST v1, Git HTTP, LFS and package clients.  
**Project Type**: Integrated web service and Git host.  
**Performance Goals**: First request after suspension denied, no ordinary dispatch after suspension, ten-second total logo budget. Use indexed lookups, set-based snapshots and paged lists.  
**Constraints**: Preserve independent OAuth2, branch rules, attribution and customer isolation. No external marketplace, billing changes or check annotations.  
**Scale/Scope**: One instance, 100 registrations per owner by default, two active keys per app, one installation per target and app.

## Constitution Check

Before research — Pass. The constitution is an unratified placeholder with no operative principles. Apply AGENTS.md and the backend, frontend, refactoring, development and testing guides. GitHub and GitLab precedents are recorded in [research](research.md).

After design — Pass. Existing layers, dependencies and migration infrastructure suffice. The [model](data-model.md), [interfaces](contracts/apps.md) and [validation guide](quickstart.md) cover the six stories. No unresolved decisions or exceptions to repository rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-gitea-apps/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/apps.md
└── quickstart.md
```

### Source Code (repository root)

```text
models/{apps,auth,user,webhook,git,perm/access}/
modelmigration/{migrations.go,v29/}
modules/{setting,structs,egress,avatar,metrics}/
services/{apps,auth,context,webhook,notify,mailer,pull}/
routers/{web,api/v1,api/packages}/
templates/{user,org,repo,admin,apps}/
web_src/{js,css}/
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/{integration,e2e}/
```

**Structure Decision**: Introduce models/apps for persistence and services/apps for business rules. Keep protocol adapters thin. Share templates between personal and organization settings. Use existing form controls, localized labels and tw-* utilities.

## Integration sequence

1. **Registration and controls (FR-001–003, 011, 021–022).** Add additive v29 migrations, indexes and settings before exposing routes. Serialize registration per owner and key generation per app. Create identity, client and audit atomically. Exclude bot accounts from login, credentials and seat accounting. Document settings in the example INI and prepare the matching external configuration cheat sheet update.
2. **Installations and access (FR-007–010, 012–014).** Implement owner decisions, repository requests, notifications and suspension transitions. Register app authentication ahead of generic OAuth2 and Basic handling in routers/api/v1/api.go, routers/web/web.go and routers/api/packages/api.go. Carry principal through Git receive hooks, LFS transfers and registry exchanges. Require an explicit operation mapping and resource authorization before reads, lists and writes. Filter before counting. Preserve branch rules and restrict bot allowlist choices to installed identities.
3. **Events and merge gates (FR-015, 018–019).** Fan out from services/webhook/notifier.go, persist lifecycle events alongside changes and dispatch after commit. Recheck queued work in deliver.go. Feed check results into existing required contexts and emit one check event per change.
4. **Delegation and manifest (FR-004–006, 016–017).** Extend linked client consent and renewal, pass attribution into publication services and render it on historical views. Reuse registration validation for both entry paths. Clean expired previews, handoffs and token snapshots with existing scheduled work.
5. **Release validation (FR-020–022).** Generate Swagger from route annotations and modules/structs. Instrument issuance, delivery and adoption. Test upgrades and feature disablement with ordinary OAuth clients present. Deploy migrations before enabling traffic on upgraded nodes. Disable Apps across nodes for rollback while retaining data and history.

## Complexity Tracking

No gate violations.
