# Contract: authenticating with a federated token

How kube-apiserver treats a bearer token when the `WorkloadIdentityFederation` feature gate is on.
Applies equally to direct requests (HTTP `Authorization: Bearer`, WebSocket protocol token),
`TokenReview` and `SelfSubjectReview`.

## Order

1. All existing authenticators run first and unchanged: request header, client certificate, token file,
   ServiceAccount (legacy and bound), bootstrap token, `--authentication-config` JWT authenticators,
   webhook.
2. Only if none of them authenticates the request is the token considered for federation.

A token another authenticator accepts yields exactly the identity it yielded before this feature.

## A token is accepted by a federation only if all hold

| # | Check | On the verified token? |
|---|---|---|
| 1 | Compact JWT, ≤ 16 KiB, JSON payload with string `iss` and `sub` | pre-check |
| 2 | `iss` is not a ServiceAccount issuer or operator-configured issuer | pre-check and verified |
| 3 | Signed with an asymmetric algorithm by a key from *this federation's* key source (issuer URL + discovery URL + CA) | yes |
| 4 | `iss` equals `spec.issuer.url` exactly | yes |
| 5 | `sub` equals a listed subject, or starts with a listed prefix | yes |
| 6 | `aud` contains one of `spec.audiences`, or the cluster federation audience when none are listed | yes |
| 7 | `exp` present and `now ≤ exp + 60s`; `nbf` (if present) `≤ now + 60s` | yes |
| 8 | Lifetime (`exp − iat`, or `exp − now` without `iat`) ≤ `--workload-identity-federation-max-token-lifetime` | yes |
| 9 | Federation is accepted: within the namespace limit, no issuer conflict, compiles | n/a |
| 10 | ServiceAccount exists, is not being deleted and, if in another namespace, lists this federation in `authentication.k8s.io/accepted-federations` | n/a |
| 11 | All claim validation rules pass | yes |

Author-supplied expressions (11 and the mappings) are evaluated only after 3–10 pass.

## Choosing among several federations

Candidates are ordered by `metadata.creationTimestamp`, then `metadata.uid`; the first that passes every
check is used. At most 16 candidates and 4 distinct key sources are examined per request.

## Resulting identity

```text
username: system:serviceaccount:<sa-namespace>:<sa-name>
uid:      <current UID of the ServiceAccount>
groups:   system:serviceaccounts
          system:serviceaccounts:<sa-namespace>
          system:authenticated
          system:federated:<federation-namespace>:<mapped group>      (0..64)
extra:    authentication.k8s.io/federation:            ["<federation-namespace>/<federation-name>"]
          authentication.kubernetes.io/credential-id:  ["JTI=<jti>"]   (only if the token has jti)
          <mapped keys>
```

## Outcomes

| Situation | Response |
|---|---|
| Not a JWT, oversized, or no federation for its issuer | not authenticated by this authenticator; no outbound request; request proceeds as it would without the feature |
| Candidates exist but none passes | `401 Unauthorized`; no detail about which check failed is returned to the caller |
| Unknown key ID | at most one key refresh per key source per minute; otherwise as above |
| Passes | authenticated as above |

## Reuse and revocation

- A successful result may be reused only for the byte-identical token, for at most 10 seconds and never
  past the token's `exp`.
- Each reuse re-checks that the federation (same UID and generation) and the ServiceAccount (same UID,
  acceptance still present) are unchanged.
- Deleting or editing a federation, deleting the ServiceAccount, or removing an acceptance stops
  affected tokens as soon as the API server observes the change; the contract is within 60 seconds.
- Turning the feature gate off (restart) stops all federated authentication.
- Until the federation and ServiceAccount informers have synced, nothing is authenticated by federation.

## Audit

Federated requests are audited with the ServiceAccount user and the extra attributes above. Writes to
federations are ordinary audited object writes.
