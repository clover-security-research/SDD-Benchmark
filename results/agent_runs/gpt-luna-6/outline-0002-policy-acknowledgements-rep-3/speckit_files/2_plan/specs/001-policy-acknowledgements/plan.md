# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Add workspace policy acknowledgement cycles for published documents and nested policy packs. Implement a request and round model, a live audience projection, immutable per-document responses, authorization-aware RPC commands, in-app and email flows, audit events, realtime progress, reminders, and asynchronous evidence exports. Use Outline’s Koa/Sequelize/Bull/MobX patterns. Keep public email confirmation separate from login and require a capability token plus explicit confirmation POST. Reuse the `FileOperation` lifecycle for private ZIP delivery and use `pdfmake` 0.3 for worker-side PDF rendering without a cloud-only service.

## Technical Context

**Language/Version**: TypeScript; repository-supported Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27`.

**Primary Dependencies**: React, React Router, MobX, Koa, `sequelize-typescript`, PostgreSQL, Redis, Bull, existing Outline email and websocket infrastructure, and `pdfmake` 0.3 for worker-side policy PDF generation.

**Storage**: PostgreSQL for requests, rounds, resolved audience, responses and settings; Redis/Bull for scheduled and asynchronous work; existing private file storage and `FileOperation` records for export downloads.

**Testing**: Vitest with collocated app/server tests, PostgreSQL-backed route/model/command tests, and focused job/email tests. Feature validation commands are listed in [quickstart.md](quickstart.md).

**Target Platform**: Outline web client and Koa API/worker; supported cloud and self-hosted installations.

**Project Type**: TypeScript React/Koa monorepo.

**Performance Goals**: Count an audience of up to 10,000 active workspace members accurately before creation; process sign-in sheets of up to 2,000 rows; bound reminder, membership reconciliation, and export work in batches; emit no more than one reminder per recipient per request per day.

**Constraints**: Enforce current audience privacy at every API and websocket boundary; enforce one open request per covered document and one response per recipient/document/round at the database layer; preserve seven-year ordinary response history; make withdrawal the explicit deletion exception; disable banners and reminders without deleting data; never let an email GET mutate a response; keep secrets out of audit event payloads.

**Scale/Scope**: Up to 10,000 current recipients per request, multiple covered documents and rounds, 2,000 imported attendance rows per operation, and seven-year response retention.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders and no ratified project principles or enforceable gates. Apply repository guidance in `AGENTS.md`: TypeScript strictness, safe authorization and transactions, migrations/indexes, typed validation, collocated Vitest coverage, and existing Outline architecture.

**Pre-design gate**: Pass. No project-specific constitutional constraint is stated in the placeholder constitution. This feature fits the existing monorepo and does not require another deployable service. Risks around anonymous confirmation, privacy, retention, duplicate work, and PDF rendering are addressed by the design below.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.yaml
```

### Source Code (repository root)

```text
shared/types/                    # acknowledgement enums and API model types
shared/utils/EventHelper.ts      # audit event names
shared/utils/PlanHelper.ts       # product eligibility if a dedicated entitlement is added
server/models/                   # request, round, audience, response models and associations
server/migrations/               # schema, constraints, and indexes
server/commands/                 # request lifecycle, audience reconciliation, response, and export commands
server/policies/                 # request, response, and report authorization
server/routes/api/acknowledgements/
                                 # validated RPC routes and schemas
server/presenters/               # response-safe API presentation
server/queues/tasks/             # reminder/closure cron, export, audience/email tasks
server/emails/templates/         # request, reminder, export-ready, and closed-link templates
server/queues/processors/        # acknowledgement realtime entity events
app/models/                      # acknowledgement request/response models
app/stores/                      # acknowledgement collection and fetch state
app/scenes/Document/components/  # covered-document notice and progress panel
app/scenes/                      # To confirm and request report scenes
app/routes/                      # authenticated and settings route registration
app/scenes/Settings/             # workspace acknowledgement setting
```

**Structure Decision**: Use the existing single monorepo and feature-domain folders. Keep request business rules in server commands and Sequelize models, route code thin, client state in MobX stores, and user-facing views in existing document, scene, and settings locations. Register the new API area in `server/routes/api/index.ts` and models through `server/models/index.ts`.

## Design Decisions

- Store the selected document tree as a request-time coverage snapshot. New descendants do not silently change the attestation scope; an owner creates a new request to cover a changed pack. Routine edits do not change the captured scope or response history.
- Maintain a resolved recipient projection as source selections change. Explicit user, group, and everyone sources are deduplicated. Group membership add/remove hooks reconcile affected open requests; retain a departed recipient if they already responded in any round, otherwise mark them ineligible for the current round.
- Make all mutating lifecycle commands transactional. Use database uniqueness and row locks to serialize request creation, audience changes, round changes, and confirmation races. Enqueue optional emails/exports after commit; workers recheck eligibility and state immediately before sending.
- Grant only missing read access to each covered document when resolving a new recipient, using Outline user document permissions. Never grant edit permission or broad group access merely to satisfy one request.
- Use one opaque per-recipient email capability, persist only its digest, and recheck request status and recipient on confirmation. The link applies to the current round when submitted. GET renders the page; POST records the response. Closed/withdrawn requests reject new responses. Store confirmation IP/user-agent only where available and restrict those details to owner/admin reports.
- Keep ordinary responses as durable rows with immutable scalar revision identifiers and timestamps; avoid cascading deletion of acknowledgement evidence when users/documents are removed. Withdrawal explicitly deletes request data and its responses.
- Add a workspace preference for enablement and a Business/Enterprise entitlement check; preserve data while disabled. Self-hosted editions are eligible without a hosted-plan entitlement. Re-enabling resumes open requests according to current due dates.
- Use persisted `Event` records for audit entries, add names to `EventHelper.AUDIT_EVENTS`, and exclude capability tokens or other secrets from event data. Use the existing notification preference model for in-app/chat preference-aware notices, while required email delivery to outstanding recipients remains independent of email notification preferences.
- Reuse `FileOperation` state, private storage, redirect authorization, and lifecycle for the ZIP. The report and ability to request a fresh export remain available after closure; a completed download follows the existing FileOperation expiry policy. Use `pdfmake` 0.3 in the worker behind a renderer adapter that maps Outline document content to a PDF document definition, so self-hosted editions do not depend on cloud-only rendering or a browser binary. The export records the export-time policy PDF and CSV plus each acknowledgement's recorded revision identifier.

## Constitution Check (post-design)

**Post-design gate**: Pass with implementation checks required. The design uses the repository's TypeScript/React/Koa/Sequelize/Redis/Bull conventions, validates routes, keeps business logic in commands, uses transactions and database constraints for races, and places tests next to code. No additional project or service is introduced. Before release, tests must demonstrate that authorization prevents cross-audience disclosure, anonymous email GETs are side-effect free, duplicate confirmations/reminders are prevented under concurrency, and user/document deletion does not erase retained response evidence. PDF rendering must work in the supported self-hosted worker runtime.

## Complexity Tracking

No constitution violations or extra deployable projects are proposed.
