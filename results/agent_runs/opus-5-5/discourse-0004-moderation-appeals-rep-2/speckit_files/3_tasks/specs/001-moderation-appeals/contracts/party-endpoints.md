# Contract: Party-facing HTTP endpoints

**Controllers**: `DsaAppealsController`, `DsaAppealAccessController`, `DsaAppealMessagesController`, `DsaAppealUploadsController`, `DsaAppealSessionsController` (new, `app/controllers/`).
All endpoints return 404 unless `Dsa::Appeals.enabled?`, **except** reading existing cases/threads and the register (spec edge case "Appeals disabled after cases exist"; register governed by its own setting).

## Actor resolution and authorisation

Every request resolves a `Dsa::AppealActor`:

| Source | Actor |
|---|---|
| `current_user` (normal session, not suspended) | account actor; is affected member when `decision.target_user_id == user.id`; otherwise party via a non-removed `dsa_appeal_parties.user_id` row; reviewers handled by reviewer endpoints |
| `_dsa_appeal_session` cookie (appeal mode) | the suspended user; only cases where they are the affected member |
| `_dsa_appeal_access` cookie grant for this decision | the grant's party |

`Dsa::AppealGuardian` answers `can_view_case?`, `can_file?`, `can_post?`, `can_rotate_code?`, `can_download_case_file?`, `can_see_content_concerned?`. Failures → **404** (never reveal that a reference exists) except authenticated actor lacking a specific permission on a visible case → **403**.

Rate limits (`Dsa::AppealRateLimiter`): join/verify per IP 10/h, per email 5/h, per reference 20/h, site-wide 200/h; file per party 3/day; reply per party 30/h and per IP 60/h; uploads per party 30/h. Exceeded → **429** with `extras.wait_seconds`.

## Endpoints

### `GET /appeals` (HTML)
Appeals entry page: "Enter reference and case access code". Ember route `appeals.index`.

### `GET /my-appeals` (HTML) · `GET /appeals/mine.json`
Signed-in member or appeal-mode session. Lists decisions targeting the user that are inside the window **or** have an undecided case (FR-015).

```json
{
  "decisions": [
    {
      "reference": "DSA-2026-000123",
      "decision_type": "post_hidden",
      "decided_at": "2026-11-02T10:00:00Z",
      "appeal_deadline": "2027-05-01T23:59:59Z",
      "status": "not_appealed | open | under_review | decided",
      "outcome": null,
      "can_appeal": true,
      "unread": false
    }
  ],
  "appeal_mode": false
}
```

### `GET /appeals/:reference` (HTML; JSON with `.json`)
Query: `code` (optional, only used to pre-fill the join flow – never grants access alone, FR-011).
Without access → JSON `404` / HTML renders the join page (`needs_verification: true` only if `code` was supplied and matches, so references cannot be probed without a code).

Success `200` (`DsaAppealCaseSerializer`, party view):

```json
{
  "case": {
    "reference": "DSA-2026-000123",
    "viewer_role": "affected_member | notice_submitter | representative",
    "decision": {
      "decision_type": "post_removed",
      "community_rule": { "ground": "…", "explanation": "…" },
      "facts": "The flagged post was removed.",
      "decided_at": "…",
      "account": { "username": "alice", "avatar_template": "…" },
      "content": {
        "available": true,
        "description": "Post in “Topic title”, created 2026-10-30",
        "topic_title": "…",
        "category_name": "…",
        "cooked": "<p>…</p>"
      },
      "signed_by": "The Example moderation team"
    },
    "appeal_deadline": "…",
    "can_file": true,
    "can_post": false,
    "status": "not_appealed | open | under_review | decided",
    "outcome": { "result": "overturned", "reason": "…", "decided_at": "…", "state": "pending | applied | partially_applied | failed", "not_applied": ["restriction_replaced"] },
    "dispute_settlement_bodies": [{ "name": "…", "url": "…" }],
    "messages_url": "/appeals/DSA-2026-000123/messages.json",
    "history": [{ "event": "filed", "at": "…" }, { "event": "party_joined", "role": "representative", "at": "…" }],
    "can_rotate_access_code": true,
    "reply_emails_enabled": true
  }
}
```

Rules: `content.cooked` only for affected member, or when the post is currently publicly visible (FR-019); otherwise `available: false` with `description`. `account` omitted for `no_action`. No reviewer/moderator identifiers anywhere (FR-021). `outcome` and `dispute_settlement_bodies` only when decided (FR-044).

### `POST /appeals/:reference/access/request-code`
Body: `{ "email": "x@y", "access_code": "ABCDE-FGHJK" }`.
- Validates code against `access_code_digest` (constant-time); invalid → `422 { errors: ["The reference or case access code is not valid."] }` (same message for unknown reference).
- Valid → creates `Dsa::EmailVerification(purpose: "appeal:<statement_id>")`, enqueues verification email in the request locale. `202 { "token": "<64 hex>" }`.

### `POST /appeals/:reference/access/verify`
Body: `{ "token", "email", "access_code", "verification_code" }`.
- Wrong code: `422`; 5 failed attempts → token unusable (`422`, "request a new code") (FR-012).
- Success: find-or-create party by role rules (research R9), create access grant, set `_dsa_appeal_access` cookie, record `party_joined` event. `200 { "role": "representative", "case_url": "/appeals/DSA-…" }`.

### `POST /appeals/:reference/file`
Body: `{ "raw": "…", "upload_ids": [1,2] }`. Service `Dsa::Appeals::FileAppeal`.
- `201 { "case": {…party view…} }`.
- `422` raw outside 50–20,000 (message names the limit), > 10 evidence items (message names 10), window closed, already filed, decision not appealable.
- Side effects: case created + routed (FR-033), first message + evidence, `filed` event, notifications to routed eligible reviewers, MessageBus ping.

### `GET /appeals/:reference/messages.json?after_id=`
Party view of thread (`DsaAppealMessageSerializer`):

```json
{
  "messages": [
    {
      "id": 10,
      "author": { "kind": "team", "label": "The Example moderation team" },
      "cooked": "<p>…</p>",
      "created_at": "…",
      "is_appeal": false,
      "evidence": [
        { "kind": "forum_post", "available": true, "snapshot": { "author_username": "bob", "author_name": "Bob", "post_created_at": "…", "category_name": "…", "topic_title": "…", "cooked": "…" } },
        { "kind": "forum_post", "available": false },
        { "kind": "upload", "url": "/appeals/DSA-…/uploads/<sha1>.png", "original_filename": "x.png" }
      ]
    }
  ]
}
```

Party author shape: `{ "kind": "party", "role": "affected_member", "username": "alice", "avatar_template": "…" }` for the affected member; `{ "kind": "party", "role": "representative", "label": "Representative" }` otherwise (FR-022).

### `POST /appeals/:reference/messages`
Body `{ "raw", "upload_ids" }`. `201 { message }`. `403` when decided (FR-044) or not a party. Normal post length limits apply.

### `POST /appeals/:reference/uploads` (multipart `file`)
`201 { "id", "url", "short_url", "original_filename", "filesize" }`. `422` on size/type per site settings (FR-024).

### `GET /appeals/:reference/uploads/:sha1(.:ext)`
Streams the upload if referenced by this case's messages/evidence/snapshot and the actor can view the case (secure uploads on) – else `404`.

### `GET /appeals/:reference/draft` · `PUT /appeals/:reference/draft` · `DELETE …/draft`
Signed-in non-suspended members only (uses `Draft` key `dsa-appeal-<reference>`); other actors keep drafts in `localStorage`. `204` on save/delete.

### `POST /appeals/:reference/access-code/rotate`
Affected member only (party view). `200 { "access_code": "ABCDE-FGHJK", "appeal_url": "…" }` – shown once. Records `access_code_rotated` (reviewer-only event).

### `GET /appeals/:reference/case-file`
Any party. `200 text/html`, `Content-Disposition: attachment; filename="DSA-2026-000123.html"`. Content: Decision panel, party-facing history, thread – same serializers as above (FR-048).

### `PUT /appeals/:reference/email-preferences` · `GET /appeals/unsubscribe/:key`
Body `{ "reply_emails_enabled": false }`. Unsubscribe link sets it to false without requiring a session and without revoking access (FR-045). `204`.

### `DELETE /appeals/session`
Ends appeal mode (revokes `dsa_appeal_sessions` row, clears cookie). `204`.

## Appeal-mode enforcement (FR-030, FR-031)

`ApplicationController#enforce_dsa_appeal_mode` when a valid `_dsa_appeal_session` cookie is present:

| Request | Result |
|---|---|
| Endpoint in `Dsa::AppealMode::ALLOWED_ENDPOINTS` (above appeals endpoints for the user's own cases, `/my-appeals`, `/appeals/session`, boot/asset/locale/status endpoints, the user's `dsa_appeal` notifications via `GET /appeals/notifications.json`) | normal handling |
| Any other HTML GET | `302` → `/my-appeals` |
| Any other request | `403 { "error_type": "dsa_appeal_mode" }` |
| Any request with API key / user API key headers | appeal cookie ignored (normal API auth rules; suspended → refused) |

Sign-in responses when appeal mode starts (password, passkey, email code, OAuth, DiscourseConnect): JSON login endpoints return `200 { "dsa_appeal_mode": true, "redirect_to": "/my-appeals" }`; redirect-based flows redirect to `/my-appeals`. All other sign-in failures are returned exactly as today.
