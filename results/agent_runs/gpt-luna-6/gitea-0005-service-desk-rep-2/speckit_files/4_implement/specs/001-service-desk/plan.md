# Implementation Plan: Gitea Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Add repository-scoped Service Desk settings, email and anonymous form intake, an agent queue, a customer portal, public replies and private notes, and engineering escalation. Keep requests as ordinary Gitea issues so existing labels, milestones, projects, assignees, references, search, and integrations continue to work. Add request metadata and participants alongside the issue model, extend comment visibility for internal notes, and enforce desk permissions in shared issue access paths. Reuse Gitea's IMAP/MIME mail pipeline, mailer, attachment storage, webhooks, Go templates, and Vue 3.

## Technical Context

**Language/Version**: Go (version in `go.mod`); TypeScript and Vue 3 for interactive UI; Go HTML templates for rendered pages

**Primary Dependencies**: chi routing, XORM, existing `services/mailer/incoming` IMAP and enmime pipeline, Gitea mailer and attachment services, Vue 3, existing issue and webhook services

**Storage**: Configured Gitea SQL databases through XORM; existing attachment storage; add relational Service Desk settings, request metadata, participant, portal token, email deduplication, and escalation records

**Testing**: Go unit and integration tests, migration tests, Vitest for isolated frontend logic, Playwright e2e for portal and agent flows; SQLite locally and the supported database matrix in CI

**Target Platform**: Gitea server on supported operating systems and databases; browser clients for agents and customers; configured SMTP and, for email intake, IMAP

**Project Type**: Existing Go web application with a Vue 3 / TypeScript frontend

**Performance Goals**: Meet spec targets: 95% of accepted email confirmations within two minutes; queue request retrieval under one minute. Paginated queue and portal lists use indexed queries and stable ordering.

**Constraints**: Email intake/reply requires instance incoming mail; confirmations, notifications, and portal links require outgoing mail. Honor existing attachment limits, plus the specified 20 referenced images per message and 5 MB per image. Do not grant repository code access to desk-only agents. Preserve customer confidentiality across every issue, comment, API, search, attachment, and notification surface.

**Scale/Scope**: Multiple desks per instance, one desk per repository, participants and requests across all desks, and queue/portal results paginated using existing Gitea conventions. No new global mail service is introduced.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template: its principles and governance are placeholders, so it defines no project-specific gates to apply. Repository architecture guidance was used instead. **Pre-research gate: PASS** — the design keeps Gitea's dependency direction (`routers → services → models`), uses the existing XORM and mailer layers, and does not introduce a new framework or unrelated refactor.

**Post-design gate: PASS** — the issue-backed model preserves existing issue workflows; the additional request metadata and centralized privacy checks are required by the spec's agent-only access, customer-facing portal, and integrations. No constitution violation can be established from the uninitialized constitution.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── interfaces.md
```

### Source Code (repository root)

```text
models/issues/                 # desk settings, request metadata, participants, portal tokens, escalation
modelmigration/                # schema migration using the current migration sequence
services/servicedesk/          # intake, permissions, notifications, portal tokens, quick actions, escalation
services/mailer/incoming/      # Service Desk dispatch integrated with the existing IMAP/MIME parser
services/mailer/               # customer-facing mail templates and public reply delivery
routers/web/servicedesk/       # desk settings, agent queue, portal and public form handlers
routers/api/v1/                # repository Service Desk and user portal API routes
routers/web/repo/              # shared issue visibility, search and attachment authorization integration
routers/web/                   # issue/comment access boundaries, dashboard and shared navigation
modules/structs/               # API request and response types
routers/api/v1/swagger/        # Swagger registration and endpoint documentation
templates/servicedesk/         # agent queue, settings, public form and portal templates
templates/mail/servicedesk/    # confirmation, public reply, state-change and portal-link mail
web_src/js/features/           # Vue/TypeScript queue and conversation behavior where interaction needs it
web_src/css/                   # Service Desk-specific styles using tw-* utilities
tests/                         # focused backend, integration, migration and e2e coverage
```

**Structure Decision**: Extend the existing Gitea web application in its current package layout. Keep persistence in `models/issues`, business rules and cross-model transactions in `services/servicedesk`, handlers in the existing routers, and UI assets in Go templates and `web_src`. The issue remains the workflow record; a dedicated request row marks it as Service Desk and stores its customer-specific fields.

## Complexity Tracking

No constitution gates are defined in the checked-in placeholder constitution; no exception is requested.
