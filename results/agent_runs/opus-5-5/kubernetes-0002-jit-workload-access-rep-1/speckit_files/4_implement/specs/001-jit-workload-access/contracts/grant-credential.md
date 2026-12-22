# Contract: Grant credential

## Issuance

`POST /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests/{name}/token` — see [api-access-v1alpha1.md](./api-access-v1alpha1.md#token-subresource). Audited (subresource `token`, annotation `access.k8s.io/token-jti`). Multiple tokens per request are allowed; all die with the request (FR-033(f)).

## Token

JWT (JWS compact), signed by the kube-apiserver service-account signer (local key or `ExternalServiceAccountTokenSigner`); verifiable with the cluster's existing service-account JWKS.

```json
{
  "iss": "<--service-account-issuer>",
  "aud": ["access.k8s.io/workload-access"],
  "sub": "system:workloadaccess:payments:inc-4821",
  "iat": 1797120000, "nbf": 1797120000,
  "exp": "<= firstApprovalTime + min(8h, cluster max duration)",
  "jti": "<uuid>",
  "access.k8s.io": {
    "namespace": "payments", "name": "inc-4821", "uid": "<request uid>",
    "requester": {"username": "alice@example.com", "uid": "<user uid>"}
  }
}
```

No scope (targets/verbs) is embedded; scope is read from live request state on every use (FR-033(c)).

## Authentication result

Bearer token accepted by the workload-access token authenticator (added to the authenticator union when the gate is on). The service-account authenticator rejects it (audience not in `--api-audiences`).

```text
user.Info{
  Name:   <requester.username>,
  UID:    <requester.uid>,
  Groups: ["system:authenticated"],
  Extra: {
    "authentication.kubernetes.io/workload-access-request-uid":  ["<request uid>"],
    "authentication.kubernetes.io/workload-access-request-name": ["<ns>/<name>"],
    "authentication.kubernetes.io/credential-id":                ["JTI=<jti>"],
  },
}
```

Authorization then goes through the credential-scope guard ([authorization.md](./authorization.md#credential-scope-guard-wraps-the-whole-union)).

## Validity guarantees

| Event | Effect on credential |
|---|---|
| Approved extension | Keeps working until new effective end; no reissue (`exp` already at the 8 h cap). |
| Target/verb removed | Removed scope refused on next use; open sessions on it closed ≤30 s. |
| Revoke / relinquish / expiry | All uses refused (authorizer NoOpinion → guard Deny); open sessions closed ≤30 s. |
| Request deleted or recreated with same name | Refused (UID mismatch). |
| Apiserver unsynced after restart | Refused with retry message; never allowed on token alone. |
| `firstApprovalTime + 8h` passes | JWT `exp` — rejected at authentication. |
