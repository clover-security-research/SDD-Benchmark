# Contract: Authentication

## Decision procedure

"Skip" means the federation authenticator has no opinion: no error, no count, and behaviour is as if the feature were absent. "Reject" returns a fixed, generic error.

1. **Parse.** Skip unless the token is a compact three-part JWS of at most 32 KiB† with a JSON payload.
2. **Find candidates** using the unverified `iss` and `aud`: active federations with that exact issuer and at least one of those audiences. Skip if there are none.
3. **Operator ownership.** Reject if `iss` is the cluster's own issuer, or if `iss` and any value of `aud` belong to a live operator JWT authenticator.
4. **Check every candidate.** Do not stop at the first pass or failure. A candidate passes only if all of these hold:
   1. The federation is not being deleted and complies with the current policy snapshot.
   2. Its issuer trust has usable keys, and one verifies the signature with a supported asymmetric algorithm. Verification runs once per distinct trust.
   3. The verified payload has the exact issuer and an effective audience.
   4. `exp`, `iat` and a non-empty `sub` are present. With a 60 s skew: not expired, `iat` not in the future, `nbf` (if present) reached.
   5. A subject entry matches.
   6. All claim validation rules pass.
   7. The ServiceAccount is in the informer cache and usable.
   8. For another namespace, the ServiceAccount allows this federation.
   9. Mapped groups and extra values evaluate without error, and no resulting group begins with `system:`.
5. **Count passes.** Zero: reject. Two or more: reject as ambiguous, and log the federation names. One: authenticate.
6. **Record** the audit annotations and the subject. Recording never blocks.

An unknown key ID schedules a background refresh and fails step 4.2 for this request. No step does network or API I/O.

† Chosen in this plan.

## Resulting identity

| Attribute | Value |
|---|---|
| Username | `system:serviceaccount:<namespace>:<name>` |
| UID | Current UID of the ServiceAccount |
| Groups | `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, approved mapped groups; `system:authenticated` is added by the existing wrapper |
| Extra `authentication.k8s.io/federation` | `<federation namespace>/<federation name>` |
| Extra `authentication.kubernetes.io/credential-id` | `JTI=<jti>`; omitted if the token has no non-empty string `jti` |
| Other extra | Approved mappings only; written before the two keys above, which cannot be overridden |

Response audiences follow the existing audience-agnostic wrapper: a federated token is valid for the API server's audiences. A `TokenReview` for unrelated audiences is not authenticated.

## Error visibility

- Direct requests get the standard `401`.
- `TokenReview.status.error` contains one of: `workload identity federation: token rejected`, `workload identity federation: token matches more than one federation`. It does not name federations or the failed check.
- The failed check is logged at `V(4)` without the token. Users diagnose through federation status.

## Audit annotations

Added only on success, to the request's own audit event:

| Key | Value |
|---|---|
| `authentication.k8s.io/federation` | `<namespace>/<name>` |
| `authentication.k8s.io/federation-issuer` | Verified issuer |
| `authentication.k8s.io/federation-subject` | Verified subject, not shortened |

## Metrics

Prefix `apiserver_authentication_federation_`, stability ALPHA. No label holds tenant-controlled data.

| Metric | Type | Labels |
|---|---|---|
| `attempts_total` | counter | `result`: `success`, `rejected`, `ambiguous` |
| `duration_seconds` | histogram | `result` |
| `issuer_fetch_total` | counter | `stage`: `discovery`, `keys`; `result`: `success` or a failure reason |
| `issuer_fetch_duration_seconds` | histogram | `stage`, `result`: `success`, `failure` |
| `config_reload_total` | counter | `status`: `success`, `failure` |

No results are reused, so there is no reuse metric ([plan](../plan.md#open-items-for-reviewers)).

## Unchanged behaviour

- ServiceAccount token validation, operator authenticators and the shared token cache are not modified.
- With the gate off, the authenticator, informer, storage, role rules and openapi entries are absent.
