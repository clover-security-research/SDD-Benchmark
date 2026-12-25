# Contract: Appeals HTTP endpoints

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

JSON over HTTP, following `DsaNoticesController` and `DsaStatementsController`. The JSON:API Kit is not used (R16). Status codes follow `CLAUDE.md`: 201 with data on create, 200 with data on read, 204 when nothing is returned.

## Conventions

- **Case lookup**: every case route is keyed by `case_reference` (`DSA-<year>-<six digits>`). An unknown reference and a reference the caller may not access both return `404`, so the endpoints do not reveal which references exist.
- **Access**: a request is authorised if the user is a party on the case (signed in), or the request carries a valid `dsa_appeal_access` cookie for a party on the case (R9). Parties without an account always need the cookie.
- **Party views**: responses for parties use the party timeline only (FR-035, FR-036). They never include `decision_maker_id`, `decided_by_id`, reviewer ids, or flagger identity.
- **Team name**: reviewer posts in the thread are returned with `author.display_name` set to the team name (site or category), never a reviewer username (FR-029).
- **Errors**: `422` with `errors` (array of strings) for validation; `403` for a reviewer who is the decision-maker (FR-030); `429` with `retry_after` for verification rate limits (R9); `409` when an outcome conflicts with current state.

## Party endpoints

### `GET /dsa/appeals`: My appeals (signed in)

Lists every decision about the signed-in member taken in the last `dsa_appeals_window_days` (FR-007, US1-6). Available in appeal mode (FR-020).

**200**

```json
{
  "decisions": [
    {
      "case_reference": "DSA-2026-000142",
      "decision_type": "suspended",
      "decided_at": "2026-11-02T10:14:00Z",
      "appealable_until": "2027-05-01T10:14:00Z",
      "appeal_status": "none | open | under_review | decided",
      "can_appeal": true
    }
  ]
}
```

`can_appeal` is false when the window has closed, when an appeal already exists, or when `decision_type` is `chat_message` (out of scope).

### `GET /dsa/appeals/cases/:case_reference`: case page (party)

**200**

```json
{
  "case_reference": "DSA-2026-000142",
  "status": "open | under_review | decided",
  "decision_panel": {
    "decision_type": "suspended",
    "community_rule": { "ground": "string", "explanation": "string" },
    "facts": "string from the statement of reasons",
    "decided_at": "2026-11-02T10:14:00Z",
    "account": { "username": "string" },
    "content": { "url": "string", "snapshot_text": "string", "snapshot_at": "2026-11-02T10:14:00Z" }
  },
  "outcome": null,
  "viewer_party": { "kind": "affected_member", "can_appeal": true },
  "thread": [
    {
      "id": 901,
      "author": { "display_name": "Trust & Safety team", "party_kind": null },
      "kind": "reviewer | party",
      "party_kind": "affected_member | notice_submitter | representative | null",
      "created_at": "2026-11-03T08:00:00Z",
      "cooked": "<p>...</p>",
      "evidence": [ { "id": 12, "kind": "forum_link", "card": { } } ]
    }
  ],
  "timeline": [ { "kind": "filed", "at": "2026-11-02T11:00:00Z" } ]
}
```

- `content.snapshot_text` is the content as it was when the decision was taken (US1-2).
- `evidence` entries are present on the post that carries them. `forum_link` cards carry `author_username`, `created_at`, `category_name` and `text` from the snapshot (FR-015).
- `timeline` is the party timeline only (FR-035).

### `POST /dsa/appeals/cases/:case_reference/verify-email`: request a code (no account)

Request body: `{ "email": "string" }`.

**200** `{ "token": "64 hex chars", "expires_in": 1800 }`

**429** `{ "errors": [...], "retry_after": 3600 }` when 3 requests per (case, email) per hour, or 10 per IP per hour, are exceeded (R9).

The code is sent by email. The response does not say whether the address matched any party.

### `POST /dsa/appeals/cases/:case_reference/verify-code`: join the case

Request body: `{ "token": "64 hex chars", "email": "string", "code": "000000" }`.

**200** Sets the `dsa_appeal_access` cookie (30 days, FR-009) and returns `{ "party": { "kind": "notice_submitter | affected_member | representative" } }` (FR-010).

**422** `{ "errors": ["..."] }` for a wrong or expired code. After 5 wrong attempts on one code the code is invalid and the person must request a new one (US3-5).

### `POST /dsa/appeals/cases/:case_reference/appeal`: file an appeal

Request body: `{ "explanation": "string", "evidence": [ { "kind": "forum_link | external_link", "url": "string" } ] }`. Uploads are added through the evidence endpoint below.

**201** `{ "case_reference": "...", "status": "open" }`

**422** for an explanation under 50 or over 20,000 characters (US1-4, FR-013), an evidence list over 10 (FR-014), or a case that already has an appeal from this party.

On success the system creates the `ReviewableDsaAppeal` and routes it (R7), creates the thread post, and writes the `filed` timeline event.

### `POST /dsa/appeals/cases/:case_reference/evidence`: add evidence

Request body: `{ "kind": "upload | forum_link | external_link", "upload_id": 1, "url": "string" }`.

**201** `{ "evidence": { "id": 12, "position": 3, "kind": "forum_link", "visible_at_capture": true } }`

**422** `{ "errors": ["Evidence limit is 10 items"] }` for the 11th item (Edge Cases, FR-014).

For a `forum_link` that is not visible to the party, the response has `visible_at_capture: false` and the link is shown as an ordinary link. The party is told in the response `warnings` array (Edge Cases).

### `POST /dsa/appeals/cases/:case_reference/replies`: reply in the thread

Request body: `{ "raw": "string" }`. Formatting, quoting and uploads follow the topic composer rules (FR-018).

**201** `{ "post": { "id": 902, "created_at": "..." } }`

A reply carries a forum-link evidence snapshot where the reply contains a forum link (FR-015). Replies are accepted in every status except when the outcome has been applied and the case is closed to replies. The "closed to replies" rule is an open item in `tasks.md`.

### `GET /dsa/appeals/cases/:case_reference/case-file`: download the case file

Available to any party at any time (FR-035).

**200** `Content-Type: text/plain; charset=utf-8`, `Content-Disposition: attachment; filename="DSA-2026-000142.txt"`.

The body is the party timeline followed by the thread, with no staff, reviewer or flagger identity (FR-036).

## Reviewer endpoints

Reviewer decisions and reassignments use the existing reviewable endpoints, so the queue, the action bar, and the staff action log behave as they do for other reviewables.

- `PUT /review/:reviewable_id/perform/:action_id`: `action_id` is `uphold`, `overturn`, `modify`, or `reassign`. The request body carries `reason` (required for uphold, overturn and modify, FR-023), `modified_until` (Modify on suspension or silence only, FR-025), and `assigned_to_id` (reassign only).
  - **200** with the updated reviewable, on success.
  - **403** when the reviewer is the decision-maker (FR-030).
  - **422** when the action is not valid for the decision type (FR-024), or when `modified_until` is not earlier than the current end or is in the past (FR-025).
- The decision is recorded in the staff action log as `appeal decided` with reviewer, case and outcome (FR-047). Reassignment is logged as `appeal reassigned` (FR-047).
- `GET /review?status=pending&type=ReviewableDsaAppeal`: the Appeals tab (FR-022). Filters: `status`, `decision_type`, `age` (days).
- `GET /review/:reviewable_id`: reviewer case view. The response includes the decision panel, the thread, the evidence cards, `timeline` (the full reviewer timeline, FR-034), and `decided_by` for decided cases (reviewer-only).

## Notice triage (new)

- `PUT /review/:reviewable_id/perform/no_action`: the `ReviewableDsaNotice` action (R5). Records a `DsaStatementOfRecord` with `decision_type: no_action` and the notice's post as the content concerned (FR-002). Returns 200 with the reviewable.

## Outbound messages

Every decision message sent while appeals are enabled includes the case reference and an **Appeal this decision** link, and replaces the legacy appeal-email line (FR-003). The change is made once, in `Dsa::AppealInstructions.message_options` (research finding F6), so all eight existing call sites inherit it. When appeals are disabled, the messages are unchanged.

Party-facing messages (notifications and email) are signed "The <site> moderation team", or "<Category> moderation team" when a category team decided (FR-028). They include no staff identity (FR-037).
