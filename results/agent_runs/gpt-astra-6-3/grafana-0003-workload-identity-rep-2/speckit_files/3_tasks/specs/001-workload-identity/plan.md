# Implementation Plan: Workload Identity for Service Accounts

**Branch** 001-workload-identity (detached checkout) · **Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Exchange signed CI and cluster identities for short-lived service-account grants. Keep policy selection and evidence storage on the exchange path. Verify subsequent requests locally and apply Grafana permissions using the issued role. Deliver backend and UI separately behind the same availability controls.

## Technical Context

- **Language and platform** Go 1.27.4 Grafana server on self-managed and Cloud deployments, TypeScript 6 and React browser UI with Node 26.13.0 and pnpm 12.21.0.
- **Dependencies** Wire, Grafana routing, authn and access control, secrets service, go-jose/v4, gobwas/glob, JMESPath, Prometheus, Grafana UI and existing Redux state.
- **Storage** Grafana SQL across SQLite, PostgreSQL and MySQL. Replica-local signing material and shared exchange controls.
- **Testing** Go testing/synctest, SQL matrix, Jest and React Testing Library, Playwright and comparative fleet load tests.
- **Scale and constraints** 20 policies per account, 500 retained attempts by default, 2,000 authenticated requests/s with zero authentication storage reads and no extra failures. Existing grants survive issuance shutdown until expiry.

## Constitution Check

Before research the constitution contained only unfilled template examples. No ratified gates apply. Repository checks pass at design stage through scoped ownership, independent frontend and backend delivery, tests, generated configuration and metric review. After design the same checks pass. No changes to shared storage protocols, external clients or static token semantics are required.

## Project Structure

### Documentation (this feature)

Under specs/001-workload-identity/ see [research.md](research.md), [data-model.md](data-model.md), [contracts/http.md](contracts/http.md) and [quickstart.md](quickstart.md) alongside this plan and the input specification.

### Source Code (repository root)

```text
conf/defaults.ini
pkg/
  setting/                         operator configuration
  services/
    featuremgmt/                   workloadIdentity
    serviceaccounts/
      api/                         scoped handlers
      manager/                     permissions and account lifecycle
      workloadidentity/            new evaluator, exchange, history and SQL store
    sqlstore/migrations/           additive schema
    authn/{clients,authnimpl}/     bearer client, registration and sync
  server/                          Wire providers and background cleanup
public/app/features/serviceaccounts/
  ServiceAccountPage.tsx
  ServiceAccountsListPage.tsx
  components/
  state/
```

Keep domain logic in the new service. Inject a narrow local verifier into authn to avoid coupling request authentication to account persistence. Colocate tests with each package.

## Implementation design

1. **Controls and management (FR-001–005, 011, 015)** Register workloadIdentity and proposed [workload_identity] settings enabled=false, max_ttl=12h, discovery_cache_ttl=15m, history_size=500, attempts_per_minute=600 and signing_key_file. Validate positive bounds. Default policy seconds to min(3600, operator cap). Apply the model's transactional limits and management contract. Regenerate with make gen-feature-toggles and make gen-go.
2. **Exchange (FR-006–013)** Bound form and JWT sizes. Use unverified issuer and subject only for candidate lookup and throttling. Filter active owners, opt-ins and optional UID before outbound work. Apply operator egress policy at each DNS resolution, connection and redirect for discovery and advertised JWKS, including manager checks. Permit approved private destinations. Require TLS, matching metadata issuer, timeouts and bounded responses. Cache per exact issuer, coalesce misses and force one refresh on unknown kid under a shared 30-second cooldown. Offline policies never fetch. Allow only configured asymmetric signing algorithms compatible with the selected key. Ignore token-provided key locations.
3. **Selection** Require verified nonempty subject, exact issuer and expiry, enforcing exp and optional nbf with 60 seconds of leeway. Match scalar or array audience exactly and evaluate all conditions. Sort complete matches by condition count descending, updated time descending and UID ascending. Evaluate only the winner's expression. Absent or empty result inherits the basic role. Accept only Viewer, Editor or Admin overrides. Errors terminate selection. Sign for the minimum of requested, policy and current operator seconds. Share evaluation with dry runs and keep signing outside that evaluator.
4. **Requests (FR-014, 018)** Register a glwi_ client before API key handling and exclude the prefix from fallback. Validate purpose, algorithm, key ID, signature, issuer, audience, expiry without leeway and org header. Preload verification keys on every replica before switching signers and retain old keys through the longest outstanding expiry. Build TypeServiceAccount identity without FetchSyncedUser or static last-used updates. Preserve account and team grants through normal authorization. Ensure permission sync uses the issued basic role and partitions caches by org, account and issued role. Preserve usage and audit attribution. Deploy verification fleet-wide before issuance and retain it during rollback.
5. **Operations (FR-012–017)** Log every attempt with sanitized reason and available attribution. Propagate org, account, policy, grant ID, repository, ref, run ID, project path, pipeline ID and subject into request logs. Emit enterprise audit events for policy changes and successful grants via an injectable sink. Register exchange counters by preset kind and outcome, duration histogram, fetch failures by kind and issuance by bounded role once per registry per contribute/backend/instrumentation.md. Use unknown buckets and keep identifiers out of labels.
6. **UI and rollout** Implement the contract in account page components with separate Redux requests for policies and history. Hide unavailable controls on older servers. Validate all stories before enabling. Review mapped privilege elevation and diagnostic disclosures before preview. Coordinate external clients against the contract and dates in the spec. Track SC-005 via Cloud stack adoption among active Terraform stacks and SC-006 via annual secret-scanning reports, outside request metrics.
