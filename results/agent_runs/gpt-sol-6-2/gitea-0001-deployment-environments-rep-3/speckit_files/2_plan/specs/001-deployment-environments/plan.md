# Implementation Plan — Deployment Environments & Approval Gates

**Feature branch** — `001-deployment-environments` (Spec Kit identifier, detached Git HEAD)  
**Date** — 2026-11-27  
**Input** — [Feature specification](spec.md)

## Summary

Add opt-in repository deployment environments to Gitea Actions. Persist gate state per concrete job attempt, enforce release at runner assignment, and expose repository settings, review and auditable history. Ship FR-001–FR-008 in 1.28 with the 1.29 extensions to FR-008 and FR-009–FR-012 following separately.

## Technical Context

| Area | Context |
|---|---|
| Languages | Go 1.27 with toolchain 1.27.4, Go HTML templates, TypeScript and Vue |
| Dependencies | Existing XORM, Gitea Actions parser and runner RPC, notification and audit services, Vite and pnpm 12.17.0 |
| Storage | Existing Gitea SQLite, MySQL, PostgreSQL and MSSQL support via registered models and `modelmigration/` |
| Testing | Go unit and integration tests, Vitest browser mode, Playwright where user interaction needs coverage |
| Target | Self-hosted Gitea server and existing registered Actions runners |
| Performance | Index pending deadlines and repository history. Bound each reconciliation batch. Measure hold median and p95 and reviewer usability and adoption per SC-004/005. |
| Constraints | Default off, no runner protocol requirement, backward compatibility for untargeted jobs, no environment value exposure before authorization |
| Scope | One deployment per targeted executable job attempt, repository scope in 1.28 and explicit shared scope in 1.29 |

## Constitution Check

**Before research** — The constitution is an unfilled template. Apply repository instructions and development conventions as the project gates. Use existing packages, consult GitHub and GitLab, preserve release scope and specify verification.

**After design** — Pass. Design uses existing settings, web and service layers, xorm migrations, Actions runner delivery, permission checks and audit views. Scoped storage, serialized gate transitions and audit integrity address explicit requirements. Follow the backend, frontend, testing and development guides when implementing. No constitution violations identified.

## Project Structure

### Design artifacts

- [Research decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [Workflow, web and integration contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

### Source code

| Location | Planned responsibility |
|---|---|
| `modules/setting/`, `modules/actions/jobparser/` | Opt-in setting, preserve and validate job target |
| `models/actions/`, `modelmigration/` | Environment, values, jobs, decisions, indexes and migrations |
| `services/actions/`, `services/notify/` | Deployment policy, job lifecycle, notification and task assembly |
| `models/audit/`, `services/audit/` | Mandatory environment audit events, integrity and existing filter/export support |
| `routers/web/`, `templates/repo/`, `web_src/js/components/`, `options/locale/locale_en-US.json` | Settings and review UI on existing repository and run surfaces |
| `routers/api/v1/`, `modules/structs/` | Public API in 1.29 |
| `tests/integration/`, `tests/e2e/` | Focused cross-layer validation |

## Implementation design

1. Add additive schema and an `[actions]` opt-in. Detect declared targets even while disabled. Create a deployment when each concrete targeted job is persisted, retaining a target-name snapshot for resolution failures. Reject unsupported declaration shapes before they can execute. Integrate initial, deferred matrix and reusable executable job expansion.
2. Feed ordinary readiness, including needs, concurrency and existing fork approval, into deployment evaluation. Resolve the target to an immutable ID. Gate on trusted provenance and typed ref before entering a protected hold. Compute the deadline once, notify eligible reviewers on entering review or policy revision, and reconcile deadlines and invalidated votes with the existing scheduler. A rule edit invalidates the prior policy's votes and reevaluates the held job. A timer edit recalculates from original hold entry. Cancellation, deletion and terminal decisions reconcile with existing job, dependency and run status.
3. Serialize policy mutation and claim using conditional state/revision updates and database transactions. Runner assignment is the release boundary. Load scoped credentials only after checking current target, trust, ref, review and deadline, with claim and authorized snapshot coordinated in the same transaction. Build the existing RPC payload and handle payload failures through claim recovery. Persist and audit start at successful assignment; reconcile runner completion, failure, timeout and cancellation idempotently against the exact task and deployment attempt.
4. Wire repository admin settings and review UI to service methods. Use stored workflow identity and compare against the last successful deployment recorded for the target at review entry. Show a useful fallback if Git history is unavailable. Batch reviews return independent outcomes. Reuse the existing run retry entry points and authorization checks, creating new deployment records only for jobs actually reexecuted.
5. Add the environment audit category and verification, covering failures as well as successful transitions. Test gate transitions and digest comparisons at unit level, one runner-facing integration flow for isolation and claims, and a focused settings/run review flow. Validate new installs and upgrades with the built-in migration test harness.
6. In 1.29, add organization grants, external callback and delivery, emergency release, and scoped REST operations using the same authorization, decision and audit services. Stage any additional schema in that release. Generate Swagger and run relevant lints then.

## Complexity Tracking

No exceptions required.
