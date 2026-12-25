# Contract: HTTP endpoints

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Classic Rails controllers under `app/controllers/dsa/appeals/`, each action
delegating to a `Service::Base` service. JSON unless stated. All
state-changing requests require the standard CSRF token.

## Conventions that apply to every endpoint

- **Actors**. *Member*: `current_user`, or the request's appeal member
  (suspended, appeal mode). *Accountless*: a valid case-access cookie.
  *Reviewer*: `current_user` who is currently eligible for the case.
- **Party endpoints accept a browser session or a case-access cookie only.**
  API keys, user API keys and impersonated sessions get the uniform not-found
  response.
- **Uniform not found (FR-015, FR-017)**. Any `/appeals/:reference…` or
  `/review/appeals/:reference…` request where the reference is malformed,
  unknown, or not accessible to the actor returns the same status (`404`) and
  the same body. The HTML shell for `/appeals/:reference` is always served and
  carries no case data.
- **Feature off (FR-073)**. With `dsa_appeals_enabled` off, every endpoint
  here returns `404`, except endpoints addressing a case that is already filed
  and undecided (reading, replying, deciding, applying, case file), and the
  admin export.
- **Party payloads never contain** a staff username, name, avatar, user id,
  profile link, assignment, internal event, flagger, score or team note, and
  never contain another side's party, submission, evidence or event. Team
  authors appear only as `{ "kind": "team", "label": "…" }`.
- **Identifiers** in party payloads are the case reference and `public_id`
  UUIDs.
- Validation failures: `422` with `errors`. Rate limits: `429`.
- 204 for actions that return nothing; 201 when a resource is created.

## Pages (HTML shell, served to anyone)

| Path | Notes |
|---|---|
| `GET /appeals` | lookup form |
| `GET /appeals/mine` | member page; signed-out visitors are sent to sign in |
| `GET /appeals/register` | `404` when the register setting is off |
| `GET /appeals/:reference` | identical shell for every reference |
| `GET /review/appeals`, `GET /review/appeals/:reference` | inside the review queue |

These skip the login-required redirect so that accountless parties can reach
them on login-required sites.

## Member

### `GET /appeals/mine.json`

Member only. Decisions about the member that are inside their window or have a
case (FR-009), newest first.

```json
{ "decisions": [ {
    "reference": "DSA-2026-000123",
    "kind": "post_hidden",
    "decided_at": "…", "appeal_deadline_at": "…",
    "can_appeal": true,
    "case": { "status": "open", "outcome": null, "application_status": "none" }
} ] }
```

### `GET /appeals/notifications.json`

Member only. The member's notifications of the appeal type only (FR-043).

## Accountless access

### `POST /appeals/access`

Body: `reference`, `email`, optional `representative_code`, optional
`display_name`, optional `locale`.

Always `202 { "token": "<64 hex>" }` for any well-formed input, whether or not
the reference exists or the address is entitled. A code is emailed only to an
entitled address (FR-011, FR-016). Rate limited per email, per reference and
per network origin.

### `POST /appeals/access/verify`

Body: `token`, `verification_code` (6 digits).

- `201 { "reference": "…" }` and sets the case-access cookie when the code is
  right and the address was entitled.
- `422` with one generic message in every other situation. At most five
  attempts per token; codes expire after 30 minutes (FR-010).

### `DELETE /appeals/:reference/access`

Ends this browser's access to the case. `204`.

### `GET /appeals/unsubscribe/:token` → confirmation page; `POST` stops reply emails for that party. `204`.

## Case (party view)

### `GET /appeals/:reference.json`

```json
{
  "reference": "DSA-2026-000123",
  "viewer": { "role": "affected", "side": "<uuid>", "can_post": true, "can_file": false },
  "status": "under_review",
  "decision": {
    "kind": "post_hidden", "community_rule": "…", "facts": "…",
    "decided_at": "…", "appeal_deadline_at": "…",
    "account": { "username": "…" },
    "content": { "withheld": false, "topic_title": "…", "cooked": "…", "url": "…" }
  },
  "outcome": { "result": "overturned", "reason_cooked": "…", "decided_at": "…",
               "from": { "kind": "team", "label": "…" }, "application_status": "applied" },
  "conversation": [ {
      "id": "<uuid>", "kind": "appeal", "created_at": "…", "cooked": "…",
      "from": { "kind": "party", "role": "affected", "representative": false, "name": "…" },
      "evidence": [
        { "id": "<uuid>", "kind": "upload", "filename": "…", "download_path": "/appeals/…/evidence/<uuid>/file" },
        { "id": "<uuid>", "kind": "external_link", "url": "…", "preview_html": "…" },
        { "id": "<uuid>", "kind": "forum_link", "url": "…", "card": null }
      ] } ],
  "events": [ { "id": "<uuid>", "kind": "filed", "created_at": "…" } ],
  "representatives": [ { "id": "<uuid>", "name": "…", "joined_at": "…" } ],
  "representative_code": "…",
  "dispute_settlement_cooked": "…",
  "draft": { "raw": "…", "evidence": [] }
}
```

Rules:

- `decision.account` and `decision.content` follow FR-021: full for the
  affected side; for a notice-submitter side, `account` is absent and
  `content` holds only the reported link unless the content was viewable
  signed out when decided. `content.withheld` with a description replaces the
  content when staff withheld it (FR-022).
- `conversation`, `events` and `representatives` contain the viewer's side
  only. `representative_code` appears only for a principal party.
- A forum-link `card` is `null` unless the viewer may see it (FR-031, FR-032);
  the `null` form is identical for a post that does not exist.
- `outcome` is `null` until decided.

### `POST /appeals/:reference/submissions`

Body: `raw`, `evidence` (array, at most 10: `{ kind: "upload", id }` or
`{ kind: "link", url }`).

- First submission on a decision without a case **files the appeal**: requires
  a principal party or their representative, the decision appealable and
  inside its window, 50–20,000 characters. Creates the case and routes it.
- Otherwise a reply: requires the case open or under review.
- `201` with the created conversation entry. `422` for length, more than 10
  items, or a closed conversation.
- Rate limited per party.

### `PUT /appeals/:reference/draft`, `DELETE /appeals/:reference/draft`

Party-scoped draft. `204`.

### `POST /appeals/:reference/evidence-uploads`

Multipart file. Applies the site's member file type and size limits; rate
limited per party (tighter for accountless parties). `201 { "id": "<uuid>",
"filename": "…" }`. The response never contains a storage address.

### `GET /appeals/:reference/evidence/:id/file`

Streams the file after the case access decision for that side. Attachment
disposition, `X-Content-Type-Options: nosniff`, sandboxing content security
policy, `Cache-Control: private, no-store`. Uniform not found otherwise
(FR-034).

### `DELETE /appeals/:reference/representatives/:id`

Principal party of that side (or a reviewer through the reviewer endpoint).
Ends that representative's access at once. `204`.

### `POST /appeals/:reference/representative-code/reset`

Principal party. `200 { "representative_code": "…" }`.

### `GET /appeals/:reference/case-file`

HTML document as a download, generated for the requesting viewer from the same
data as their case view (FR-063, FR-064). Works for parties and reviewers;
reviewers' files include the internal timeline. Rate limited.

## Reviewer

All require `current_user` who is eligible for the case **at the time of the
request** (research R12). Otherwise uniform not found.

### `GET /review/appeals.json`

Query: `status`, `kind`, `age`, `page`. Only cases the user is eligible for
(FR-050).

### `GET /review/appeals/:reference.json`

Decision panel, every submission with its side and real author, evidence
(cards subject to the reviewer's own permission), all events, assignment, the
timeline (review history only when the reviewer can see that review item),
who a reply will be visible to for each addressing option, party emails only
for admins and appeals-group members (FR-023), and links to the member's other
cases where permitted (FR-052).

### `PUT /review/appeals/:reference/assignment`

Body: optional `user_id`. Without it the reviewer picks the case up. With it,
admins and appeals-group members reassign to another eligible reviewer
(FR-051). `422` when the target is not eligible. Logged.

### `POST /review/appeals/:reference/replies`

Body: `raw`, `to` (`"all"` or an array of side ids). `201`.

### `POST /review/appeals/:reference/outcome`

Body: `outcome` (`uphold`, `overturn`, `modify`), `reason`, optional
`ends_at`.

- `201` with the decided case.
- `422`: no reason; Modify not offered for the kind; `ends_at` not earlier
  than the end date in force.
- `409`: already decided.
- Uniform not found: not eligible, excluded, or not personally permitted for
  that kind (FR-047, FR-048).

### `PUT /review/appeals/:reference/content-withholding`

Body: `withheld`, `description`. FR-022. `204`.

### `DELETE /review/appeals/:reference/representatives/:id` → `204`.

## Notices

### `PUT /dsa/notices/:id/close`

Notice-handling group members and admins. Body: `outcome` (`no_action` or
`action_taken`), and for `action_taken` the `decision_references` to link
(limited to decisions about the post the notice resolves to). Records the
decision or links, creates the notice-submitter party, sends the outcome
email. `200` with the notice state and the case reference(s). `409` if already
closed.

## Public and admin

### `GET /appeals/register.json`

Anyone, when the register setting is on. Query: `year`, `outcome`, `page`.

```json
{ "entries": [ { "reference": "DSA-2026-000123", "decided_on": "2026-03-01",
  "kind": "post_hidden", "community_rule": "…", "appealed": true,
  "outcome": "overturned", "days_to_decision": 3 } ],
  "years": [2026], "total": 1 }
```

No other attribute is ever present (FR-066).

### `GET /admin/dsa/appeals/export.csv`

Admins only. Same rows and columns as the register for the same filters.
Available when the register is off (FR-067).

## Changed existing endpoints

| Endpoint | Change |
|---|---|
| `POST /session`, passkey, email login, login-code and external-login completion | a suspended member with appeal access is signed in to appeal mode; the response tells the client to go to `/appeals/mine` instead of returning the suspended error. Members without appeal access are refused exactly as today |
| Every other endpoint | a request carrying an appeal member is redirected to `/appeals/mine` (page navigation) or refused with `403` (anything else), unless the action is on the appeal-mode allow-list |
| `PUT /review/:id/perform/:action` | refused for the person who took the "no action" decision when the review item was created by overturning it (FR-060) |
| Message bus | a connection carrying an appeal member is refused |
