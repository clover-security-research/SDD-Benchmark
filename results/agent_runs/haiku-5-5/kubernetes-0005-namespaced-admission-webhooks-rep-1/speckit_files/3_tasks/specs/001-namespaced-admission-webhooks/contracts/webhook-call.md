# Contract: Outgoing Webhook Call

**Feature**: `001-namespaced-admission-webhooks` | **Scope**: what a namespaced webhook receives and how a failure is reported

The wire format is the standard admission review (`admission.k8s.io/v1`), as the cluster-level webhooks already send it. This document lists what is different or required for namespaced webhooks.

## Request

`POST <url>` (or the service path) with `Content-Type: application/json`.

| Header | Value | When |
|---|---|---|
| `Content-Type` | `application/json` | Always |
| `Authorization` | `Bearer <value>` | Only when `credentialRef` is set (FR-015). Sent only to the configured host (FR-018) |

The body is an `AdmissionReview` with:

- `apiVersion: admission.k8s.io/v1`
- `request.uid`, `request.kind`, `request.resource`, `request.subResource`, `request.name`, `request.namespace`, `request.operation`
- `request.userInfo` (requester identity, FR-014)
- `request.object` (the full new object, after any earlier mutation in the chain) and `request.oldObject` where one exists (FR-014)
- `request.options` (the operation options)
- `request.dryRun` (true for dry-run requests, FR-014 and the edge case in the spec)

## Response handling

| Response | Outcome | Error to the requester |
|---|---|---|
| 2xx with valid `AdmissionReview` response, `allowed: true` | Admitted. If a `patch` is present, it is applied (mutating only) | None |
| 2xx with `allowed: false` and a message | Denied | `<namespace>/<configuration>/<webhook>: <message>` (FR-025) |
| 2xx with `allowed: false` and no message | Denied | `<namespace>/<configuration>/<webhook>: no message returned` (FR-025, edge case) |
| Non-2xx | Failed | `<namespace>/<configuration>/<webhook>: HTTP <status>: <first 1 KiB of body>` (FR-026) |
| 2xx but body is not a valid `AdmissionReview` | Failed | `<namespace>/<configuration>/<webhook>: malformed AdmissionReview response: <first 1 KiB of body>` (edge case) |
| TLS handshake error | Failed | `<namespace>/<configuration>/<webhook>: <TLS error text>` (FR-026) |
| Dial error, including a service with no ready endpoints | Failed | `<namespace>/<configuration>/<webhook>: <dial error text>, service <namespace>/<name>` (FR-026, edge case) |
| Client timeout (`timeoutSeconds`) | Failed (timeout) | `<namespace>/<configuration>/<webhook>: timed out after <N>s` and the `WebhookTimeout` event (FR-028) |
| Missing credential Secret or key | Failed, webhook not called | `<namespace>/<configuration>/<webhook>: credential <secret>/<key> not found` (edge case). The value is never included |
| Marker removed from a cross-namespace Secret | Failed, webhook not called | `<namespace>/<configuration>/<webhook>: credential <secret> must be annotated admission.k8s.io/shareable: "true"` |
| Redirect to another host | Failed, token not sent to that host | `<namespace>/<configuration>/<webhook>: redirect to <host> refused, the bearer token is only sent to <configured host>` (FR-018) |
| More than 3 redirects | Failed | `<namespace>/<configuration>/<webhook>: more than 3 redirects` (FR-018) |

Under `failurePolicy: Ignore`, a Failed outcome admits the request and records the failure in status and events. Under `Fail`, it rejects the request with the error above.

## Redirects (FR-018)

- Up to 3 hops.
- The next host must match the host of the configured URL or service. A host change fails the call. The token is not sent to any host other than the configured one.
- Same-host redirects are followed with the same headers.

## Credential (FR-015, FR-017, FR-020)

- Read through the API server's client, never through the team's identity.
- Cached for at most 5 minutes after read. A rotation takes effect within that window (FR-020).
- The value is set only on the outgoing `Authorization` header. It must not appear in any log line, status, event, audit annotation, or error (FR-017, FR-026).

## Call ordering and reinvocation

- Namespaced mutating webhooks run after `MutatingAdmissionWebhook` and `MutatingAdmissionPolicy` (FR-021).
- Namespaced validating webhooks run after `ValidatingAdmissionWebhook` and see the final object (FR-023).
- With `reinvocationPolicy: IfNeeded`, the webhook is called again when a later mutation changes the object, as cluster-level webhooks are (FR-022).

## Dry run (edge case)

Dry-run requests are sent with `request.dryRun: true`. Whether the webhook runs on dry-run follows `sideEffects`, the same rule as cluster-level webhooks.

## Coverage and skips (FR-013, FR-030, FR-011)

A webhook is not called (no request is sent) when any of these hold:

- The request namespace is not covered (R-1, R-3).
- The request namespace is excluded (FR-011).
- The configuration is paused (FR-030). Only that configuration's namespaced webhooks are skipped.
- The rules, object selector, or match conditions do not match.
- The gate `NamespacedAdmissionWebhooks` is off.
