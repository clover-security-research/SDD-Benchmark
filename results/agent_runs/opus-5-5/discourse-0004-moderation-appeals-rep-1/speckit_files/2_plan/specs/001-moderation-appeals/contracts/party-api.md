# Contract: Party-facing HTTP API

Controller: `DsaAppealsController` (Rails JSON, `Service::Base` services). All routes 404 unless `dsa_reporting_enabled`. The controller skips `redirect_to_login_if_required` and `redirect_to_profile_if_required`, like `DsaNoticesController`. HTML GETs render `default/empty` to boot the Ember app.

## Case access resolution

Every `:reference` endpoint resolves the case through `Dsa::CaseAccess.for(request, current_user)`. The requester is authorised if **any** of these hold:

1. `current_user` is the affected member (`statement.affected_user_id`, not for `no_action`).
2. `current_user` is a non-removed party on the case.
3. The `_dsa_appeal_access` cookie holds a valid grant for the case (see data-model §8).
4. `current_user` passes `Guardian#can_review_dsa_appeal_case?` (routed reviewer or admin). Reviewer views are served by [reviewer-api.md](./reviewer-api.md), and party endpoints return the party view to reviewers only for preview.

Otherwise the response is **404 `{"errors": ["…not found…"]}`**, identical for "no such reference" and "not authorised" (FR-018). References are normalised with `strip.upcase`.

## Identity rules for every party response (FR-020 to FR-022)

These responses never include:

- user ids, usernames, names or avatars of staff, reviewers or flaggers
- the moderator of the original decision
- `decided_by_id`, `assigned_to_id` or `acting_user_id`
- emails of other parties
- notice-submitter identity (for affected member or representative viewers)
- reviewable notes or flag details

Staff posts and outcomes carry `author_label` = the team signature (`"<Site title> moderation team"` or `"<Category name> moderation team"`).

---

## GET `/my-appeals` (HTML) · GET `/my-appeals.json`

Requires sign-in (normal or appeal mode). Lists the signed-in member's decisions where `affected_user_id = current_user.id` and (`appealable_until > now` or a case exists), plus cases where they are a party.

```json
{
  "cases": [
    {
      "reference": "DSA-2027-000042",
      "decision_type": "suspended",
      "decided_at": "2027-02-10T12:00:00Z",
      "appealable_until": "2027-08-09T12:00:00Z",
      "status": "not_appealed | open | under_review | decided",
      "outcome": null,
      "can_appeal": true,
      "party_role": "affected_member"
    }
  ],
  "appeal_mode": true
}
```

## GET `/appeals` (HTML)

The join page. Its form has reference, access code, email, and then the code step.

## POST `/appeals/access/request-code`

Body: `{ "reference": "DSA-2027-000042", "access_code": "ABCDE-FGHJK" | null, "email": "x@example.com" }`

- Validates: email format (as `Dsa::RequestNoticeVerification`) and reference `≤ 32` chars.
- Rate limits (`Dsa::AppealRateLimiter`): per IP 5/h, per email digest 3/day, per normalised reference 10/h, and a global cap. On exceeding a limit: **429**.
- **Always** responds `202 { "token": "<64 hex>" }` when the input is valid, and emails a 6-digit code (`dsa_appeal_verification` template) whether or not the case exists. The email is in the request locale.
- Invalid input: `422 { "errors": [...] }`.

## POST `/appeals/access/verify`

Body: `{ token, email, verification_code, reference, access_code? }`

Flow: `Dsa::NoticeVerification.verify`, then `consume`, then `Dsa::JoinAppealCase`. The join rules are in [research.md R11](../research.md#r11-accountless-access-verification-join-and-grants-fr-014-to-fr-018).

- Success: `200 { "reference": "...", "party_role": "notice_submitter|representative|affected_member" }`. Sets the `_dsa_appeal_access` cookie (encrypted, httponly, `SameSite=Lax`, `secure` when `force_https`, expires in 30 days). Records a `party_joined` event (party-visible, role only) on first join.
- Wrong code: `422`, `type: "verification_invalid"`, and counts towards attempts (5 per token).
- Valid code but no case match or bad access code: `404` generic, and counts towards the per-reference limit.

## POST `/appeals/cases/:reference/join` (signed in)

For signed-in members whose confirmed account email matches a notice on the case (edge case "notice submitter is also a member"), or who hold the access code. Body: `{ access_code? }`. Uses the same join service with `email = Dsa::Notice.verified_account_email(current_user)`. Response as for verify, with no cookie (the account is the credential).

## GET `/appeals/cases/:reference` (HTML) · GET `/appeals/cases/:reference.json`

```json
{
  "case": {
    "reference": "DSA-2027-000042",
    "status": "open",
    "outcome": null,
    "outcome_reason": null,
    "modified_until": null,
    "application_status": null,
    "application_note": null,
    "appealable_until": "2027-08-09T12:00:00Z",
    "can_appeal": false,
    "can_reply": true,
    "viewer_role": "affected_member",
    "signature": "Example forum moderation team",
    "decision": {
      "decision_type": "suspended",
      "decided_at": "2027-02-10T12:00:00Z",
      "facts": "The author of the flagged post was suspended.",
      "community_rule": { "ground": "…", "explanation": "…" } ,
      "restriction_ends_at": "2027-03-10T12:00:00Z",
      "account": { "username": "affected_user", "created_at": "2020-01-01" },
      "content": { "cooked": "<p>…</p>", "created_at": "…", "topic_title": "…", "category_name": "…" }
    },
    "parties": [ { "role": "affected_member", "is_you": true }, { "role": "representative", "is_you": false } ],
    "events": [ { "type": "filed", "created_at": "…", "role": "affected_member" } ],
    "posts": [
      {
        "id": 123,
        "author_label": "Affected member | Notice submitter | Representative | Example forum moderation team",
        "is_you": true,
        "kind": "appeal | reply | system",
        "cooked": "<p>…</p>",
        "created_at": "…",
        "evidence": [
          { "kind": "forum_post", "available": true, "snapshot": { "author_username": "…", "created_at": "…", "category_name": "…", "cooked": "…" } },
          { "kind": "forum_post", "available": false },
          { "kind": "external_link", "url": "https://…" },
          { "kind": "upload", "url": "/secure-uploads/…", "original_filename": "…" }
        ]
      }
    ],
    "dispute_settlement_bodies": [ { "name": "…", "url": "…", "description": "…" } ],
    "draft_key": "dsa-appeal-case-123"
  }
}
```

Notes:
- `community_rule` is `null` when there is no classification (the Decision panel says no rule was recorded).
- `decision.account`/`content` come from `statement.snapshot` (FR-028, edge case "content later deleted").
- `decision.account` is omitted for `no_action` when the viewer is a notice submitter. The content-concerned snapshot is still shown.
- `parties` never exposes emails or notice-submitter identities. `is_you` lets the UI highlight the viewer.
- `draft_key` is present only for signed-in viewers.

## POST `/appeals/cases/:reference/appeal`

Files the appeal. Body: `{ raw, upload_ids: [] }`. Service: `Dsa::FileAppeal`.

- **201** `{ case: <as above> }`
- **422**: raw outside 50..20,000 (`errors` say which limit), more than 10 evidence items ("at most 10 evidence items"), window closed (`type: "appeal_window_closed"`), or already filed (`type: "already_filed"`; the client then posts a reply instead).
- **403**: appeals disabled (`dsa_appeals_enabled` off), or a `no_action` affected author attempting.

Side effects:
- creates the case (if absent) and the thread topic with the first post
- runs routing (R13) and stores evidence items
- records `filed` and `evidence_added` events
- notifies reviewers (`dsa_appeal_update`) and other parties
- sets the status to `open`

## POST `/appeals/cases/:reference/replies`

Body: `{ raw, upload_ids: [] }`. Service: `Dsa::ReplyToAppealCase`. Length is `min_post_length..20,000`, with at most 10 evidence items.

- **201** `{ post: <post shape> }`
- **422** validation errors
- **403** case decided (parties)

Triggers notifications (R16), including batched emails for accountless parties.

## Uploads

The existing `POST /uploads.json` with `type=dsa_appeal_case` and `dsa_appeal_reference=<ref>` is allowed for case parties (including appeal mode). Accountless parties with a grant use `POST /appeals/cases/:reference/uploads` (a thin wrapper around `UploadCreator`, the same limits as `UploadsController`). Uploads are linked to the thread post on submit.

## Drafts

The existing `/drafts/:key` endpoints with key `dsa-appeal-case-<case_id>`, for signed-in parties only.

## GET `/appeals/cases/:reference/case-file`

Returns `200 text/html` with `Content-Disposition: attachment; filename="DSA-2027-000042.html"`. Content: the Decision panel, party-visible events and the full thread with identity masking. Unauthorised requests get a 404 (FR-047, US8-AS2).

## DELETE `/appeals/access/:reference`

Forgets this browser's grant: removes it from the cookie and deletes the grant row. `204`.
