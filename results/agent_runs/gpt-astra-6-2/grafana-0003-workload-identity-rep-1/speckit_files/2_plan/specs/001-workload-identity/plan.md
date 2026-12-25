# Implementation Plan: Workload Identity for Service Accounts

**Feature** `001-workload-identity` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Let CI jobs and pods exchange an OIDC ID token for a short-lived bearer credential representing one Grafana service account in one org. Managers configure trust on the account they already manage. Put discovery, verification, policy evaluation and history behind a Go service shared by exchange and the manager's diagnostic tools. A separate authentication client verifies Grafana-issued tokens locally on subsequent requests.

## Technical Context

| Area | Baseline and design target |
| --- | --- |
| Platform | Grafana OSS/Enterprise server, multi-replica Cloud and self-managed deployments. Go 1.27.4, React and TypeScript in the pnpm workspace. |
| Dependencies | Existing go-jose v4, Grafana signingkeys and secrets services, JMESPath, HTTP client provider, Wire, RBAC, Prometheus and Grafana UI. |
| Storage | Additive SQL migrations for SQLite, PostgreSQL and MySQL. Exchange reads authoritative policies. Bearer verification uses only local public keys and signed fields. |
| Scale | 20 policies per account, 500 history entries per account by default, 600 exchanges/minute per verified issuer and subject. Measure at 2,000 authenticated requests/second. |
| Testing | Go unit tests with synctest, httptest OIDC issuer, SQL matrix, HTTP and authentication integration tests, React Testing Library, Jest and client acceptance runs. |

## Constitution Check

Before research, the checked-in constitution is an unratified template with no operative gates. Apply AGENTS.md requirements for focused changes, new functionality tests, instrumentation review, generated artifacts and separate frontend/backend PRs. Post-design review passes those checks at design level. The plan introduces no new module or service deployment. Runtime and performance acceptance require implementation.

## Project Structure

| Repository location | Planned responsibility |
| --- | --- |
| specs/001-workload-identity/ | [Research](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/interfaces.md), [client contract](contracts/clients.md) and [validation guide](quickstart.md). |
| pkg/services/serviceaccounts/ | New workloadidentity package for exchange, checks, history and issuance. Extend api, database, manager and service interfaces using existing org and UID resolution. |
| pkg/services/sqlstore/migrations/ | Register portable additive schema and indexes, migrate grants. |
| pkg/services/authn/clients/, pkg/services/authn/authnimpl/, pkg/services/accesscontrol/, pkg/registry/apis/iam/ | Authenticate, propagate role and attribution, update resource permission mappings. |
| pkg/services/signingkeys/, pkg/infra/httpclient/, pkg/services/secrets/ | Reuse instance signing, configured network transport and credential encryption. |
| pkg/services/featuremgmt/, pkg/setting/, conf/defaults.ini, pkg/server/ | Toggle, configuration, dependency registration and background workers. |
| pkg/middleware/loggermw/, pkg/infra/usagestats/ | Request attribution and service-account usage classification. |
| public/app/features/serviceaccounts/ | Account editor, Exchanges and org setting. Colocate components and tests. |

## Implementation sequence

1. **Introduce storage and permissions (FR-001, 011–014).** Add tables and indexes before readers or writers deploy. Resolve account UID to org-scoped internal ID with the existing account middleware. Register trust read/write in OSS account grants, fixed roles and IAM mappings. Reconcile existing direct and team grants, including older granular read grants. Put backend availability behind workloadIdentity and the instance setting. Resolve org issuance independently.
2. **Build a shared evaluator (FR-002–008, 013).** Read the untrusted issuer only to look up eligible policies. Fetch solely from configured issuers through the standard outbound transport, including private issuers. Require HTTPS, exact metadata issuer, trusted TLS, checked redirect destinations, bounded responses and timeouts. Never follow token-specified key URLs. Accept only compatible asymmetric signing keys and algorithms. Verify each distinct trust source before using claims for matches or disclosure. Handle scalar/list audiences, required expiry, optional not-before and 60-second time leeway. Use one evaluator for checks and issuance.
3. **Select and issue (FR-005–009, 011, 014).** Evaluate all candidates, sort matches by condition count descending, update time descending and UID ascending. Map the selected policy's role. Fail on an unsupported result. Serialize final eligibility with administrative writes, revalidate policy versions and candidate ordering after evaluation, and restart selection on changes. Keep network calls outside this transaction. Count verified attempts atomically across replicas. Sign with a workload-specific key and commit attributable history before returning success. Record terminal outcomes once.
4. **Authenticate requests (FR-010, 015).** Register a prefix-specific authn client ahead of APIKey and exclude glwi_ from its catch-all. Keep validation available for outstanding tokens during issuance shutdown. Load dedicated verification keys at startup and distribute rotation keys ahead of activation, keeping old keys through the longest outstanding expiry. Verify purpose, issuer, audience, algorithm, signature, required identifiers and expiry. Populate the service-account requester and org from signed claims, rejecting a conflicting org selection before downstream routing. Skip account hydration, static-key activity hooks and role synchronization. Preserve account-scoped grants through normal authorization. Partition effective-permission caches and in-flight lookups by account, org and mapped role in both legacy and delegated authorization paths. Carry attribution through the request context, usage reporting and audit.
5. **Deliver diagnostics and UI (FR-001–002, 009, 011–015).** Implement thin HTTP routes and publish their schema before the separate frontend PR. Render read/write controls from scoped access metadata. Use the same evaluator for manager checks and live preview, debounce requests and discard stale responses. Record stable IDs for request correlation. Log each exchange once under workloadidentity, emit enterprise audit events through an injected adapter with an OSS noop, and register metrics once with the injected registry. Review against contribute/backend/instrumentation.md. Label exchange counts by issuer kind/outcome, fetch errors by kind, issuance by role. Use a seconds histogram for exchange duration. Keep unbounded IDs, URLs and claim values out of labels.
6. **Ship clients and verify (FR-016, SC-001–005).** Coordinate the Action and Terraform releases for public preview. Verify CLI renewal, GitLab jobs and Kubernetes consumers against the same server fixtures. Run the validation guide on an isolated instance before enablement. Publish backend/API changes first, then the UI and external releases. Run make gen-go, make gen-feature-toggles and make swagger-gen with respective backend changes, and make i18n-extract for UI strings.

## Rollout and measurement

Keep self-managed issuance disabled by default. Operators can stop new issuance per org or instance while outstanding credentials expire. Deploy tolerant readers and schema before enabling mixed-version fleets, and enable only when every serving node can validate workload tokens. Preserve schema and verification keys during rollback. The spec lists dogfood December 14, 2026 as a target, not a confirmed result. Partner preview targets January 18, public preview February 10 (13.2), Cloud enablement March 1 and GA May 12 (13.4). Gate promotion on the compatibility matrix and SC-004 load comparison. Time delegated setup from entry to first successful call (median under ten minutes). With Cloud and secret-scanning owners, compare adopting Terraform stacks to all active Terraform stacks by Q3 2027 (30%) and comparable annual revocations to the 4,870 baseline (at most 2,435).
