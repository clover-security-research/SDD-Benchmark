# Implementation Plan: External Secret Backends and Rotation for Actions

**Branch** `001-actions-external-secrets` (Spec Kit feature identifier, detached HEAD at `23836eb610`) | **Date** 2026-12-25 | **Spec** [Feature specification](spec.md)

**Input** [specs/001-actions-external-secrets/spec.md](spec.md)

## Summary

Add default-off organization connections and exact grants for Vault and AWS Secrets Manager. Resolve explicit requests after task claim, validate the complete batch before delivery and supervise temporary authority through closure. Preserve the existing stored-secret path for ordinary jobs.

## Technical Context

- **Language/Version** Go 1.27, toolchain 1.27.4, Go templates and existing Actions YAML tooling.
- **Primary dependencies** actionslib, yaml/v4, net/http, XORM, Prometheus and new AWS SDK v2 STS and Secrets Manager modules.
- **Storage** Gitea SQL databases via XORM. SQLite for local tests, migration coverage on MySQL, PostgreSQL and MSSQL. No persistent result cache.
- **Testing** Go unit, integration and migration tests, browser E2E and isolated provider exercises.
- **Target platform and project type** Gitea 1.29 server, organization web and REST surfaces, Actions runner RPC.
- **Performance goals** No provider traffic for ordinary jobs. Bound each batch by the fetch deadline, cancel outstanding work on failure and measure fresh reads and rotation latency. No latency target specified.
- **Constraints and scale** Fail closed on unproven trust, freshness or scope. Validate three pilots, 100 paired runs and 20 trials per provider.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no enforceable gates. Apply AGENTS.md, the specification and repository guides. After design, pass. Changes stay in existing layers, prior art is recorded and verification covers each story. Production enablement depends on the provider and runner checks below.

## Project Structure

### Documentation (this feature)

```text
specs/001-actions-external-secrets/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── management.md
│   └── execution.md
└── quickstart.md
```

### Source Code (repository root)

```text
modules/{setting,egress,secret,metrics}/
custom/conf/app.example.ini
models/actions/                 modelmigration/{migrations.go,v29/}
services/actions/               services/actions/externalsecrets/ (new)
routers/web/org/                routers/api/v1/org/
routers/api/actions/runner/     templates/org/settings/
options/locale/locale_en-US.json
tests/{integration,e2e}/
```

**Structure decision** — Keep policy and provider orchestration in the new service package. Models own transactions. Pass trusted job data from services/actions to avoid an import cycle. Both management interfaces use the same service.

## Phase 0 research

[Decisions and alternatives](research.md) resolve caller provenance, approval, provider capabilities, caching and recovery. Treat unsupported deployment capabilities as explicit denials.

## Phase 1 design

1. **Administration (FR-001–005)** Register settings in modules/setting/actions.go and the example INI. Plan the companion configuration cheat sheet PR per docs/development.md. Register additive schema changes in modelmigration. Wire organization-only groups in routers/web/web.go and routers/api/v1/api.go, navigation and localized forms per [management contract](contracts/management.md). Run periodic bounded health probes under the Actions service lifecycle.
2. **Dispatch (FR-006–009)** Carry origin through run creation, reusable expansion and rerun. Gate named jobs before scheduling. In PickTask/buildRunnerTask assemble the authorized batch per [execution contract](contracts/execution.md). On denial use terminal failure with normal status notifications and dependent-job updates. Roll back partial acquisitions even on lost fetch responses.
3. **Lifecycle (FR-010–013)** Use [durable state](data-model.md) to coordinate policy edits, transfers, cancellation, runner loss and restart. Integrate completion in runner UpdateTask and cancellation in services/actions/cancel.go. Start reconciliation before accepting work. During disable, block new operations immediately and drain existing leases through cleanup only. Retain cleanup support across rollback until expiry.
4. **Evidence (FR-014–015)** Commit sanitized audit events with management mutations and before delivery. Fail closed if the decision cannot be recorded. Render safe outcomes separately from runner-written summaries. Export aggregate metrics. Verify with the [validation guide](quickstart.md) before pilot rollout.

## Complexity Tracking

No constitutional exceptions.
