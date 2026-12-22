# External Check Interfaces

## Administration

Paths are relative to `/api/v1`. Repository administrators manage checks at `/repos/{owner}/{repo}/external-checks`.

| Method and suffix | Behavior | Success |
| --- | --- | --- |
| GET collection | Paginate checks with `page`, `limit` and `X-Total-Count` | 200 |
| POST collection | Create with `name`, `url` and write-only `secret` | 201 |
| PATCH /{id} | Replace supplied editable configuration and invalidate evidence for the old revision | 200 |
| DELETE /{id} | Remove the check and its eligibility to satisfy requirements | 204 |
| POST /{id}/test | Send a signed test event through the live destination policy, returning connection status and up to 4 KiB sanitized detail without writing a commit status | 200 |

An organization owner uses `PUT /orgs/{org}/external-check-approvals/{repo_id}/{check_id}` with the current `revision` to approve a configuration (204). Verify current organization ownership, repository ownership and revision. The equivalent settings controls show the destination and revision but never return the shared secret. Rules can name ordinary status contexts and external check names as separate typed requirements. Resolve an inherited name in each applicable repository and verify its organization approval.

## Delivery

Send an HTTP POST with JSON, a stable delivery ID in `X-Gitea-Delivery` and a hex HMAC-SHA256 of the exact body in `X-Gitea-Signature`. Test events have `event: test`. Live events have `event: push` or `pull_request_head`, plus `repository`, `ref`, `before`, `after`, `pusher` and optional `pull_request` identity. Send a live job only for matching requirements with a new head and a configured check. Derive pusher and repository context on the server.

Expect a 2xx JSON object with `status` (`success`, `failure`, or `pending`), `description`, and optional `details_url`. Project the result to `ruleset/<name>`. Store failure on unsuccessful HTTP or malformed results and expose up to 1 KiB of sanitized detail in PR checks and Insights. Bound reads, sanitize before storing or rendering, remove configured secrets, authentication material and matched credentials, and reject unsafe details links. Store only sanitized diagnostics.

Default timeout is 10 seconds per attempt. Retry transient timeouts, transport failures, 429 and 5xx up to three times after the initial attempt with increasing delays. Destination-policy denial and malformed JSON end the run. Validate scheme, host, resolved address, proxy policy and origin on every hop. Follow at most five redirects, permitting an origin change only through an operator grant for that check. Send the signed payload only across approved hops.

The authoritative evidence binds the check ID and revision, repository, ref or PR context, exact new commit and current dispatch generation. Stale, missing, failed and pending results fail a required merge. Normal status API calls cannot provide external check evidence. A superseded response cannot replace a current result.
