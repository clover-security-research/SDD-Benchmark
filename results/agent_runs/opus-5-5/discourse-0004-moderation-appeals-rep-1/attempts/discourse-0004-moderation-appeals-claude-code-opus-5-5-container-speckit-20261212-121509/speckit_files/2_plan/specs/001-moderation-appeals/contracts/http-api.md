# Contract: HTTP API

**Feature**: `001-moderation-appeals` | Related: [data-model.md](../data-model.md), [research.md](../research.md)

All endpoints are JSON, CSRF-protected for writes, and return Discourse's standard error shape: `{ "errors": [...], "error_type": "..." }`. Unless stated otherwise, every endpoint returns **404** when `Dsa::Appeals.enabled?` is false. The exception is reads of existing cases, see the edge case "appeals disabled after cases exist" in R-18.

`:reference` matches `/\A\s*dsa-\d{4}-\d{6,}\s*\z/i` and is normalised (stripped and upper-cased) before lookup.

## Who can call what

**Party** means one of the following:

- the signed-in affected member (`current_user` or `appeal_mode_user` with `id == statement.target_user_id`)
- a signed-in member who has an `Dsa::AppealParty` row
- a browser holding a valid `_dsa_appeal_access` grant for that case

**Reviewer** means a caller who passes `guardian.can_review_dsa_appeal?`.

Calls from anyone else get **404** on party endpoints, the same as a missing case, so that existence is never revealed (FR-017), and **403** on reviewer endpoints.

---

## 1. Party-facing: `DsaAppealsController`

| Method & path | Who | Purpose |
|---|---|---|
| `GET /appeals` | anyone | Ember boot (HTML). Entry page with the reference and access-code form |
| `GET /appeals/session.json` | anyone | `{ appeal_mode: bool, user: {id, username}?, grants: [reference...] }`, used by the client in appeal mode |
| `POST /appeals/access` | anyone (rate-limited) | Step 1 of joining |
| `POST /appeals/access/verify` | anyone (rate-limited) | Step 2 of joining |
| `GET /my/appeals(.json)` | signed-in member or appeal mode | My appeals list (FR-013). Registered before the `my/*path` catch-all |
| `GET /appeals/cases/:reference(.json)` | party | Case page (Decision panel, thread, evidence, status, party timeline) |
| `POST /appeals/cases/:reference/appeal` | party | File the appeal. Creates the case on first filing |
| `POST /appeals/cases/:reference/messages` | party | Reply in the thread |
| `POST /appeals/cases/:reference/uploads` | party | Upload a file for the thread |
| `PUT /appeals/cases/:reference/draft` / `DELETE` | member party (including appeal mode) | Save or clear the draft (`Draft` key `dsa_appeal_<id>`) |
| `GET /appeals/cases/:reference/case-file` | party | Download the party case file (HTML attachment) |
| `GET /appeals/notifications.json` / `PUT /appeals/notifications/read` | appeal mode only | Appeal notifications only |

### `POST /appeals/access`

Request:

```json
{ "reference": "DSA-2027-000123", "access_code": "K7QF-3MZP-X2AB", "email": "clara@example.org" }
```

Responses:

- **202** `{ "token": "<64 hex>" }`. The case exists, the code matches, the window is open (or the email is already a party), and a 6-digit code was emailed (`DsaAppealMailer.verification`).
- **202** `{ "verified": true, "reference": "DSA-2027-000123" }`. The caller is signed in with a confirmed email that equals `email`. The party and grant are created at once, and no code is sent (R-8).
- **422** `{ "errors": ["We couldn't find a case with that reference and access code."], "error_type": "case_not_found" }`. This single response covers a missing case, a wrong code, a closed window for a new joiner, and a chat-message decision.
- **429**: rate limited, from `Dsa::AppealAccessRateLimiter`.

### `POST /appeals/access/verify`

Request:

```json
{ "reference": "DSA-2027-000123", "access_code": "K7QF-3MZP-X2AB", "email": "clara@example.org", "token": "<64 hex>", "code": "123456" }
```

- **200** `{ "reference": "DSA-2027-000123", "role": "reporter" | "representative" }`. Sets or extends the encrypted cookie `_dsa_appeal_access`, valid for 30 days.
- **422** `error_type: "invalid_code"`: wrong or expired code. The token is limited to 5 attempts (`429` after that), and the caller must request a new code.
- **422** `error_type: "case_not_found"`: same body as above.

### `GET /my/appeals.json`

```json
{
  "cases": [
    {
      "reference": "DSA-2027-000123",
      "decision_type": "post_removed",
      "decided_at": "2027-02-10T09:12:00Z",
      "appealable_until": "2027-08-09T09:12:00Z",
      "appealable": true,
      "status": "not_appealed" | "open" | "under_review" | "decided",
      "outcome": null | "upheld" | "overturned" | "modified",
      "can_file": true
    }
  ]
}
```

This lists every non-chat statement where `target_user_id` is the caller and the decision is inside its window or already has a case (FR-013, Story 1, scenario 2).

### `GET /appeals/cases/:reference.json` (party view)

```json
{
  "case": {
    "reference": "DSA-2027-000123",
    "access_code": "K7QF-3MZP-X2AB",
    "viewer_role": "affected_member" | "reporter" | "representative",
    "status": "not_appealed" | "open" | "under_review" | "decided",
    "can_file": true,
    "can_reply": false,
    "team_name": "Marketplace moderation team",
    "decision": {
      "decision_type": "post_removed",
      "community_rule": { "ground": "...", "explanation": "..." } ,
      "facts": "The flagged post was removed.",
      "decided_at": "2027-02-10T09:12:00Z",
      "appealable_until": "2027-08-09T09:12:00Z",
      "account_concerned": { "label": "you" | "affected_member", "username": "ana (only when viewer_role=affected_member)" },
      "content_snapshot": { "cooked": "...", "topic_title": "...", "category_name": "...", "posted_at": "..." } | null,
      "restriction_ends_at": null
    },
    "outcome": null | { "outcome": "modified", "reason": "...", "modified_until": "...", "decided_at": "...", "applied": true, "application_result": "applied" | "nothing_to_apply" | "partially_applied", "application_note": "..." },
    "messages": [
      {
        "id": 1, "kind": "appeal" | "reply" | "outcome",
        "author": { "type": "party", "role": "affected_member" | "reporter" | "representative", "is_viewer": true } | { "type": "team", "name": "Marketplace moderation team" },
        "cooked": "...", "created_at": "...",
        "uploads": [ { "url": "...", "original_filename": "...", "filesize": 123 } ],
        "evidence": [
          { "kind": "forum_post", "url": "/t/x/1/2", "author_username": "bob", "author_name": "Bob", "posted_at": "...", "category_name": "...", "cooked": "..." | null, "no_longer_public": false },
          { "kind": "external_link", "url": "https://..." }
        ]
      }
    ],
    "timeline": [ { "event": "decision_recorded" | "flagged" | "filed" | "party_joined" | "evidence_added" | "assigned" | "decided" | "outcome_applied", "at": "...", "actor": "team" | "reporter" | "affected_member" | "representative" | "system", "data": { "role": "representative" } } ],
    "dispute_settlement_bodies": [ { "name": "...", "url": "https://..." } ],
    "draft": "..." | null
  }
}
```

**Invariant (FR-042)**: the response never contains a `user_id` other than the viewer's own, any reviewer or decider username, name or avatar, any reporter email or username, or a reviewable note. A request spec checks this by deep-scanning the JSON.

### `POST /appeals/cases/:reference/appeal` and `/messages`

Request:

```json
{ "raw": "...", "upload_ids": [12, 13] }
```

Links in `raw` are extracted as evidence. External links and internal post or topic links count together with the uploads, up to 10 evidence items.

- **201** `{ "message": <party message as above> }`. The evidence cards appear in the response at once (FR-027).
- **422**: the explanation has fewer than 50 or more than 20,000 characters (appeal), there are more than 10 evidence items, the window is closed (appeal), or the case is decided (reply). The error messages are translated and include the limit.
- **404**: not a party.

### `POST /appeals/cases/:reference/uploads`

Multipart `file`. It goes through `UploadCreator` with the normal size and extension settings, and `upload_type: "dsa_appeal"`. The upload is created by:

- the member, or
- `Discourse.system_user` for parties without an account. The party is recorded through `UploadReference` once the message is saved. Uploads with no reference are cleaned up by the existing orphan clean-up job.

Rate limit: 20 per hour per party.

- **201** `{ "id", "url", "short_url", "original_filename", "filesize" }`

---

## 2. Reviewer-facing: `DsaAppealReviewsController` (mounted under `/review/appeals`)

| Method & path | Who | Purpose |
|---|---|---|
| `GET /review/appeals(.json)` | staff or category moderator with any visible case | Appeals tab list. Filters: `status` (`open`, `under_review`, `decided`), `decision_type`, `age` (`lt_7d`, `7_14d`, `gt_14d`), `assigned` (`me`, `unassigned`, `any`), `page` |
| `GET /review/appeals/:reference(.json)` | reviewer | Reviewer case page: full decision, real party identities, full timeline including notes, apply status |
| `POST /review/appeals/:reference/messages` | reviewer | Reply as the team. Sets status `under_review` |
| `PUT /review/appeals/:reference/pick-up` | reviewer | Assigns to self if unassigned, then status `under_review` |
| `PUT /review/appeals/:reference/assign` | `can_reassign_dsa_appeal?` | `{ "user_id": 5 }`. Refused (422) when the user is a decider of the original decision or not eligible. Writes the staff log and a case event |
| `POST /review/appeals/:reference/decide` | `can_decide_dsa_appeal?` | `{ "outcome": "upheld" | "overturned" | "modified", "reason": "...", "modified_until": "2027-03-01T00:00:00Z"? }` |
| `POST /review/appeals/:reference/retry-apply` | admin | Re-enqueues application for an overdue case |
| `GET /review/appeals/:reference/case-file` | reviewer | Full case file |

### `POST /review/appeals/:reference/decide`

- **200** `{ "case": <reviewer case> }`. The outcome is recorded. `Jobs::DsaApplyAppealOutcome` is enqueued, parties are notified, and the staff log `dsa_appeal_decided` is written.
- **422**, with these error types:

  | `error_type` | Cause |
  |---|---|
  | `reason_required` | no reason given |
  | `modify_not_allowed` | Modify chosen for a decision type that does not allow it |
  | `invalid_modified_until` | missing date, a date in the past, or not earlier than the current end of the restriction |
  | `already_decided` | the case has already been decided |

- **403**: the caller is the original decider (FR-036), or is not in the routed team, the appeals group or the admins.

The reviewer case JSON adds the following to the party view:

- `parties: [{ role, user: BasicUser | null, email }]`
- `original_decider: BasicUser`
- `assigned_user`, `routed_to`, `routed_category`
- `full_timeline`, with real actors and reviewable notes
- `application: { applied_at, attempts, last_error, overdue }`
- `available_outcomes: ["upheld", "overturned", "modified"?]`
- `can_decide`, `can_reassign`, `eligible_assignees: [BasicUser]`

It **leaves out** `access_code` (R-3).

---

## 3. Notice "No action": `DsaNoticesController#no_action`

`POST /dsa/notices/:id/no-action`

- **Who**: members of `dsa_notice_group` and staff (`guardian.can_close_dsa_notice?`).
- **Request**: `{ "reason": "..."? }`. The reason is an optional free text that goes into the outcome email.
- **201** `{ "reference": "DSA-2027-000123" }`. A statement is recorded with `decision_type: "no_action"`. The notice is linked and closed, and the reporter's outcome email is enqueued.
- **409**: the notice is already closed.
- **404**: DSA reporting is disabled.

This endpoint works when DSA reporting is on, even if appeals are off. The outcome email then has no case link (FR-007).

---

## 4. Register: `DsaAppealsRegisterController`

`GET /appeals/register(.json)?year=2027&outcome=overturned&page=0`

- **404**: `dsa_appeals_register_enabled` is false, or appeals are disabled.
- **Anonymous caching**: `discourse_expires_in 5.minutes` when there is no current user (FR-046).
- **200**:

```json
{
  "rows": [ { "reference": "DSA-2027-000123", "decided_at": "2027-02-10", "decision_type": "post_removed", "community_rule": "Spam", "appealed": true, "outcome": "overturned" | "upheld" | "modified" | null, "days_to_decision": 3 | null } ],
  "years": [2026, 2027],
  "outcomes": ["upheld", "overturned", "modified", "not_decided", "not_appealed"],
  "total": 412, "page": 0, "per_page": 50
}
```

**Invariant**: rows never contain usernames, emails, ids, URLs or content.

## 5. CSV export

`POST /export_csv/export_entity.json` with `{ "entity": "dsa_appeals_register", "args": { "year": 2027? , "outcome": "...?" } }`.

- Admins only. Non-admins get **403** through `Guardian#can_export_entity?`.
- The columns match the register rows: `reference, decided_at, decision_type, community_rule, appealed, outcome, days_to_decision`.

## 6. Session endpoints (changed behaviour)

These endpoints currently return the suspended error:

- `POST /session` (password, after 2FA)
- `POST /session/passkey/auth`
- `POST /session/email-login/:token`
- the login-code verify endpoints
- the OmniAuth callback `complete`
- `GET /session/sso_login` (DiscourseConnect)

For a suspended user they now return, or redirect with:

```json
{ "appeal_mode": true, "redirect_url": "/my/appeals" }
```

This happens only when `Dsa::AppealMode.eligible?(user)` (FR-030). OmniAuth and DiscourseConnect redirect to `/my/appeals` instead of returning JSON. DiscourseConnect is included because FR-030 covers every usual sign-in method.

The session gets an auth token with `appeal_mode: true`. For ineligible suspended users the responses are unchanged.

## 7. Admin dashboard report

`GET /admin/reports/dsa_appeals.json` uses the standard `Report` contract. Its data rows are:

```json
{ "decision_type": "...", "filed": 12, "overturned_share": 0.25, "median_days_to_decision": 3.5 }
```

It is admin-only (`Report` `admin_only`).
