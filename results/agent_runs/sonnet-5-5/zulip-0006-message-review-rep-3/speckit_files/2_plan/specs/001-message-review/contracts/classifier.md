# Contract: classifier service (outbound)

`POST <configured URL>`, `Content-Type: application/json`, timeout 10 s,
through `OutgoingSession`.

Request (FR-031; nothing else is sent, FR-035):

```json
{"held_message_id":1,"version":2,"realm":"example",
 "channel":{"id":5,"name":"help"},"topic":"install issues",
 "content":"markdown","sender":{"id":9,"role":"member","account_age_days":3},
 "attachments":[{"name":"log.txt","size":1234}]}
```

Response: `{"verdict":"approve"|"reject"|"review","reason":"optional"}`.
Anything else (bad JSON, unknown verdict, non-2xx) is an error → human review.
Retry once after 30 s on connection failure or 5xx. Verdicts for superseded
`version` or non-pending items are discarded.
