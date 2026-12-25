# Contract: Workload token (`glwi_`)

Format `glwi_<compact JWS>`; accepted as `Authorization: Bearer` (or basic-auth password) on every route accepting service-account tokens.

Header: `alg`, `kid` (instance signing key), `typ=JWT`.
Claims: `iss` (root URL), `aud` (`grafana-workload-identity`), `sub` (`service-account:<uid>`), `org`, `sa`, `role`, `pol` (policy uid), `jti`, `iat`, `nbf`, `exp`, and attribution claims copied when present: `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `subject`.

Verification: signature via signing keys JWKS; exp/nbf; `pol`/`sa`/`org` not in revocation snapshot; snapshot age ≤ 60 s; effective role = min(`role`, SA current role). `X-Grafana-Org-Id` is ignored for these identities. Token never appears in the SA token list.
