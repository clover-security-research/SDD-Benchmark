# Implementation Plan: Private Plugin Catalog and In-App Provisioning

**Feature identifier** `001-add-plugin-hub` · **Date** 2026-11-27 · [Specification](spec.md)

## Summary

Add an entitlement-gated Plugin Hub to Grafana plugin administration. An account control plane owns private submissions, trust, approval, and deployment policy. A stack executor stages and verifies a selected package, provisions optional data-source settings, and activates it through Grafana's plugin runtime. The catalog presents public listings alongside approved private versions.

## Technical Context

| Area | Design |
| --- | --- |
| Language and tools | Go 1.27.4, Wire, TypeScript and React, Node v26.13.0, pnpm |
| Dependencies | Grafana access control, feature management, licensing, plugin manager, data-source services, secrets, and edition audit and telemetry adapters |
| Storage | SQL metadata, immutable artifact storage, account secret references, stack-local package and runtime state |
| Testing | Go unit and SQL integration suites, React Testing Library with Jest, Playwright, and isolated deployment validation |
| Deployment | Enterprise self-managed and Cloud, including a local control plane for air-gapped Enterprise |
| Performance | Median complete eligible rollout under 10 minutes and p90 update activation under 48 hours. Default five concurrent deployments per account. Track incomplete rollouts separately. |
| Scope | Review, federation, trust, provisioning, pinning, audit and measurement. Existing plugin runtime and instance-local management retain their current entry points. |

## Constitution Check

Before research and after design, the Spec Kit constitution was an unfilled template with no ratified gates. Repository guidance applies. Use focused backend and frontend PRs, regenerate feature flags and Wire when their definitions change, test new behavior, and review metrics against `contribute/backend/instrumentation.md`. The design keeps access control and secrets on the server and uses existing Grafana service boundaries. No exceptions are required.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `pkg/services/pluginhub/` | Proposed service for metadata, review, trust, and durable fleet reconciliation |
| `pkg/api/`, `pkg/server/`, `pkg/services/featuremgmt/` | Thin authenticated routes, dependency wiring, and toggle |
| `pkg/services/sqlstore/migrations/` | Hub storage migration for self-managed deployments |
| `pkg/services/pluginsintegration/`, `pkg/plugins/manager/` | Stack execution, verification, staging, and runtime activation |
| `pkg/services/secrets/`, `pkg/services/provisioning/datasources/` | Existing security and provisioning integration points |
| `public/app/features/plugins/admin/` | Catalog, review, preview, trust and provisioning views |
| `specs/001-add-plugin-hub/` | Design artifacts and validation guide |

## Implementation Design

1. **Availability and authorization (FR-001–002).** Introduce `pluginHub` through feature management. Bind identity to an authoritative account and resolve stack and organization from the registry. Apply account or stack actions consistently across routes, background delivery, and runtime execution. OSS uses unavailable adapters by default. Separate account rights from target stack grants.
2. **Submission and governance (FR-003–005, FR-008).** Expose account signing instructions and key registration to authorized users without handling private signing key material. Verify submitted artifacts, enforce immutable version identities, and retain sanitized review information. Generate review differences against the highest currently approved prior semantic version of the same private plugin. Store approval and revocation with audit and reconciliation outbox records in one transaction. Merge paginated public and private listings with explicit origin and trust.
3. **Trust and acquisition (FR-006–008).** Match registered sources against normalized scheme, authority, port, and configured path scope where applicable. Enforce policy at each redirect and asset fetch, including resolved destination, with bounded redirects, transfer sizes, and unpack sizes. Allow explicit local infrastructure in isolated deployments. Verify the trusted signature, plugin identity, version, signed origin and covered digests before promotion. Reject traversal, escaping links, and incomplete coverage. Store verified declared assets locally and expose them only through the promoted package. Recheck eligibility and key trust immediately before activation. Connected deployments use existing Grafana public key refresh. Air-gapped mode disables upstream catalog, key, and usage traffic and permits only local configured sources.
4. **Stack install and credentials (FR-009–010).** Lock per stack, organization, and plugin. Stage candidate separately and keep a durable activation journal with the prior package and any Hub-managed data-source state. Apply templates through data-source provisioning with a stable resource UID, preserving unrelated resources. Activate through the existing plugin loader and check registration. Roll back candidate resources and restore the previous package and configuration on failure. Recover interrupted operations from the journal. Restrict mutation responses and logs to safe projections. Major or origin changes require an explicit install intent.
5. **Fleet rollout (FR-011–012).** Queue eligible private deployments using durable deduplication and renewable account concurrency leases. Stack opt-in gates initial installation. Existing unpinned Hub deployments check newer eligible releases within their active major. Respect pins and serialize explicit and automated changes. Use bounded backoff for transient outcomes and surface terminal errors per stack. Revocation and retirement prevent stale jobs from activating candidates. Revoked active versions are flagged for operator action.
6. **Audit, measurement and release (FR-013–015).** Record actor, account, origin, plugin, version, action and outcome plus applicable stack using existing audit integration. Aggregate approval-to-activation, publication, pin coverage and unsigned-setting adoption through the standard enabled telemetry pipeline. Avoid account and plugin identifiers as operational metric labels. Collect usability results in preview. Ship behind the toggle in private preview, complete AppSec review and publish enablement and operator docs before Enterprise GA, then enable Cloud in cohorts. Confirm release dates with release management during delivery.

Runtime preflight checks plugin IDs and aliases against the stack registry. Dependency acquisition uses the same scoped policy and verification as the requested plugin. The stack executor uses the existing data-source service and Grafana Secrets Manager references for account-scoped template credentials.

The edition integration requires authoritative account and stack adapters and the existing edition audit and telemetry facilities. Validate cross-stack execution with edition-provided fixtures before rollout.
