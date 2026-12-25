# Contract: Grant tokens and authentication

**Feature**: `001-workload-access-jit` | **Gate**: `WorkloadAccessRequests` | **Research**: [../research.md](../research.md) (R3, R11)

A grant token lets a terminal service (web console, runbook bot) open sessions for one engineer under one request. It is a bearer token signed by the apiserver's service-account signer. It is not stored in etcd.

## Issuance

- Endpoint: `POST /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests/{name}/token`
- Caller: the requester only (FR-036).
- Precondition: request phase is `Active` (US8 AS5). Otherwise refused with the state message in [api.md](./api.md).
- Response: a `TokenRequest`-shaped body with `status.token` and `status.expirationTimestamp`.
- Lifetime: `expirationTimestamp = min(approvedAt + 8h, request effective end)` (FR-039). Extending the request does not require a new token (FR-038).

## Claims

Standard claims follow the service-account token format used by the signer.

| Claim | Value |
|-------|-------|
| `iss` | The apiserver's service-account issuer (existing setting). |
| `sub` | The requester identity. The token authenticates as the requester (FR-037). |
| `aud` | The apiserver audience (existing default). |
| `exp` | As above. |
| `iat` | Issuance time. |
| `workloadaccess.k8s.io/request` | Request name. |
| `workloadaccess.k8s.io/request-uid` | Request UID. Guards against name reuse. |
| `workloadaccess.k8s.io/namespace` | Namespace of the request. |

Targets and verbs are not in the token. They are read from the request on every use (FR-037, FR-038). The token therefore cannot grant anything the request does not grant.

## Authentication

The grant-token authenticator (R11) runs before the service-account authenticator. It handles only tokens whose claims include `workloadaccess.k8s.io/request`.

On each request it:

1. Verifies the signature, issuer, audience and expiry. Failure is a standard 401.
2. Reads the request from the request informer by name and namespace. Refuses if the UID does not match the claim (401 with `token refers to a request that no longer exists`).
3. Refuses if the request phase is not `Active`, or if the effective end has passed, even when the token's own `exp` has not (FR-025, US8 AS4). Refusal is 401 with `request "<name>" has ended; ask the requester for a new token after filing a new request`.
4. On success, the user is the requester identity, with `Extra["workloadaccess.k8s.io/request"]` set to the request name. The JIT authorizer uses that extra to restrict coverage to this request only (FR-037).

Steps 2 and 3 use the informer cache. Staleness is bounded by informer delay. The 5-second expiry timer (R5) and the 30-second close guarantee (FR-024) apply to open sessions, not to the authentication decision, which is re-evaluated on each new session.

Authentication refuses until the request informer has synced (fail closed, R4).

## Escalation identity

`system:workloadaccess-escalation` is a reserved name. The authenticator refuses any token whose `sub` equals this name. The identity is not issuable by the token endpoint (FR-043, spec Assumptions).

## Rotation and revocation

- Rotation: request a new token. Old tokens stop working when the request ends, not when they are rotated, so rotate by ending the request if a leak is suspected (revoke or complete).
- Revocation: revoke or complete the request. All tokens for it stop at the next use and open sessions close within 30 s (FR-023, FR-024).

## Operator settings

| Setting | Component | Default |
|---------|-----------|---------|
| Signing key and issuer | kube-apiserver (existing service-account flags) | existing values |
| Token maximum lifetime | fixed 8 h | not configurable in Alpha |
| Escalation identity enablement | kube-controller-manager flag `--workloadaccess-escalation-enabled` | false |

## Test expectations

- Covered pod, verb allowed: session admitted and recorded as the requester (SC-009).
- Uncovered pod or verb: refused (US8 AS3).
- After revoke or expiry, token still valid by `exp`: refused (US8 AS4).
- Extension adds a target: token admits sessions to it (US8 AS6).
- Request not Active at issuance: no token (US8 AS5).
- Token with name of escalation identity: refused.
