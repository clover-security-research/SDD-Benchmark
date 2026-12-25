# Contract: Widget, Identity Token, Feedback and Webhook

**Feature**: `001-releases-changelog` | **Plan**: [../plan.md](../plan.md) | **Research**: D11, D15

## 1. Embed snippet

Copy-ready snippet from Settings → Changelog → Widget. It contains the workspace identifier and the widget key only. It never contains the identity secret (FR-041, FR-043).

```html
<script async src="{SPACE_ORIGIN}/spaces/changelog-widget.js"
        data-workspace="{workspace_slug}"
        data-widget-key="{widget_key}"></script>
```

- The script is `async` and renders into a Shadow DOM root, so it does not block the host page and loads nothing else from Plane (FR-049).
- The widget reads an identity token from `window.PlaneChangelog.identify(token)` if the host page calls it. It sends the token as `Authorization: Bearer` on widget requests. A token that fails verification or has expired is ignored (FR-044).
- Regenerating the key makes the old snippet return no entries and the widget shows a reload notice (Edge Cases).

## 2. Widget entries

### GET `/api/public/changelog/widget/{widget_key}/entries/`

- Returns the latest 20 published entries visible to the reader, with `unread_count` (FR-042, FR-046).
- Anonymous readers get untargeted entries only (FR-045, US8-2).
- Identified readers get entries whose audiences intersect the token's audiences (FR-045). Unknown audience keys are ignored.
- **404** for an unknown or regenerated key. The widget shows no entries (US8-8).
- Caching: anonymous responses `public, max-age=60`; identified responses `private, no-store` (D10).
- Target: p95 under 150 ms at the edge (SC-006). Anonymous responses are served from the edge cache (SC-007).

### Identity token

- Format: JWT, HS256, signed with the changelog's identity secret (D11).
- Claims:

| Claim | Type | Required | Notes |
|---|---|---|---|
| `sub` | string | yes | The customer's user id. |
| `email` | string | yes | Shown on feedback. |
| `name` | string | yes | Shown on feedback. |
| `audiences` | array of string | yes | Audience keys. Unknown keys are ignored. |
| `iat` | integer | yes | Issued-at. |
| `exp` | integer | yes | At most `iat + 86400` (24 hours). Longer lifetimes are rejected (FR-043). |

- Verification: signature must match with a constant-time comparison; `exp` must be in the future; any failure means the reader is anonymous (FR-044, US8-4, SC-005).
- The customer backend issues the token; the secret never leaves the backend (Assumptions, "Identity signing secret").

## 3. Reactions

Covered by the public changelog contract: `PUT /api/public/changelog/{workspace_slug}/releases/{version_slug}/reactions/`. One emoji per reader per entry; the second send changes it (FR-046, US8-5). Works for anonymous readers keyed by browser token (D12).

## 4. Feedback

### POST `/api/public/changelog/widget/{widget_key}/entries/{release_id}/{entry_key}/feedback/`

Body: `{ "body": string }` (at most 5,000 characters).

- Identified readers only. Anonymous readers get **403** (FR-047, US8-6).
- Hidden when no feedback project is configured: the endpoint returns **404** and the widget does not render the action (FR-048, US8-7).
- Creates an intake item in the configured feedback project, titled `Feedback on <release> — <entry>`. The requester is the reader's name and email; the release is linked (FR-047).
- Records a `ReaderFeedback` row linking the reader, the release and the intake item (data-model).
- **201** with the intake item identifier.

## 5. Webhook: release published

Subscription: the `release` boolean on the workspace `Webhook` (D15).

Delivery: `webhook_send_task` (existing), once per successful publication (FR-029, FR-027).

Headers: the existing set (`X-Plane-Event: release`, `X-Plane-Delivery`, HMAC `X-Plane-Signature` when a secret is set).

Payload, using the existing envelope:

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "<uuid>",
  "workspace_id": "<uuid>",
  "workspace_slug": "<slug>",
  "data": {
    "id": "<release uuid>",
    "name": "<name>",
    "version": "<version>",
    "version_slug": "<slug>",
    "publication_id": "<uuid>",
    "published_at": "<iso8601>",
    "url": "<public release url>"
  },
  "activity": { "actor": { "id": "<uuid>" } }
}
```

- Fired exactly once per publication, from the same conditional update that sets `ready` (D8).
- `activity.actor` is null for a scheduled publish.
- The event name in documentation is `release.published` (the spec's name); the envelope fields are `event` and `action`, which the existing payload uses.
