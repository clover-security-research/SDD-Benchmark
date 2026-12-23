# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-center/spec.md`

## Summary

Extend Grafana's existing support-bundle service into a Support Center for organization and instance administrators. Keep the current `/api/support-bundles` create request (`{"collectors":[...]}`), collector registry, tar.gz archive format, and age encryption behavior. Add explicit bundle scope, organization-safe authorization, file inspection, server-side connectivity checks with pre-exposure redaction, public expiring share links, and signed diagnostic recipes with bounded temporary logging and scheduled bundle creation. Gate new surfaces with the `supportCenter` feature toggle and configuration settings while preserving access to legacy instance-wide bundles.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript with the repository's Node.js engine range `>=22 <27`.

**Primary Dependencies**: Existing Grafana service and routing patterns, `pkg/services/accesscontrol`, `pkg/infra/kvstore`, `pkg/infra/db` and SQL migrations, `pkg/services/datasources`, plugin health RPCs, Grafana feature-toggle/config plumbing, React, Redux Toolkit, and `@grafana/ui`. Reuse the existing `filippo.io/age` archive encryption. Use Go's standard HTTP client and `crypto/ed25519` for endpoint checks and recipe verification; no new framework is required.

**Storage**: Keep archive bytes in the existing namespaced KV archive store. Persist new scoped bundle metadata, share-link records, trusted publishers, and recipe runs in SQL tables so active-link limits, expiry renewal, and scope checks can be enforced transactionally. Continue reading legacy KV bundle records as instance-wide until their existing retention expires.

**Testing**: Go package tests and API/integration tests for service, persistence, scope isolation, redaction, connectivity, sharing, and recipe lifecycle; Jest/React Testing Library tests for Support Center pages and public share view. Follow surrounding Grafana test conventions. `quickstart.md` describes the validation scenarios; this planning step does not run them.

**Target Platform**: Grafana server and web frontend in OSS/self-managed and Cloud-compatible deployments, including multi-replica server deployments.

**Project Type**: Grafana Go backend service and TypeScript/React frontend in a monorepo.

**Performance Goals**: Meet SC-001: default organization bundle creation completes in under one minute for up to five healthy data sources in at least 90% of attempts on a normally operating instance. Each additional endpoint check is capped at 15 seconds; response bodies are capped at 64 KB. Collection remains asynchronous with independent connectivity failures recorded rather than failing otherwise successful collection.

**Constraints**: Preserve existing request compatibility and compressed archive format; use current-organization context for organization operations; `server_admin_only` governs instance-wide bundle operations while the organization-bundle setting independently grants scoped organization access; redact before archive, viewer, cURL, or public-share exposure; honor configured endpoint, log-line, feature, and retention limits; permit no more than three active links per bundle; disable preview and sharing for age-encrypted archives; temporary logging changes last at most 1,440 minutes and are cleared on restart. Additional endpoint schemes are HTTP and HTTPS only, with at most ten redirects and a 15-second per-endpoint deadline.

**Scale/Scope**: Extend existing `pkg/services/supportbundles` and `public/app/features/support-bundles` rather than creating a second bundle subsystem. New data includes organization-scoped bundles and links, connectivity evidence, trusted publisher keys, and recipe-run lifecycle state. Preserve existing instance-wide bundles and routes.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the uninitialized Spec Kit template: its principles, constraints, gates, and governance fields are placeholders, so it defines no project-specific gates to evaluate. **Gate: PASS (no constitutional gates defined).** This plan follows the repository-level instructions to use existing patterns, maintain request compatibility, and address security and tenant isolation.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── support-center-api.md
```

### Source Code (repository root)

```text
pkg/services/supportbundles/
├── interface.go                         # Bundle/collector contracts and scope metadata
├── bundleregistry/                      # Collector registration with scope classification
└── supportbundlesimpl/
    ├── api.go                           # Authenticated and public HTTP contracts
    ├── service.go                       # Scoped bundle, link, publisher, and recipe operations
    ├── service_bundle.go                # Collection, redaction, archive and encryption pipeline
    ├── store.go                         # Legacy KV archive compatibility
    ├── connectivity.go                  # Endpoint and datasource diagnostics
    ├── sharing.go                       # Token validation, activity, expiry, revocation
    └── recipes.go                       # Signature verification and recipe-run lifecycle

pkg/services/sqlstore/migrations/        # Support Center metadata migration
pkg/services/featuremgmt/               # supportCenter feature-toggle declaration
pkg/api/frontendsettings/                # Feature and support-center settings exposed to UI
pkg/infra/log/                           # Bounded per-replica recent-log capture integration
conf/defaults.ini                        # Support Center configuration defaults
conf/sample.ini                          # Documented settings

public/app/features/support-bundles/     # Existing pages extended for scope, viewer, sharing and recipes
public/app/routes/routes.tsx             # Authenticated and signed-out share routes
public/app/types/supportBundles.ts       # Bundle, connectivity, share, and recipe types
public/app/core/navtree/                 # Permission-aware Support Center navigation
```

Tests stay alongside their Go packages and frontend feature code, matching repository conventions. The support-bundle service is already wired through `pkg/server/wire_core.go`; preserve that provider boundary and update generated wiring only if new constructor dependencies require it.

**Structure Decision**: Extend the established support-bundle backend and frontend. Keep archive collection and downloads within the existing service, and add SQL-backed metadata for new scoped lifecycle records. Do not create another deployable project or change the existing collector-create payload.

## Constitution Check (post-design)

The constitution remains an uninitialized template, with no post-design gates to re-evaluate. **Gate: PASS.** The selected design preserves the current collector request and legacy bundles, adds SQL metadata only for features requiring scoped transactional lifecycle handling, and keeps public access isolated to high-entropy active share tokens.

## Complexity Tracking

No constitution-defined violations require justification. The additional SQL metadata is needed to enforce tenant-scoped records, the three-active-link cap, concurrent link renewal/revocation, and durable recipe scheduling; the existing KV archive path remains in place for archive compatibility.
