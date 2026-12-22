# Contract: API server → team webhook call, and what users see

## Request

- **Method / path**: `POST <url>` or `POST https://<svc>.<ns>.svc:<port><path>`.
- **Body**: `admission.k8s.io/v1` `AdmissionReview`, identical to what cluster-level webhooks receive (FR-024): `uid`, `kind`, `resource`, `subResource`, `requestKind`, `requestResource`, `name`, `namespace`, `operation`, `userInfo` (original requester), `object`, `oldObject`, `dryRun`, `options`.
- **Headers**:
  - `Content-Type: application/json`
  - `Authorization: Bearer <secret value>`: only when `clientConfig.credential` is set, and only to hosts in the credential's allowed-host set (research R8).
  - No other credentials are sent. Operator admission kubeconfig credentials are never used for namespaced webhooks.
- **Timeout**: `timeoutSeconds` (1–30, default 10).
- **TLS**: `caBundle`, or the system roots if it's empty. HTTP/1.1.

## Transport guarantees (enforced before any request bytes are sent)

1. **Every dialed address is checked.** Each address a host resolves to is checked, on every connection including redirects, against the denied set: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`), unspecified (`0.0.0.0`, `::`), IPv4-mapped forms of these, and the operator's `deniedDestinationCIDRs`. If any resolved address is denied, the call is refused.
2. **Redirects are limited.** At most 3 redirects are followed, and each hop must be `https`.
3. **Environment proxies are ignored.** `HTTP(S)_PROXY` doesn't apply. The configured egress selector is used.

## Response handling

Same as cluster-level webhooks: `response.allowed`, `response.status`, `response.patch` + `patchType: JSONPatch`, `response.warnings`, `response.auditAnnotations`. The webhook's `auditAnnotations` are prefixed with `<ns>.<config>.<webhook>/`.

Extra rule for mutating webhooks when `resource == namespaces`: the patched object may differ from the input only in non-protected `metadata.labels` and `metadata.annotations` keys (FR-021). Anything else is a call error.

## User-facing errors (FR-028)

| Outcome | Status code to client | Message |
|---|---|---|
| Denied | from `response.status.code`, default 403 | `<ns>/<config>/<webhook>: <response.status.message>` |
| Non-2xx (Fail) | 500 | `<ns>/<config>/<webhook>: failed calling webhook: HTTP <code>: <first 1 KiB of body>` |
| Connection/TLS error (Fail) | 500 | `<ns>/<config>/<webhook>: failed calling webhook: <error text>` |
| Timeout (Fail) | 504 | `<ns>/<config>/<webhook>: failed calling webhook: timeout after <n>s` |
| Malformed response (Fail) | 500 | `<ns>/<config>/<webhook>: failed calling webhook: malformed response: <detail>` |
| Destination denied (Fail) | 500 | `<ns>/<config>/<webhook>: failed calling webhook: destination <addr> is not allowed` |
| Credential unavailable (Fail) | 500 | `<ns>/<config>/<webhook>: failed calling webhook: credential <ns>/<name>[<key>] unavailable: <reason>` |
| Protected Namespace key patched (Fail) | 500 | `<ns>/<config>/<webhook>: patch modifies protected key "<key>" on Namespace` |
| Any failure with `Ignore` | request proceeds | Audit `failed-open.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>`, and a warning header with the same text |

Bodies are trimmed to 1 KiB, and non-printable bytes are replaced with `�`.

## Audit annotations (FR-031)

| Key | Level | Value |
|---|---|---|
| `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` | Metadata | `{"allowed":true,"mutated":false}` |
| `namespaced-webhook.admission.k8s.io/<ns>.<config>.paused` | Metadata | `<RFC 3339 until>` (config skipped because paused) |
| `namespaced-webhook.admission.k8s.io/<ns>.<config>.omitted` | Metadata | `PerRequestCapExceeded` |
| `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Request | `{"configuration":"<ns>/<config>","webhook":"<name>","patch":[...],"patchType":"JSONPatch"}` |
| `failed-open.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Metadata | `true` |

## Events on the config (FR-029)

| Reason | Type | When | Rate |
|---|---|---|---|
| `WebhookCallFailed` | Warning | 3 consecutive call failures | ≤ 1/min/config/API server |
| `WebhookTimeout` | Warning | 3 consecutive failures, the last a timeout | ≤ 1/min/config/API server |
| `WebhookCallsOmitted` | Warning | Config skipped by the per-request cap | ≤ 1/min/config/API server |

## Metrics (FR-030, ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_namespaced_admission_webhook_admission_duration_seconds` | Histogram | `namespace, config, webhook, type(validating\|admit), rejected` |
| `apiserver_namespaced_admission_webhook_rejection_count` | Counter | `namespace, config, reason(denied\|calling_webhook_error\|timeout\|no_error)` |
| `apiserver_namespaced_admission_webhook_paused` | Gauge | `namespace, config` |
| `apiserver_namespaced_admission_webhook_pause_changes_total` | Counter | `namespace, config` |
| `apiserver_namespaced_admission_webhook_calls_omitted_total` | Counter | `namespace, config` |
