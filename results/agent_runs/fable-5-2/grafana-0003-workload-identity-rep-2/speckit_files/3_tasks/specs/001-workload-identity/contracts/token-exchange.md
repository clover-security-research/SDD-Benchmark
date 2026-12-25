# Contract: Token Exchange

Consumed by workloads and by client integrations delivered in other repositories (GitHub Action, GitLab CI component, Terraform provider, `grafanactl`, Grafana Operator, Alloy).

## Request

```http
POST /api/workload-identity/token
Content-Type: application/x-www-form-urlencoded
```

No Grafana authentication. Any `Authorization` header or session cookie is ignored. Body at most 64 KiB.

| Parameter | Required | Value |
|-----------|----------|-------|
| `grant_type` | yes | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | The platform-issued JWT, at most 16 KiB |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:jwt` or `urn:ietf:params:oauth:token-type:id_token` |
| `requested_token_type` | no | If present, `urn:ietf:params:oauth:token-type:access_token` |
| `service_account` | no | Service account UID. Restricts evaluation to that account's policies |
| `lifetime_seconds` | no | Positive integer. Values above the policy maximum are reduced to it |

## Success: `200 OK`

Headers: `Content-Type: application/json`, `Cache-Control: no-store`.

```json
{
  "access_token": "glwi_eyJhbGciOiJFUzI1NiIs...",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": { "uid": "fe1xejlha91xce", "name": "ci-dashboards" },
  "org_id": 3,
  "role": "Editor"
}
```

`expires_in` = smallest of the policy maximum, the instance ceiling and `lifetime_seconds`.

## Errors

Body: `{"error": "<code>", "error_description": "<text>"}`.

| Status | `error` | When |
|--------|---------|------|
| 400 | `invalid_request` | Missing or unsupported `grant_type`, `subject_token_type` or `requested_token_type`; missing, oversized or unparseable `subject_token`; `lifetime_seconds` zero, negative or not an integer |
| 400 | `invalid_grant` | Verification failed, or no policy matched, or role mapping returned an unsupported value |
| 403 | `access_denied` | Workload Identity is disabled in the instance configuration |
| 404 | — | The `workloadIdentity` feature toggle is off (route not registered) |
| 429 | `slow_down` | Rate limit reached; `Retry-After` header gives seconds |

### `invalid_grant` descriptions

**Verification failure** (nothing about policies, service accounts or orgs is included):

```text
token verification failed: <reason>
```

`<reason>` is one of: `issuer is not trusted`, `unsupported signing algorithm`, `signature is not valid`, `token is expired`, `token is not yet valid`. The first is returned without contacting the issuer.

**No policy matched** (only after signature and validity are verified, and only for policies whose own key source verified the token):

```text
no trust policy matched (2 evaluated)
- policy "deploy-main" on service account "ci-dashboards" in org 3 "Brightline":
    repository: expected "brightline/dashboards", got "brightline/dashboards-v2"
- policy "deploy-release" on service account "ci-release" in org 3 "Brightline":
    audience: expected "https://grafana.brightline.example", got ["https://other.example"]
    ref: expected glob "refs/tags/v*", got "refs/heads/main"
```

Rules: `expected`/`got` use JSON string quoting; a missing claim reads `got nothing`; an `in` condition reads `expected one of [...]`. At most 10 policies are listed, those with the fewest failed checks first, followed by `and N more` when applicable. With `service_account` set, only that account's policies are evaluated and listed.

**Role mapping**:

```text
role mapping of policy "deploy-main" returned unsupported role "GrafanaAdmin"
```

## Behavioural guarantees

- A token satisfies a policy only if `iss` equals the policy issuer exactly, `aud` (string or list) contains the policy audience exactly, and every condition holds.
- Among matching policies the one with the most conditions wins; ties go to the most recently updated.
- Policies that are disabled, on a disabled or deleted service account, or in an org with Workload Identity turned off are never evaluated.
- `exp` and `nbf` are checked with 60 seconds of leeway. Unsigned tokens and symmetric algorithms are never accepted.
- The role is the service account's role, or the mapped role when the mapping returns `Viewer`, `Editor` or `Admin`, never higher than the service account's role.
- The presented and issued tokens are never written to logs or history.

## Client guidance

Send the returned `access_token` as `Authorization: Bearer <token>`. Exchange again shortly before `expires_in` elapses. To act in several orgs, exchange once per org against a service account in each.
