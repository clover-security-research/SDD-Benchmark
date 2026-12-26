# Implementation Plan: Workload Identity for Service Accounts

**Feature** `001-workload-identity` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [spec.md](./spec.md)

## Summary

Let a delegated account manager trust a CI job or Kubernetes service account and give each matching run a short-lived Grafana bearer credential. Keep discovery, policy evaluation, authorization to issue, and exchange history on the exchange path. On each subsequent request Grafana verifies its own signature locally and constructs the service-account identity in the signed org.

## Technical Context

| Area | Choice and constraint |
| --- | --- |
| Platform | Grafana OSS/self-managed and Cloud, with Enterprise audit integration. Go 1.27.4 backend, TypeScript/React frontend, Node from .nvmrc and pnpm from package.json. |
| Dependencies | Grafana routing, Wire, authn, accesscontrol, signingkeys, secrets, SQLStore and go-jose/v4. Use Grafana UI, i18n, existing account feature request and permission patterns. |
| Storage | Additive SQLite, PostgreSQL and MySQL migrations. Existing service-account identity remains authoritative. Persist policy revisions, org settings and protected exchange records. |
| Scale | At most 20 policies per account, 500 history entries per account by default, ten-minute pruning. Index exact issuer candidate lookup; targeted lookup also restricts account. Zero SQL reads per workload bearer authentication, including cold requests at 2,000 requests/s. |
| Verification | Go table tests, testing/synctest, controlled TLS discovery server, SQL matrix, Jest/React Testing Library and real issuer/client scenarios. |

## Constitution Check

**Before research:** The checked-in constitution contains unratified template placeholders. It supplies no project-specific gates. Apply the repository instructions on scoped changes, test coverage, separate frontend/backend delivery, generated files and instrumentation.

**After design:** Pass. The design uses existing auth, SQL, RBAC and UI packages, additive migrations, and separate backend and frontend changes. Tests cover all supported databases, authentication and scoped UI behavior. Metric registration follows contribute/backend/instrumentation.md. No exception or complexity waiver is required.

## Project Structure

| Location (relative to repository root) | Responsibility |
| --- | --- |
| specs/001-workload-identity/ | [Research](./research.md), [data model](./data-model.md), [HTTP contract](./contracts/http.md), [client contract](./contracts/clients.md), [validation guide](./quickstart.md) |
| pkg/services/serviceaccounts/workloadidentity/ (new) | Policy store, exchange coordinator, issuer resolver, evaluator, issuer/verifier adapters, diagnostics, metrics and pruning worker |
| pkg/services/serviceaccounts/api/ and pkg/api/ | Thin request binding, scoped administration, separate sessionless POST registration and runtime route documentation |
| pkg/services/authn/clients/ and pkg/services/authn/authnimpl/ | Bearer classification, local verification, identity construction and auth hook registration |
| pkg/services/accesscontrol/, pkg/services/serviceaccounts/manager/ | Account action sets, UID scope resolution, fixed roles, access metadata and delegated permissions |
| pkg/services/sqlstore/migrations/, pkg/services/secrets/ | Portable schema and protected history inputs, including encryption-key rotation support |
| conf/defaults.ini, pkg/setting/, pkg/services/featuremgmt/, pkg/server/ | Operator config, feature toggle, service and background worker wiring |
| public/app/features/serviceaccounts/ | Account detail, policy editor and Exchanges, org Settings, typed request state and component tests |

## Delivery design

1. **Authority and configuration (FR-001, 005, 011, 012).** Gate issuance and administration on workloadIdentity and [workload_identity] enabled, default off for self-managed. Expose operator settings for lifetime ceiling (12h), JWKS freshness (15m), per-issuer/subject requests per minute (600) and history depth (500). Validate settings at startup. Default new policies to min(1h, ceiling). Store org availability separately and include it in every exchange decision. Add serviceaccounts.trustpolicies:read/write as two distinct scoped actions. Preserve legacy read grants, add View where absent, retain Edit behavior and extend Admin, including team and org grants. Update corresponding access-control translations and account metadata. Use the authenticated org on every manager operation including rechecks.
2. **Resolve and evaluate (FR-003–009, 013).** Share one evaluator between exchange and check. Bound input size, require subject, exact configured issuer, required expiration and valid signature, and check nbf with 60s leeway. Verify against the candidate's configured key source. For discovery, cache keys for 15m and on unknown kid coalesce one forced discovery plus JWKS fetch per issuer per 30s, including failures. Coordinate the cooldown across replicas via an expiring store lease and publish refreshed results by source. Never substitute another policy's static key set. After verification, enforce the instance-wide limiter keyed on exact issuer and subject using an atomic shared minute counter with expiry. Require exact audience membership and AND all conditions. Match case-sensitive strings, list membership and anchored whole-string globs (wildcards may span slashes); reject malformed patterns. Apply deterministic ordering and mapping from the data model. An invalid nonempty mapping on the winner rejects issuance. Use a single policy-independent pre-verification request-size and concurrency bound to protect upstream work.
3. **Issue and authenticate (FR-006, 009, 010, 015).** Recheck revisions and gates after network calls. Persist success and protected input in the issuance transaction and return the credential only after commit. Verify local workload key, token type, issuer, audience, expiry and required signed identity fields before populating authn.Identity. Bind only the signed org, role and permission snapshot. Ensure cold-start key readiness before serving and keep old verification keys through expiry. Bypass API-key last-used updates and SQL-backed sync hooks. Propagate service-account type, numeric ID, UID, workload token ID and available attribution fields into request context, audit and usage paths. Test bearer routing and rejection with other configured auth clients active. An issued bearer remains usable through expiry after policy, account or org exchange disablement.
4. **Diagnostics and operations (FR-009, 013, 014, 016).** Save verified failures once per attributable account and encrypted historical inputs for manager-only server-side revalidation. A check produces an evaluation without issuing or recording an exchange. Run bounded pruning in Grafana's background service lifecycle. Use the workloadidentity structured logger for each exchange and existing request logging hooks for attribution. Wire Enterprise audit delivery through an injectable event sink for successful exchanges and policy mutations, with an OSS no-op. Register counters for exchanges (issuer kind/outcome), issuer fetch errors (kind), issuance (role), and a duration histogram in seconds through the injected Prometheus registerer once. Use bounded enumerations and an unknown kind. Keep credentials and full claims out of logs, labels and audit payloads.
5. **Management UI (FR-002, 011–014).** Extend ServiceAccountPage below Tokens using the resolved account and its scoped access metadata. Add a policy list, preset editor with live condition preview, issuer and policy checks, and a separate Exchanges view. GitHub Actions fixes the issuer to https://token.actions.githubusercontent.com and suggests repository/ref/environment. GitLab.com fixes https://gitlab.com and self-managed GitLab takes a base URL; both suggest project_path/ref. Kubernetes suggests sub and supports pasted public keys. Generic OIDC takes an issuer URL. Preserve the configured root URL exactly as the default audience. Show what zero conditions will trust. Render read-only views for viewers and mutation controls for managers. On the org service-account list expose Settings to org admins. Feature-detect the backend and tolerate mixed-version rollout.
6. **Interoperability and rollout (FR-017).** Publish the shared exchange fixtures and client contract to consumer maintainers. Sequence backend behind the default-off gate, then frontend, then client releases. Verify mixed-version clusters have workload-aware authenticators on every serving node before enabling issuance. Disabling issuance provides rollback while existing bearers drain. Generate Wire, feature-toggle and Swagger outputs when their respective inputs change. Follow the spec's partner, public preview and GA targets, tracking independently released clients separately.

## Validation and outcome measurement

- Exercise candidate ties including identical update times, explicit target misses, parallel 20th/21st creates, cross-org isolation, multi-audience tokens, clock boundaries, key rollover, shared refresh cooldown, stale state after disable, mapped roles and role fallback. Test overlapping issuer strings with independent key sources.
- Run store integration tests on SQLite/MySQL/PostgreSQL, including concurrent mutations and idempotent pruning. Verify old managed tokens, account pages and default-off behavior. Cover readers, team managers and org admins at HTTP and UI boundaries.
- Run a SQL-counting test through the full HTTP authentication middleware and benchmark with representative permission sets, cold replicas and realistic ingress header limits. Gate preview on the zero-read target and successful use through supported ingress. Run the five preset scenarios and diagnostic exercise in [quickstart.md](./quickstart.md) for SC-004/005.
- For SC-003, time delegated managers from opening the account to the first successful job and require a median under ten minutes. For SC-001, use Cloud adoption reporting to measure workload-auth stacks divided by active Terraform-provider stacks by Q3 2027 (target 30%). Compare annual secret-scanner revocations against 4,870 (target at most 2,435) for SC-002. Keep adoption measurement out of per-account metric labels.
