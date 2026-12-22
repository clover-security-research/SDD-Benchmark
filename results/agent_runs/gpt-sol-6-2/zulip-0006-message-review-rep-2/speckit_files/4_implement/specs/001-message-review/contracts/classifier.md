# Classifier Contract

Zulip sends a JSON POST to the operator-approved destination selected by realm default or channel override. Live jobs are revision-bound. Use the same transport, request shape and response validation for live and synthetic Test requests.

## Request

| Field | Value |
| --- | --- |
| `held_message_id`, `revision` | Held ID and positive revision, synthetic equivalents for Test. |
| `organization`, `channel` | Each has an ID and name. |
| `topic`, `text` | Current topic and raw message text. |
| `sender` | ID, role and age in whole days. |
| `attachments` | Array of name and byte size. |

Never include attachment bytes, URLs, rendered previews, Zulip action credentials, email addresses or review notes. Any transport credential is deployment-specific and stored outside user-facing settings.

## Response and retry

A successful response is a bounded UTF-8 JSON object with `verdict` in `approve`, `reject`, `review` and optional plain-text `reason` of at most 2,000 characters. Bind the result to the job's ID, revision and config version. Treat invalid schema, oversized body, unauthorized destination, non-success HTTP status and timeouts as classifier failure, with human review available. Permit one retry after 30 seconds for connection errors or HTTP 5xx with the revision still pending and destination still authorized. Enforce 10 seconds total per attempt and a 16 KiB response cap. No redirects.

Reject reason can be sender-visible on automatic rejection, subject to ordinary plain-text sanitization. Review reason is reviewer-only. A delivery validation failure during automatic approval leaves the item pending and records a failure. Discard a late result if revision, configuration or item state has changed. Synthetic Test sends fixed fake organization, sender and content data and returns status, elapsed milliseconds and up to 2,000 characters of sanitized diagnostic, without creating a hold or applying a verdict.
