# Contract: Reviewer endpoints (`/review/appeals`) and notice closing

All require a signed-in user and `Dsa::Appeals.active?` (else `404`). Authorization rules are in [authorization.md](./authorization.md). Every action re-checks eligibility at execution time inside its service.

## Common responses

- Not allowed to see the case, or it does not exist: `404`.
- Listed but not allowed to act (decision-maker, classifier, party, left the team): `403 { "errors": [...], "error_type": "invalid_access" }`; nothing is changed.
- `409` for an action on a decided appeal; `422` for validation.

## `GET /review/appeals.json`

Query: `status` (`open`, `under_review`, `decided`; default open and under review), `decision_type`, `min_age_days`, `max_age_days`, `assigned` (`me`, `none`), `offset`.

Returns only cases routed to a team the user belongs to (all cases for admins and appeals-group members' queue).

```json
{
  "appeals": [
    {
      "reference": "DSA-2026-000123",
      "decision_type": "post_hidden",
      "status": "open",
      "filed_at": "…",
      "age_days": 2,
      "routed_to": { "type": "category | appeals_group", "name": "…" },
      "assigned_to": { "id": 5, "username": "…" },
      "can_handle": true,
      "cannot_handle_reason": null
    }
  ],
  "meta": { "total": 12, "load_more": "/review/appeals.json?offset=30" }
}
```

`cannot_handle_reason`: `took_decision`, `recorded_statement`, `is_party`, `not_in_team`.

## `GET /review/appeals/:reference.json`

Requires `can_see_appeal?`. A user who took the decision gets the list row only: this endpoint returns `403` for them, except an admin, who receives the full record with `can_handle: false`.

```json
{
  "appeal": {
    "reference": "…",
    "status": "under_review",
    "can_handle": true,
    "can_reassign": false,
    "available_outcomes": ["uphold", "overturn", "modify"],
    "modify": { "kind": "end_date", "current_until": "2027-06-30T00:00:00Z" },
    "decision": { "type": "…", "community_rule": {}, "facts": "…", "decided_at": "…", "appealable_until": "…", "account": {}, "content": {}, "reported_link": null, "reviewable_id": 99 },
    "conversations": [
      {
        "party": { "id": 1, "role": "affected_member", "username": "…", "email": null },
        "representatives": [{ "id": 3, "email": "…", "joined_at": "…" }],
        "messages": [{ "id": 1, "kind": "appeal", "author": {}, "cooked": "…", "created_at": "…", "evidence": [] }]
      }
    ],
    "timeline": [{ "type": "flagged | acted | note | assigned | filed | decided | applied | …", "user": {}, "created_at": "…", "detail": "…" }],
    "outcome": { "value": null, "reason": null, "modified_until": null, "application_status": null, "application_result": null }
  }
}
```

Evidence items here always include the captured `card` and, for forum links, `post_url`; the client shows the live post only if the reviewer's own permissions allow it.

## Actions

| Method | Path | Body | Result |
|---|---|---|---|
| PUT | `/review/appeals/:reference/assign` | — | Assigns to self; `open → under_review`; `200 { appeal }` |
| PUT | `/review/appeals/:reference/reassign` | `{ "username": "…" }` | Admins and appeals-group members only; target must pass `can_handle_appeal?`; logged |
| POST | `/review/appeals/:reference/messages` | `{ "conversation_party_id": 1, "raw": "…" }` | Team reply shown to that conversation under the team name; `201` |
| PUT | `/review/appeals/:reference/decide` | `{ "outcome": "uphold \| overturn \| modify", "reason": "…", "modified_until": "…" }` | Records the decision, enqueues application; `200 { appeal }` |
| PUT | `/review/appeals/:reference/retry-application` | — | Only when `application_status = failed` |
| GET | `/review/appeals/:reference/evidence/:id/file` | — | Streams an evidence file of the case |

`decide` validation:

- `reason` required, 1–5,000 characters.
- `modify` only when the decision type defines one (`post_removed`, `silenced`, `suspended`).
- `modified_until` required for `silenced` / `suspended`: strictly later than now and strictly earlier than the measure's current end; refused for indefinite-to-later or any extension.
- Exactly one of two simultaneous requests succeeds; the other gets `409`.

## Close a notice with no action

### `PUT /dsa/notices/:id/no-action`

Allowed for members of the notice group and admins who can see the notice message. Requires `dsa_reporting_enabled`.

- Creates a `no_action` case (decided by the caller), links and closes the notice, adds the submitter as party, sends the outcome email (with reference and case link when appeals are active).
- `200 { "notice": { "id", "status": "closed", "case_reference": "DSA-2026-000124" } }`
- `409` if the notice is already closed.
