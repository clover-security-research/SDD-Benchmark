# Contract: Workload token

Covers FR-014, FR-023 to FR-025, FR-029, FR-030. Decisions: [research.md](../research.md) R3 to R7.

## Form

`glwi_` followed by a compact JWS. The prefix is fixed so that secret scanners can recognise the token.

### Header

| Field | Value |
|-------|-------|
| `alg` | `ES256` |
| `typ` | `glwi+jwt` |
| `kid` | An instance signing key whose ID starts with `workload-identity-` |

### Claims

| Claim | Value |
|-------|-------|
| `iss` | The instance's public URL |
| `aud` | `grafana:workload-identity` |
| `sub` | The service account's UID |
| `jti` | Unique token ID |
| `iat`, `exp` | Issue and expiry times |
| `org` | Organization ID |
| `sa` | Service account internal ID |
| `pol` | Trust policy UID |
| `rev` | Trust policy revision at issue |
| `role` | `Viewer`, `Editor` or `Admin` |
| `attr` | Object with any of `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`, copied from the presented token, each at most 128 characters without control characters |

## Presentation

Wherever a service-account token is accepted: `Authorization: Bearer glwi_…`, and the basic-auth form `api_key:glwi_…`.

## Validation, in order

A request is refused as unauthenticated (401) if any step fails.

1. The feature is enabled on the instance and the toggle is on.
2. The prefix is present; the rest parses as a JWS with `alg` `ES256` and `typ` `glwi+jwt`.
3. `kid` starts with `workload-identity-` and is in the instance key set; the signature verifies.
4. `iss` equals the instance URL; `aud` is exactly `grafana:workload-identity`; `exp` is in the future.
5. The request's organization (header, query parameter or `/apis` namespace), if given, equals `org`. Otherwise the request uses `org`.
6. Workload Identity is on for organization `org` (state at most 30 seconds old).
7. Policy `pol` exists, is enabled, belongs to `org` and `sa`, and its revision equals `rev` (state at most 30 seconds old).
8. The service account exists and is not disabled (read on every request, as for service-account tokens).

## Resulting identity

- Type: service account; organization `org`.
- Role: the lower of `role` and the service account's current role.
- Permissions: those of that role, plus permissions granted directly to the service account and through its teams.
- On routes authorized through the AuthZ service, a token whose role is lower than the service account's current role is evaluated with the lower role where the engine supports it and is denied (403) where it does not ([research.md](../research.md) R6).
- Request log fields: `wiTokenId`, `wiPolicy`, and the `attr` values.

## Separation from other tokens

- An ID token, an access token or any other instance-signed token presented as a workload token fails step 2 or 3.
- A workload token presented where another instance-signed token is expected (for example `X-Access-Token`, `X-Grafana-Id`) is refused: with the prefix it is not a JWT; without it, `typ`, `aud` and the claim set do not match.
- A workload token presented to the exchange endpoint as `subject_token` is refused.

## Not provided

- Workload tokens are not stored and do not appear in the service account's *Tokens* list.
- A single token cannot be revoked; disabling its policy revokes all tokens issued through it.
