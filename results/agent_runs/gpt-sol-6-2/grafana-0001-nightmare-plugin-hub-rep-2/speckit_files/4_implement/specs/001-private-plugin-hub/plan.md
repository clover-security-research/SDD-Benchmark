# Implementation Plan for Private Plugin Catalog & In-App Provisioning

**Feature** `001-private-plugin-hub` · **Date** 2026-11-30 · [Specification](spec.md)

## Summary

Add an entitled Plugin Hub to Grafana's plugin administration experience. Authors submit immutable signed releases, account curators review and approve them, and stack admins install private and public releases with visible provenance. An account-scoped control plane owns release and trust state. A stack reconciler owns staged verification, activation, templates and pins.

## Technical Context

| Area | Decision |
|---|---|
| Languages | Go 1.27.4 and TypeScript/React with Node 26.13.0, as pinned in the checkout |
| Dependencies | Grafana access control, licensing, plugin repository, installer and loader, data-source and secrets services, Wire, RTK Query, Grafana UI |
| Storage | Grafana SQL stores and migrations, registered artifact stores, stack-local managed staging, secrets service for credential encryption |
| Testing | Go unit and SQL integration tests, React Testing Library, browser acceptance tests and connected/isolated fleet validation |
| Platform | Enterprise Grafana servers and Cloud stacks, with deployment-specific account, licensing and signing adapters |
| Performance | Median approval-to-working-fleet installation under ten minutes, 90% of eligible unpinned installs current within 48 hours. Start with four account slots and measure against a representative 32-stack fixture |
| Constraints | Explicit authorization and account isolation, verified signed activation, crash recovery, local operation in air-gapped deployments |
| Scope | Catalog and review UI, control-plane APIs, trust management, stack reconciliation, templates, audit, telemetry and GA enablement documentation |

## Constitution Check

The constitution file contains template placeholders and defines no ratified gates. Pre-design review used the repository's AGENTS.md conventions. Post-design review confirms existing Go and React boundaries, Wire for service initialization, targeted tests and separate frontend/backend delivery. The scheduled pre-GA security review and operator enablement documentation are release gates.

## Project Structure

| Location | Responsibility |
|---|---|
| `pkg/services/pluginhub/` (proposed) | Release, trust, authorization orchestration, durable queue, audit and reconciliation |
| `pkg/api/`, `pkg/server/` | Route registration and Wire integration |
| `pkg/services/sqlstore/migrations/` | Account and stack persistence |
| `pkg/plugins/repo/`, `pkg/plugins/manager/`, `pkg/plugins/manager/signature/` | Distribution, staged installation and verification integration |
| `pkg/services/licensing/`, `pkg/services/datasources/`, `pkg/services/secrets/` | Deployment eligibility and secure provisioning integrations |
| `public/app/features/plugins/admin/`, `public/app/features/plugins/routes.tsx` | Unified catalog, review, source management and stack controls |
| `docs/` | GA enablement and operator documentation |

## Implementation Design

1. **Eligibility and tenancy (FR-001–002).** Introduce default-off rollout controls with a licensed Enterprise path and per-account Cloud rollout. Resolve tenancy at the server and verify membership, stack ownership and action permission before accessing state. Apply eligibility in both HTTP and worker paths.
2. **Publication and curation (FR-003–004).** Validate signed immutable release metadata before persisting submissions. Derive review inventory and diff from verified content, and compare with the latest approved release of the same identity. Persist approval, actor, audit and a durable fan-out event atomically. Merge upstream public metadata at read time and retain source identity throughout selection.
3. **Trust and retrieval (FR-005–007, FR-012).** Centralize validation for archive and asset retrieval, including caches, redirects and review prefetch. Verify trusted signer, release identity, signed file coverage and asset digests, and exact target-origin coverage for private releases. Bind retrieved bytes to the reviewed descriptor. Rotate and withdraw account keys using versioned trust policy and reconcile affected active releases. Preserve upstream refresh for connected public trust and use local trust in isolated mode.
4. **Reconciliation and activation (FR-008–010).** Resolve desired state using current trust, revocation, explicit install intent, pin and same-source SemVer policy. Apply durable bounded work with retry and lease recovery. Prepare candidate files and any data-source state before activation. Recheck eligibility and desired-state revision at commit, with a recoverable activation record spanning SQL and runtime effects. Restore the prior eligible release and template on failure, or remove first-install partial state. Disable active releases that lose trust regardless of pin. Scope writes to Hub-owned state.
5. **Operations and rollout (FR-011–012).** Capture lifecycle audit with idempotent event identity and aggregate metrics with bounded labels. Track approval-to-working-fleet latency, update lag, publication, installs and pin coverage. Measure adoption and unsigned-setting usage against comparable entitled cohorts where telemetry is permitted, and conduct preview usability sessions. Validate offline behavior, document enablement and complete security review before GA.

## Design Artifacts

[Research](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/hub.md) · [Validation guide](quickstart.md)
