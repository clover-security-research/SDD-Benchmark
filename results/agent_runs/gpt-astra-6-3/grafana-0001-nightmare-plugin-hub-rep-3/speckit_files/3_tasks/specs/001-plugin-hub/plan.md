# Implementation Plan: Plugin Hub

**Branch** `001-plugin-hub` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Plugin Hub](spec.md)

**Input** `specs/001-plugin-hub/spec.md`

## Summary

Add an entitlement-gated account catalog to Grafana. A coordinator records immutable reviews, delegates signing and schedules durable work. Stack-local workers verify releases and apply configuration through existing Grafana services. Enforce trust again on every load. Keep ordinary local installations outside Hub management.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0, pnpm 12.21.0 |
| Primary dependencies | Wire, featuremgmt, licensing, accesscontrol, plugin pipeline, Grafana Secrets Manager, data source service, RTK Query, Emotion and Grafana UI |
| Storage | Grafana SQL migrations for SQLite, PostgreSQL and MySQL, account store for private artifacts, stack-local immutable files and recovery state |
| Testing | Go testing/synctest, SQL integration matrix, Jest and React Testing Library, Playwright |
| Target platform and type | Grafana server and browser application for connected Enterprise, isolated Enterprise and entitled Cloud fleets |
| Performance | Event-driven provisioning, median fleet completion under ten minutes, p90 update lag under 48 hours |
| Constraints and scale | Multiple accounts and stacks, five concurrent deployments per account by default, bounded streaming and paginated reads, no external isolated traffic or credential disclosure |

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md conventions for service boundaries, focused changes, tests, generation and separate frontend and backend reviews.

**After design — pass.** The design uses existing workspaces, explicit provider interfaces, server enforcement and separate test layers. No constitution exceptions. Security review and production provider readiness remain release gates.

## Project Structure

### Documentation (this feature)

Under `specs/001-plugin-hub/` use [research.md](research.md), [data-model.md](data-model.md), [contracts/hub.md](contracts/hub.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source Code (repository root)

```text
pkg/api/                                      Hub routes and request DTOs
pkg/services/pluginhub/                       domain, SQL store, coordinator, worker, provider interfaces
pkg/services/sqlstore/migrations/              additive tables and indexes
pkg/services/featuremgmt/                      pluginHub default off
pkg/services/pluginsintegration/               RBAC, policy adapters and loader wiring
pkg/plugins/manager/                           pipeline, signature and staged activation
pkg/server/                                    Wire providers and lifecycle
public/app/features/plugins/admin/hub/         pages, hooks, API and colocated tests
public/app/features/plugins/admin/routes.tsx   gated navigation
e2e-playwright/plugin-catalog-suite/           cross-role journeys
docs/sources/                                  enablement and recovery guide
```

**Structure decision** Keep policy interfaces in the plugin module and implement them in the application layer to avoid circular imports. Use thin HTTP handlers and a shared authorization service for human and background actions. Run make gen-feature-toggles and make gen-go after registration, and make i18n-extract for UI strings.

## Delivery design

1. **Account boundary (FR-001–003).** Register independent actions in pluginaccesscontrol. Resolve membership and ownership before resource lookup, including caches. Only the bootstrap settings operation can enable an eligible account. Stop scheduling, claims and in-flight commits on disablement or lost entitlement. Preserve managed markers and deny new managed loads without current policy. Leave running workloads and ordinary local plugins alone.
2. **Publication and trust (FR-004–012).** Validate bounded uploads without executing code. Derive identity, permissions and file inventory from the contents. Sign private builds with the account's active key and registered roots, then independently verify stored bytes. Verify public versions before review. Freeze review inputs, compare against the last approved snapshot and commit approval plus queue intent transactionally. Seed account trust during enrollment, synchronize only authenticated Grafana keys when connected and expose rotation impact before retirement. Invalidate affected eligibility immediately.
3. **Distribution (FR-009–014).** Route all requests including metadata, images, retries and redirects through a source-specific client. Validate scheme, exact registered origin, allowed path and resolved destination before each dial. Bind connections to checked addresses, forbid ambient proxy fallback and refuse unregistered destinations. Require local allowlists in isolation. Disable remote catalog, key retrieval, CDN, tracking and update checks in isolated deployments, including browser preloads. Serve only verified local assets. Reject traversal, links, duplicate normalized paths, special files and excessive expansion. Compare the complete regular-file set excluding the signature envelope against authenticated checksums.
4. **Activation (FR-013–018).** Use the [state model](data-model.md) and [worker contract](contracts/hub.md). Verify before registration or serving frontend assets. Integrate managed checks into startup, reload, cache and install paths ahead of unsigned allowances. Prevent legacy install, sync and update routes from overwriting managed slots. Keep the prior eligible generation available on failure. Preserve dashboard, sandbox and data access checks.
5. **Experience and operations (FR-019–020).** Deliver backend contracts first. In a separate frontend change use useStyles2, localized accessible controls and server capabilities. Display review, fleet status, trust and template screens per contract. Record sanitized audit outcomes and build local reporting dashboards from scoped aggregates. Follow contribute/backend/instrumentation.md before metric registration. Keep account and plugin identifiers out of metric labels.

## Validation and rollout

Follow [quickstart.md](quickstart.md). During private preview require SC-006 and record unaided preview, install and first query for six partner administrators (SC-005 target at least five). Gate Enterprise GA on security review, tested restore, dashboards and a guide covering enrollment, signing, review, isolated setup, provisioning, retries, rotation and pins. Phase Cloud rollout by entitlement. Roll back by stopping work and retaining enforcement, records and prior eligible files. Never downgrade to a loader unaware of managed files while they are discoverable.

At day 90 measure distinct eligible Enterprise accounts publishing privately divided by eligible accounts (SC-001 target ≥50%). Compare paired unsigned-loading prevalence immediately before adoption and 90 days later (SC-004 target decrease). Report coverage and missing cohorts separately. Compute SC-002/003 from deployment observations defined in the model. Keep isolated reports local.
