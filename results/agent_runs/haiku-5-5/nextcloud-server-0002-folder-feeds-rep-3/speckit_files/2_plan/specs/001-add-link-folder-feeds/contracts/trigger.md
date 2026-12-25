# Contract: Feed Trigger Endpoint

**Feature**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Data model**: [data-model.md](../data-model.md)

A public endpoint for build pipelines that have no Nextcloud account (US4). It has no session and no CSRF token. Authentication is only the feed's signing secret, when one is set.

## Request

```text
POST /apps/files_feeds/trigger/{identifier}
Content-Type: application/json            (optional body)
X-Nextcloud-Feeds-Signature: sha256=<hex>  (required only when the feed has a signing secret)
```

- `{identifier}` is the feed's UUID (`identifier` in data-model.md).
- The body is optional. When present, it may contain:

```json
{
  "url": "https://builds.example.com/artifacts/app-1.2.3.zip",
  "fileName": "app-1.2.3.zip"
}
```

Both fields apply to this run only and never change the saved address or name (FR-031, US4 AS2 and AS3). Both are optional.

- The signature is HMAC-SHA256 over the raw request body bytes, keyed with the feed's signing secret, hex encoded and prefixed with `sha256=` (FR-033). A request with no body signs the empty string.

## Processing order

The order is fixed so that cheap checks run first and no check is skipped (FR-047):

1. Global switch: if feeds are off, respond `404` (US6 AS2).
2. Look up the feed by `identifier`. Unknown, or paused, responds `404` `not_found` (FR-034, US4 AS6). The response does not say which of the two it was.
3. Rate limit: increment the per-feed counter in the distributed cache for the current 60-second window. If the count is above 30, respond `429` with `Retry-After` (FR-035, US4 AS7). The request does not reach signature verification or the run queue.
4. Signature: if the feed has a signing secret, compute the HMAC over the raw body and compare with `hash_equals`. A missing or non-matching header responds `401` `unauthorised` and no run starts (FR-033, US4 AS5).
5. Body: parse the JSON body. An invalid body responds `400` `invalid_body`.
6. Address override: if `url` is present, run the address rule (FR-026). A refused address responds `422` `address_not_reachable`, with the same message as a saved address (spec edge case). The run is not queued.
7. Queue: if the feed is idle, record the run with `trigger = trigger` and `trigger_caller` set to the caller's address, then queue it. If the feed is running, mark `run_pending` (FR-021). Respond `202`.

## Responses

| Status | JSON body | When |
|--------|----------------------|------|
| `202` | `{ "status": "queued", "runId": 412 }` | Run queued (FR-032) |
| `401` | `{ "error": "unauthorised" }` | Signature missing or wrong (FR-033) |
| `400` | `{ "error": "invalid_body" }` | Body is not JSON or has unknown types |
| `404` | `{ "error": "not_found" }` | Unknown or paused feed (FR-034) |
| `422` | `{ "error": "address_not_reachable", "message": "This address can't be reached from Nextcloud" }` | Override address refused |
| `429` | `{ "error": "rate_limited" }` with `Retry-After` | Above 30 per minute (FR-035) |

The `202` response must arrive within 2 seconds in 99% of requests (SC-009). The run is always queued, never executed inside the request.

## Security notes

- Without a signing secret, anyone who knows the identifier can start a run and supply a per-run address that passes the address rule. The rate limit is the only control. This is the spec's recorded security decision (spec, Assumptions), and the security review before release must decide whether per-run addresses require a signing secret.
- Saved sign-in details are sent only to the saved host, never to the per-run host (FR-028). A per-run address therefore never receives sign-in details.
- The endpoint never echoes the feed's address, name, secret or sign-in details in any response.
- Responses to unknown and paused feeds are identical, so the endpoint does not reveal whether an identifier exists beyond the status code the spec requires.

## Logging

Each accepted, rejected or rate-limited trigger is recorded in the admin audit log when it starts a run (FR-057). Rejected requests are logged at debug level with the feed identifier and reason only. They never include the body, the signature or a secret.
