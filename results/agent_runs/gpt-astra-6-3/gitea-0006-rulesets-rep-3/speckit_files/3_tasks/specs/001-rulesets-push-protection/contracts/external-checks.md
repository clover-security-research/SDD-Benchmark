# External check protocol

Use a queued HTTP POST with application/json. Sign exact request bytes using the registration secret and HMAC-SHA256, sent as lowercase hexadecimal in X-Gitea-Signature. X-Gitea-Delivery identifies the event across retries. Do not transmit the secret. Example payload

```json
{"event":"pull_request","repository":{"id":42,"full_name":"acme/app"},
 "ref":"refs/heads/main","before":"0123456789012345678901234567890123456789",
 "after":"1234567890123456789012345678901234567890",
 "pull_request":{"number":8},"pusher":{"id":12,"login":"dev"}}
```

For push, omit pull_request and use the accepted old/new tip (zero old on creation). Skip deletions. For PR opening and head changes use base repository and target branch, previous and current head. Enqueue once per selected registration per event across matching policies, including exempt updates. For test use event test and synthetic revisions without publishing results.

Accept only 2xx and a single JSON object such as

```json
{"state":"success","description":"Policy satisfied","target_url":"https://checks.example/results/8"}
```

State must be success, failure or pending. Description and HTTP(S) target URL are optional, default link to safe destination. Reject URL credentials. Pending remains unsatisfied. Schedule a fresh evaluation for pending on merge recheck, coalescing outstanding work. New events start pending. Ignore superseded responses. No inbound callback. Missing or removed bindings remain unsatisfied. Publish as ruleset/<name> on evaluated revision with safe description and link for Active checks. Only trusted result rows can satisfy requirements. Preview-only results appear only in Insights.

Use the same egress policy for tests and real calls. Check scheme, destination, proxy restrictions and allowed addresses on each hop. Allow up to five method-preserving redirects within the approved origin, refuse downgrades and cross-origin forwarding. Apply configured 10s default per attempt including redirects and body. Retry timeouts, transient network errors, 429 and 5xx after 1, 2 and 4 seconds. Terminal errors, other non-2xx, invalid JSON and unknown states fail. Bound response reads to 64 × 1024 bytes and reject oversized results.

Redact secret echoes, authorization data, configured detectors and credential-bearing URLs before display. Suppress uncertain truncated values. Render plain escaped text, retaining at most 4096 bytes for admin test preview and 1024 bytes for failed PR checks and Insights. Never persist raw bodies or log sensitive URLs.
