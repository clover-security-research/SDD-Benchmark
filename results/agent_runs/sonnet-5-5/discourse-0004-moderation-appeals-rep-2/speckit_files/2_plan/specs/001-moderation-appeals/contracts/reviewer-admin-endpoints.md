# Contract: Reviewer and admin endpoints

Authorised via Guardian (`can_review_dsa_appeals?`: staff, appeals group, or member of the routed category moderation group). Responses may include actors; never reachable by parties.

| Method & path | Purpose | Notes |
|---|---|---|
| `GET /review/appeals.json` | queue; filters `status`, `decision_type`, `age`, paging | visible only to routed team + admins; `overdue` flag at >14 days |
| `GET /review/appeals/:reference.json` | case + party-view + full timeline | |
| `POST /review/appeals/:reference/posts.json` | reviewer reply (shown as team) | |
| `PUT /review/appeals/:reference/assign.json` | pick up / reassign (`user_id`) | 403 if target is decision-maker or a party; logs event + staff action |
| `PUT /review/appeals/:reference/decide.json` | `{outcome: upheld\|overturned\|modified, reason, modified_end_date?}` | 422 blank reason; 403 decision-maker/party/ineligible; 409 already decided; 200 `{apply_status}` |
| `PUT /review/appeals/:reference/posts/:id/hide.json` | hide abusive post | recorded |
| `DELETE /review/appeals/:reference/parties/:id.json` | remove representative | 204; revokes access rows |
| `GET /admin/users/:id/dsa-appeals.json` | member's other cases | admin user page |
| `GET /admin/dsa-appeals/summary.json` | filed, % overturned, median days, by decision type | admin |
| `GET /admin/dsa-appeals/export.csv` | CSV same data as register, formula-neutralised | admin only |

Staff action log: `dsa_appeal_decided`, `dsa_appeal_outcome_applied` (system), `dsa_appeal_reassigned` (new `UserHistory` action types).
