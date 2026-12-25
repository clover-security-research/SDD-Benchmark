# Contract: Terminal-service credential

## Issue

`POST /apis/access.k8s.io/v1alpha1/namespaces/<ns>/workloadaccessrequests/<name>/credential`. Caller must be the requester (UID match) and the request Active.

## Token

JWT signed with the existing service-account signing key set (no new key management).

| Claim | Value |
|---|---|
| `iss` | apiserver issuer |
| `aud` | `access.k8s.io/session` |
| `sub` | requester username |
| `exp` | min(requested expiry, `status.maxEnd`); default and ceiling are `maxEnd` |
| `kubernetes.io/workloadaccess` | `{namespace, name, requestUID, requesterUID}` |

No scope or verb claims: everything is decided from the live request at use.

## Use

- Accepted only on `pods/exec`, `pods/attach`, `pods/portforward`. Any other path fails authentication (FR-031).
- Authenticated user: requester username and UID, extra `authentication.kubernetes.io/workloadaccess-request: <name>`.
- Checks at every use: request exists and UID matches; Active; within window; target and verb; session limit (via the same gate as kubectl sessions); informers synced else refuse (Story 7 scenario 6).
- Extension of the request does not need a new token; reductions and revocation apply immediately (FR-029, FR-030).
- Sessions are recorded and counted the same as direct sessions; audit shows the request and approver.
