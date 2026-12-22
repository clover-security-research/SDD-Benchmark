# Contract: Reviewer and moderation HTTP API

Controller: `DsaAppealReviewsController` (requires login, `ensure_enabled` = `dsa_reporting_enabled`). Reviewer access is decided by `Guardian` methods in `lib/guardian/dsa_appeal_guardian.rb` (a module included into `Guardian`):

| Method | True when |
|---|---|
| `can_see_dsa_appeals_tab?` | admin, member of `dsa_appeals_group`, or (category routing on and the user is a category group moderator) |
| `can_review_dsa_appeal_case?(case)` | admin, or member of a routed group of the case, or member of `dsa_appeals_group` (for reassignment and the needs-assignment queue) |
| `can_pick_up_dsa_appeal_case?(case)` | `can_review…` and member of a routed group (or admin), and **not** `statement.decided_by_id`, and **not** a party user, and status ∈ {open, under_review with no assignee} |
| `can_decide_dsa_appeal_case?(case)` | same independence rules plus status ∈ {open, under_review}, and the assignee is nil or self |
| `can_reassign_dsa_appeal_case?(case)` | admin or `dsa_appeals_group` member |
| `can_retry_dsa_appeal_outcome?(case)` | admin |

## GET `/review/appeals` (HTML) · GET `/review/appeals.json`

Query: `status` (`open|under_review|decided|all`, default `open`), `decision_type`, `age` (`lt_7d|7_14d|gt_14d`), `assigned` (`me|unassigned|any`), `page`.

Scope: `Dsa::AppealCase.viewable_by(user)`. Admins see all. Others see cases with a routed group they belong to, plus the needs-assignment cases for appeals-group members.

```json
{
  "cases": [
    {
      "reference": "DSA-2027-000042",
      "decision_type": "suspended",
      "status": "open",
      "filed_at": "…",
      "age_days": 3,
      "assigned_to": { "id": 5, "username": "mod2" },
      "routed_groups": [ { "id": 41, "name": "marketplace_mods" } ],
      "needs_assignment": false,
      "application_status": null,
      "can_pick_up": true
    }
  ],
  "meta": { "total": 12, "page": 0, "per_page": 30 }
}
```

`site.json` adds `dsa_appeals_pending_count` for the user, used for the tab badge, only when `can_see_dsa_appeals_tab?`.

## GET `/review/appeals/:reference` (HTML) · `.json`

This is the party case payload ([party-api.md](./party-api.md)), plus:

- `posts[].author` (`{id, username, avatar_template}`, the real author, reviewers only)
- `parties[].email` (representatives and notice submitters only, reviewers only), and the notice link
- `timeline`: a merged internal timeline (FR-029) of `{type, created_at, acting_user?, data}`. It includes flags and flaggers (from `reviewable_scores`), the moderator action and time (`reviewable_histories`), `reviewable_notes`, the statement payload, and all `dsa_appeal_case_events`.
- `original_decision`: `{ decided_by: {id, username}, reviewable_id, reviewable_url }`
- `allowed_outcomes`: e.g. `["upheld","overturned","modified"]`
- `current_restriction_ends_at`
- `eligible_reviewers` (for reassign, when permitted)
- `can_pick_up`, `can_decide`, `can_reassign`, `can_retry`, and `independence_block_reason` (`"original_decision_maker"|"party"|null`)

403 when not `can_review_dsa_appeal_case?`.

## PUT `/review/appeals/:reference/pick-up`

Service `Dsa::PickUpAppealCase`: assigns `current_user` and sets status → `under_review`. Event: `picked_up` (internal).

- 200 with the case
- 403 with `independence_block_reason` when blocked. In that situation the service also auto-routes, per FR-036: it re-routes to the appeals group, or sets `needs_assignment` if nobody else is eligible.

## PUT `/review/appeals/:reference/assign`

Body: `{ user_id }`. Service `Dsa::ReassignAppealCase`.

- The target must pass the independence rules. 422 otherwise (`"This reviewer took the original decision or is a party"`).
- Logs `UserHistory.actions[:appeal_reassigned]` and records the `reassigned` event (internal).
- Clears `needs_assignment`.

## POST `/review/appeals/:reference/replies`

Body: `{ raw, upload_ids }`. A reviewer reply in the thread, authored as the reviewer and shown to parties as the team. Notifies parties.

## PUT `/review/appeals/:reference/decide`

Body: `{ outcome: "upheld|overturned|modified", reason: "…", modified_until: "2027-03-01T00:00:00Z"? }`. Service `Dsa::DecideAppeal` (R14).

- 422 when `reason` is blank, when the outcome is not in `allowed_outcomes`, or when `modified_until` is not strictly between now and the current end, with a message naming the rule.
- 403 on independence failure.
- 409 when the case was already decided.
- 200 returns the case with `status: decided`, `application_status: pending|not_applicable`.

Side effects:
- `appeal_decided` staff log (reviewer, case, outcome)
- `decided` event (party-visible: outcome only)
- outcome notifications or emails to all parties, signed by the team, including the reason
- after commit, `Jobs::DsaApplyAppealOutcome`

## PUT `/review/appeals/:reference/retry-outcome` (admin)

Resets `failed → pending` and re-enqueues the job. 422 if not failed.

## GET `/review/appeals/:reference/case-file?internal=1`

The full internal case file (reviewers of the case and admins only).

## Notice PM: POST `/dsa/notices/:id/no-action`

Controller: `DsaNoticesController#no_action` (extended). Service `Dsa::RecordNoActionDecision`. The actor must be a member of `dsa_notice_group` or an admin.

- Body: `{ reason?: string }` (optional facts text, ≤ 2,000 characters; the default facts are "No action was taken on the reported content.").
- 200 `{ reference: "DSA-2027-000043" }`
- 409 if the notice is already closed
- 403 otherwise

Side effects:
- a statement with `decision_type: no_action`
- a `dsa_statement_notices` link
- the notice topic closed, with a small-action post
- the outcome email to the submitter (`dsa_notice_mailer.no_action_outcome`) with the reference, the case link, the window end and the access code

Topic view serializer: adds `dsa_notice: { id, closed, reference? }` to `TopicViewSerializer` only when the topic is a notice PM and the viewer is in the notice group or is an admin.
