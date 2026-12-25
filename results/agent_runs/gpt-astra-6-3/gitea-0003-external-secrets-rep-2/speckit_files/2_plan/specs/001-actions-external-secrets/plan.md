# Implementation Plan: External Secrets and Rotation for Actions

**Branch** `001-actions-external-secrets` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

**Input** [External Secrets and Rotation for Actions](spec.md)

## Summary

Add opt-in organization connections and exact grants. Resolve explicit references on trusted job startup, under repository and environment specific provider identities. Keep ordinary Actions delivery unchanged. Require coordinated provider and runner support before enabling each capability.

## Technical Context

- **Language/Version** Go 1.27 (toolchain 1.27.4), Go templates, existing TypeScript where needed.
- **Primary dependencies** Gitea actionslib, YAML v4, XORM, Connect RPC, modules/egress, Prometheus, new AWS SDK Go v2 service modules.
- **Storage** Existing supported SQL databases through models/db. Only encrypted configuration and safe metadata persist.
- **Testing** Go unit and integration tests, migration tests, Playwright, provider sandbox and runner interoperability trials.
- **Target platform** Gitea 1.29 server and compatible trusted Actions runners.
- **Project type** Existing web service, REST API and runner protocol.
- **Performance goals** Validate 100 simultaneous attempts across two repositories and two environments. Bound provider calls with context deadlines and cancellation. No network waits inside SQL transactions.
- **Constraints** Default off, no shared authority, no stale delivery, no durable runtime secrets. Reuse disabled within the default 60-second ceiling.
- **Scale/scope** Organization Actions only, Vault AppRole and AWS Secrets Manager IAM roles. No version pins or upstream secret management.

## Constitution Check

Before design, .specify/memory/constitution.md contains only template placeholders. No ratified gates apply. Repository checks cover prior art, existing package boundaries, configuration, migrations and tests. Feature gates require fail-closed trust, fresh authorization and redaction.

After design, these checks pass at design level. The [runtime contract](contracts/runtime.md) makes runner compatibility, provider policy verification and freshness coordination rollout prerequisites. Real provider and runner validation remains required before release.

## Project Structure

### Documentation (this feature)

Under specs/001-actions-external-secrets/ the [research](research.md), [data model](data-model.md), [management](contracts/management.md) and [runtime](contracts/runtime.md) contracts support the [validation guide](quickstart.md).

### Source Code (repository root)

| Area | Planned responsibility |
| --- | --- |
| modules/setting, custom/conf/app.example.ini | Add the Actions switch and document default. Prepare matching configuration cheat sheet change in the docs repository. |
| models/actions, modelmigration | Register additive tables, indexes and migration tests. Keep provider calls in services. |
| services/actions/externalsecrets | Shared authorization, reference parser, guarded clients, resolution, audit and lease controller. |
| routers/web/org, templates/org/settings, options/locale/locale_en-US.json | Owner navigation, forms, health, grants and audit views. |
| routers/api/v1/org, modules/structs | Scoped management handlers and explicit response types. Regenerate Swagger. |
| services/actions, routers/api/actions/runner | Capture provenance during workflow processing, preserve through rerun and reusable calls, reserve slots during dispatch and authenticate startup. |
| routers/api/actions/job_summary.go, modules/metrics | Separate safe reference summaries from runner content and expose aggregate measurements. |
| tests/integration, tests/e2e | Exercise both management channels and job lifecycle with controlled providers. |

**Structure decision** Extend the existing Actions service and adapters. Coordinate runner and protocol changes upstream. No new Gitea daemon.

## Delivery sequence

1. Establish default-off settings, schema and owner operations (FR-001–005). Use one policy service for web and REST. Invalidate affected attempts on edits, transfer and deletion.
2. Integrate parsing and immutable origin evidence before generic expression evaluation. Add trusted start negotiation, scope checks and provider reads (FR-006–010). Preserve local secrets and terminate failed external jobs before steps.
3. Coordinate delivery with invalidation, cleanup and optional delegated access (FR-011–014). Wire task state updates, cancellation, runner loss and restart reconciliation to the same idempotent cleanup path.
4. Include audit writes with each decision from the outset. Verify summaries, metrics and acceptance trials before rollout (FR-015–016, SC-001–006).

## Complexity Tracking

No constitutional exceptions. The runner exchange and provider coordination are necessary for startup timing and immediate invalidation. See [research](research.md) for rejected alternatives.
