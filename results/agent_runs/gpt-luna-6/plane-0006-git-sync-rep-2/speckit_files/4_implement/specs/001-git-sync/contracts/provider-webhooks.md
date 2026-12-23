# Provider Webhook Contract

## Inbound endpoint

Each connection exposes a Plane-generated webhook URL in the form:

```text
POST /api/git-sync/webhooks/{provider}/{connection_id}/
```

The exact URL is returned with the connection setup details. Self-managed connections use a connection-specific secret. GitHub.com uses the configured shared GitHub App delivery integration. The secret is displayed only once when generated and can be rotated by a workspace admin.

## Request requirements

- Accept the provider's original JSON payload and required delivery/event headers. Do not trust repository URLs, host names, or connection IDs embedded in the body as routing authority.
- Resolve the connection from the URL, then verify the provider-specific HMAC/signature against the connection secret (or shared GitHub App configuration) using constant-time comparison before persisting or queueing the event.
- Validate required delivery ID and event type headers. Enforce a bounded request body size and supported content type. Reject invalid signatures or malformed envelopes without recording secret material.
- On a valid first delivery, persist a redacted/minimized receipt with unique `(provider, host, delivery_id)`, enqueue background processing and return `202 Accepted` promptly. A duplicate receipt returns a success acknowledgment without creating a second job effect.
- The asynchronous processor fetches any missing provider detail using only the saved connection's validated host and authorization. It must not follow a redirect to another host or use a URL supplied by the event as an API destination.

## Supported event families

Provider adapters normalize the provider-specific event envelope into the internal event families below. Exact provider event names and signature headers belong in adapter code and must be covered by contract tests.

| Internal event | Data needed | Result |
|---|---|---|
| Branch created/updated/deleted | Repository ID, ref, commit SHA, actor | Upsert or mark branch record; apply configured creation mapping once |
| Pull/merge request opened, edited, ready, closed, merged | Repository/object IDs, title/body, source/target refs, draft/state, actor, CI snapshot | Upsert request and references, apply configured mapping, update one summary comment |
| Push/commit | Repository ID, default branch/ref, commit IDs/messages/authors | Upsert commit records, resolve references; apply merged state only for closing keywords on default-branch commits |
| CI status/check change | Repository and commit/request association, status | Update CI status displayed on associated request/branch |

Only events associated with a known repository and active project link create new project activity. Existing records remain queryable after unlink. One event may affect multiple project links and one text source may reference multiple work items.

## Delivery lifecycle and idempotency

`received -> queued -> processed | ignored | failed`

- Persist a delivery receipt before queueing. A duplicate delivery ID is acknowledged but does not repeat state transitions, record creation, or provider comments.
- Upsert development objects by provider repository/object identity. Upsert work-item references by development-record/issue identity.
- Guard state automation so already-completed issues never transition to an incomplete state and repeated/out-of-order deliveries do not create duplicate activity.
- Outbound comment and branch/PR operations record provider object IDs and attempt outcomes. Retry with provider idempotency support when available; otherwise check for the existing object/comment before creating another.
- Replay creates a new attempt attached to the original receipt and runs through the same processor. It does not bypass signature validation, current permissions, or deduplication.

## Diagnostics and redaction

Store outcome, processing timestamps, provider status, stable error category, relevant provider object IDs, retry count and a redacted response excerpt capped at 2 KB. Never store bearer tokens, OAuth codes, webhook secrets/signatures, cookies, full authorization headers, or unredacted private keys. Log entries expire after 30 days. Provider activity snapshots needed for the Development panel follow the separate history-retention rules in [data-model.md](../data-model.md).

## Outbound provider operations

Repository browse, connection tests, branch creation, draft PR/MR creation and summary-comment create/update use the connection selected on the project repository link. Requests use verified TLS, the configured certificate bundle when present, bounded timeouts, safe redirects (no cross-host redirects), provider rate-limit handling, and redacted diagnostics. A provider access error must not silently fall back to another workspace or personal connection.
