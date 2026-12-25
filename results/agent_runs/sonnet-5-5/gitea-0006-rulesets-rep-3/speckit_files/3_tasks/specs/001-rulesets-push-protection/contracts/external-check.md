# External check request contract

`POST <url>` JSON: `{repository, ref, before, after, pull_request (number|null), pusher, check_name, test: bool}`.
Headers: `X-Gitea-Ruleset-Signature: sha256=<hex HMAC-SHA256(secret, body)>`, `X-Gitea-Event: ruleset_check`.
Response: 2xx JSON `{state: success|failure|pending, description, target_url}`; anything else → `failure` with first 1 KB of body. Timeout default 10 s, 3 retries with backoff on transient errors, ≤5 redirects, each destination validated by the instance egress policy. Result stored as commit status `ruleset/<name>`. Test connection returns status and first 4 KB of body to admins only.
