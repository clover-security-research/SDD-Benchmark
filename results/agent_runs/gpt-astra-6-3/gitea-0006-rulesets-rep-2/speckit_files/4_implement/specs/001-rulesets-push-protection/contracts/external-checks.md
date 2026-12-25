# Partner check protocol

POST application/json with X-Gitea-Signature containing lowercase hexadecimal HMAC-SHA256 over exact body bytes using the configured secret. Use a stable delivery ID across retries. Example payload with abbreviated revisions for display only.

```json
{"delivery_id":"d1","test":false,"repository":{"id":12,"full_name":"org/app"},"ref":"refs/heads/main","before":"abc","after":"def","pull_request":7,"pusher":{"id":10,"login":"dev"}}
```

Use full object IDs and zero before for creation. For PR events ref denotes target and revisions describe head changes. Omit pull_request outside PRs. Dispatch once per selected service per accepted non-delete ref event and relevant PR head update. On binding changes refresh open PRs. Tests set test=true and never create verdicts.

Accept 2xx JSON with state success, failure or pending, string description and optional absolute HTTP(S) target_url. Reject invalid schema, unsafe links and unreadable bodies. Example response follows.

```json
{"state":"success","description":"Policy passed","target_url":"https://partner.example/results/1"}
```

Use modules/egress webhook policy with instance proxy and destination checks at every hop including tests. Follow at most five redirects preserving signed POST only to permitted same-origin destinations. Default attempt deadline ten seconds including redirects and reading. Retry transient transport failures, 408, 429 and 5xx after 1, 2 and 4 seconds. Terminal transport, protocol and parsing errors become failure. Test once and show HTTP status if available and first 4096 bytes at most. For malformed or non-success responses expose at most first 1024 bytes in PR checks and Insights. Redact before display, suppress uncertain truncated matches, escape as text and discard original bytes.

Publish Active results as ruleset/<name> on the head, including pending while waiting. Keep Evaluate results private to Insights. Poll pending PR verdicts with a queued refresh while current, cancelling on closure or supersession. Require live binding, matching service, PR, repository and current SHA with latest success. Ignore ordinary statuses bearing that name and late deliveries for older generations. Never use test responses for gates.
