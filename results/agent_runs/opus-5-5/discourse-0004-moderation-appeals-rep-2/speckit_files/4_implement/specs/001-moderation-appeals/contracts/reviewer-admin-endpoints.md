# Contract: Reviewer, notice and admin endpoints

All require login (`requires_login`), return 404 when the actor cannot see the case, and use `Service::Base` services with controller `on_*` handlers (`.skills/discourse-service-authoring`).

## Access rules (`Guardian` extensions in `lib/guardian/dsa_appeal_guardian.rb`)

| Method | True when |
|---|---|
| `can_see_dsa_appeals_queue?` | appeals enabled (or open cases exist) and user is admin, member of `dsa_appeals_group`, or member of any `CategoryModerationGroup` group (with category group moderation on) |
| `can_see_dsa_appeal_case?(case)` | admin, appeals-group member, or member of one of `case.routed_group_ids` (FR-017, FR-034) |
| `can_act_on_dsa_appeal?(case)` | `can_see…` **and** user not in `Dsa::Appeals::Eligibility.ineligible_user_ids` (FR-035/036) and not suspended |
| `can_decide_dsa_appeal?(case, outcome)` | `can_act_on…` **and** authority for overturn/modify (FR-038: post-level → staff or category moderator of the recorded category; account-level → `can_suspend?`/`can_silence_user?` on the affected user) |
| `can_reassign_dsa_appeal?(case)` | admin or appeals-group member (FR-043) |

## `GET /review/appeals.json`
Query: `status` (`open|under_review|decided`, default open+under_review), `decision_type`, `age` (`lt_7d|7_14d|gt_14d`), `user_id` (affected user; for admin user page link, FR-050), `page`.

```json
{
  "appeals": [
    { "id": 5, "reference": "DSA-2026-000123", "decision_type": "post_hidden", "status": "open",
      "filed_at": "…", "age_days": 3, "routed_team": "Support moderation team",
      "assigned_to": { "id": 9, "username": "mod2" }, "can_act": true }
  ],
  "meta": { "total": 12, "load_more": "/review/appeals.json?page=2" }
}
```

## `GET /review/appeals/:id.json`
Reviewer case view (`ReviewDsaAppealSerializer`): everything in the party view plus: affected user, full content snapshot, raw URLs of unavailable evidence, parties with emails/roles, `ineligible_reasons` for current user, assignee, routed groups, eligible assignees (for reassign), internal notes, `timeline` (FR-047) merging reviewable histories (who acted, when), reviewable scores (flaggers, scores), reviewable notes, statement payload & classification, and all `dsa_appeal_events` with acting users.

## `POST /review/appeals/:id/messages`
Body `{ raw, upload_ids }`. Requires `can_act_on_dsa_appeal?`. Stored as `author_kind: team`. `201`. Parties see the team label only.

## `POST /review/appeals/:id/notes`
Body `{ content }` (≤ 5,000). Reviewer-only internal note. `201`.

## `PUT /review/appeals/:id/pick-up` · `DELETE /review/appeals/:id/pick-up`
Self-assign / release. Requires `can_act_on…`. `200 { appeal }`. `403` with `ineligible_reason` key when ineligible.

## `PUT /review/appeals/:id/assignee`
Body `{ user_id }`. Requires `can_reassign…`; target must be eligible and in a routed/fallback team. Logs `appeal_reassigned` (`UserHistory`, details: from/to) and `reassigned` event. `200`. `422` for ineligible target.

## `POST /review/appeals/:id/decide`
Body:
```json
{ "outcome": "upheld | overturned | modified", "reason": "…", "new_end_date": "2026-12-20T00:00:00Z" }
```
Service `Dsa::Appeals::Decide`:
- `422` reason blank (FR-037), `modified` not allowed for type (FR-039), `new_end_date` not in (now, current end) (Story 2 #2), restriction no longer the snapshotted one for Modify.
- `403` ineligible or lacking authority.
- `409` already decided (optimistic lock on `status`).
- `200 { appeal }` – status `decided`, `outcome_state` `pending` (or `applied` for upheld). Logs `appeal_decided`. Enqueues `Jobs::DsaApplyAppealOutcome` and party notifications (FR-042).

## `POST /review/appeals/:id/outcome/mark-handled`
After `outcome_state = failed`. Appeals-group member or admin. Body `{ note }`. Sets `applied`, logs `appeal_outcome_applied` with `context: manual`. `200`.

## `DELETE /review/appeals/:id/parties/:party_id`
Representatives only (FR-016). Revokes all grants immediately; existing messages remain. `204`.

## `POST /review/appeals/:id/access-code/rotate`
`200 { access_code, appeal_url }` (reviewer can pass it to the affected member out of band). `can_act_on…` or admin.

## Notice "No action" — `POST /dsa/notices/:notice_id/no-action`
Controller `DsaNoticesController#no_action`; service `Dsa::CloseNoticeWithNoAction`.
Body:
```json
{ "notice_ids": [12, 15], "dsa_classification": { "community_rule": "<rule id>", "category": "STATEMENT_CATEGORY_…" } }
```
- Requires staff or member of `dsa_notice_group`; all notices open and resolving to the same content (`resolved_post_id` or identical `content_url`).
- `200 { reference, notice_ids }`. `409` if any notice already closed. Records a `no_action` decision (with reference, snapshot, access code), closes notice PMs with a small action post, emails each submitter `DsaNoticeMailer#outcome` (FR-006, FR-009).

`TopicViewSerializer` gains `dsa_notice: { id, closed, outcome, reference, can_close, related_open_notice_ids }` only for members allowed above, on notice PM topics.

## Admin

- **CSV** (FR-052): `POST /export_csv/export_entity.json` with `entity=dsa_appeals_register`, `args[year]=2026`. `Guardian#can_export_entity?` returns true only for admins for this entity. Columns: `reference, decision_date, decision_type, community_rule, appealed, outcome, days_to_decision`.
- **Dashboard** (FR-053): report `dsa_appeals` via `GET /admin/reports/dsa_appeals.json?start_date&end_date`; table rows per decision type: `filed`, `overturned_percent`, `median_days_to_decision`; computed by `Dsa::Appeals::RegisterQuery`.
- **User page** (FR-050): `AdminDetailedUserSerializer` gains `dsa_decisions_count`; admin user page links to `/review/appeals?user_id=<id>&status=all`.
- **Admin notice** (FR-003): `ProblemCheck::DsaAppealsDisabled` – triggers when `dsa_reporting_enabled`, `dsa_moderation_appeal_email` present and `dsa_appeals_enabled` false.

## Staff action log (FR-049)

| Action | `acting_user` | `target_user` | `details` / `context` |
|---|---|---|---|
| `appeal_decided` | deciding reviewer | affected user | reference, outcome |
| `appeal_outcome_applied` | deciding reviewer (authority) | affected user | reference, actions applied/skipped, `context: automatic|manual` |
| `appeal_reassigned` | reassigner | new assignee | reference, from user, to user |

Staff action log entries are reviewer/admin only; they are never rendered to parties.
