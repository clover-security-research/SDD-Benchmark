# Contract: Runtime Behaviour

**Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md)

This contract covers what the kube-apiserver does with a namespaced configuration and what developers, team admins and reviewers see: outbound requests, error text, pause behaviour, credential handling, audit, metrics and events.

## Outbound request

- Method `POST`, body an `AdmissionReview` `v1` (FR-011). The body carries the requesting user, the new object, the old object where one exists, the request options and `dryRun`. The full object is included.
- Headers: `Content-Type: application/json`. When a `credentialRef` resolves, `Authorization: Bearer <value>`. The value is added by the client for each request, never stored in the request object.
- Target: the configured `url`, or the service reference resolved through the existing service resolver (the namespace in a service reference may be any namespace, FR-002).
- Timeout: `timeoutSeconds` (1 to 30, default 10). Exceeding it is a call failure (FR-017), handled by `failurePolicy`.

## Redirect policy (FR-016)

| Condition | Result |
|---|---|
| Up to 3 redirects, each to HTTPS | Followed |
| More than 3 redirects, or a loop | Call fails: `redirect limit of 3 exceeded` |
| A redirect target is not HTTPS | Call fails: `redirect to non-HTTPS URL is not allowed` |
| A credential is attached and the redirect host differs from the configured host | Call fails: `credential not sent to redirect host H; configure the regional endpoint directly in the webhook URL` |
| No credential, different host | Followed (HTTPS only) |

The bearer token is never sent to a host other than the configured one.

## Call failure and rejection text (FR-024, FR-025, FR-026)

Format: `<namespace>/<configuration>/<webhook>: <detail>`

| Situation | Detail | Example developer-facing error |
|---|---|---|
| Webhook rejected the request | The webhook's `result.message`, else its status reason | `payments-prod/payments-guardrails/pods: image must come from registry.payments.example` |
| Non-success HTTP status | `HTTP <status>: <first 1 KiB of body>` | `payments-prod/payments-guardrails/pods: HTTP 401: token expired` |
| Connection failure | `dial: <error text>` | `payments-prod/payments-guardrails/pods: dial tcp 10.0.0.5:443: connect: connection refused` |
| TLS failure | `tls: <error text>` | `payments-prod/payments-guardrails/pods: tls: x509: certificate signed by unknown authority` |
| Timeout | `timeout after <N>s` | `payments-prod/payments-guardrails/pods: timeout after 10s` |
| Malformed response (not a valid `AdmissionReview`, wrong version, missing required fields) | `malformed response: <reason>: <first 1 KiB of body>` | `payments-prod/payments-guardrails/pods: malformed response: unsupported apiVersion v1beta1: <body>` |
| Credential Secret missing or not shared | As in `api.md` | `payments-prod/payments-guardrails/pods: credential Secret platform-policy/vendor-token is not available to this namespace (missing, or not shared with it)` |
| Redirect limit or host policy | As in the redirect table | |
| Paused configuration | Not an error: the configuration's webhooks are skipped | (no message to the developer) |

Rules:

- The first 1 KiB of any response body is included, never more.
- No credential value, token, Authorization header or secret key value appears in any message, event, status, audit record or log line.
- Where the failure policy is `Ignore`, the call's failure is recorded in status and events and the request continues. Where it is `Fail`, the developer sees the message above.

## Status and events (FR-034, FR-035)

- Status: `coveredNamespaces`, `lastCallTime`, `lastError` (same text as the developer error). Written by a throttled worker, at most once per 10 seconds per configuration, and only on change.
- Events on the configuration: for repeated call failures and timeouts (for example, after the same failure occurs on consecutive calls). Reason `NamespacedWebhookCallFailed`, message is the same error text.

## Pause (FR-021 to FR-023)

- Set by annotation `admissionregistration.k8s.io/paused-until` (RFC 3339), validated per `api.md`.
- While `now < paused-until`, the configuration's webhooks are not called for requests it covers. The skip is counted in metrics (`paused` gauge = 1). No per-call audit annotation is written for skipped calls (decision D12).
- Cluster-level webhooks, validating and mutating admission policies, and Pod Security run as normal (FR-022, FR-030).
- Clearing the annotation or expiry restores calls with no further action (FR-023, User Story 6 scenario 4).
- Each write that sets a pause is in the API audit log (the configuration write), so repeated pauses are visible to reviewers.

## Credential handling (FR-012, FR-013, FR-014, FR-015, SC-008)

- Resolved by the apiserver through its own client, not a Secret informer (D8).
- Cached in memory per (namespace, name, key) for 60 seconds. Rotation takes effect within that window (within FR-015's 5 minutes).
- Never returned in any API response for the configuration, its status, its events, or in errors. A team admin can create a configuration that refers to a credential without being able to read the value (FR-013).
- A reference to a Secret outside the configuration's namespace is allowed only when the Secret carries `admissionregistration.k8s.io/shared-with-namespaces` listing the configuration's namespace (D6). The same message is used for missing and not shared (D7).

## Audit (FR-037)

- Configuration create, update and delete: normal API audit, with the requester recorded.
- Per call reaching a webhook: one annotation.

  | Key | Value |
  |---|---|
  | `namespacedwebhook.admission.k8s.io/<namespace>.<configuration>.<webhook>` | `allowed=<bool>,mutated=<bool>` |

- Never recorded: patch content, response bodies, credential values.
- The requester in the audit event is the user who made the request, not the apiserver (FR-037).
- Key length and character set are to be confirmed against the audit backend during implementation (research open item).

## Metrics (FR-036)

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| `apiserver_admission_namespaced_webhook_call_duration_seconds` | histogram | `namespace`, `configuration`, `webhook`, `outcome` (`allowed`, `rejected`, `error`, `timeout`) | Call duration per outcome |
| `apiserver_admission_namespaced_webhook_rejections_total` | counter | `namespace`, `configuration`, `webhook`, `reason` | Rejections by reason (`webhook`, `http_status`, `dial`, `tls`, `timeout`, `malformed`, `credential`, `redirect`) |
| `apiserver_admission_namespaced_webhook_paused` | gauge | `namespace`, `configuration` | 1 while the configuration is paused, 0 otherwise |

Cardinality: the per-namespace label grows with the number of covered namespaces. Watch series count in the quickstart's latency check.

## Ordering and guardrails (FR-018 to FR-020, FR-030, FR-031)

- Mutating: cluster-level mutating webhooks and admission policies run first, then namespaced mutating webhooks. Reinvocation with `IfNeeded` works across both (FR-019).
- Validating: validating admission policies and cluster-level webhooks are unchanged. Namespaced validating webhooks see the final mutated object (FR-020).
- `system:masters` is not exempted, matching cluster-level webhooks (FR-031).
- Pod Security, cluster-level webhooks, validating and mutating admission policies make the same decisions with or without namespaced configurations (FR-030, SC-010).

## Requests never sent to namespaced webhooks

- Anything outside a covered namespace (FR-010), except Namespace objects that are themselves covered (FR-008).
- Any request on the namespaced configuration kinds (any verb, including `status`), so that a pause is always writable (D5).
- Any request in an excluded namespace (FR-009).
