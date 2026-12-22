# Contract: Grant credential (terminal services)

Issued by `POST .../workloadaccessrequests/{name}/token` (see [api-access-v1alpha1.md](./api-access-v1alpha1.md)).

## Token format

A JWS compact-serialised JWT, signed by the cluster's service-account token signer (local key or external
signer).

```json
{
  "iss": "<--service-account-issuer[0]>",
  "aud": ["workloadaccess.access.k8s.io"],
  "sub": "system:workloadaccess:payments:war-x",
  "iat": 1797000000,
  "nbf": 1797000000,
  "exp": 1797028800,
  "jti": "<tokenID uuid>",
  "access.k8s.io": {
    "namespace": "payments",
    "name": "war-x",
    "uid": "<request uid>",
    "requesterUsername": "alice",
    "requesterUID": "<uid>",
    "tokenID": "<uuid>"
  }
}
```

- `exp` ≤ `status.approval.approvedTime + 8h`. Extensions don't need reissue (FR-042).
- No scope is embedded. Scope and state are always read live (FR-041).
- The audience `workloadaccess.access.k8s.io` is reserved. If it appears in `--api-audiences`, apiserver
  startup fails with `--api-audiences must not include reserved audience workloadaccess.access.k8s.io`. This
  stops the token from authenticating through the service-account authenticator.

## Authentication result

| Request | Result |
|---|---|
| `pods/{exec,attach,portforward}` connect in the token's namespace, or in `workload-access-system` | user `system:workloadaccess:<ns>:<name>`, groups `[system:workloadaccess, system:authenticated]`, extra `access.k8s.io/request-uid`, `access.k8s.io/requester-username`, `access.k8s.io/requester-uid`, `access.k8s.io/token-id` |
| Anything else | not authenticated (401). The token is not a general credential. |

## Use

```sh
kubectl --token="$(cat grant.jwt)" -n payments exec -it payments-api-7f9c -- sh
```

## Guarantees

- The only grant the identity receives comes from the `WorkloadAccess` authorizer, and only for the
  referenced request UID while it is Approved and covers the target and verb.
- Revoke, expiry, done and narrowing take effect within 30 s for open sessions, and immediately for new
  ones (FR-024, FR-041).
- Approve, deny, revoke, done, token and update are all rejected for `system:workloadaccess` callers (FR-011).
- Sessions record `authPath: GrantCredential` and `tokenID` (FR-043).
