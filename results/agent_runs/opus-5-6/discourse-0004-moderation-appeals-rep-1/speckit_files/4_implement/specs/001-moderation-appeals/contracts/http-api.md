# Contract: HTTP API

JSON under the site base path. All routes return `404` while `dsa_appeals_enabled` is off. State changes need a CSRF token. `:reference` matches `DSA-\d{4}-\d{6,}`. Who may call what is defined in [access-control.md](./access-control.md).

## Party endpoints (`DsaAppealsController`, `DsaMyAppealsController`)

| Method and path | Purpose | Success |
|---|---|---|
| `GET /my/appeals` | page and list for the signed-in or appeal-mode member; declared before `my/*path` | 200 |
| `GET /appeals` | reference entry page | 200 |
| `GET /appeals/case/:reference` | page; JSON returns the case for the current party | 200 |
| `POST /appeals/case/:reference/verify-email` | `{email}` → `{token}`; same reply for unknown cases | 202 |
| `POST /appeals/case/:reference/join` | `{token, email, verification_code, access_code?, name?}`; sets the cookie | 201 |
| `DELETE /appeals/case/:reference/access` | end access in this browser | 204 |
| `POST /appeals/case/:reference/appeal` | `{raw, evidence: []}` | 201 |
| `POST /appeals/case/:reference/messages` | `{raw, evidence: []}` | 201 |
| `GET /appeals/case/:reference/status` | `{version, status}` for polling | 200 |
| `POST /appeals/case/:reference/files` | multipart `file` → evidence id | 201 |
| `GET /appeals/case/:reference/files/:id` | file contents | 200 |
| `DELETE /appeals/case/:reference/files/:id` | remove own unsubmitted file | 204 |
| `DELETE /appeals/case/:reference/representatives/:party_id` | remove a representative and replace the code | 200 with new code |
| `GET /appeals/case/:reference/case-file` | HTML attachment | 200 |

An `evidence` item is `{kind: "file", id}` or `{kind: "url", url}`. The server decides whether a URL is a forum post.

### Case for a party

```json
{
  "dsa_appeal": {
    "reference": "DSA-2027-000412",
    "status": "appealable | open | decided | closed",
    "deadline": "2027-08-02T10:00:00Z",
    "can_appeal": true,
    "can_reply": false,
    "decision": {
      "kind": "post_hidden",
      "decided_at": "…",
      "restriction_ends_at": null,
      "community_rule": { "ground": "…", "explanation": "…" },
      "content": { "title": "…", "cooked": "…", "url": "…", "created_at": "…", "approximate": false },
      "account": { "username": "…" }
    },
    "notice": null,
    "access_code": "K7QF-9M2P-XT4R-H8WD",
    "me": { "role": "affected_member" },
    "representatives": [{ "id": 7, "name": "…", "email": "…" }],
    "messages": [
      { "id": 1, "from": "you | representative | party | team", "name": "The Example moderation team",
        "cooked": "…", "created_at": "…", "evidence": [] }
    ],
    "outcome": null,
    "dispute_bodies": [{ "name": "…", "url": "…" }]
  }
}
```

- `status` is `appealable` for a side that has not appealed, even when another side has. It is `closed` when the window ended without an appeal.
- `community_rule` is null while unclassified. `content` and `account` are null when the submitter could not read the content.
- A hidden card is `{ "kind": "post_card", "url": "…", "available": false }` in every case.
- `version` in `status` changes only for events this side can see.

### Errors

| Case | Response |
|---|---|
| Unknown reference, wrong access code or unmatched email | `422`, one identical message |
| Old notice reference (`DSA-12`) | `422`, explains the format; checked by pattern only |
| Wrong or expired email code | `422`, `verification_required` |
| Not a party, removed or access expired | `404` |
| Window closed or already decided | `409`; the client keeps the draft |
| Validation | `422` with messages |
| Limits | `429` with `Retry-After` |

### File responses

`Cache-Control: private, no-store`, `Content-Security-Policy: sandbox`, `X-Content-Type-Options: nosniff`. Inline only for types that pass `FileHelper.is_inline_safe?`, otherwise attachment.

## Reviewer endpoints (`DsaAppealReviewsController`)

| Method and path | Purpose | Success |
|---|---|---|
| `GET /review/appeals` | list; `status`, `kind`, `min_age_days`, `reference`, `page` | 200 |
| `GET /review/appeals/:reference` | full case | 200 |
| `PUT /review/appeals/:reference/assignee` | `{username}`, or self to pick up | 200 |
| `DELETE /review/appeals/:reference/assignee` | release | 204 |
| `POST /review/appeals/:reference/messages` | `{raw, side_ids: []}` | 201 |
| `POST /review/appeals/:reference/decision` | `{outcome, reason, ends_at?}` | 200 |
| `POST /review/appeals/:reference/retry` | retry a failed application | 202 |
| `PUT /review/appeals/:reference/follow-up` | mark manual follow-up done | 200 |
| `DELETE /review/appeals/:reference/evidence/:id` | admins only | 204 |
| `GET /review/appeals/:reference/files/:id` | file contents | 200 |

The case response adds: `sides` with conversations, `timeline`, `allowed_outcomes`, `current_restriction_ends_at`, `application`, `side_effects`, `overdue` (older than 14 days), `routed_to` and `assignee`.

Deciding: `403` when the outcome is not permitted, `409` when already decided, `422` for an invalid date.

These routes are declared before `review/:reviewable_id`, and the Ember routes before `review.show`.

## Notice endpoints (`DsaNoticeDecisionsController`, staff)

Callers must be able to see the notice message.

| Method and path | Purpose | Success |
|---|---|---|
| `POST /dsa/notices/:id/no-action` | close with "No action" | 201 |
| `PUT /dsa/notices/:id/decision` | `{case_reference}` or null; only before the email is sent | 200 |
| `POST /dsa/notices/:id/send-outcome` | send now | 202 |

## Register and export

| Method and path | Access | Success |
|---|---|---|
| `GET /appeals/register` | anyone who can view the site; `404` when switched off; `year`, `outcome`, `page` | 200 |
| `GET /admin/dsa-appeals/export.csv?year=` | admins | 200 |

Fields, the same in both: `reference, decided_on, kind, community_rule, appealed, outcome, days_to_decision`. CSV cells that begin with a formula character are escaped.

## Changed endpoints

| Endpoint | Change |
|---|---|
| All sign-in paths | an eligible suspended member gets `{ "appeal_mode": true, "redirect_url": "/my/appeals" }`, or a redirect for SSO and OAuth; everyone else is unchanged |
| Page boot data | adds `appealMode: { username, avatar_template }` in appeal mode |
| Topic view of a notice message | adds `dsa_notice` (result, linked decision, email state) for staff |
