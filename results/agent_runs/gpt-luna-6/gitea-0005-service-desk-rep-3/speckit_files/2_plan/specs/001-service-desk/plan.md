# Implementation Plan: Gitea Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Add an opt-in, repository-scoped service desk that stores each request as a normal Gitea issue while keeping customer participants, portal credentials, and agent-only notes in service-desk-specific records. Extend the existing IMAP and mailer paths for intake and replies, add a permission-aware Desk workspace and customer portal, and expose service-desk operations through documented REST and webhook contracts. Centralized permission checks must keep requests private even in public repositories and allow desk teams to work without source-code access.

## Technical Context

**Language/Version**: Go 1.27; TypeScript/JavaScript with Vue 3 where interaction needs it; Go HTML templates for rendered pages.

**Primary Dependencies**: chi, XORM, Gitea issue, notification, attachment, mailer and audit services; Vue 3, pnpm and existing frontend utilities. No new dependency is planned.

**Storage**: XORM-backed supported Gitea databases (SQLite, MySQL, PostgreSQL and MSSQL); existing attachment storage for uploaded files.

**Testing**: Go unit and integration tests, migration tests for persisted model changes, Vitest for frontend behavior, and Playwright e2e for the portal and Desk UI. See `docs/testing.md`.

**Target Platform**: Gitea server deployments with a configured mailer; email intake additionally requires configured incoming email. Web intake and portal do not require incoming email.

**Project Type**: Go web service with Go HTML templates and Vue/TypeScript frontend modules.

**Performance Goals**: No numeric latency or throughput goal is stated. Paginate queue and portal listings, bound message parsing with configured attachment limits, and enforce the specified remote-image limits.

**Constraints**: Feature-level instance switch defaults off; each repository opts in separately. Preserve normal issue behavior and APIs for non-desk issues. Do not expose internal notes or customer contact data to unauthorized users or integrations. Keep request permissions independent from source-code and unrelated repository permissions. Remote image fetching must enforce count/size bounds, timeouts and private-network protections.

**Scale/Scope**: Multiple desks per instance, one desk per repository, requests stored in their desk repository, and a participant portal spanning enabled desks. No deployment-specific volume target is specified.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is still the unfilled Spec Kit placeholder: it defines no ratified principles, gates, version, or governance rules. No project-specific gate can be evaluated from it; this is recorded rather than treating template text as policy. The repository guides provide the concrete constraints used here: preserve the Go/chi/XORM dependency direction, use migrations for persisted model changes, use Go templates for simple pages and Vue only where needed, and keep API routes documented in Swagger.

**Pre-research gate**: No defined constitutional rule is violated. Privacy and permission requirements are treated as hard feature gates below.

**Post-design gate**: Pass against the available repository guidance. The design adds domain models and API/UI surfaces in existing layers, keeps privileged escalation inside a service, and treats privacy filtering as part of query and integration boundaries. There are no defined constitutional limits on the required added complexity.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── service-desk-api.md
```

`tasks.md` is left for the separate Spec Kit tasks step.

### Source Code (repository root)

```text
modules/setting/                 # instance-level feature and mail intake configuration
models/servicedesk/              # desk, request metadata, participants, notes and portal tokens
modelmigration/                  # schema migration(s) for service-desk records
services/servicedesk/            # intake, authorization, portal, metrics, quick actions and escalation logic
services/mailer/incoming/        # dispatch for desk intake and participant replies
services/mailer/                 # public-reply delivery to external participants
services/attachment/             # reuse existing upload policy; bounded remote-image storage
services/notify/                 # normal watcher notifications and service-desk events
services/webhook/                # permission-filtered desk webhook events
services/audit/                  # instance and repository setting audit events
routers/web/                     # public form, portal, Desk workspace and settings handlers
routers/api/v1/                  # service-desk REST routes and Swagger definitions
modules/structs/                 # REST request and response structs
templates/repo/                  # Desk workspace and repository settings pages
templates/service_desk/          # public intake and participant portal pages
web_src/js/                      # focused frontend modules only for interactive views
tests/integration/               # permission, intake, API and migration coverage
web_src/js/**/*.test.ts          # focused frontend unit coverage where behavior warrants it
```

**Structure Decision**: Follow the existing layered Gitea web-service structure. Keep service-desk-specific durable models and authorization in domain packages; call existing issue, attachment, notification, mailer, webhook and audit services instead of duplicating their responsibilities. Route both UI and API operations through the same service authorization checks.

## Complexity Tracking

The spec requires desk-only team access while retaining issue-backed requests. Existing repository unit permissions do not represent this grant, so permission checks must be extended across request queries, issue views, attachment reads, search and integrations. This cross-cutting work is required by FR-020 and FR-021; a settings-only or UI-only filter would leave customer data exposed.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Service-desk-specific permission capability and privacy filtering | Desk agents must use issue-backed requests without gaining repository source or pull-request access; customer data must remain private even for public repositories. | Reusing repository-wide read/write access would grant source access, while hiding requests only in the Desk page would leak through existing issue routes, APIs, search, attachments or webhooks. |
| Separate participant, portal-token and internal-note records | External contacts do not necessarily have accounts; portal access is address-based; internal notes must never enter customer-facing comment delivery. | Mapping customers to ordinary accounts or comments would either require accounts or risk leaking private notes and contact data through existing issue integrations. |

## Delivery Gates

- **Privacy**: A non-agent cannot read a desk request by browsing, direct issue URL, list/search/API, attachment URL, notification or webhook. Internal notes are available only to desk agents and explicitly authorized integrations; they never enter public mail or portal output.
- **Least privilege**: Desk-only membership grants request work only. It does not grant source code, pull-request, or other repository access. Escalation validates the target repository belongs to the desk owner and uses a narrowly scoped service operation.
- **Compatibility**: Non-desk issues retain existing behavior. Standard issue/comment events continue for public request activity; desk-specific events carry only the fields and visibility allowed by their contract.
- **Idempotency**: Reprocessing the same received message cannot create duplicate requests, replies, or participants.
- **Configuration**: Instance feature defaults off; repository desks are separately opted in; email-dependent behavior is unavailable unless incoming email is configured, without disabling form or portal use.
