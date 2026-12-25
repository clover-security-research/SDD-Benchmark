# Contract: Webhook Call and Error Text

## Request
Standard `admission.k8s.io/v1` `AdmissionReview` (requesting user, object, oldObject, options, `dryRun`), identical to cluster-level calls (FR-024). `dryRun: true` honors `sideEffects` as cluster-level does.
- `https`: header `Authorization: Bearer <value>` only when a credential is bound and the request host equals the bound host.
- `service`: resolved as for cluster-level webhooks.
- Redirects: at most 3, same host, `https` only; the Authorization header is never forwarded elsewhere.

## Response handling
A response that uses an undeclared `patchType` or review version is malformed. Namespaced mutating patches on a Namespace are filtered by protected keys (data-model.md). Warnings are surfaced to the requester.

## Error text (user-visible)

| Case | Format |
|------|--------|
| Denial | `admission webhook "<ns>/<config>/<webhook>" denied the request: <message>` (always begins with `<ns>/<config>/<webhook>`) |
| Non-2xx | `<ns>/<config>/<webhook>: call failed with HTTP 401 Unauthorized: "<body ≤1 KiB>"` |
| Dial/TLS | `<ns>/<config>/<webhook>: call failed: dial tcp ...: connection refused` / `tls: failed to verify certificate: x509: certificate signed by unknown authority` |
| Timeout | `<ns>/<config>/<webhook>: call timed out after 10s` |
| Redirect refused | `<ns>/<config>/<webhook>: redirect to "https://other/" refused: redirects must stay on host "h" over https` (no body) |
| Destination refused | `<ns>/<config>/<webhook>: destination not permitted by operator policy` (no body) |
| Budget exhausted | `<ns>/<config>/<webhook>: skipped, namespaced webhook budget of 30s/50 calls exhausted` |
| Credential | `<ns>/<config>/<webhook>: credential ns/name key "k" is missing, empty or unreadable` |

The body excerpt has non-printable bytes removed and the credential value redacted. Bodies from refused or redirected destinations are never included. Status `lastError` carries the same text.
