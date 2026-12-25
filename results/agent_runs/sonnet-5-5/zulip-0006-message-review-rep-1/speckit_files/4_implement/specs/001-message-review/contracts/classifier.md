# Contract: Classifier service

Request: `POST <url>`, `Content-Type: application/json`, timeout 10 s, through `OutgoingSession`. No credentials or auth headers.

```json
{"held_message_id": 1, "version": 2, "realm": "example.zulipchat.com", "channel": {"id": 5, "name": "help"},
 "topic": "install", "content": "markdown", "sender": {"id": 9, "role": "member", "account_age_days": 3},
 "attachments": [{"name": "a.png", "size": 1234}]}
```

Response (HTTP 200): `{"verdict": "approve" | "reject" | "review", "reason": "optional string"}`.

Outcomes: valid approve/reject → applied if `version` is still current, recorded as `path=classifier`; `review` → left for humans with reason; HTTP 4xx, malformed body, unknown verdict, or timeout → left for humans with error shown; connection error or 5xx → retried once after 30 s.
