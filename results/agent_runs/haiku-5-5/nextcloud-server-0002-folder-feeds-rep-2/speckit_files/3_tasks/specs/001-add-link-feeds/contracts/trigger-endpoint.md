# Contract: Feed Trigger Endpoint

**Feature**: `001-add-link-feeds` | **Covers**: FR-022 to FR-029, User Story 3 | **Plan**: [../plan.md](../plan.md)

The only interface for external build systems. It needs no Nextcloud account and no session.

## Request

```http
POST /index.php/apps/files_feeds/trigger/{feedId}
Content-Type: application/json            (optional; only when a body is sent)
X-Feed-Signature: sha256=<hex>            (required only when the feed has a signing secret)
```

- `{feedId}`: the feed's ID, shown to folder members with the trigger address (FR-029).
- **Body** (optional). Empty body uses the saved source address and name.

```json
{
  "url": "https://builds.example.com/artefacts/report.pdf",
  "name": "report.pdf"
}
```

| Field | Type | Meaning |
|-------|------|---------|
| `url` | string | Fetch this address for this run only. Same address rules, size and budget as the feed (FR-024). The saved address is unchanged. |
| `name` | string | File name for this run. The feed keeps the name actually used (FR-023, Edge Cases). |

- **Signature**: `sha256=` followed by the lowercase hex HMAC-SHA256 of the **raw** request body, keyed with the feed's signing secret. An empty body is signed as the empty string.

## Checks, in order

| Step | Check | Failure response |
|------|-------|------------------|
| 1 | Rate limit for this feed: more than 30 requests in the last minute (FR-027) | `429 Too Many Requests` |
| 2 | Feed exists and is not paused (FR-026) | `404 Not Found` |
| 3 | Signature, if the feed has a secret (FR-025) | `401 Unauthorized` |
| 4 | Body is valid JSON with `url` and `name` as strings when present (FR-028) | `400 Bad Request` |
| 5 | Creator still has upload permission on the folder; otherwise the feed is paused and the request gets `404` (FR-046, SC-005) | `404 Not Found` |
| 6 | `url` passes the address rules (FR-024, FR-035) | `403 Forbidden` with the reason |
| 7 | Daily budget of the creator fits the expected size (FR-049) | `429 Too Many Requests` with the budget reason, and the run is not queued |
| 8 | Run queued (FR-020: at most one pending follow-up) | — |

Step 1 runs before step 3 so that signature guessing is rate limited as well.

## Responses

**`202 Accepted`** (run queued)

```json
{ "status": "queued", "feed": 12 }
```

Body never includes the source address, sign-in details or signing secret (FR-031).

**Error body** (all failures)

```json
{ "status": "error", "reason": "This address can't be reached from Nextcloud" }
```

`reason` is a fixed, user-readable string. It never echoes the request body or any secret.

## Timing

- The response is returned after the run is queued, not after the download (FR-022).
- The run starts when the queued job is picked up by background jobs (SC-003). Under Nextcloud's default 5-minute cron, the one-minute target in SC-003 is not met; see plan.md risks.

## Security notes

- Feed IDs are sequential. Unsigned triggers are accepted by design (spec Assumptions). Signing is the protection for teams that need it.
- The `url` in the body is validated by the same rules as a saved address; a trigger cannot reach private hosts that are not on the internal hosts list.
- Caller IP is recorded in the run and the audit log (FR-056). It is not logged for other purposes.
