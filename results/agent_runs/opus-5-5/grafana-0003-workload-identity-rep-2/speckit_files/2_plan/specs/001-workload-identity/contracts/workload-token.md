# Contract: Workload Token (`glwi_`)

**Requirements**: FR-017, FR-021 – FR-025, FR-037.

## Wire format

```text
glwi_<compact JWS>
```

- Prefix `glwi_`: secret scanners recognize it (FR-022). Scanner regex: `glwi_[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+`.
- The JWS is signed with **ES256** using the instance key that `signingkeys` creates under prefix `wi`.

### Header

```json
{ "alg": "ES256", "kid": "wi-<signingkeys id>", "typ": "glwi+jwt" }
```

### Claims

| Claim | Example | Meaning |
|---|---|---|
| `iss` | `https://grafana.example.com` | instance root URL (`cfg.AppURL`) |
| `aud` | `grafana:workload-identity` | fixed; domain separation |
| `sub` | `service-account:ci-dashboards-uid` | service account UID |
| `jti` | `wit_01JF…` | unique token ID (shown in the Exchanges tab and request logs) |
| `iat`, `nbf`, `exp` | unix seconds | `exp - iat` = granted lifetime |
| `org_id` | `1` | bound org |
| `namespace` | `default` / `stacks-123` | from `claims.OrgNamespaceFormatter` |
| `sa_id` | `42` | numeric service account ID (avoids a lookup) |
| `policy_uid` | `p_abc123` | trust policy used |
| `role` | `Viewer` \| `Editor` \| `Admin` \| `None` | granted role (already capped) |
| `attr` | `{"repository":"kestrel/observability-as-code","ref":"refs/heads/main","run_id":"123","sub":"repo:kestrel/…"}` | attribution copied from the OIDC token when present: `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`; each value is a string ≤ 256 chars |

## Acceptance rules (authn client `workload_identity`)

A request with `Authorization: Bearer glwi_…` is accepted only if **all** of these hold:

1. The prefix is `glwi_`, and the rest is a JWS with `typ == glwi+jwt`, `alg == ES256`, and a `kid` that starts with `wi-` and is found in the instance JWKS.
2. The signature is valid, `aud == grafana:workload-identity`, `iss == cfg.AppURL`, and `exp`/`nbf` are valid (leeway 0 s for Grafana-issued tokens).
3. The feature toggle, `[workload_identity] enabled` and the org switch are all on.
4. The revocation snapshot ([data-model §6](../data-model.md#6-revocationsnapshot-in-memory-per-replica-ttl-30-s)) shows that the policy exists and is enabled, and that the service account exists and is enabled.
5. If the request selects an org (`/apis/.../namespaces/<ns>`, `?orgId=`, `?targetOrgId=` or `X-Grafana-Org-Id`), that org is the token's `org_id`.

**Resulting identity**: service account `sa_id` in `org_id`, with role `min(token.role, current saRole)`. RBAC permissions are those of a service account with that role plus its own managed and fixed role assignments. This is the same evaluation as a `glsa_` token (FR-023).

**Rejection**: `401` with the standard Grafana authn error body. Message IDs: `workloadidentity.token-invalid`, `workloadidentity.token-expired`, `workloadidentity.token-revoked`, `workloadidentity.org-mismatch`.

**Never accepted elsewhere**: The ID-token verifier, the ext-JWT client and the API-key client refuse `glwi_` tokens (FR-022). The API-key client's `Test()` returns false for the `glwi_` prefix.

## Request log fields (FR-037)

`Request Completed` log lines for requests authenticated with a workload token add: `wi_token_id`, `wi_policy_uid`, `wi_repository`, `wi_ref`, `wi_run_id`, `wi_project_path`, `wi_pipeline_id`, `wi_sub`. Fields without a value are left out.
