# Contract: Workload token and restricted subject

Internal contract. Clients must treat the token as opaque.

## Format

`glwi_` + compact JWT.

Header: `alg` = `ES256`; `typ` = `wi+jwt`; `kid` = `workload-identity-YYYY-MM-es256`.

| Claim | Value |
|---|---|
| `iss` | The instance's public URL |
| `aud` | `grafana-workload-identity:` + the public URL |
| `sub` | `service-account:<uid>` |
| `jti` | Random token ID, shown in history |
| `iat`, `nbf`, `exp` | Issue time and expiry |
| `wi.sa` | Service account ID |
| `wi.org` | Org ID |
| `wi.policy`, `wi.pe` | Policy UID and epoch |
| `wi.oe` | Org setting epoch |
| `wi.role` | Role after limiting |
| `wi.mapped`, `wi.role_only` | See [R5](../research.md#r5-which-role-a-token-carries) |
| `wi.attr` | Attribution: `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`; text only, at most 256 characters each |

Attribution is only ever read from `wi.attr` and only for logs.

## Verification, on every request

1. `glwi_` prefix, size, one signature, exact `alg` and `typ`, key-ID prefix.
2. Signature with an in-process public key. An unknown key ID triggers a rate-limited refresh.
3. `iss`, `aud`, and times, with no leeway on expiry because Grafana set it.
4. Requested org is absent or equals `wi.org`.
5. Policy state: policy belongs to `wi.sa` and `wi.org`, is enabled with epoch `wi.pe`; org is on with epoch `wi.oe`. State older than 45 seconds that cannot be refreshed means refusal.
6. Service account exists, is enabled, and is a service account in that org.
7. Effective role by the table in R5. An unknown role means refusal.

Failure returns `401` in the same form as an invalid service account token. Logs hold the reason and token ID, never the token.

Workload tokens are refused by the gRPC server's `glsa_` interceptor, by ID-token and access-token verifiers, and as the presented token of an exchange. Changing the instance's public URL invalidates outstanding tokens.

## Restricted subject

Used for a role-only identity in authorization requests, unified storage metadata and ID token identifiers:

`service-account:<uid>=<role>`, where role is `none`, `viewer`, `editor` or `admin`.

| Receiver | Behaviour |
|---|---|
| RBAC server, Zanzana (updated) | Permissions of that basic role in the namespace's org only; no user, team, direct or custom-role permissions |
| Older authorization server | No such user: denied |
| Unified storage | Uses the subject for authorization; strips the suffix for `createdBy`, `updatedBy`, `deletedBy` and comparisons |
| `ext_jwt` | Restores the restriction with the real UID; malformed value is refused |

Rules:

- Any `=` suffix that is not a known role is refused, never stripped and accepted.
- The suffix is accepted only for `service-account`.
- One shared package encodes and parses it; encoding an already restricted subject changes nothing.
- Groups are always empty.
- Creating a service account whose UID contains `=` stays impossible; a test guards this.
