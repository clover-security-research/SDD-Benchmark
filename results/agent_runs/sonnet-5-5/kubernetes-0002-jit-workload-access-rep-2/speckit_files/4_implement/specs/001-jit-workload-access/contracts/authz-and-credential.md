# Contract: Authorization, admission and grant credentials

## Authorizer `WorkloadAccess`

- Enabled via `--authorization-config` type `WorkloadAccess` (no special flag). **Must be first**; startup fails otherwise when the gate is on.
- Input: attributes (user, verb, resource `pods`, subresource, namespace, name).
- Output table:

| User | Attributes | Decision |
|------|-----------|----------|
| Any | namespace not labelled `access.k8s.io/mode=jit`, or cache unsynced/stale (>5 s) | `NoOpinion` (credential users: `Deny`) |
| Requester | `create`/`get` on `pods/exec|attach|portforward`, pod covered with effective verb, request active | `Allow` + annotates context with request ref |
| Requester via credential | same | `Allow` as above |
| Credential user | anything else (including `impersonate`, any read) | `Deny` |
| Anyone else | any | `NoOpinion` (RBAC decides; feature never removes access, FR-019) |

Only the requester can be matched; a request never grants access to others (spec edge case).

## Admission plugin `WorkloadAccess`

Operations and behaviour:

1. `CONNECT pods/exec|attach|portforward` with request context annotation or credential: authoritative CAS via `sessions`
   (research D5). Refusals use the messages in [rest-api.md](./rest-api.md). Sets audit annotations
   `access.k8s.io/request|approver|session` (FR-040).
2. `CREATE/UPDATE pods`: reject label `access.k8s.io/request` unless user is the controller identity (protects node-debug coverage and the PSA exemption).
3. Namespace JIT label changes need no special handling; the label is read live.

## Credential token

- Request: `POST /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests/{name}/credential` (body `WorkloadAccessCredentialRequest{}`), response `{token, expirationTimestamp}`.
- Preconditions: caller UID == requester UID, request `Active` (else 403).
- Format: JWT; issuer `kubernetes.io/workload-access`; claims in [data-model.md](../data-model.md); `exp = approvedAt + 8h`.
- Authentication: dedicated authenticator → user = requester (name, UID, groups) with extra
  `authentication.k8s.io/workload-access-request: ["<ns>/<name>"]`. Not accepted by service-account validation.
- Usage rules: only the session verbs above, only via the authorizer's `Allow` and the admission CAS; revocation, expiry, target/verb removal and
  unknown state refuse (FR-034, SC-003). Extension with approval needs no new token.
- Audit: issuing and every session carry request name and requester (FR-036).
