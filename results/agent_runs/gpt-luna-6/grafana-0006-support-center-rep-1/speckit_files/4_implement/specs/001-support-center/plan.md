# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend Grafana’s existing support bundle service into a scope-aware Support Center. Reuse the current collector, archive, access-control, shared KV, and frontend foundations; add organization-scoped bundle ownership, bounded connectivity capture, browser review, anonymous expiring shares, trusted signed recipes, and durable recipe status. Keep archive downloads and the existing collector-list create request compatible, treating records without scope metadata as instance-wide.

## Technical Context

**Language/Version**: Go 1.27.4 for backend services; TypeScript 6 and React 19.2.8 for the frontend.

**Primary Dependencies**: Grafana HTTP routing and access control, plugin and data source services, shared SQL-backed KV store, sqlstore migrations for indexed relational records, Grafana feature management, React Router, Redux Toolkit, and existing Grafana UI components. Use the Go standard library crypto/ed25519 for recipe signature verification and crypto/rand for share credentials.

**Storage**: Keep bundle archive bytes and legacy-compatible bundle records in the existing shared KV namespaces. Add SQL-backed records for shares, trusted publishers, recipe runs and durable action state, and operational audit events where transactional updates, expiry queries, or uniqueness checks are required. SQL and KV remain Grafana’s existing database-backed services; no external service is introduced.

**Testing**: Go package tests and API/integration coverage under pkg/services/supportbundles and pkg/api; frontend Jest and React Testing Library coverage under public/app/features/support-bundles; migration coverage through the sqlstore migration suite. The implementation should also cover single-server and multi-replica behavior.

**Target Platform**: Grafana OSS and Enterprise on supported server platforms, in single-server and high-availability deployments.

**Project Type**: Go and React web application in the Grafana monorepo.

**Performance Goals**: Meet SC-001: at least 90% of successful default organization bundle runs complete in under 60 seconds under normal operating conditions. Keep endpoint checks bounded to a 15-second timeout each, with at most 10 additional endpoints and 10 redirects per endpoint; cap captured response content at 64 KB per exchange.

**Constraints**: Preserve the existing POST body containing collectors, download URL, tar.gz format, and age-encrypted download behavior. Organization requests and collector execution must be organization-filtered. Use shared durable state across replicas; identify the replica supplying the local server log. Anonymous share access must be limited to its bundle and stop on expiry, revocation, or deletion. Recipe actions must be verified before execution, bounded to 1,440 minutes, and restore logging state after stop, expiry, or restart. Apply configured support-center limits and the existing support-bundle sensitive-setting redaction rule.

**Scale/Scope**: Bundles, collectors, data sources, recipes, and publishers are scoped to either an organization or the Grafana instance. Up to 10 additional endpoint URLs can be submitted per bundle, up to three active shares can exist per bundle, and organizations may maintain their own trusted publisher set. The spec does not set a maximum number of organization data sources or a maximum bundle size; collection work therefore remains asynchronous and existing service timeouts and retention behavior must be made configurable where specified.

## Constitution Check

The checked-in .specify/memory/constitution.md still contains template placeholders rather than ratified project principles. Apply the repository guidance in AGENTS.md: follow surrounding patterns, keep the change focused, maintain compatibility, protect against injection and data disclosure, and add tests for new functionality.

| Gate | Result | Evidence |
| --- | --- | --- |
| Use established Grafana service and frontend patterns | PASS | Extends pkg/services/supportbundles and public/app/features/support-bundles rather than introducing a parallel application stack. |
| Preserve compatibility | PASS | Retains existing instance-wide bundle records and create/download contracts; missing scope data maps to instance-wide. |
| Tenant isolation and security | PASS | Scope-aware authorization, organization-filtered collection, protected share credentials, recipe signature verification, bounded outbound checks, and redacted diagnostic content are part of the design. |
| Persistence and HA | PASS | Shared SQL/KV state is used; local log collection records the supplying replica; recipe logging overrides are reconciled across replicas and on restart. |
| Focus and complexity | PASS | The feature uses existing Grafana services and does not add an external runtime dependency. Relational records are limited to workflows requiring indexed or transactional state. |

No constitution gate failure needs a complexity exception.

### Post-Design Recheck

PASS. The Phase 1 design keeps organization boundaries in authorization and collector execution, uses shared Grafana persistence for replica-visible state, preserves the existing instance bundle contract, bounds diagnostic collection, and validates recipes before side effects. The contract and data model introduce no external service or repository-pattern exception.

## Project Structure

### Documentation (this feature)

specs/001-support-center/plan.md — this plan

specs/001-support-center/research.md — implementation decisions and alternatives

specs/001-support-center/data-model.md — entities, validation, and state transitions

specs/001-support-center/contracts/support-center-api.yaml — REST interface contract

specs/001-support-center/quickstart.md — end-to-end validation guide

specs/001-support-center/tasks.md — generated in the separate task-generation step

### Source Code (repository root)

- pkg/services/supportbundles/ — collector and bundle domain interfaces and metadata
- pkg/services/supportbundles/supportbundlesimpl/ — scope-aware service, storage adapters, APIs, connectivity, sharing, recipe, and retention workflows
- pkg/services/supportbundles/bundleregistry/ — scope-aware collector registration and filtering
- pkg/services/sqlstore/migrations/ — relational tables for share, publisher, recipe-run, and audit state
- pkg/infra/log/ — bounded runtime logger overrides and restoration hooks for recipe actions
- pkg/services/featuremgmt/ — supportCenter feature toggle metadata and generated toggle registration
- conf/defaults.ini — Support Center limits and publisher/configuration defaults
- pkg/server/wire.go and pkg/server/bootstrap/wire/ — dependency wiring when new services require it
- public/app/features/support-bundles/ — bundle list, create, detail, viewer, sharing, and recipe workflows
- public/app/routes/routes.tsx — lazy routes for authenticated and share experiences
- public/app/types/supportBundles.ts and public/app/types/accessControl.ts — API models and action identifiers
- public/app/core/navtree/sections/help.navEntry.ts — support navigation visibility

**Structure Decision**: Keep the implementation in Grafana’s existing Go support-bundle service and React support-bundles feature. Use shared SQL-backed persistence for new relational workflow state and the current KV-backed bundle archive path for compatibility. Add only the API, migration, configuration, logger, feature-toggle, and UI extensions needed by the requirements.

## Complexity Tracking

No constitution violations or additional project layers are proposed.
