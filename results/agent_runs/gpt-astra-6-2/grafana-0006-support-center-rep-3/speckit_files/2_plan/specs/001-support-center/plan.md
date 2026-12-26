# Implementation Plan: Support Center

**Feature** `001-support-center` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Extend Grafana's existing support bundle service with org-scoped collection, sanitized connectivity evidence, revocable anonymous access and signed, scheduled recipes. Keep instance ticket URLs and existing collector-selection requests working throughout upgrade. The Go service owns scope, disclosure and lifecycle decisions. The React pages consume the same policy and archive metadata.

## Technical Context

| Area | Design |
| --- | --- |
| Stack | Grafana Go 1.27.4 backend, React 19, TypeScript 6, Node v26.13.0, pnpm, Grafana UI, Emotion and RTK Query. |
| Storage and runtime | Existing SQLite single-node and shared PostgreSQL/MySQL for HA. Add SQL metadata, archive chunks, links, trust and run state. Read legacy KV in place. Use existing tar/gzip and age encryption, Go Ed25519 and a tested RFC 8785 canonicalizer. |
| Targets | Org and instance admin surfaces, anonymous shared viewer, equivalent access from any replica. Default bundle within one minute in the SC-001 fixture; stream archives larger than 25 MB. |
| Resource bounds | Bounded concurrent probes, per-endpoint 15s including redirects, ten redirect hops, ten additional endpoints by default, 64 KiB text prefix per exchange, replica log ring default 2,000 lines. |
| Verification | Go unit tests with synctest, SQL matrix integration tests, frontend RTL/Jest, Playwright and two-org/two-replica acceptance. |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains only template placeholders and supplies no ratified gates. Applicable repository gates are focused changes, tests for new behavior, separate backend and frontend PRs, generated flag and Wire updates when applicable, and instrumentation review.

After design, these gates pass for the proposed work. The backend can ship gated before frontend activation. The verification guide covers authorization, disclosure, compatibility, HA and UI. No change to unified storage, new runtime service or constitution exception is required.

## Project Structure

| Repository path | Planned work |
| --- | --- |
| pkg/services/supportbundles/{bundleregistry,supportbundlesimpl} and interface.go | Extend registration, scoped service, HTTP endpoints, SQL store, worker, shares, recipe verifier and scheduler. |
| pkg/services/sqlstore/migrations/, pkg/services/accesscontrol/, pkg/server/ | Add dialect-compatible schema, role registration and service wiring. |
| pkg/api/, pkg/services/pluginsintegration/clientmiddleware/, pkg/infra/httpclient/, pkg/infra/log/ | Reuse normal plugin health execution, add scoped capture, permitted endpoint checks, replica buffer and reversible overlays. |
| conf/defaults.ini, pkg/services/featuremgmt/, pkg/services/navtree/navtreeimpl/ | Read support policy and publisher settings, register feature, project permitted navigation. |
| public/app/features/support-bundles/, public/app/types/supportBundles.ts, public/app/routes/routes.tsx, public/app/core/navtree/sections/ | Preserve legacy views and add scoped picker, archive/trace viewer, shares, recipes and org trust management. Scope query caches by org and clear on org switch. |

Design artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/support-center.md](contracts/support-center.md) and [quickstart.md](quickstart.md).

## Implementation sequence

1. **Compatibility and authority (FR-001–004, 017–018).** Add SQL records and legacy adapter first. Keep server_admin_only=true for instance operations by default. With it false preserve intended instance delegation via explicit instance grants. Preserve fixed reader/writer roles, add support.bundles:share to writer and support.publishers:write to fixed:support.publishers:writer. Default the three scoped roles to org Admin and Grafana Admin when org bundles are enabled. Editors/Viewers receive none. Keep explicit Enterprise read delegation scope-aware. Distinguish legacy instance grants from new org grants at authorization and provisioning.
2. **Collection (FR-003, 005–010).** Enforce the spec's matrix through a shared selection function. Always include basic and server-logs; instance defaults also select settings, db and usage-stats. Instance-only optional collectors are users, auth-ldap and oauth-*. Both scopes default plugins, folder-stats and connectivity. Validate all inputs before dispatch. Collect authorized evidence with bounded fan-out. Redact every member before tar creation and encryption: replace matching setting values with exactly nine asterisks, allowlist structured diagnostics and omit opaque credential-bearing material. Fail closed if a member cannot be made safe. Keep per-target failures in the summary. A mandatory collector failure fails the build.
3. **Sharing (FR-004, 009–012).** Add the authenticated manifest and independent link grants over immutable archive content. Enforce the three-link cap, fixed 168h default expiry and retention under the same transaction guard. Exclude encrypted bundles. Build the anonymous shell and shared viewer from the contract.
4. **Recipes (FR-013–016).** Resolve trusted keys by applying scope, verify signature and expiry twice, then persist run and deadlines atomically. Reconcile replica-local overlays, serialize Stop and claims, and fence publication. Reserve delayed share for one-time reveal by the applying user. Show remaining time from server deadlines.
5. **Observability and release (FR-019–020).** Register collectors once with the injected Prometheus registerer following `contribute/backend/instrumentation.md`. Count creations by scope, selections by bounded collector category, links created, successful link downloads and applies by publisher type. Use histogram `grafana_support_bundle_duration_seconds{scope}` and unlabeled counter `grafana_support_share_downloads_total`. Log one `supportbundle.service` info event per creation, successful download, share, deletion and Apply with applicable UID, org, login (anonymous for public downloads) and sanitized label. Exclude URLs, key IDs, labels and UIDs from metric dimensions. Register supportCenter off in 13.4 nightly; after mixed-version and acceptance checks, enable by default for 13.5 preview including all Cloud stacks on 2027-02-23. Remove the flag at 13.6 GA on 2027-04-20, retaining operational switches. Rollback disables new admissions, stops overrides and anonymous access, and preserves legacy downloads and durable records.

## Complexity Tracking

No gate exceptions. Durable leases, archive chunks and link transactions address the explicit HA and large-download requirements.
