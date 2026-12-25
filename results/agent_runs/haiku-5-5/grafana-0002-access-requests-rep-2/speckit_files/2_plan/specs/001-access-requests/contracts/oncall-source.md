# Contract: On-Call Sources

**Feature**: `001-access-requests` | **Research**: [R12](../research.md) | **Spec**: User Story 5, FR-033 to FR-038

Each policy may name one on-call source. Grafana asks the source whether a requester is on call when a request arrives. The answer is a list of email addresses. This contract describes what Grafana sends and expects for each source type.

## Common rules

- **Answer**: a list of lower-cased email addresses. The requester is on call only when their email is in the list (case-insensitive).
- **Failure**: a connection error, timeout, non-2xx status, unreadable body, or no addresses at all resolves to "not on call". The request then goes to the normal approvers (FR-035). A failed lookup never approves.
- **Cache**: each policy's answer is cached for 30 seconds (FR-036). Requests in the window reuse the answer.
- **Observability**: each lookup increments `grafana_access_requests_oncall_lookups_total{provider,outcome}` with outcome `ok`, `error`, `malformed` or `empty` (R15), and is logged without secret values.
- **Timeout**: each lookup has a short timeout (default 5 seconds) so an unresponsive source cannot delay a request.
- **Secrets**: API keys, tokens and header values are stored encrypted (FR-038) and are never returned to the browser or logged.

## Type: `irm`

Grafana IRM on-call schedules.

- Input: `endpoint` is the schedule id. Credentials are the IRM service token, stored encrypted.
- Request: the provider queries the IRM on-call endpoint for the schedule's current on-call users, then returns their emails.
- Answer: emails of users on call at the time of the request.

## Type: `pagerduty`

- Input: `endpoint` is the schedule id. Credential: a PagerDuty REST API token, stored encrypted.
- Request: `GET /oncalls?schedule_ids[]={id}` with the token in the `Authorization` header.
- Answer: the on-call users' emails, taken from the returned users (`user.email`).

## Type: `opsgenie`

- Input: `endpoint` is the region key, `us` or `eu`. Credential: an Opsgenie API key, stored encrypted, plus the schedule identifier.
- Request: the on-call endpoint for the schedule in the selected region, with the key in the `Authorization: GenieKey` header.
- Answer: the on-call participants' emails from the response.

## Type: `http` (custom)

- Input: `endpoint` is an HTTPS URL. Optional headers (stored encrypted, values write-only). `email_path` is a JSON path.
- Request: `GET {endpoint}` with the configured headers and `Accept: application/json`.
- Response: a JSON document. Grafana selects emails with `email_path`. Example:

  ```json
  {"oncall": [{"name": "Grace", "email": "grace@example.com"}, {"name": "Ada", "email": "ada@example.com"}]}
  ```

  With `email_path = "$.oncall[*].email"`, the answer is `["grace@example.com", "ada@example.com"]`.
- Malformed JSON, a path that matches nothing, or non-string values are treated as `malformed` or `empty` and resolve to "not on call".
- Redirects are not followed to a different host. Private and link-local addresses are refused unless the operator allows them in configuration (R12).

## Test source (FR-037)

The **Test source** action runs the same provider for the policy's source and returns:

```json
{"status": 200, "body": "<response body, with secret header values masked>", "emails": ["grace@example.com"], "error": null}
```

- `status` is the HTTP status (or `null` for a transport error); `error` describes a transport or parse failure.
- The body is truncated to a fixed maximum size before return.
- The test does not record any on-call decision and does not change request state.
