# Contract: Workload token (`glwi_`)

Clients must treat the token as opaque. This describes it for Grafana's own code and for secret scanners (`glwi_` followed by three base64url parts).

**Header**: `alg: ES256`, `typ: glwi+jwt`, `kid: workload-identity-<yyyy-mm>-es256`

| Claim | Value |
|---|---|
| `iss` | Instance public URL (`root_url`) |
| `aud` | `grafana-workload-identity` |
| `sub` | `service-account:<uid>` |
| `jti` | Token ID, as shown in the history and logs |
| `iat`, `exp` | Issue and expiry time |
| `org` | Org ID |
| `sa` | Service account ID |
| `pol`, `gen` | Policy UID and generation |
| `role` | `None`, `Viewer`, `Editor` or `Admin` |
| `attr` | Those present of `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`; each cut to 256 bytes |

## Accepting a token

Sent as `Authorization: Bearer glwi_…`, or basic auth with user `api_key`, as for `glsa_`. All checks must pass, in this order:

1. Toggle and instance setting are on.
2. Prefix, `typ`, `alg`, `kid` prefix and signature.
3. `iss`, `aud`, `exp` (no leeway for our own tokens' expiry).
4. The org selected by the request is absent or equals `org`.
5. Policy state is at most 50 s old, contains `pol`, and its generation, org and service account match.
6. The service account exists in that org and is enabled.
7. Effective role = the lower of `role` and the current role. If they differ, the deployment supports role limits.

Any failure returns `401` and ends authentication: no later method, including anonymous access or a session cookie, is tried. The client sees `Invalid workload token`; the reason is in the server log, without the token.

Changing `root_url` invalidates issued tokens.
