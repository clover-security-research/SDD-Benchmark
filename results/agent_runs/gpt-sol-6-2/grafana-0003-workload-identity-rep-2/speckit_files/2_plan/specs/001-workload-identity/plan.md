# Implementation Plan — Workload Identity for Service Accounts

**Feature branch** `001-workload-identity` | **Checkout** detached at `688b14290a6` | **Date** 2026-12-08 | [Specification](spec.md)

## Summary

Exchange a verified workload OIDC token for a short-lived Grafana service-account credential bound to an org and an effective role. Add delegated policy administration, issuer and policy checks, and account-scoped exchange history to the existing service account experience.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Go 1.27.4 per `go.mod`, TypeScript and React with Node 26.13.0 per `.nvmrc` |
| Dependencies | Grafana HTTP routing, service accounts, authn, access control, SQLStore, signing keys, go-jose, JMESPath helpers and Prometheus. Use existing React, Grafana UI and service account state patterns. |
| Storage | SQLite, PostgreSQL and MySQL through migrations and SQLStore. Use bounded public-key caching and shared rate accounting. |
| Testing | Go unit and database integration tests, React Testing Library and Jest, Playwright acceptance, comparative request load and SQL-read counting |
| Target | Grafana OSS and Enterprise, single node and HA, Cloud subject to operator configuration |
| Performance | Zero added per-request SQL reads versus service-account Bearer auth. Compare completion rate at 2,000 authenticated requests/s. |
| Scale | 20 policies per account, 500 retained exchanges by default, 600 exchanges/min per verified issuer and subject by default |
| Constraints | Feature toggle and instance setting default off. Org disable, private issuer approval, strict org and permission boundaries, token redaction and deterministic policy selection. |

## Constitution Check

The pre-research check found an unfilled constitution template. Apply repository AGENTS.md as the concrete engineering guidance. The design keeps business logic in the Go service, follows existing SQLStore, Wire and frontend patterns, and separates backend and frontend review. It includes targeted tests for new behavior, uses synctest for time-dependent Go checks, and uses the instrumentation guide for bounded labels and registration.

The post-design check passes against those repository rules. The plan uses existing service ownership and dependencies, adds focused SQL migrations and authn integration, and defines user-visible contracts and validation. No constitution exceptions are recorded.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `pkg/services/serviceaccounts/workloadidentity/` (new) | Verification, matching, diagnostics, issuance, retention and service interfaces |
| `pkg/services/serviceaccounts/api/`, `pkg/services/serviceaccounts/database/`, `pkg/services/sqlstore/migrations/` | Scoped API, SQL transactions and indexes |
| `pkg/services/authn/clients/`, `pkg/services/authn/`, `pkg/services/accesscontrol/` | Bearer authentication, single-org identity, ceiling enforcement through permissions and role checks |
| `pkg/services/signingkeys/`, `pkg/server/` | Signing-key lifecycle and Wire providers |
| `pkg/setting/`, `conf/defaults.ini`, `pkg/services/featuremgmt/` | Operator controls and generated feature toggle |
| `public/app/features/serviceaccounts/` | Policy editor and previews, Exchanges tab, org controls |
| `specs/001-workload-identity/` | Plan, research, data model, quickstart and interface contracts |

## Design sequence

1. Define configuration, migrations and scoped permissions. Serialize policy quota changes and stop new issuance when account, org or policy state changes. Gate settings and APIs consistently.
2. Build the verifier, shared rate limiter and policy evaluator. Capture diagnostic context only after verification and independently establishing the workload binding. Implement Check issuer and Check policy through the same verifier and evaluation paths. Treat history replay as a partial preview if a condition or expression uses unavailable claims.
3. Issue signed credentials and wire the Bearer path through ordinary service-account request entry points. Reject conflicting organization selections before authorization. Load current account authority with the usual lookup budget. Apply the role ceiling to role checks, permission maps, account-specific grants and downstream identity conversion. Preserve org and actor attribution in logs, avoiding cache contamination between credentials with different roles.
4. Add history, periodic retention, metrics and Enterprise audit integration. Record successes with credential metadata alongside issuance finalization. Track duration, outcomes, key-fetch failures and issued roles with bounded labels. Keep issuer strings, account IDs and claims out of metric labels. Generate Wire and feature toggles with repository commands.
5. Add presets, live condition preview, policy management, org settings and Exchanges under the existing account UI. Carry action permissions to the UI, with server-side enforcement for all mutations and checks. Validate the full path against the acceptance matrix in the quickstart.
6. Coordinate preview with the GitHub Action and Terraform provider maintainers. Validate GitLab CI, grafanactl, Grafana Operator and Alloy against the shared contract. Client release work depends on the respective repositories. Track adoption and revocation targets with release reporting, using the dates in the spec as release assumptions.

See [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/workload-identity.md) and [validation guide](quickstart.md).
