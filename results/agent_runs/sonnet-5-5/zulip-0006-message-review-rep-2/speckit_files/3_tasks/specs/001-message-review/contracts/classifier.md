# Contract: Classifier (outbound)

`POST <classifier url>` with `Content-Type: application/json`, 10 s timeout, via Smokescreen:
```json
{"held_message_id":1,"realm":"example.zulipchat.com","channel":{"id":5,"name":"help"},
 "topic":"install","content":"as written","sender":{"id":9,"role":"member","account_age_days":2},
 "attachments":[{"name":"a.png","size":1234}]}
```
Nothing else is sent. Expected `200` JSON: `{"verdict":"approve"|"reject"|"review","reason":"<=500 chars"}`. Anything else (non-200, invalid JSON, unknown verdict, oversized reason, timeout) → item stays queued with error shown; connection/5xx retried once after 30 s. Results for an older `version` or non-pending item are discarded. Blocked destination → "not permitted" without detail.
