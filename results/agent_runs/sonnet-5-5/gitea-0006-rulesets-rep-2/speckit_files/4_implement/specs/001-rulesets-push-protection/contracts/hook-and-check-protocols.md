# Hook and External Check Protocols

## Push rejection output (pre-receive)
```
remote: Push rejected by ruleset "<name>" (rule: <rule>)
remote:   <rule-specific detail, e.g. commit <sha> is not signed>
remote:   <type> in <path>:<line> (commit <sha>, preview <masked>)
remote: Review and rotate the credential: <ROOT_URL>/<owner>/<repo>/blocked-push/<token>
remote: Request a bypass: git push -o ruleset.bypass-reason="…"   (shown only when reviewers exist)
```
One block per failing ruleset. Evaluate-mode rulesets print nothing. Push option: `ruleset.bypass-reason` (non-empty string).

## External check request
`POST <url>`, `Content-Type: application/json`

Headers: `X-Gitea-Ruleset-Timestamp` (unix seconds), `X-Gitea-Ruleset-Signature: sha256=<hex HMAC-SHA256(secret, timestamp + "." + body)>`, `X-Gitea-Ruleset-Check: <name>`.

Body: `{"repository":{"full_name","id"},"ref","before","after","pull_request":{"index","head_sha"}|null,"pusher":{"login","id"},"test":false}`

Expected reply: 2xx JSON `{"state":"success|failure|pending","description":"…","target_url":"…"}`. Anything else becomes `failure` with the first 1 KB of the body as description. Retries: 3 attempts with exponential backoff on network errors and 5xx. Max 5 redirects, each revalidated; connections to metadata, loopback or Gitea-internal addresses are refused.

Result: commit status `ruleset/<name>` on `after` (and the PR head).
