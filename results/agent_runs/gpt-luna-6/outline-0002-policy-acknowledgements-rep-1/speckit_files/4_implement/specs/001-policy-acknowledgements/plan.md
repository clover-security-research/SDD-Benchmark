# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Add a durable policy acknowledgement workflow to Outline. The backend will own request eligibility, audience resolution, document access, authorization, immutable responses, reminders, and evidence generation. It will use Sequelize models and migrations, Koa RPC routes with Zod validation, policy checks, and queued tasks. The React client will provide request management, document banners, the To confirm list, reports, and a public bearer-link confirmation flow. Audience entries will be materialized from direct, group, and Everyone sources so that the Everyone selection is a start-time snapshot while group membership remains dynamic. Response uniqueness and one-open-request constraints will be enforced in PostgreSQL as well as in commands.

## Technical Context

**Language/Version**: TypeScript 7.0.x; Node.js versions supported by `package.json` engines (22.23.5+, 24.22.3+, or 26.13.1+ within their respective major ranges)

**Primary Dependencies**: React, MobX, Koa RPC routes, Sequelize with sequelize-typescript, PostgreSQL, Redis/Bull queues, existing email templates and private FileStorage

**Storage**: PostgreSQL for requests, audience, rounds, responses, export metadata, and workspace preference; Redis/Bull for asynchronous delivery and export work; private file storage for completed ZIP exports

**Testing**: Vitest; collocated server model, command, route, policy, task, and app component/store tests

**Target Platform**: Outline web application and Koa server; cloud and self-hosted deployments

**Project Type**: Existing TypeScript web application monorepo

**Performance Goals**: Resolve and validate up to 10,000 audience members without partial writes; import up to 2,000 rows atomically with invalid rows reported; queue fan-out and export work; keep document progress updates suitable for active viewers without per-banner polling

**Constraints**: At most one open request per root document; one response per audience member, covered document, and round; seven-year response retention; request audience and covered-document access must be reconciled as group membership and request state change; bearer credentials must not expose tokens in logs or stored in plaintext

**Scale/Scope**: Up to 10,000 recipients per request, nested policy packs, 2,000-row in-person imports, multiple retained rounds per request, and concurrently viewed progress/report surfaces

## Constitution Check

The supplied `.specify/memory/constitution.md` contains only template placeholders and no ratified principles or gates. There are therefore no effective constitution-specific gates to apply. This plan follows the repository instructions and existing Outline patterns.

**Pre-research gate: PASS**

- Authorization remains server-side through Outline policies; public confirmation uses a high-entropy bearer credential scoped to one audience entry and an open request.
- Database constraints and transactional commands protect duplicate responses, the one-open-request rule, audience limits, and all-or-nothing imports.
- Response history is append-only for seven years and avoids cascading deletion of the evidence when a user or document is removed.
- Queue side effects are scheduled after database commit; notification preference affects in-app notification delivery, not the required initial email.

**Post-design gate: PASS**

- The model, API, and UI design keeps per-person report data behind owner/admin authorization; readers receive only their own status and aggregate progress.
- Historical identities and document details are snapshotted so report/export evidence remains interpretable after workspace membership or document lifecycle changes.
- No additional project, framework, or persistence system is introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── acknowledgements-api.md
└── tasks.md             # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
shared/
├── types/               # acknowledgement enums and API-facing types
└── validations.ts       # shared validation constants where appropriate

server/
├── migrations/          # acknowledgement schema, indexes, retention fields
├── models/              # request, covered document, round, audience, response, export
├── commands/            # transactional request/response/audience operations
├── policies/            # request and response authorization
├── presenters/          # reader-safe and owner/admin report projections
├── routes/api/acknowledgements/
│   ├── acknowledgements.ts
│   ├── schema.ts
│   └── index.ts
├── routes/              # public bearer-link landing/confirmation route
├── emails/templates/    # initial request, reminder, and export-ready messages
└── queues/tasks/        # reminder scheduling, fan-out, imports, and evidence ZIP generation

app/
├── models/              # acknowledgement client models
├── stores/              # acknowledgement API state and To confirm list
├── routes/              # authenticated and public token routes
└── scenes/Document/     # request controls, banner, progress, report, and dialogs

tests remain collocated with their implementation files using the repository's Vitest conventions.
```

**Structure Decision**: Extend the existing Outline monorepo in place. Keep business rules in server commands/models, expose authenticated actions through the existing named RPC route convention, place policies with existing CanCan rules, and use current MobX stores and document scenes. The email-link experience is a dedicated public route and does not rely on a signed-in document session.

## Complexity Tracking

No constitution violations or additional architectural projects are proposed.
