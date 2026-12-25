# Contract: Token delivery webhook

Outbound `POST` to the registered URL, `Content-Type: application/json`, 10 s timeout, ≤3 redirects, any 2xx = delivered.

```json
{ "tokenId": 42, "token": "xxxxx-xxxxx-...", "expires": 1790000000 }
```

Test delivery (no real token):

```json
{ "test": true, "tokenId": 0, "token": "SAMPLE-NOT-A-REAL-TOKEN", "expires": 1790000000 }
```

Retries: 1, 2, 4, 8, 15 min, then hourly, until 24 h after the first attempt; old token stays valid until success or the end of the window. Log record per attempt: time, URL, status, duration, first 4096 bytes of the response. Requirements: FR-022 to FR-027, US5.
