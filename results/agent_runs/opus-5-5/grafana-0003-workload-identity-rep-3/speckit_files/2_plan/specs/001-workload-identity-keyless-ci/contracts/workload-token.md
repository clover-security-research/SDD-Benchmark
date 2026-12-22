# Contract: Workload Token (`glwi_`)

This contract covers FR-017 and FR-022 to FR-026. Research R-06, R-07 and R-09 explain the design choices.

## Wire format

```text
glwi_<compact JWS>
```

- Callers send it as `Authorization: Bearer glwi_…`. `Authorization: Basic base64("api_key:glwi_…")` is also accepted, for parity with `glsa_`.
- The signature algorithm is ES256. The signing key comes from `signingkeys.GetOrCreatePrivateKey(ctx, "wi", ES256)`. Its `kid` looks like `wi-YYYY-MM-ES256`.
- Secret scanners can match tokens with the regex `glwi_[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+`.

### JOSE header

```json
{ "alg": "ES256", "kid": "wi-2026-12-ES256", "typ": "glwi+jwt" }
```

### Claims

| Claim | Type | Example | Meaning |
|---|---|---|---|
| `iss` | string | `https://grafana.example.com` | `cfg.AppURL` with no trailing `/` |
| `aud` | string | `grafana:workload` | fixed value. The verifier requires it |
| `sub` | string | `service-account:ae3f9c1b-…` | the service account UID |
| `namespace` | string | `stacks-123` / `org-3` | the claims namespace for the org (`claims.OrgNamespaceFormatter`) |
| `org_id` | number | `3` | the org of the service account |
| `sa_id` | number | `42` | the service account's internal ID |
| `role` | string | `Editor` | the role granted at issue time, already capped at the service account's role |
| `pol` | string | `p-7d1c…` | UID of the trust policy that issued the token |
| `jti` | string | ULID | unique token ID, recorded in the exchange history |
| `iat`, `nbf`, `exp` | number | | `exp - iat` is at most the policy's maximum lifetime, which is at most the instance maximum |
| `att` | object | `{"iss":"https://token.actions…","sub":"repo:…","repository":"kestrel/observability-as-code","ref":"refs/heads/main","run_id":"9876"}` | attribution copied from the presented token |

#### Attribution allowlist (`att`)

`att` holds only allowlisted claims. Each value is converted to a string and cut to 256 characters:

- **GitHub**: `repository`, `ref`, `sha`, `run_id`, `run_attempt`, `workflow_ref`, `environment`, `actor`
- **GitLab**: `project_path`, `ref`, `pipeline_id`, `job_id`, `environment`, `user_login`
- **Kubernetes**: `kubernetes.io.namespace`, `kubernetes.io.serviceaccount.name`, `kubernetes.io.pod.name` (flattened from the nested `kubernetes.io` object)
- **Always**: `iss`, `sub`

## Verification on each request (authn client `auth.client.workload-identity`, priority 25)

The client runs these steps in order:

1. Check that the token has the `glwi_` prefix. Without it, `Test()` returns false and the next client is tried.
2. Parse the JWS and allow only ES256. The `kid` must start with `wi-`, and `typ` must be `glwi+jwt`.
3. Look up the `kid` in the in-memory instance JWKS (from `signingkeys.GetJWKS`). On a miss, refresh at most once every 10 seconds.
4. Verify the signature, then check `exp` and `nbf` with 0 s leeway. `iss` must equal `cfg.AppURL` and `aud` must equal `grafana:workload`.
5. Look up `(org_id, sa_id, pol)` in the snapshot. The token is rejected if the entry is missing, or if the snapshot is older than its freshness bound.
6. Resolve the org. If the request's org is `0`, use `org_id`. If the request names a different org, reject with `org-mismatch` (FR-023).
7. Set the effective role to `min(role, snapshot.SA.Role)`.
8. Build the identity: `TypeServiceAccount`, with `AuthenticatedBy = "workload_identity"`, `SyncPermissions = true` and `FetchSyncedUser = false`.
9. Add attribution fields to the request log: `wi_policy`, `wi_jti`, `wi_sub` and the `wi_<attr>` fields (FR-026).

None of these steps reads from the database (FR-024).

### Errors (`401`, errutil `Unauthorized`)

| Message ID | Public message |
|---|---|
| `workload-identity.invalid` | `Invalid workload token` |
| `workload-identity.expired` | `Expired workload token` |
| `workload-identity.revoked` | `Workload token is no longer valid` (policy, service account or org is disabled or deleted) |
| `workload-identity.org-mismatch` | `Workload token does not belong to the requested organization` |
| `workload-identity.state-stale` | `Workload token could not be validated` (the snapshot is stale, so the client fails closed) |
| `workload-identity.disabled` | `Workload identity is disabled` (toggle or setting is off) |

## Non-goals and guarantees

- No API lists workload tokens. They never appear in `GET /api/serviceaccounts/:id/tokens` (FR-027).
- No endpoint revokes a single workload token. To revoke, disable the policy or the service account (FR-025).
- A `glwi_` token is never accepted by `ext_jwt`, by the ID-token verifier, or as a session. Negative tests cover this.
