# Contract: peer shared-data interface

`POST /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/shareddata`

## Request

```yaml
kind: SharedDataRequest
spec:
  consumerNamespace: checkout   # required, exactly one
  exportUID: "..."              # set once the import is bound
  knownVersion: "..."           # optional, from the previous response
```

## Successful response (201)

```yaml
status:
  exportUID: "..."
  version: "..."          # opaque; changes with the export spec or source Secret
  sourceVersion: "..."
  notModified: false      # true omits type, data and configMapKeys
  type: Opaque
  data: {ca.crt: "<base64>"}
  configMapKeys: [ca.crt]
  failureReason: ""       # SourceMissing, KeyMissing or SourceNotShareable; then no data
```

`failureReason` is returned only to an authorized consumer. A caller-supplied `status` is rejected. Responses set `Cache-Control: no-store`.

## Server rules, in order

1. Standard authentication and authorization (`create` on `secretexports/shareddata`).
2. `user.Extra` has exactly one `authentication.kubernetes.io/jwt-issuer` and one `authentication.kubernetes.io/jwt-subject`.
3. The subject is `system:serviceaccount:kube-system:secret-sharing-controller`, and exactly one peer has that issuer in `spec.inbound`.
4. Validate `consumerNamespace`.
5. Read the export, then the Secret, then the export again. Authorize against the second read: same UID, `exportUID` matches if given, and the peer and namespace are listed.
6. Build the response from the second export read. Record the recipient; a recording failure is logged and does not fail the request.

Local cluster administrators fail step 2: this interface is for peers only.

## Refusals

| Case | Response |
|---|---|
| Not authenticated | 401 |
| Steps 1 to 3 fail | 403, generic |
| Export missing, not listed, or UID mismatch | 403 with details cause `SecretExportNotAvailable`, identical in all three cases |

## Client rules

- Token: audience `sharing.k8s.io/peer/<peer name>`, 10 minutes, never persisted or logged.
- Trust only `outbound.caBundle`.
- Follow at most 3 redirects, 307 or 308 only, to `server` or `redirectServers` only. Check before connecting. Anything else is category `Redirect`.
- Accept at most 4 MiB and validate the response before writing.
- Enforce `configMapKeys` locally.
- Re-check that the peer still exists immediately before writing.

| Observation | Reported as |
|---|---|
| DNS, dial or timeout failure | `RemoteUnavailable` / `Connection` |
| TLS verification failure | `RemoteUnavailable` / `Certificate` |
| 401 | `RemoteUnavailable` / `Authentication` |
| 403 with `SecretExportNotAvailable` | `NotAConsumer` |
| Other 403 | `RemoteUnavailable` / `Access` |
| 404 (API not served) or 5xx | `RemoteUnavailable` / `Server` |
| Oversized or malformed body, or other status | `RemoteUnavailable` / `InvalidResponse` |

Messages give the HTTP status, category and next step. Bodies, redirect targets and raw errors never reach status or events. Operator logs may contain the redirect target and connection error, but not bodies or credentials.
