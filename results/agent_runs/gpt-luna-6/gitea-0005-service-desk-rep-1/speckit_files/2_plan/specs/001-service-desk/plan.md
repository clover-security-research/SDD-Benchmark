# Implementation Plan: Gitea Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Add a per-repository Service Desk that stores customer requests as a distinct kind of Gitea issue, reusing issue labels, assignment, milestones, projects, search, references, and repository notifications. Add a dedicated Service Desk permission unit and enforce request privacy across normal issue routes and queries. Route desk email through a dedicated intake/reply handler, support agent-only notes and customer-visible replies, provide a verified email portal and optional web form, and expose desk operations to authorized integrations. Detailed decisions and prior art are in [research.md](research.md); the data entities and HTTP contract are in [data-model.md](data-model.md) and [contracts/http-api.md](contracts/http-api.md).

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript with Vue 3; Go HTML templates

**Primary Dependencies**: Existing Gitea chi routers, XORM models, issue and notification services, `enmime` incoming email parser, mail sender, attachment storage, Swagger API documentation, and existing Vue/Tailwind frontend

**Storage**: Existing SQL databases supported by XORM; existing attachment storage for files. New desk, participant, escalation, portal-token/session, and request metadata records use model registration and migrations as needed.

**Testing**: Go unit and integration tests, migration tests, Vitest for interactive frontend behavior where needed, and focused Playwright end-to-end coverage. Existing SQLite test setup is the local default.

**Target Platform**: Gitea server and browser clients on supported platforms; email intake requires configured incoming email, while the web form and portal require outgoing mail only.

**Project Type**: Existing Go web application with Vue/TypeScript frontend, Go templates, JSON REST API, and mail integrations

**Performance Goals**: No new latency target is specified. Desk queue and portal lists must use stable pagination and the same practical query behavior as existing issue lists; dashboard measures are computed per desk without scanning unrelated repository data.

**Constraints**: Preserve existing per-user email reply and unsubscribe token behavior. Portal links are single-use and expire after seven days. Remote images are fetched only when enabled and are limited to 20 images and 5 MB each per message. Internal notes must never enter customer-facing output. Desk-only permissions must not grant code, pull request, or target-repository access.

**Scale/Scope**: One desk configuration per repository; customer portal identity is an email address and may span multiple desks. Request traffic and storage follow existing issue, comment, and attachment facilities.

## Constitution Check

The checked-in constitution contains only unfilled template placeholders; it defines no project principles or gates to apply. No constitution violation is identified. The design follows repository guidance: preserve dependency direction, use existing models/services/router layers, use existing database and attachment abstractions, and document REST additions through Gitea's Swagger conventions. Privacy and permissions are treated as cross-cutting acceptance gates from the feature specification.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md                 # Phase 2 output; not created in this step
```

### Source Code (repository root)

```text
models/issues/               # Issue discriminator and comment visibility
models/servicedesk/          # Desk, request metadata, participants, portal and escalation records
models/unit/                 # Service Desk repository unit type
models/repo/                 # Repository unit configuration and team access
models/perm/access/          # Desk permission resolution
modelmigration/              # Schema and data migrations
services/servicedesk/        # Intake, request lifecycle, portal, escalation and metrics logic
services/mailer/incoming/    # Desk email routing and reply handling alongside existing account replies
services/mailer/             # Customer-facing reply and acknowledgement composition
services/issue/              # Reuse issue lifecycle and activity behavior where authorization permits
services/audit/              # Desk setting audit events
services/notify/             # Agent and repository watcher notifications
routers/web/repo/            # Desk workspace and settings handlers
routers/web/servicedesk/      # Public request form and customer portal handlers
routers/api/v1/repo/         # Authenticated integration endpoints and Swagger declarations
routers/web/web.go           # Web and API route registration
modules/structs/             # API request and response structs
templates/repo/servicedesk/  # Agent workspace and repository settings
templates/servicedesk/       # Public form and customer portal pages
web_src/js/features/         # Interactive desk workspace behavior, if needed
tests/integration/           # Persistence, permissions, email flow, API and migration coverage
tests/e2e/                   # Form, portal and agent workspace journeys
```

**Structure Decision**: Extend the existing Gitea web application in its current package layers. Store the desk request as an issue with a dedicated persisted discriminator and desk-specific metadata, so normal issue capabilities can be reused. Put desk-only entities and business rules in focused `models/servicedesk` and `services/servicedesk` packages; adapt issue-level visibility and permission helpers rather than exposing desk requests through generic issue access. Keep external contract shapes in Gitea's API structs and Swagger generation flow.

## Complexity Tracking

No constitution gate is defined and no exception is being proposed. The dedicated permission unit, request discriminator, and customer portal token records are required to meet the specification's privacy and access boundaries while reusing Gitea's issue model.
