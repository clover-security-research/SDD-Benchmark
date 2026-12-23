# Implementation Plan: Deployment Environments and Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add named deployment environments to Gitea Actions and stop deployment jobs before runner task creation until their configured protections pass. Store environment-scoped values separately from workflow payloads, resolve them only for the authorized target job, and expose environment configuration, pending decisions, deployment history, and an append-only audit trail through Gitea’s existing web, API, database, and Actions patterns. Deliver repository environments, scoped secrets and variables, reviewer approval, wait timers, and ref policies in the initial capability set; add organization-shared environments, external approval gates, expanded history APIs, and emergency override in the later rollout described by the spec.

## Technical Context

**Language/Version**: Go 1.27 for backend; TypeScript with Vue 3 and Go templates for web UI

**Primary Dependencies**: Existing Gitea Actions workflow parser and runner task protocol, chi routers, XORM models, existing Actions secret/variable services, audit and notification services; no new dependency planned

**Storage**: Gitea-supported SQL databases through XORM; encrypted environment secrets use the existing `SECRET_KEY` facilities

**Testing**: Go unit and integration tests, migration tests, Vitest for any TypeScript behavior, and Playwright e2e coverage for settings and approval flows

**Target Platform**: Gitea server platforms and database engines already supported by this checkout, with Gitea Actions runners

**Project Type**: Existing monolithic Go web application with a Vue/TypeScript frontend and server-rendered templates

**Performance Goals**: No numeric SLO is stated. Gate checks must use persisted state and avoid outbound network calls in runner polling; reviewer change summaries are loaded on demand.

**Constraints**: Fail closed for unknown or deleted environments, ref-policy failures, rejected gates, and unverifiable external decisions. Never include environment values in a task until the deployment is released. Keep all SQL behavior portable across supported database engines. Persist wait deadlines instead of sleeping in a worker. Preserve fork-secret protections, Actions rerun semantics, and existing permissions.

**Scale/Scope**: No deployment volume target is stated. Use indexed, paginated environment, deployment, decision, and audit queries; scope environment names to their repository or organization.

## Constitution Check

The checked-in constitution contains only template placeholders and no ratified principles or enforceable gates. No constitution gate applies. Repository-specific development guidance remains binding: keep the existing dependency direction, follow XORM migration rules, document REST contracts in Swagger structs/comments, and prefer focused tests.

**Gate result**: PASS (no ratified constitution constraints to evaluate).

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── actions-environments.md
```

### Source Code (repository root)

```text
modelmigration/
├── migrations.go                  # register schema migrations
└── v29/                           # current post-1.28 migration set in this checkout
models/
├── actions/                       # environments, deployments, decisions and events
├── audit/                         # actions:environment event-family integration
└── secret/                        # encrypted secret resolution and existing scope rules
modules/
├── actions/jobparser/             # parse and evaluate jobs.<id>.environment
└── structs/                       # API request and response types
services/
├── actions/                       # resolution, gate state machine, task release and history
├── audit/                         # append-only event recording and filtering
├── mailer/                        # reviewer notifications through existing notification paths
└── secrets/                       # validation and write-only secret operations
routers/
├── api/v1/{repo,org,swagger}/      # environment, decision, history and external-gate APIs
└── web/{repo/setting,shared}/      # settings and deployment review handlers
templates/repo/settings/           # environment configuration views
web_src/js/                        # limited interaction for multi-deployment review
services/actions/task.go           # defer scoped value resolution until gate release
```

**Structure Decision**: Extend the existing Actions model/service/router layers and the job parser. Keep environment-scoped secrets and variables in the established Actions scope model, adding an environment scope dimension as the Gitea prior-art change does. Keep deployment attempts, individual decisions, and hash-linked environment events as explicit persisted records so retries, bulk decisions, and history remain attributable. Render standard configuration pages with Go templates and use TypeScript only where batch review needs interactive behavior.

## Delivery Slices

1. **Initial capability set**: Repository environments; write-only secrets and variables; environment name and URL in workflow jobs; required users/teams and distinct-reviewer count; wait timer; branch/tag policy; held-job details and review; notifications; environment-scoped audit and history sufficient for the initial deployment flow.
2. **Later rollout**: Organization-shared environments with repository-name precedence; external approval service request and verified callback; broader programmatic history and event access; instance-admin emergency override with required reason.

The shared model and gate state machine must accommodate the later slice without exposing those controls before they are implemented. The spec's release staging is the source of truth even though this checkout's migration registry is already in the v29 set.

## Key Design Decisions

- Parse and persist the workflow's environment name on the Actions job, including evaluated matrix values. An unknown name fails before runner assignment; workflow use does not implicitly create an environment.
- Create or load one deployment attempt for the stable run/job identity and source commit. A retry of the same run and commit reuses its accepted decisions; a new run has a new attempt.
- Use Gitea's blocked job state for a held deployment, with a separate gate state as the source of truth. Update queue, concurrency, rerun, and unblock paths so they cannot release a gate-blocked job early.
- Resolve repository environment secrets and variables only when assembling the runner task after every gate has passed. Apply reusable-workflow caller secret restrictions before adding environment-scoped secrets, then pass only the resulting permitted scope to descendants.
- Evaluate a wait timer from a persisted deadline and a scheduled release check. A ref-policy mismatch is terminal for that job and produces no environment values.
- Count a person once even when they belong to multiple configured teams. Check reviewer membership and current repository write permission at decision time; reject initiator self-approval. Keep already-recorded decisions attributed to their actor.
- Snapshot the environment name, source ref/SHA, initiating actor, and protection configuration on the deployment attempt. Environment deletion marks the environment unavailable, fails its pending jobs closed, removes its secrets/variables, and retains attempt and event history.
- Record environment changes and deployment gate outcomes in an append-only event stream with a per-scope sequence, previous digest, and event digest. Persist the event with its state transition in one transaction; expose the `actions:environment` event family and do not provide event update/delete operations.
- Send external gate requests through Gitea's outbound HTTP safety checks. Bind each callback to one deployment attempt and request nonce, authenticate it with the configured gate credential, and accept only the first valid decision while that attempt is pending. Reject local and sensitive instance destinations; delivery/verification failures remain held or fail closed.
- Use the GitHub-compatible repository environment API shapes where they fit Gitea's REST conventions. Define Gitea-specific batch review and external callback contracts for requirements that do not fit a run-scoped GitHub endpoint.

## Constitution Check (Post-Design)

No ratified constitution gates exist. The design follows the repository's established package direction and supported database abstraction. The explicit deployment, decision, and event records are required to preserve authorization, retries, history, and tamper detection; they are not an avoidable architectural layer.

**Post-design gate result**: PASS.

## Complexity Tracking

No constitution violations. The additional state records and event chain are required by the spec's approval, replay, audit, and emergency-override requirements.
