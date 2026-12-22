# Contract: HTTP API

**Feature**: `001-moderation-appeals` | Data shapes: [../data-model.md](../data-model.md)

All endpoints are JSON, except the case file and the CSV. All return 404 when `dsa_reporting_enabled` or `dsa_appeals_enabled` is off, **except**:

- reads and decisions on cases that already exist (edge "Appeals disabled after cases exist");
- the register, which also requires `dsa_appeals_register_enabled`.

Errors use the standard `render_json_error` shape: `{ "errors": [...], "error_type": "..." }`. Controllers are thin: each action calls one `Service::Base` service and maps `on_*` outcomes, the same way `DsaNoticesController` does.

## Common rules

- **Case access** (`Dsa::Appeals::CaseAccess.for(case, user:, grant_tokens:)`) gives one of `affected_member | notice_submitter | representative | reviewer(deciding|observer) | none`.
  - Party access comes from `user_id` (signed in) or a valid grant token from the `_dsa_case_access` cookie.
  - Reviewer access needs membership in a routed group (or admin) **and** no conflict of interest (FR-026).
  - A user who is both a party and a reviewer is treated as a **party only** (US7.6).
- **`none` ⇒ 403** with `error_type: "dsa_case_access_key_required"` and a fixed message, for unknown references too (FR-013).
- **Party responses never contain**: any `user_id`, `username`, `name` or `avatar_template` of staff, flaggers or other parties; other parties' emails; `decided_by_id`; `assigned_user_id`; reviewable notes; `linked_post_id`/`linked_topic_id` of unavailable evidence.
- **Moderation team label**: `"<SiteSetting.title> moderation team"`, or `"<Category name> moderation team"` when the case's deciding group is a category moderation group.

---

## Party endpoints (`Dsa::AppealsController`)

### `GET /appeals` (HTML shell) and `GET /appeals/mine.json`

**My appeals** (FR-008, US1.2, US1.7). Needs a signed-in user, including one in appeal mode.

Response `200`:

```json
{
  "decisions": [
    {
      "reference": "DSA-2026-000042",
      "decision_kind": "post_hidden",
      "decided_at": "2026-11-02T10:00:00Z",
      "appeal_deadline": "2027-05-01T10:00:00Z",
      "appealable": true,
      "case_status": "open | awaiting_appeal | under_review | decided | null",
      "outcome": "upheld | overturned | modified | null"
    }
  ],
  "appeal_mode": false
}
```

Lists the user's decisions that are within their window **or** have a case, newest first.

### `GET /appeals/:reference` (HTML shell) and `GET /appeals/:reference.json`

**Case page** (FR-012). Optional query `?key=`: when present and correct, the client goes on to the access flow below and then strips `key` from the URL.

Party response `200`:

```json
{
  "case": {
    "reference": "DSA-2026-000042",
    "status": "open",
    "appeal_deadline": "2027-05-01T10:00:00Z",
    "can_file": true,
    "can_post": true,
    "viewer_role": "affected_member",
    "access_key": "1a2b-3c4d-5e6f-7a8b-9c0d",
    "moderation_team_label": "Example moderation team",
    "decision": {
      "kind": "post_hidden",
      "decided_at": "...",
      "community_rule": { "ground": "...", "explanation": "..." },
      "community_rule_status": "classified | not_yet_classified",
      "facts": "Access to the flagged post was disabled.",
      "account": { "username": "affected_user" },
      "content": {
        "available": true,
        "captured_at_decision": true,
        "topic_title": "...",
        "category_name": "...",
        "created_at": "...",
        "cooked": "<p>…</p>"
      },
      "restriction_ends_at": null
    },
    "parties": [ { "id": 7, "role": "representative", "is_viewer": false, "removable": true } ],
    "outcome": null,
    "out_of_court_bodies": [ { "name": "...", "url": "https://..." } ],
    "posts": [ "PartyPost…" ]
  }
}
```

- `decision.account` is only present for the affected member, or when `content_public_at_decision` is true.
- `decision.content.available` is `false` for non-affected parties when the content was not public at decision time.
- `community_rule` is `null` and `community_rule_status` is `"not_yet_classified"` when the statement is still pending.

**PartyPost**:

```json
{
  "id": 991,
  "post_number": 2,
  "created_at": "...",
  "author": { "kind": "party | moderation_team | system", "role": "notice_submitter", "label": "Notice submitter", "is_viewer": false },
  "cooked": "<p>…anonymized…</p>",
  "evidence": [
    { "url": "https://forum.example/t/x/12/3", "status": "captured",
      "snapshot": { "author_username": "...", "author_name": "...", "created_at": "...", "category_name": "...", "topic_title": "...", "cooked": "..." } },
    { "url": "https://forum.example/t/y/99", "status": "unavailable" }
  ]
}
```

Evidence cards look the same for parties and reviewers (FR-017). Reviewers additionally get `linked_post_id`, `linked_topic_id` and `can_open` on unavailable cards.

### `POST /appeals/:reference/access`: open a case with reference + key

Body: `{ "access_key": "1a2b3c4d5e6f7a8b9c0d" }`. Dashes and spaces are ignored; matching is case-insensitive.

- `200` returns `{ "verification_required": true }`. The key is held in server session state, so the next step can be bound to it.
- `403` returns `dsa_case_access_key_required` for a wrong key or an unknown reference.
- `429` when rate-limited (research R11).

### `POST /appeals/:reference/access/request-code`

Body: `{ "email": "a@b.c" }`. Needs the key from the previous step in server session state.

- `202` returns `{ "token": "<64 hex>" }`.
- `422` for an invalid email.
- `429` when rate-limited.

### `POST /appeals/:reference/access/verify-code`

Body: `{ "token": "...", "email": "...", "verification_code": "123456" }`.

- `200` returns `{ "role": "notice_submitter | representative | affected_member" }`, creates or reuses the party (research R10), and sets or extends the `_dsa_case_access` cookie entry for 30 days.
- `422` returns `dsa_notice.verification_invalid` for a wrong code (after the 5th failure the token is dead, US4.4).

### `POST /appeals/:reference/posts`: file an appeal or reply

Body: `{ "raw": "...", "upload_ids": [1, 2] }`.

- **Appeal**: the first party submission while `status = awaiting_appeal`. `raw` must be 50–20,000 characters (FR-014). The decision must be within its window (else `422` with `error_type: "dsa_appeal_window_passed"`, US1.8).
- **Reply**: `raw` must be 1–20,000 characters, and the case status must not be `decided` (else `422` with `error_type: "dsa_case_decided"`).
- More than 10 evidence items in one submission → `422` with `error_type: "dsa_too_much_evidence"` (US1.5).
- `201` returns `{ "post": PartyPost, "case_status": "open" }`.
- Works for silenced members (FR-023) and for members in appeal mode.
- Rate limits: `429`.

### `POST /appeals/:reference/uploads`

Multipart upload for parties, including accountless ones. Uses `UploadCreator` with the site's upload rules (FR-018). Returns the standard upload JSON **without** `user_id`.

### `DELETE /appeals/:reference/parties/:party_id`

Remove a representative (FR-010). Only the affected member may do this, and only for `role = representative`.

- `204` on success; grants are revoked immediately.
- `403` otherwise.

### `GET /appeals/:reference/case-file`

The party case file (FR-037), served as `text/html` with `Content-Disposition: attachment; filename="DSA-2026-000042.html"`. It contains:

- the Decision panel;
- party-visible events;
- the anonymized thread;
- evidence cards.

It contains no flagger identities, no other parties' emails, and no reviewable notes. Available to every party, including after a decision.

---

## Notice handler endpoint (`DsaNoticesController`)

### `PUT /dsa/notices/:id/no-action`

Close a notice with **No action** (FR-002). Needs membership in `dsa_notice_group`, or admin.

- `200` returns `{ "reference": "DSA-2026-000043" }`. It records a `no_action` statement, links the notice, sets `closed_at`, and enqueues the outcome email.
- `409` if the notice is already closed or answered.

---

## Reviewer endpoints (`Dsa::AppealReviewsController`, under `/review/appeals`)

### `GET /review/appeals.json`

Query: `status`, `decision_kind`, `age` (`lt_7d | 7_14d | gt_14d`), `assigned` (`me | anyone | unassigned`), `page`.

Lists cases where the viewer is an eligible reviewer (deciding or observer). Cases where the viewer is conflicted are excluded (US7.6).

Row:

```json
{ "reference": "...", "status": "...", "decision_kind": "...", "filed_at": "...", "age_days": 3, "routed_to": "Marketplace moderation team", "assigned_to": { "username": "mod2" }, "can_decide": true }
```

### `GET /review/appeals/:reference.json`

The reviewer case page. It returns the party payload plus:

- `timeline`: merged events, flags, actions **with actors**, reviewable notes and the statement;
- `assigned_to`;
- `routing`: `{deciding_groups, observer_groups}`;
- `available_outcomes`: e.g. `["upheld", "overturned"]`, computed per research R12/R13;
- `modify_bounds`: `{min, max}` for restriction cases;
- the real author of each post, for reviewers only.

### `POST /review/appeals/:reference/posts`

A reviewer reply, stored as authored by the system user (research R6). Body: `{ "raw": "..." }`. Allowed for deciding and observer reviewers while the case is not decided.

### `PUT /review/appeals/:reference/decide`

Body: `{ "outcome": "upheld | overturned | modified", "reason": "...", "modified_ends_at": "2026-12-20T00:00:00Z" }`.

- `200` returns `{ "case": ReviewerCase }`, with `outcome_status: "pending"`.
- `403` when:
  - the reviewer is the decision-maker or conflicted (US7.5);
  - the reviewer is not a deciding reviewer;
  - the guardian check for the reversing action fails (FR-027).
- `422`:
  - missing reason (US2.7);
  - outcome not offered for this kind (US2.4–2.6);
  - `modified_ends_at` outside `(now, current_end)` (US2.2);
  - case already decided.
- `409` on concurrent decisions (`lock` on the case row).

### `PUT /review/appeals/:reference/assign`

Body: `{ "user_id": 123 }`. Only admins and appeals-group members (FR-033). The assignee must be an eligible, non-conflicted member of a deciding group.

- `200` on success; logs `dsa_appeal_reassigned` and a `reassigned` event.
- `422` for an ineligible assignee.

---

## Public register (`Dsa::AppealsRegisterController`)

### `GET /appeals/register` (HTML) and `GET /appeals/register.json`

Query: `year` (any year with decisions), `outcome` (`not_appealed | pending | upheld | overturned | modified`), `page`.

```json
{
  "years": [2025, 2026],
  "rows": [
    { "reference": "DSA-2026-000042", "decided_at": "2026-11-02", "decision_kind": "post_hidden",
      "community_rule": "No spam", "appealed": true, "outcome": "overturned", "days_to_decision": 4 }
  ],
  "total": 123,
  "load_more_url": "/appeals/register.json?year=2026&page=2"
}
```

No usernames, emails, content, or links to content (FR-040). `404` when the register is disabled (US9.2).

---

## Admin (`Admin::DsaAppealsController`)

### `GET /admin/config/appeals.json`

Summary (FR-041), returned as `{ "years": [...], "summary": [ { "decision_kind": "...", "filed": 10, "overturned_pct": 30.0, "median_days_to_decision": 4.5 } ] }`, plus the settings for the config page.

### `GET /admin/appeals/export.csv?year=2026`

Admins only (US9.3). Streams `text/csv` with columns `reference,decided_at,decision_kind,community_rule,appealed,outcome,days_to_decision`. Non-admins get `403`/`404` through the standard admin constraint.

---

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `POST /session`, omniauth callbacks, passkey login, email/code login | A suspended user who is appeal-mode eligible signs in; the response includes `"dsa_appeal_mode": true`. Anyone else keeps the existing `{ "error": suspended_message, "reason": "suspended" }` (US3.2). |
| `GET /session/current.json`, preloaded `currentUser` | Adds `dsa_appeal_mode` (bool) and `can_review_dsa_appeals` (bool). The current-user `Fields` interface and its type test are updated. |
| Every other controller action during appeal mode | `403` JSON (`error_type: "dsa_appeal_mode"`) or a `302` to `/appeals` for HTML (FR-020/021). |
| `GET /t/:id.json` for a notice PM (notice-group members) | Adds `dsa_notice: { id, closed: bool, reference }` so the **No action** button can be shown. |
