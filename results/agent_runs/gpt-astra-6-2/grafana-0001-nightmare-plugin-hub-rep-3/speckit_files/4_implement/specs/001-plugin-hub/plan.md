# Implementation Plan: Private Plugin Catalog & In-App Provisioning

**Feature** `001-plugin-hub` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Add an account-scoped catalog and review service with a stack-local deployment worker. Approval identifies an immutable release. A target stack separately authorizes deployment, verifies the release and applies any reviewed data-source template before publishing the installed generation. Public catalog downloads stay at their original source in connected deployments.

## Technical Context

| Area | Design baseline |
|---|---|
| Languages and platform | Grafana Go workspace (Go 1.27.4), TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0. Enterprise and Cloud Grafana server, web UI and independently deployed stacks. |
| Dependencies | Existing Wire initialization, feature management, access control, licensing adapters, plugin repository/loader, Grafana Secrets Manager, data-source service, Grafana UI and RTK Query. |
| Storage | Account SQL records and transactional queue on SQLite, MySQL and PostgreSQL. Immutable source artifacts, stack-local staged plugin generations and encrypted secret storage. |
| Testing | Go unit and SQL matrix tests, testing/synctest for scheduler behavior, React Testing Library/Jest, browser acceptance and multi-stack integration fixtures. |
| Scale and targets | Five concurrent deployments per account by default. Paginate catalog reads and fan out jobs in bounded batches. Median completed fleet rollout under 10 minutes and p90 eligible unpinned update lag under 48 hours. |
| Constraints | Signed-only Hub lifecycle, account isolation, local-only air-gapped operation, independent frontend/backend delivery, per-stack rollback and no change to instance-local plugin policy. |

## Constitution Check

The constitution file contains an unratified template. It supplies no project-specific gates. Before research the applicable repository gates were established patterns, focused changes, new-functionality tests and separate frontend/backend PRs. Post-design these pass by design through the service boundaries, delivery ordering and validation below. No complexity exception is requested. The scheduled AppSec review remains a GA release gate.

## Project Structure

| Repository area | Planned work |
|---|---|
| pkg/services/pluginhub/ (new), pkg/api/, pkg/server/ | Account domain, scoped API, worker, authenticated deployment adapters and Wire registration. |
| pkg/services/sqlstore/migrations/, pkg/services/featuremgmt/ | Additive Hub tables and indexes, off-by-default pluginHub toggle and generated outputs. |
| pkg/plugins/manager/, pkg/services/pluginsintegration/ | Source-specific verification, staged installation and startup/load/asset enforcement for managed slots. |
| pkg/services/datasources/, apps/secret/ | Consume existing service interfaces for protected template storage and targeted application. |
| public/app/features/plugins/admin/ | Member browse, submit, review, defaults preview, install, pin, fleet outcomes and trust settings using shared Grafana UI components and server capabilities. |
| docs/, dashboards | Admin enablement guide under plugin administration docs and provisionable usage dashboard delivered with GA. |
| specs/001-plugin-hub/ | [Research](research.md), [data model](data-model.md), [API and worker contracts](contracts/hub.md), [validation guide](quickstart.md). |

## Delivery design

1. **Authority and review (FR-001–006).** Register the feature, entitlement and independent grants. Resolve callers through deployment-owned bindings. Implement additive schemas, signer/key rotation, public federation, immutable evidence and safe previews. A changed submission receives a distinct review identity. Admin UI lists affected releases before key retirement. Refresh public trust only in connected mode. Allow local imports via an admin-controlled source.
2. **Verified delivery (FR-005–009).** Resolve approved source locations server-side. Before each connection and redirect, validate scheme, exact registered origin, resolved destination and deployment network policy, binding the connection to the checked address. Scope credentials to their origin. Apply size, file-count and expanded-byte limits. Reject absolute, escaping, duplicate or linked paths and unsupported file types. Check every delivered file against signed inventory, reject extras, prefetch signed assets through the same policy and serve only verified local bytes. Match private signed roots against the configured canonical Grafana origin. Verify before initialization, including on restart. Preserve normal Grafana execution after verification.
3. **Fleet reconciliation (FR-008–012).** Snapshot enrollment at approval and write durable rollout intent. Recheck membership, enrollment or manual authority, version/pin, trust, target and approval under a generation fence at activation. Use a periodic sweep (hourly default) to reconcile missed events. Stage updates independently per target. Journal the active generation and managed data-source UID so replay after interruption converges. Record safe per-stack outcomes and audit automation under its own identity.
4. **Product surfaces (FR-002–004, FR-008–010).** Deliver the backend contract first. Add a member-accessible Hub route before the admin catalog's dynamic ID route. Render qualified publisher and source, review diff, safe settings, pin state, progress and current active version. Enable actions from returned capabilities and enforce them again on the server. Keep an older UI compatible while the flag is off.
5. **Measurement and rollout (FR-012–014).** Track publications, approvals, install outcomes, outstanding rollouts, approval-to-last-success duration, update lag and pinned/total installations. For SC-001 divide distinct publishing accounts by entitled Enterprise accounts at GA+90 days. For SC-003 compare the unsigned-setting prevalence in the same adopter cohort at adoption and day 90. Preserve denominators and failures alongside latency percentiles. Use local dashboards for isolated deployments and exclude them from connected cohort estimates with coverage disclosed. Validate SC-005 in the browser. Ship the admin guide covering enablement, trust, enrollment, revocation and recovery. Record PRD milestones as historical targets (11.5 preview, 11.6 Enterprise GA, phased Cloud from 2026-05-18). Actual enablement requires preview evidence and scheduled AppSec sign-off before GA.

## Compatibility and rollback

Deploy additive migrations and disabled backend support before the web UI. Require a Hub-capable worker and loader on every serving replica before enrollment. Disabling Hub suspends operations and fails closed on managed loads; retain provenance markers and keep managed trees outside legacy discovery through rollback. Unmanaged plugins continue through their original lifecycle. Restore Hub-compatible binaries before resuming queued work. Revocation blocks future loads while an authorized stack operator controls stopping a running process.
