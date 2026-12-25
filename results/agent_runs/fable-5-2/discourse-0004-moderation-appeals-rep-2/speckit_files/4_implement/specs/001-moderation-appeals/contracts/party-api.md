# Contract: Party endpoints (`/appeals`)

Used by affected members (signed in, or suspended in appeal mode), notice submitters and representatives. JSON over the site's normal session and CSRF handling. See [authorization.md](./authorization.md) for who may call what and [data-model.md](../data-model.md) for fields.

## Common rules

- Every endpoint returns **404** when `Dsa::Appeals.active?` is false.
- **Acting party resolution**, in this order, per request and per case:
  1. `current_user` → that user's active party row in the case.
  2. `appeal_mode_user` → that user's active party row in the case.
  3. Case-access cookie → the party of a valid grant for this case.
  Otherwise there is no acting party.
- **Uniform refusal**: for any `:reference` endpoint, "no such case", "malformed reference", "not a party" and "grant expired/revoked" all return the same response: `404 { "errors": [<generic not found>], "error_type": "not_found" }`. No header, timing-relevant work or body differs.
- Case-access cookie: name `_dsa_case_access`, `HttpOnly`, `Secure` (when the site forces HTTPS), `SameSite=Lax`, path `/appeals`, holds up to 10 opaque tokens. Tokens never appear in URLs or response bodies.
- All state-changing endpoints are `POST`/`PUT`/`DELETE` with CSRF protection.
- Validation failures: `422 { "errors": [...] }`. Rate limits: `429` with `Retry-After`.
- No response contains: a staff username, id or avatar; another party's identity, address, messages or evidence; upload URLs, short URLs or hashes; internal ids of posts the party cannot view.

## Pages (HTML shell)

| Method | Path | Notes |
|---|---|---|
| GET | `/appeals` | My appeals for members; case entry form for everyone else |
| GET | `/appeals/:reference` | Case page. The shell is identical whether or not the case exists; data comes from the JSON endpoint |
| GET | `/appeals/register` | See [public-and-admin.md](./public-and-admin.md) |

These skip the login redirect so they work on sign-in-required sites. In appeal mode the shell preloads `appealSession: { active: true, username }` and nothing else about the user.

## Email-code access

### `POST /appeals/access/request`

Body: `{ "reference": "DSA-2026-000123", "email": "person@example.com" }`

Response: always `202 { "token": "<64 hex>" }` for any syntactically valid input. A code is emailed only if the address belongs to an active party of that case that has no account.

Errors: `422` only for a malformed email or reference shape (independent of whether anything exists); `429`.

### `POST /appeals/access/verify`

Body: `{ "token": "<64 hex>", "code": "123456" }`

- Success: `200 { "reference": "DSA-2026-000123" }`, sets the cookie, records `party_joined` for a representative's first verification.
- Any failure (unknown token, wrong code, expired, used, too many attempts, party removed meanwhile): `422 { "errors": [<same generic message>] }`.

### `DELETE /appeals/access/:reference`

Revokes this browser's grant for the case. `204`.

## My appeals

### `GET /appeals/cases.json`

Requires `current_user` or `appeal_mode_user` (otherwise `403`). Returns that account's cases decided in the last 180 days or with an open appeal, newest first.

```json
{
  "cases": [
    {
      "reference": "DSA-2026-000123",
      "decision_type": "post_hidden",
      "decided_at": "2026-11-02T10:15:00Z",
      "appealable_until": "2027-05-01T10:15:00Z",
      "status": "not_appealed | open | under_review | decided",
      "outcome": null,
      "can_appeal": true,
      "unread": false
    }
  ]
}
```

## Case

### `GET /appeals/cases/:reference.json`

```json
{
  "case": {
    "reference": "DSA-2026-000123",
    "viewer": { "role": "affected_member | notice_submitter | representative", "acting_for": "affected_member | notice_submitter | null" },
    "decision": {
      "type": "post_removed",
      "community_rule": { "ground": "…", "explanation": "…" },
      "rule_recorded": true,
      "facts": "…",
      "decided_at": "…",
      "appealable_until": "…",
      "account": { "username": "…" },
      "content": { "cooked": "…", "topic_title": "…", "created_at": "…" },
      "reported_link": null
    },
    "appeal": {
      "status": "open",
      "filed_at": "…",
      "outcome": null,
      "outcome_reason": null,
      "modified_until": null,
      "outcome_applied": false
    },
    "team_name": "The Example moderation team",
    "can_appeal": false,
    "can_reply": true,
    "messages": [
      {
        "id": 1,
        "kind": "appeal | reply | team_reply | outcome",
        "from": "you | representative | team",
        "cooked": "…",
        "created_at": "…",
        "evidence": [
          { "id": 7, "kind": "upload", "filename": "screenshot.png" },
          { "id": 8, "kind": "external_link", "url": "https://…", "preview": "…" },
          { "id": 9, "kind": "forum_link", "url": "https://…", "card": { "author": "…", "created_at": "…", "category": "…", "cooked": "…" } },
          { "id": 10, "kind": "forum_link", "url": "https://…", "card": null }
        ]
      }
    ],
    "representatives": [{ "id": 3, "email": "rep@example.com", "joined": true }],
    "dispute_settlement_information": "…",
    "draft": { "raw": "…", "evidence_item_ids": [] }
  }
}
```

- `account` and `content` are present only on the affected member's side; `reported_link` only on the notice submitter's side; the other is always `null`.
- `card` is `null` whenever the party may not view the linked post now or could not at capture; the item then has the same shape for existing and non-existing posts.
- `representatives` lists only those named by the viewer's own root party; a representative sees an empty list.
- `outcome_applied` becomes `true` only after application succeeded.

### `POST /appeals/cases/:reference/appeal`

Body: `{ "explanation": "…", "evidence_item_ids": [7], "links": ["https://…"] }`

- `explanation` 50–20,000 characters; `evidence_item_ids.length + links.length ≤ 10`.
- `201 { "case": … }` (same shape as above).
- `422` when limits fail, when the window has closed (message says so), when the decision type is not appealable in-product, or when this party already filed. `409` when the case is already decided.

### `POST /appeals/cases/:reference/messages`

Body: `{ "raw": "…", "evidence_item_ids": [], "links": [] }`. Requires an open or under-review appeal. `201 { "message": … }`. `409` once decided.

### `PUT /appeals/cases/:reference/draft` · `DELETE /appeals/cases/:reference/draft`

Body: `{ "raw": "…", "evidence_item_ids": [] }`. `204`.

### `POST /appeals/cases/:reference/uploads`

Multipart `file`. Applies the site's authorised extensions and size limits. `201 { "evidence_item": { "id": 7, "kind": "upload", "filename": "…" } }`.

### `GET /appeals/cases/:reference/evidence/:id/file`

Streams the file (or redirects to a short-lived signed URL when the store supports it) with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`. Only for evidence in the viewer's own conversation. Same uniform `404` otherwise.

### `POST /appeals/cases/:reference/representatives`

Body: `{ "email": "rep@example.com" }`. Root parties only; at most 3 active. Sends the invitation email (case reference and instructions; no token). `201 { "representative": { "id", "email", "joined": false } }`.

### `DELETE /appeals/cases/:reference/representatives/:id`

Root parties only, own representatives only. Sets `removed_at` and revokes the representative's grants. `204`.

### `GET /appeals/cases/:reference/file`

`200 text/plain; charset=utf-8`, `Content-Disposition: attachment; filename="DSA-2026-000123.txt"`. Contents: decision and reasons, status history (event names and dates only), the viewer's conversation and evidence list, outcome and reason. Built from the same data as the case JSON.

## Appeal mode only

| Method | Path | Result |
|---|---|---|
| GET | `/appeals/notifications.json` | Case notifications of the account (`dsa_appeal_update` only) |
| PUT | `/appeals/notifications/read` | `204` |
| DELETE | `/appeals/session` | Destroys the auth token, clears cookies, `204` |

## Reply-email preferences

| Method | Path | Result |
|---|---|---|
| GET | `/appeals/email/unsubscribe/:key` | Confirmation page; grants no access |
| POST | `/appeals/email/unsubscribe/:key` | Stops reply emails for that party. Same response for unknown keys |
