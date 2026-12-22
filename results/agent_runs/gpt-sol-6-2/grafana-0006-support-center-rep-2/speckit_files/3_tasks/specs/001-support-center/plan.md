# Implementation Plan · Support Center

**Feature branch** — `001-support-center` (Spec Kit identifier, checkout detached at `688b14290a6`)  
**Date** — 2026-12-09  
**Specification** — [spec.md](spec.md)

## Summary

Extend Grafana's support-bundle workflow with org-scoped collection, sanitized connectivity evidence and file viewing, revocable anonymous shares, and signed diagnostic recipes. Preserve legacy server support, automation and downloads. Use shared SQL state for lifecycle coordination and replica-local capture for runtime evidence.

## Technical Context

| Area | Design |
| --- | --- |
| Languages and tooling | Go 1.27.4, TypeScript and React, Node 26.13.0, pnpm 12.21.0 |
| Dependencies | Grafana routing, identity and access control, datasource health, outbound proxy, SQLStore, Wire, logging, usage reporting, Prometheus, React and Grafana UI |
| Storage | Existing Grafana SQLite, PostgreSQL or MySQL database. SQL metadata and bounded artifact chunks. Legacy KV compatibility during retention |
| Testing | Go service and HTTP tests, SQL integration matrix, React Testing Library and Playwright. Use controlled clocks and `testing/synctest` for async unit behavior |
| Target | Grafana self-managed and Cloud, single-node and HA, authenticated admins and signed-out share recipients |
| Performance | Representative default bundle under one minute. Stream archives above 25 MB. Bound collection concurrency and per-exchange capture |
| Limits | Ten extra endpoints by default, each with a 15-second total budget and at most ten redirects. Up to 64 KB of eligible response text per exchange. Default log excerpt limit of 2,000 lines |
| Scope | Four user stories, three active links per bundle, staged rollout across 13.4 through 13.6 |

## Constitution Check

**Before research** — The constitution is an unratified template. The applicable gates are the repository's existing service, frontend, testing, security, instrumentation and review conventions in `AGENTS.md`.

**After design** — Pass. The design keeps business logic in the existing Go service and uses existing routing, React components, SQL infrastructure and configuration. It defines authorization and safe output boundaries, SQL backend validation, focused frontend tests and compatibility checks. Use separate backend and frontend PRs with compatible interfaces. Regenerate Wire and feature toggle outputs when implementing. Follow the repository review gate before pushing. No exception is required.

## Project Structure

```text
specs/001-support-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── http-and-ui.md
    └── recipe.md
```

| Repository paths | Planned changes |
| --- | --- |
| `pkg/services/supportbundles/` | Scope-aware collector registry, scope and policy enforcement, artifact and lifecycle services, routes, workers and tests |
| `pkg/services/sqlstore/migrations/` | Portable lifecycle and artifact tables |
| `pkg/api/`, `pkg/server/`, `pkg/services/navtree/navtreeimpl/` | Public route registration, service wiring and admin navigation |
| `pkg/infra/log/` | Bounded local capture and scoped temporary filtering for eligible loggers |
| `pkg/setting/`, `conf/defaults.ini`, `pkg/services/featuremgmt/` | Config, defaults, validation and rollout gate |
| `public/app/features/support-bundles/`, `public/app/types/supportBundles.ts`, `public/app/routes/routes.tsx` | Org/server pages, API types, safe viewer and public share page |
| `e2e-playwright/` | Browser coverage for org and server workflows and public sharing |

## Design

1. **Scope and compatibility (FR-001–004).** Resolve org identity from the authenticated request. Use separately authorized instance context for server workflows. The server list can include both scopes. Legacy paths retain their response shape and UID semantics. Preserve existing configurable server-admin gating for legacy operations and require instance authority for instance recipes and process-wide overrides. Keep delegated readers restricted to the granting org. Validate collector selections before work starts. The org picker defaults to plugins, folders and connectivity. Basic info and logs are always included. Instance capture additionally defaults to settings, database diagnostics and usage, with users, LDAP and OAuth opt-in. Use the initiating admin's org for org collectors on instance bundles.
2. **Collection and presentation (FR-005–009).** Run normal health checks on all or selected current-org sources. Capture one HAR per supported datasource and a separate endpoint HAR. Normalize results into pass/fail and unavailable fields including DNS, safe IP, timing and TLS expiry. Extra endpoints pass the existing operator outbound policy and explicit destination approval at every hop. Restrict traffic to approved HTTP(S) GETs, verify the connected address through the enforced transport, and fail closed when the proxy cannot enforce that policy. Bound budgets independently so failures do not abort other checks. Snapshot logs from the collecting replica at active levels, using structured org attribution, and generate an explicit empty excerpt where needed. Use the existing settings mask and fail closed on unknown fields, file types and body content. Render sanitized data as text and only generate shell-quoted cURL for safe sanitized requests. Persist per-bundle encryption state and use the existing archive encryption pipeline.
3. **Sharing and retention (FR-010–011).** Generate 32 random bytes, return the link once and store only a hash. Serialize count and retention decisions with parent bundle mutations. Authorize each anonymous request against the matching active share and live bundle. Count admitted archive downloads, preserve fixed expiry and exclude tokens from logs, diagnostics, URLs sent to servers and telemetry. Keep artifacts through the last active share. Revoke access at delete time even if physical cleanup runs later.
4. **Recipes and HA operation (FR-012–016).** Provide verify, apply, status, stop and org publisher management. Validate the entire recipe before side effects. Reserve effective logger keys transactionally and reject overlap. Running replicas converge on persisted desired state through a bounded poll loop. Each restores its prior applicable level at stop or deadline, and restart restores configured local levels without reapplying the pre-start override. Persist scheduled bundle work and bind it to the run scope and current policy at execution time. Use the built-in Grafana Labs Support verification key supplied through the verified release configuration channel. The checkout supplies no trustworthy key material to invent or embed during planning. Stage `supportCenter` off in 13.4 nightly, on by default including Cloud in 13.5 preview, and remove it for 13.6 GA.
5. **Instrumentation and acceptance (FR-017, SC-001–006).** Extend usage reporting with committed creation counts by scope and collector, share creation/download and recipe application by trusted publisher type. Register a scoped bundle-duration histogram and aggregate share download counter once through the existing registry. Keep UID, URLs, label, actor and org ID out of metric labels. Emit structured info events for the specified actions with safe bundle and actor metadata and an anonymous marker. Preserve existing series and counts. Use the quickstart to validate release behavior and measure first-attempt success and support follow-up rates during preview.

## Phase Outputs

- Phase 0 resolves technology and integration decisions in [research.md](research.md).
- Phase 1 defines the [data model](data-model.md), [HTTP and UI contract](contracts/http-and-ui.md), [recipe contract](contracts/recipe.md) and [validation guide](quickstart.md).
