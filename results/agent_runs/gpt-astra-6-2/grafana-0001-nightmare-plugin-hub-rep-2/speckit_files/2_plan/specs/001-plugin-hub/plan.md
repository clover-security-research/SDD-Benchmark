# Implementation Plan: Private Plugin Catalog & In-App Provisioning

**Feature** `001-plugin-hub` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

An account approves an immutable plugin release once. Each enrolled stack independently authorizes its deployment and verifies the exact reviewed content before exposing files or starting a backend. Build the coordinator and stack integration in Grafana's Go service layer and extend the existing React plugin catalog. Keep account-wide decisions separate from stack-local runtime state.

## Technical Context

| Area | Choice |
|---|---|
| Platform | Grafana Enterprise and Cloud, with self-hosted disconnected operation. Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 as pinned in this checkout. |
| Dependencies | Existing access control, licensing, plugin distribution, signature pipeline, secrets manager, data-source service, SQL migrations, Wire and Grafana UI. Deployment-owned identity, signing, storage and audit adapters are required for production. |
| Storage | Account-scoped relational records and durable work queue in Grafana-supported SQL databases. Store plugin bytes in the configured artifact store and verified generations on the target filesystem. |
| Testing | Go unit tests with synctest, database-matrix integration tests, local HTTP fixture services, React Testing Library/Jest and Playwright against enrolled stacks. |
| Scale and goals | Fan out to opted-in stacks at five concurrent targets per account by default. Median approval-to-last-target success under 10 minutes. Unpinned eligible-update lag p90 under 48 hours. |
| Constraints | No runtime sandbox change. Local plugins continue through existing paths. Private metadata, signing authority, template credentials and telemetry remain inside their authorized boundaries. |

## Constitution Check

Before research, the constitution file contained an unratified template with no enforceable project-specific principles. Apply repository AGENTS.md gates for scoped changes, tests, separate backend/frontend delivery, instrumentation review and human approval before push. After design, the service, UI, validation and rollout boundaries below satisfy those gates. No complexity exception required.

## Project Structure

| Repository location | Responsibility |
|---|---|
| specs/001-plugin-hub/ | [Research](research.md), [data model](data-model.md), [contracts](contracts/hub.md) and [validation guide](quickstart.md). |
| pkg/services/pluginhub/ (new), pkg/api/, pkg/services/sqlstore/migrations/ | Account policy, catalog, review, durable reconciliation, API adapters and schema. |
| pkg/services/featuremgmt/, pkg/setting/, conf/defaults.ini, pkg/server/ | Disabled-by-default pluginHub gate, trusted deployment settings and Wire registration. |
| pkg/plugins/manager/, pkg/services/pluginsintegration/ | Restricted acquisition, generation staging, verification, activation, restart discovery and existing runtime registration. |
| apps/secret/, pkg/registry/apis/secret/, pkg/services/datasources/ | Namespaced secret references, target-only application and managed connection settings. |
| public/app/features/plugins/admin/ | Member browse, review evidence and target administration through authenticated Hub queries. |
| docs/sources/administration/plugin-management/, grafana-mixin/dashboards/ | Enablement guide, operations documentation and adoption dashboard. |

## Delivery design

1. **Account and review (FR-001–005, 008).** Introduce tenant-scoped repository queries and authoritative identity adapters. Distinguish account enablement, membership, submit, curate and target install permissions. Bootstrap the account key once. Submit only from permitted sources, capture review evidence and stamp the decision on its immutable revision. Internal IDs permit signing onboarding only. Combine upstream catalog metadata with private entries; keep public artifacts on Grafana distribution. In offline mode use locally available metadata and previously authorized verified public bytes, report uncached public versions unavailable, and allow complete private workflows against local sources.
2. **Acquisition and verification (FR-005–008).** Use one constrained transport for archive download, prefetch and every manifest-listed asset. Canonicalize allowed origins, validate each initial URL, resolved connection address and redirect before dialing, enforce transport security and bind the dial to the checked address. Permit explicitly enrolled internal endpoints. Scope credentials to their origin. Set byte, file-count and expansion limits. Reject escaping, absolute, duplicate or link entries and unlisted payloads. Verify the signed manifest envelope and its complete file inventory in an isolated directory, including cached bytes and separately fetched assets. Make only that read-only generation available to static and backend loaders. Match identity, signer scope, canonical signed root and account against trusted installation context. Use strict Hub verification on every load independently of instance dev/unsigned settings.
3. **Deployment (FR-009–012).** Record approval plus durable fan-out intent. First release targets opted-in stacks. For existing installations reconcile to the highest approved compatible semver in the installed major, respecting pin and target delegation. Explicit manual installs can select another major. Require a new explicit choice for prereleases unless the stack already selected that prerelease line. Recheck all policy at activation. Hold a fenced per-target activation lock, retain the old generation, stage the managed data source, then switch visibility as a unit. Gate plugin and source access during commit. Journal recovery restores prior files, registration and source settings on failure. Report success only after observing the selected runtime version and persisted configuration. Never roll back to a now-ineligible release. Revocation denies future loads without forcing removal of a running instance.
4. **Templates (FR-010).** Bind destination, auth mode, credential references and nonsecret options to the review digest. Only target provisioning may resolve the captured immutable secret versions. Apply with the normal org-scoped data-source service and stable UID, preserve permissions across updates and reject ownership collisions. Protect destination/credential pairing on ordinary edit, proxy and redirect paths. Strip sensitive inputs at logging, audit, tracing and DTO boundaries. Existing dashboard queries and backend execution use normal Grafana authorization.
5. **UI and operations (FR-012–014).** Ship server contracts before the separate frontend change. Keep existing admin routes working when Hub is unavailable. Route private assets and detail queries through the authenticated backend. Disable external tracking/media for private and offline views. Persist allowlisted audit events and deliver via an idempotent outbox to the configured audit sink. Register bounded outcome/action metrics once. Deliver operator documentation covering legacy signing, delegation, trust configuration, fleet opt-in, preview, rotation, withdrawal, pins, offline maintenance and partial-rollout recovery.
6. **Acceptance and rollout.** Snapshot the Enterprise account denominator at GA and measure first private publication by day 90 (target ≥50%). For each approval with targets compute elapsed time to final success, with incomplete counts and ages alongside the median. Compare unsigned-allowance usage immediately before adoption and day 90 on the same accounts. Track unpinned eligibility intervals through activation or observation time and publish p90 plus outstanding counts; expose pin coverage as pinned/installed. Keep cohort joins local and export only approved aggregates. Verify one-action credentialed dashboard query per SC-005. Treat 11.5 design-partner preview, 11.6 Enterprise GA and phased Cloud from 2026-05-18 as PRD milestones subject to integration readiness and AppSec review.

## Validation gates

Run the [validation guide](quickstart.md) on the backend integration before enabling UI rollout. Exercise policy and restart behavior on cold and warm caches, transaction recovery on every supported database and redaction through all read and telemetry surfaces. Regenerate feature toggles and Wire after backend registration. Validate frontend permissions with direct server requests as well as UI tests. Feature disablement stops Hub operations and preserves unrelated instance-local plugin behavior.
