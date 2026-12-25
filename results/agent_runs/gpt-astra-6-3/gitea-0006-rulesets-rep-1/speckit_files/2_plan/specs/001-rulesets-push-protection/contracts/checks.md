# Proposed external check protocol

Register with JSON name, url and secret. Return ID, name and URL only. Require HTTP(S) without embedded credentials. Use the instance proxy and outbound policy on every connection and redirect, allowing internal DNS and addresses by default within operator restrictions. Follow at most five same-origin redirects preserving POST and authentication. Fail unsafe redirects. Default total timeout per attempt is ten seconds.

POST UTF-8 JSON with Content-Type application/json, X-Gitea-Delivery (stable event ID) and X-Gitea-Signature (lowercase hex HMAC-SHA256 over exact body bytes using shared secret). Receivers validate before processing and deduplicate retries.

```json
{"repository":{"id":42,"full_name":"acme/app"},"ref":"refs/heads/main","before":"0000000000000000000000000000000000000000","after":"1111111111111111111111111111111111111111","pull_request":null,"pusher":{"id":7,"login":"sam"},"test":false}
```

Use repository object format, zero for missing tips, PR number when relevant and proposed PR head for after on PR events. Deletion has no new status target. Test uses sample values and test=true, returning HTTP status and up to 4096 safe body bytes or transport error without changing real results.

Accept only 2xx JSON with state success, failure or pending, string description and optional HTTP(S) target_url.

```json
{"state":"success","description":"Release approved","target_url":"https://checks.example/results/42"}
```

Queue once per selected service and event across matching non-bypassed policies. Retry transport and non-2xx failures after 1, 2 and 4 seconds. Malformed results and exhausted retries become failure. Explicit failure is terminal. Poll pending PR heads after 30 seconds with a new delivery ID until terminal, superseded, disabled or closed. Discard stale completions. Record status and first 1024 safe body bytes or error without body. Remove configured secrets and recognized sensitive values before truncation, escape plain text and never log bodies. Keep previews separate from short status descriptions.

Publish `ruleset/<name>` on available revisions through Gitea commit statuses. Preserve unavailable revision diagnostics in Insights. Require latest trusted success for exact service ID, repository, PR head and target context. Ordinary status publishers cannot satisfy this lookup. Replacing a service creates a fresh ID and invalidates prior success until rebound and rerun.
