# Workload Identity Validation Quickstart

This guide validates the server-side flow against a test OIDC issuer. Configure the issuer to serve standard discovery metadata and a JWKS endpoint, and configure it to sign test identity JWTs. The feature is disabled by default; enable it only in a disposable development instance for this scenario.

For entity fields and retention semantics, see [data-model.md](data-model.md). For request/response details, see [contracts/workload-identity-http.md](contracts/workload-identity-http.md).

## Prerequisites

- A Grafana development instance backed by the repository's default SQLite database or a supported SQL test database.
- A test OIDC issuer reachable from the Grafana process, with `/.well-known/openid-configuration` and a JWKS endpoint.
- A service account in one organization and a Grafana user with Admin permission on that account.
- A signed test identity with `iss`, `sub`, `aud`, `exp`, `nbf`, and claims used by the policy.
- The workload-identity instance option enabled for this local run. Keep the organization's setting enabled.

Suggested development configuration (keys to be finalized alongside the feature implementation):

```ini
[workload_identity]
enabled = true
max_lifetime = 12h
issuer_cache_ttl = 15m
exchange_rate_limit = 600
history_limit = 500
```

Use the instance's public URL as the policy audience default or set an explicit audience that is also present in the test identity's `aud` claim.

## Configure and exchange

1. As the service-account manager, create a policy using the API contract. Configure an issuer, audience, and conditions that match the valid test identity. Set a role mapping that returns `Editor` for the intended branch claim and yields no role for an unmatched branch.
2. Run the policy check with the valid identity token. Confirm signature, time, issuer, audience, each condition, and the effective role succeed. Confirm the response contains no credential.
3. Exchange the same identity:

   ```sh
   curl --fail-with-body --silent --show-error \
     -X POST "$GRAFANA_URL/api/workload-identity/exchange" \
     -H "Authorization: Bearer $OIDC_TOKEN" \
     -H 'Content-Type: application/json' \
     -d '{"serviceAccountUid":"'"$SERVICE_ACCOUNT_UID"'","requestedLifetimeSeconds":900}'
   ```

   Confirm the response includes a one-time bearer credential, credential ID, expiry, service-account UID, and `Editor` role.
4. Use the returned credential against one API action allowed to the service account. Confirm it is authorized as that service account in its own organization, and cannot access a different organization.
5. Exchange an identity for a claim value mapped to `Viewer`; confirm the returned role is Viewer. Exchange an identity where the role expression returns no role; confirm fallback to the service account's configured role.

## Reject invalid identities and enforce policy behavior

- Change the test JWT audience, issuer, signature, expiry, or not-before value one at a time. Confirm no credential is returned and the response reason identifies the validation category.
- Present a valid token that fails one claim condition. Confirm the unauthenticated caller receives a generic condition-mismatch reason without private claim values. As an authorized service-account reader, verify the exchange history entry contains the expected/actual condition diagnostic and normalized claims.
- Create two matching policies with different condition counts and verify the more specific policy wins. Give two matching policies equal condition counts and verify the later-updated policy wins.
- Disable the policy or organization and retry exchange. Confirm new issuance is denied. Verify a credential issued before the change remains accepted only until its recorded expiry.
- Create the twentieth policy and attempt a twenty-first; confirm the latter fails with a clear limit error.
- Configure a static JWKS policy for a test Kubernetes issuer that Grafana cannot reach. Confirm a correctly signed identity is accepted and a token signed by a different key is rejected.
- Generate more than the configured history bound in test traffic; confirm history returns no more than 500 most recent entries and is denied to an unauthorized reader.
- Send more than 600 exchange attempts for one issuer/subject in a minute; confirm the limit applies across server replicas and excess requests return a rate-limit response without issuance.

## Automated validation commands

After implementation, run focused backend, migration, API, and frontend checks from the repository root:

```sh
go test ./pkg/services/workloadidentity/...
go test ./pkg/services/authn/clients -run WorkloadIdentity
go test ./pkg/services/sqlstore/migrations/... -run WorkloadIdentity
pnpm exec jest --no-watch public/app/features/serviceaccounts/workload-identity
```

Expected outcome: all policy, issuer/JWKS, credential, history, access-control, and UI tests pass. The dedicated integration test should exercise a signed identity from the test issuer through exchange, then use the issued credential on an authorized API route.
