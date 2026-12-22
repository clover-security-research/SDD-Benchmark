# Implementation Plan: Deployment Environments & Approval Gates

**Branch** — Spec Kit feature `001-deployment-environments`, detached checkout at `23836eb610`  
**Date** — 2026-11-27  
**Spec** — [Deployment Environments & Approval Gates](spec.md)

## Summary

Add repository deployment environments to Gitea Actions behind a default-off instance setting. Persist a deployment attempt per targeted job execution. Resolve trust, ref, timer and reviews before dispatch. Recheck the effective policy and reviewer eligibility at claim, then supply scoped values through the existing runner protocol. Build organization inheritance, external gates, overrides and integration history on the same model for 1.29.

## Technical Context

- **Language and version** — Go 1.27 with toolchain 1.27.4, Go templates, TypeScript and Vue where interactive Actions views need them.
- **Dependencies** — chi routing, XORM, existing Actions parser and runner RPC, Git compare helpers, team permissions, notifications and audit services.
- **Storage** — Existing SQLite, MySQL, PostgreSQL and MSSQL support. Add indexed XORM models and release-appropriate migrations. Reuse Gitea secret encryption and an independent audit checkpoint destination.
- **Testing** — Go unit tests, SQLite integration through Make, cross-database migration and claim checks, and a focused Playwright flow.
- **Platform** — Self-hosted Gitea server with registered Actions runners. Continue using the existing task protocol.
- **Performance goals** — Bound reconciliation by indexed state and deadline, page deployment and audit lists, and keep Git evidence preparation outside runner claim transactions. Report hold duration from persisted timestamps. Use the pilot targets in SC-003–005.
- **Constraints** — Default off, targeted jobs fail closed, reviewer and trust rules apply across UI and API, and encrypted values enter only the authorized task payload.
- **Scope** — FR-001–011 for 1.28 and FR-012–015 for 1.29. Each expanded matrix entry and retry has its own attempt.

## Constitution Check

Pre-design and post-design pass. The repository constitution is an unfilled template with no ratified gates. The design follows the repository's backend/frontend, testing and migration guides. Business rules live in services, persistence in models, and UI/API use the same authorization and transition logic.

## Project Structure

| Area | Existing location and planned change |
|---|---|
| Persistence | `models/actions/`, `models/secret/`, `models/audit/` and `modelmigration/` for attempt state, scoped values and durable evidence |
| Settings and parser | `modules/setting/`, `custom/conf/app.example.ini` and `modules/actions/jobparser/` for the flag and target declaration |
| Actions lifecycle | `services/actions/` for materialization, dependency readiness, gate reconciliation, claim, cancellation, task status and retry |
| Audit and integrations | `services/audit/`, `services/webhook/` and existing audit routes for filters, verification and external delivery |
| Settings and run UI | `routers/web/repo/setting/`, `routers/web/repo/actions/`, `templates/repo/`, `web_src/` and `options/locale/locale_en-US.json` |
| REST | `routers/api/v1/repo/`, `routers/api/v1/api.go` and `modules/structs/` for API types, routes and generated Swagger |
| Validation | `tests/integration/`, `tests/e2e/` and model/service test packages |

## Phase 0 — Research

[Research decisions](research.md) cover prior art, lifecycle, evidence, audit integrity and 1.29 integration boundaries.

## Phase 1 — Design

1. Add the setting and additive schema. Preserve legacy untargeted jobs and capture declarations in normalized job data through reusable workflow and matrix materialization paths.
2. Add admin configuration and encrypted values. Treat name deletion, recreation and rule revision as identity-affecting changes for pending jobs. Audit settings mutations transactionally.
3. Integrate a shared attempt transition service with initial queueing, fork workflow approval, dependency and concurrency resolution, deferred matrix expansion, reusable leaf jobs, runner claim, cancellation, task completion and rerun. Carry authorization through `claimJobForRunner` and `buildRunnerTask`. Apply the overlay after reusable caller secret scoping. Keep held attempts out of runner selection and release only the exact claimed attempt. Use existing cross-worker coordination and conditional writes. Persist review evidence before review and derive a stable baseline from the last successful deployment in the same repository and environment.
4. Add review and settings interfaces, notifications, audit verification and scoped API operations. Use the indexed attempt state to recover holds and propagate blocked or terminal outcomes to dependency and run status.
5. Extend definitions with shared scope and explicit inheritance in 1.29. Add external delivery and decision handling, emergency overrides and paginated history. Keep those interfaces out of the 1.28 rollout.

[Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
