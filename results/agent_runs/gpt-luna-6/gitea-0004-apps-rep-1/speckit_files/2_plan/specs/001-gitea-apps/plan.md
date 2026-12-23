# Implementation Plan: Gitea Apps

**Branch**: `001-gitea-apps` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-gitea-apps/spec.md`

## Summary

Add first-party Gitea Apps with owner-managed registration, app bot identity, install-time repository consent, signed app authentication, short-lived installation credentials, user authorization, event delivery, and instance administration. Keep app data and lifecycle separate from existing OAuth2 applications, use Gitea's existing OAuth authorization-code flow for user authorization, and add an app-aware authorization context at the existing permission boundary so each request is bounded by repository coverage, app permissions, and current Gitea ACLs.

## Technical Context

**Language/Version**: Go (version declared in `go.mod`), TypeScript, Go HTML templates

**Primary Dependencies**: Gitea's chi routers, XORM, Vue 3 where interaction requires it, Go HTML templates for simple and indexable pages, Go `crypto/rsa`, and the existing `github.com/golang-jwt/jwt/v5` dependency; no new dependency is planned

**Storage**: Gitea's configured SQL database via XORM; normalized app, key, installation, repository coverage, credential, authorization, conversion, and event-delivery records; imported app logos stored by Gitea

**Testing**: Go unit and integration tests, migration tests, Vitest for frontend logic, and focused Playwright e2e coverage following `docs/testing.md`

**Target Platform**: Gitea server on supported deployment platforms and configured SQL databases

**Project Type**: Existing Go web service with a Vue/TypeScript frontend and server-rendered templates

**Performance Goals**: No feature-specific throughput or latency target is stated. Keep app lookups indexed, paginate list endpoints, and use the existing asynchronous webhook delivery queue. Logo import is bounded by the specified one-megabyte default and ten-second timeout.

**Constraints**: App and install credentials must not widen Gitea ACLs; new app credentials are capped at one hour; app proof expires within ten minutes; user access expires after the configured duration (eight hours by default) and refresh credentials after 30 days; app registration defaults and limits follow FR-026. User authorization is the intersection of readable-by-user repositories, installation coverage, and installation permissions.

**Scale/Scope**: One instance-wide unique slug per app; up to 100 apps per owner by default; at most two active app keys; one configured app webhook destination; repository coverage can be all current and future repositories or an explicit selected set.

## Constitution Check

The supplied `.specify/memory/constitution.md` contains only unfilled template placeholders and establishes no ratified principles or project gates. The plan therefore evaluates against the repository's provided `AGENTS.md` instructions and `docs/` guides. No known repository constraint is violated by the proposed structure. The main cross-cutting requirement is permission enforcement on all supported access surfaces; the design places this at shared authentication and access-control boundaries and explicitly includes REST, Git-over-HTTP, LFS, and package-registry validation.

**Gate**: Pass with the limitation above recorded; no unresolved clarification remains from the feature specification.

## Project Structure

### Documentation (this feature)

```text
specs/001-gitea-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── apps-api.md
```

### Source Code (repository root)

```text
models/app/                         # App, key, installation, credential, conversion, delivery persistence
models/perm/access/                 # App-aware repository and unit permission intersection
models/user/                        # App credential identity context attached to request actors
models/system/                      # Persisted instance app policy settings
modelmigration/v29/                 # Schema migration(s); register the next sequential migration ID
modules/structs/                    # API request and response types
modules/egress/                     # Existing outbound request policy for logo import and webhook delivery
services/auth/                      # App proof and installation credential authentication context
routers/api/v1/app/                 # App authentication, installation and credential API
routers/api/v1/swagger/             # Swagger response and model registrations
routers/web/app/                    # App directory, install, and app owner pages
routers/web/admin/                  # Instance app policy, suspension and activity views
routers/web/auth/                   # App client support in the OAuth authorization-code flow
services/oauth2_provider/          # App user-authorization token and refresh support
services/app/                       # Registration, installation, token, event and lifecycle operations
services/audit/                     # App-specific audit event definitions and recording
services/uinotification/            # App permission/event change and install-request notifications
services/webhook/                   # App event payload creation and queued deliveries
templates/app/                      # App directory, details, install, and owner views
templates/admin/                    # Instance Apps administration view
templates/user/settings/            # App registration and owner settings entry points
web_src/js/                         # Focused Vue/TypeScript interactions only where needed
tests/integration/                  # End-to-end backend authorization and lifecycle coverage
tests/e2e/                          # Browser registration, installation, and administration flows
```

**Structure Decision**: Extend the existing monolithic Gitea service using its current backend dependency direction (`routers → services → models → modules`). Keep app persistence in a focused `models/app` package and business rules in `services/app`. Persist live instance policies through Gitea's database-backed `models/system` settings so the site Apps page takes effect immediately without an application restart. Reuse `models/perm/access` for the repository access decision, `services/oauth2_provider` for the OAuth protocol machinery, and the webhook queue/notification/audit services for delivery and operations. Use Go templates for simple and indexable pages; use Vue only for complex repository selection or manifest preview interactions. API types and Swagger registrations follow the documented Gitea API conventions.

## Complexity Tracking

No constitution violation requiring an exception was identified. The cross-surface permission adapter is required by FR-017 and avoids maintaining a separate permission implementation in each protocol handler.

## Post-Design Constitution Check

The plan, data model, API contract and validation guide remain within the existing Gitea architecture and repository guidance. The permission adapter is the one intentional cross-cutting extension and is required to meet the spec's REST, Git, LFS, and package access guarantee. The constitution remains an unfilled template, as noted above.
