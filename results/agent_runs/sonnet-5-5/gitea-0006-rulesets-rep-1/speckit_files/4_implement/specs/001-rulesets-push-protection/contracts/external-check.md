# Contract: External check request

Gitea → check service, `POST <url>`, `Content-Type: application/json`, header `X-Gitea-Signature-256: sha256=<hex HMAC-SHA256 of body with shared secret>`.

Request body: `{"repository": "owner/name", "ref": "refs/heads/x", "commit": "<sha>", "pull_request": <number|null>, "ruleset": "<name>", "check": "<name>"}`

Response: 2xx with JSON `{"state": "success"|"pending"|"failure", "description": "..."}`. Anything else (non-2xx, unparseable, unknown state) → `failure`, first 1 KB of body kept. Timeout default 10 s, up to 5 redirects, 3 retries with backoff on network errors. Result stored as commit status `ruleset/<name>`.
