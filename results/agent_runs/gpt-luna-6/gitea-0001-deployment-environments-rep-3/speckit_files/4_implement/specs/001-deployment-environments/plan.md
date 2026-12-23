# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Add repository-scoped Actions environments behind a new, disabled-by-default `[actions] ENABLE_ENVIRONMENTS` setting. Persist environment policies and job deployment attempts, capture policy when a job enters review, and keep the job blocked before runner assignment until its ref, timer, and distinct reviewer requirements pass. Only task construction after that gate may add environment-scoped values to the runner payload. Repository settings UI and GitHub-shaped REST endpoints manage environments and values; run and environment views support review. Record configuration and deployment decisions in the `actions:environment` audit family with a verifiable integrity chain.

## Technical Context

**Language/Version**: Go 1.27; TypeScript, Vue 3, and Go HTML templates for the web UI.

**Primary Dependencies**: Existing chi routers, XORM models, `actionslib` runner task protocol, Gitea Actions job parser, secret encryption helpers, and audit services. No new external dependency is planned.

**Storage**: Existing supported SQL databases through XORM. Add repository environment, environment secret, environment variable, deployment attempt, review decision, and integrity-chain state tables/columns through model migrations. Persist pending time and policy snapshots; do not keep gate state only in process memory.

**Testing**: Go unit, integration, and migration tests; frontend Vitest for interactive UI; e2e for environment settings and approval flow. Use the existing `make test-backend`, `make test-integration`, `make test-migration`, `pnpm exec vitest <path-filter>`, and `GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e` workflows.

**Target Platform**: Gitea server and browser UI, with task payloads delivered to the existing external Gitea Actions runner.

**Project Type**: Go web application with a TypeScript/Vue frontend and Go templates.

**Performance Goals**: No new numeric latency target is specified. Pending gates must not occupy a runner or an Actions concurrency slot; indexed due-time and environment lookups must let the existing scheduler re-evaluate eligible jobs without scanning unrelated runs.

**Constraints**: Disabled by default and fail closed for disabled or missing environments. Secrets stay encrypted at rest, write-only in management responses, absent from audit metadata, and unavailable before gate release. Scope is repository environments; organization-shared environments, callbacks, bypass, and full deployment-history views remain out of scope. Branch and tag policies use separate pattern types. An approval is unique per reviewer and deployment attempt; reviewer membership and repository write access are checked at decision time.

## Constitution Check

The checked-in `.specify/memory/constitution.md` still contains template placeholders and defines no ratified project gates. The repository's `AGENTS.md` and development guides are therefore the applicable constraints.

- **Architecture**: PASS. Extend existing Actions model, service, router, and UI layers without changing the dependency direction.
- **Security**: PASS. Keep environment values out of run-wide expression evaluation and withhold them from the runner payload until the server-side gate passes; fail closed on resolution errors.
- **Persistence/API**: PASS. Use XORM migrations and existing API structs, authorization middleware, and Swagger generation conventions.
- **Scope**: PASS. No new project, external dependency, organization-wide environment scope, or complete deployment-history product is introduced.

Post-design recheck: all gates still pass; the integrity-chain work is required by FR-014 because current audit rows alone are mutable/prunable and do not provide tamper evidence.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── actions-environments-api.md
└── tasks.md                 # Created by the separate tasks step
```

### Source Code (repository root)

```text
modules/setting/actions.go                 # feature setting
modules/actions/jobparser/                 # parse the job environment target
models/actions/                            # environments, values, deployments, reviews
models/secret/secret.go                    # encrypted value access at task assembly
modelmigration/v29/                        # schema changes
modelmigration/migrations.go               # migration registration
services/actions/                          # policy evaluation, approvals, task values
services/audit/                            # integrity-aware environment audit recording
models/audit/action.go                     # actions:environment event definitions
routers/api/v1/repo/                       # REST environment and review handlers
routers/api/v1/api.go                      # route registration and permissions
routers/api/v1/swagger/                    # API schema registration
routers/web/repo/setting/                  # environment settings handlers
routers/web/repo/actions/                  # run review and environment pending views
templates/repo/settings/                   # environment settings templates
templates/repo/actions/                    # run review controls
web_src/js/features/                       # environment and batch-review interactions
tests/integration/                         # persistence, authorization, and gate flows
```

**Structure Decision**: Keep feature code in Gitea's existing Actions packages. Store environment-specific secrets and variables separately from repository and organization scopes so existing scope queries cannot expose them accidentally. Reuse the runner task payload and existing authorization, encryption, audit presentation, and UI patterns. Register new persisted models and fields through the next `modelmigration/v29` migration and the central migration list.

