# Contract: Management API

For signed-in users. `{sa}` is a service account ID or UID, resolved within the caller's org. When the feature is off, every route returns `404`. Errors use Grafana's `errutil` format with a stable `messageId`. Fields and limits are defined in [data-model.md](../data-model.md).

`read` and `write` mean `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` on `serviceaccounts:id:{sa}`.

| Method and path                                               | Permission                                    | Purpose                                              |
| ------------------------------------------------------------- | --------------------------------------------- | ---------------------------------------------------- |
| `GET /api/serviceaccounts/{sa}/trust-policies`                | read                                          | List                                                 |
| `POST /api/serviceaccounts/{sa}/trust-policies`               | write                                         | Create; `201`                                        |
| `GET /api/serviceaccounts/{sa}/trust-policies/{uid}`          | read                                          | Get one                                              |
| `PUT /api/serviceaccounts/{sa}/trust-policies/{uid}`          | write                                         | Replace; needs `version`, `409` if stale             |
| `DELETE /api/serviceaccounts/{sa}/trust-policies/{uid}`       | write                                         | Delete                                               |
| `POST /api/serviceaccounts/{sa}/trust-policies/{uid}/enable`  | write                                         | Enable                                               |
| `POST /api/serviceaccounts/{sa}/trust-policies/{uid}/disable` | write                                         | Disable and revoke; needs no `version`               |
| `POST /api/serviceaccounts/{sa}/trust-policies/check-issuer`  | write                                         | Check issuer                                         |
| `POST /api/serviceaccounts/{sa}/trust-policies/{uid}/check`   | write                                         | Check policy                                         |
| `GET /api/serviceaccounts/{sa}/workload-identity-exchanges`   | read                                          | History; `limit`, `before`, `referenceId`, `outcome` |
| `GET /api/workload-identity/settings`                         | signed in, with `read` on any service account | Org state, instance limits, default audience         |
| `PUT /api/workload-identity/settings`                         | `write` on `serviceaccounts:*`                | `{"enabled": false}` for the org                     |

Every handler loads the service account with the caller's org, and every policy or history query filters by org and service account. A policy of another account returns `404`.

## Trust policy

```json
{
  "uid": "aeb1c2d3e4f5g6",
  "name": "observability-as-code",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [{ "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" }],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "trustAllWorkloads": false,
  "version": 3,
  "tokensRevokedAt": null,
  "createdBy": "user:fe1xejlha91abc",
  "created": "2027-02-10T09:00:00Z",
  "updated": "2027-02-10T09:00:00Z"
}
```

Write requests omit `uid`, `tokensRevokedAt`, `createdBy`, `created` and `updated`. `audience` defaults to `root_url` without its trailing slash. Setting `enabled` to false with `PUT` also revokes. Validation errors list each field with its reason.

## Check issuer

Request: `{"issuer": "https://gitlab.halvorsen.example"}`. This always returns `200`, with the outcome in the body.

```json
{ "ok": true, "metadata": { "issuer": "…", "jwks_uri": "…" }, "keys": [{ "kid": "…", "kty": "RSA", "alg": "RS256" }] }
```

```json
{ "ok": false, "step": "discovery", "failure": "not_permitted", "httpStatus": null }
```

- `step`: `discovery` or `keys`.
- `failure`: `not_permitted`, `name_not_found`, `connection`, `certificate`, `http_status`, `invalid_content`, `issuer_mismatch`.
- Only recognised metadata fields and public key parameters are returned. No address, body or header is included. For `not_permitted`, the UI tells the manager to contact the operator.

## Check policy

Request: exactly one of `{"token": "…"}` or `{"exchangeId": 123}`. The history entry must belong to the same service account.

```json
{
  "matched": false,
  "source": "token",
  "checks": [
    { "check": "issuer", "result": "pass", "expected": "…", "actual": "…" },
    { "check": "signature", "result": "pass" },
    { "check": "time", "result": "pass" },
    { "check": "audience", "result": "pass", "expected": "…", "actual": ["…"] },
    {
      "check": "condition",
      "claim": "repository",
      "operator": "equals",
      "result": "fail",
      "expected": "kestrel/observability-as-code",
      "actual": "brightline/dashboards-v2"
    }
  ],
  "role": null,
  "roleReason": null
}
```

`result` is `pass`, `fail` or `skipped`. For a history entry, signature and time are `skipped`. For a disabled policy, signature is `skipped` unless keys are cached or pasted, because Grafana contacts issuers only for enabled policies. If the policy matches, `role` holds the result, or `roleReason` holds an exchange reason. The token is never stored or logged.

## History entry

`id`, `referenceId`, `time`, `policyUid`, `policyName`, `outcome` (`success` or `failure`), `reason`, `issuer`, `subject`, `claims`, `claimsTruncated`, `checks`, and for successes `tokenId`, `role`, `tokenExpires`.

## Permission assignment

| Holder                                                    | read           | write          |
| --------------------------------------------------------- | -------------- | -------------- |
| Edit on the service account                               | yes            | no             |
| Admin on the service account                              | yes            | yes            |
| Org admin (fixed service account reader and writer roles) | all in the org | all in the org |
