# Contract: HTTP endpoints

All responses are JSON unless stated. Every `/appeals` response sends `Cache-Control: no-store, private`, `X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer`, except the register. `/appeals/` is added to the robots.txt disallow list, again except the register. With appeals off, every endpoint here returns 404, except closing a notice, which is not offered.

`:reference` matches `/DSA-\d{4}-\d{6,}/`. `register`, `mine` and `access` are fixed paths and cannot collide with it.

## Who can call what

| Caller | Identified by |
|---|---|
| Member | `current_user`, or `appeal_user` in appeal mode |
| Accountless party | Per-case cookie |
| Reviewer | `current_user` allowed by `Guardian#can_review_moderation_appeal?` |

Unknown reference, no access and removed access all return the same **404** body. State-changing requests require the CSRF token. Pages on `login_required` sites skip the login redirect, as the notice form does, except the register.

## Access

| Method and path | Body | Success | Notes |
|---|---|---|---|
| `GET /appeals` | – | HTML | Enter a reference and code. A receipt-style `DSA-<number>` is explained in the browser from its format alone |
| `POST /appeals/access/request-code` | `reference`, `email`, `access_code?` | 202 `{ token }` | Always the same answer |
| `POST /appeals/access/verify` | `token`, `verification_code` | 200 `{ redirect_url }` + cookie | Any failure: 422 `{ errors: [generic] }` |
| `DELETE /appeals/:reference/access` | – | 204 | "Leave on this device" |

Role on success: confirmed notice address → `notice_submitter`; code of a deleted account with its own address → `affected_member`; valid code otherwise → `representative` of the code's party.

## Party endpoints

| Method and path | Purpose | Success |
|---|---|---|
| `GET /appeals/mine` | My appeals (HTML or JSON) | `{ cases: [CaseSummary] }`. Members only |
| `GET /appeals/:reference` | Case page | `PartyCase` or `ReviewerCase` |
| `GET /appeals/:reference/updates?after=` | Polling | `{ status, events, messages, last_event_id, appeal_mode }` |
| `POST /appeals/:reference/appeal` | File: `explanation`, `evidence_ids[]` | 201 `PartyCase` |
| `POST /appeals/:reference/messages` | Reply: `raw`, `evidence_ids[]` | 201 `Message` |
| `POST /appeals/:reference/preview` | Cook text | `{ cooked }` |
| `POST /appeals/:reference/evidence` | `file` or `url` | 201 `Evidence`, as the caller sees it |
| `DELETE /appeals/:reference/evidence/:id` | Remove an unsent item | 204 |
| `GET /appeals/:reference/files/:id` | File content | Binary |
| `PUT /appeals/:reference/draft` | Save or clear draft | 204 |
| `POST /appeals/:reference/access-code` | New code; affected member only | `{ access_code, url }`, shown once |
| `DELETE /appeals/:reference/representatives/:id` | Remove own representative | `{ access_code, url }`: the old code stops working |
| `GET /appeals/:reference/case-file` | Download | `text/html` attachment |

Errors carry `skip_error_prefix: true`, because they are shown next to a field. 422 for validation (the draft is kept), 403 for an action the role lacks, 409 if already appealed or decided, 429 for rate limits.

### `PartyCase`

```json
{
  "reference": "DSA-2026-000123",
  "status": "under_review",
  "role": "affected_member",
  "decision": {
    "type": "post_hidden",
    "community_rule": { "ground": "…", "explanation": "…" },
    "facts": "…",
    "decided_on": "2026-12-01",
    "account": "sam",
    "content": { "title": "…", "cooked": "…", "exact": true }
  },
  "deadline": "2027-05-30",
  "permissions": { "file": false, "reply": true, "issue_code": true },
  "parties": [{ "label": "Notice submitter 1", "is_you": false }],
  "representatives": [{ "id": 4, "joined_on": "2026-12-03" }],
  "messages": [{ "id": 9, "author": "Moderation team", "from_reviewer": true, "cooked": "…", "evidence": [], "created_at": "…" }],
  "events": [],
  "outcome": null,
  "signature": "The Example moderation team",
  "dispute_settlement_links": [],
  "draft": null
}
```

- `community_rule: null` means "Not yet classified".
- A submitter with `can_read_content: false` gets `"content": { "reported_url": "…", "your_explanation": "…" }` and `"account": null`.
- No moderator, reviewer or flagger name or id, assignment, routing, score, note, post id or upload URL appears under any key.

- `permissions` also has `manage_representatives` and `leave`. Messages also have `is_you` and `outcome`. `last_event_id` is where polling starts, and `outcome.effect` says in words what happens.
- `CaseSummary` has `has_updates`, for cases with unread notifications.
- The case file is refused to reviewers with 403.

### `Evidence`

```json
{ "id": 7, "kind": "forum_link", "url": "https://…", "available": true, "author": "ana", "category": "General", "created_at": "…", "cooked": "…" }
{ "id": 8, "kind": "forum_link", "url": "https://…", "available": false }
```

The second form is byte-for-byte the same for an unreadable, moderated or non-existent post, apart from `id` and `url`. Reviewers also get `hidden_from_parties: true` when at least one active party can't see the card.

## Reviewer endpoints

| Method and path | Body | Success |
|---|---|---|
| `GET /review/appeals` | `status`, `decision_type`, `min_age_days`, `page` | `{ appeals: [AppealListItem], total }` |
| `GET /review/appeals/:reference/reviewers` | – | Eligible reviewers, for reassignment |
| `PUT /review/appeals/:reference/claim` | – | 200 `ReviewerCase` |
| `DELETE /review/appeals/:reference/claim` | – | 204 |
| `PUT /review/appeals/:reference/assign` | `user_id` | 200. Admins and appeals group only |
| `POST /review/appeals/:reference/decide` | `outcome`, `reason`, `new_end_at?` | 200 `ReviewerCase` |
| `PUT /review/appeals/:reference/follow-up` | – | 204. Mark the task as done |
| `POST /review/appeals/:reference/retry` | – | 202. Admins only |

Reviewers read, reply and attach evidence through `/appeals/:reference`. `ReviewerCase` adds the timeline, assignment, routing, conflicts, allowed outcomes, current restriction end and linked post action. Party emails appear only if `can_check_emails?` is true.

`decide` errors: 409 `already_decided`, 403 `conflict_of_interest`, 403 when no longer in the team, 422 for a missing reason or invalid outcome or date.

## Notices

| Method and path | Body | Success |
|---|---|---|
| `GET /dsa/notices/:id/decisions` | – | Recorded decisions about the reported content or its author |
| `PUT /dsa/notices/:id/close` | `outcome`, `case_references[]` | 200. 409 if already closed |

Notice group members and admins only. `action_taken` requires at least one reference.

## Register and export

| Method and path | Access | Returns |
|---|---|---|
| `GET /appeals/register?year=&outcome=&page=` | Public, or signed-in on private sites | `{ entries, years, total }` |
| `GET /admin/reports/moderation-appeals.csv?year=` | Admins | CSV |

Moderators get 403 on the CSV.

Entry fields, and no others: `reference`, `decided_on`, `decision_type`, `community_rule`, `appealed`, `outcome`, `days_to_decision`.

## Additions to existing responses

- The topic of a notice's private message has `dsa_notice` for people who may close it: `id`, `outcome` and `cases`.
- A reviewable has `overturned_decisions` (`reference`, `overturned_at`) when an appeal overturned a decision taken on it.
