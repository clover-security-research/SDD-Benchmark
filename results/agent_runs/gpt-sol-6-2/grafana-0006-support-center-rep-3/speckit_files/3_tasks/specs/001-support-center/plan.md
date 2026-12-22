# Implementation Plan for Support Center

**Feature** — `001-support-center` (Spec Kit identifier)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Extend Grafana's support bundle service with current-org diagnostics, a redacted archive viewer, revocable sharing, and signed diagnostic recipes. Preserve the legacy instance workflow and download URLs. Use Grafana's shared SQL database for access decisions, retention, and durable job coordination, and use the existing background service lifecycle to reconcile recipe runs and replica-local logging.

## Technical Context

| Area | Decision |
| --- | --- |
| Languages | Go 1.27.4 and TypeScript 6 with React 19. Node.js 26.13.0 and pnpm 12.21.0 |
| Dependencies | Grafana routing, access control, sqlstore, Wire, HTTP client provider, and log infrastructure. Go Ed25519 and crypto/rand. Grafana UI, Emotion, RTK Query, and existing localization tooling |
| Storage | Existing SQLite, PostgreSQL, or MySQL. Transactional metadata with separate archive bytes, plus compatibility reads for legacy KV |
| Testing | Go unit and SQL integration tests, React Testing Library, Playwright workflows, and two Grafana replicas on one SQL database |
| Target and project type | Existing Grafana web application in single-node, HA, and Cloud deployments |
| Performance | At least 95% of pilot default bundles within 60 seconds. Bound check concurrency, capture memory, and archive expansion |
| Constraints | Current-org authorization and redaction before persistence. No additional external service. Preserve existing encryption, API clients, and instance archive references |
| Scope | Administration Support, Server admin Support, signed-out share viewer, recipe status, and trusted publisher management |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained the unratified template with no operative gates. Applied the repository rules in `AGENTS.md` for existing architecture, focused frontend/backend changes, security, tests, instrumentation, and generated artifacts.

After design, the plan stays within the existing service, SQL, routing, and UI conventions. Go and frontend changes can land separately behind the rollout flag, with additive compatibility during rollout. Implementation includes Wire and feature-toggle generation and SQL coverage on supported databases. No constitution exceptions are required.

## Project Structure

| Path | Planned change |
| --- | --- |
| `pkg/services/supportbundles/` | Extend service models and registry with scope and eligibility |
| `pkg/services/supportbundles/supportbundlesimpl/` | Handlers, SQL store, job worker, collector policy, redacted artifacts, sharing, and recipe orchestration |
| `pkg/services/sqlstore/migrations/` | Add bundle, archive, share, publisher, and recipe state tables and constraints |
| `pkg/api/datasources.go`, `pkg/infra/httpclient/`, `pkg/infra/log/` | Reuse the health-check flow and integrate bounded capture and scoped logging |
| `pkg/setting/`, `conf/defaults.ini`, `pkg/services/featuremgmt/`, `pkg/api/frontendsettings/`, `pkg/server/` | Settings, flag, UI capability settings, and service wiring |
| `public/app/features/support-bundles/`, `public/app/types/supportBundles.ts`, `public/app/routes/`, `public/app/core/navtree/`, `pkg/services/navtree/navtreeimpl/` | Extend the current feature and add scope-specific routes, viewer and recipe screens, and navigation |

## Delivery Sequence

1. Introduce additive SQL schema and scope-aware service APIs. Preserve legacy fields, routes, and downloads and keep legacy compatibility across binary rollout. Verify grants, object scope, and legacy behavior first.
2. Add scoped collectors, health-check integration, endpoint policy, log capture, and one redacted artifact pipeline. Expose the bundle states and viewer contract before enabling sharing.
3. Add share token issuance and request-time authorization, transactional counters and revocation, and retention reconciliation. Wire the signed-out viewer to the same safe rendering components.
4. Add signature verification, publisher trust, and durable recipe runs. Reconcile logger effects and scheduled collection from shared state. Exercise concurrent claims, stop, expiration, and restart in HA.
5. Enable the gated UI, add operational counters and audit events, and run pilot validation. Use opt-in 13.4 nightly, default-on 13.5 preview including Cloud, and flag removal in 13.6 GA. Keep org-bundle and sharing settings independent of the rollout flag. Extend the existing `[support_bundles]` section with proposed keys `org_enabled` (true), `sharing_enabled` (true within the rollout gate), `share_lifetime` (168h), `log_line_limit` (2000), `endpoint_limit` (10), and `instance_publisher_keys`. Preserve the existing `enabled`, `server_admin_only`, and archive-encryption `public_keys` settings.

Use the existing Prometheus registry and bounded dimensions for creation and duration by scope, collector selections by registered collector ID, shares created and downloaded, and recipe applications by publisher type. Emit structured operation logs with applicable bundle, org, actor and sanitized share label, plus an account-free marker on public downloads. Keep identifiers and token material out of metric labels and bearer secrets out of logs.

## Design Artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [UI and HTTP contracts](contracts/support-center.md)
- [Validation quickstart](quickstart.md)
