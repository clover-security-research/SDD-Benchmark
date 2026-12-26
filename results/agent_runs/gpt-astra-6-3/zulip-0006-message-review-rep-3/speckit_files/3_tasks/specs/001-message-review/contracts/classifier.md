# Classifier HTTP contract (FR-21–23)

POST JSON to the effective URL after commit for each hold or revision. Use HTTPS by default, no redirects, deployment egress controls and explicit operator exceptions for internal self-hosted destinations. Validate resolved destinations at connection time. Disable URL credentials, cookies and ambient authentication. Never log bodies.

Example synthetic request for Test

```json
{
  "held_id": "00000000-0000-4000-8000-000000000001",
  "revision": 1,
  "organization": {"id": 1, "name": "Example"},
  "channel": {"id": 2, "name": "help"},
  "topic": "Setup",
  "content": "**How** do I start?",
  "sender": {"id": 3, "name": "Example Member", "role": "member", "account_age_days": 2},
  "attachments": [{"name": "example.txt", "size": 42}]
}
```

Send original Markdown, actual author, whole elapsed days and byte sizes. Exclude file bytes, download credentials and reviewer data. A 2xx JSON object must contain verdict approve, reject or review and may contain a string reason. Example response

```json
{"verdict":"review","reason":"Needs a specialist"}
```

Bound each attempt to ten seconds total and 64 KiB response. Reject malformed, oversized and unknown results. Surface safe errors or review reason immediately for humans. Retry only connection failures and 5xx once after 30 seconds. Recheck pending state, revision, effective configuration generation and attempt before dispatch and under lock on completion. Discard stale results. Hold automatic decisions during claims. Route automatic decisions through the same approval and rejection actions with classifier attribution.

Test uses synthetic fields only, one attempt and no persistence or decision. Return elapsed_ms, nullable http_status, up to 2,000 decoded response characters as plain text even on invalid replies, and safe error on transport failure.
