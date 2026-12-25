# Contract: Access Matrix

Applies to every interface. Each cell below is a contract test. "404" always means the shared body `{"error": "The required object does not exist.", "code": "not_found"}`.

**Checks, in order**: time tracking available on the instance → active workspace member → record belongs to the workspace → record accessible → action allowed → state allows it. The first three failures and an inaccessible record give 404; a disallowed action on a visible record gives 403; a state conflict gives 409.

| Action | Restricted guest | Guest / member | Project admin | Project lead (not finance) | Current approver | Billing manager | Workspace admin |
|---|---|---|---|---|---|---|---|
| View time on an openable work item | own items | yes | yes | yes | as own role | as own role | as own role; time in all projects through time-tracking screens |
| See value, rates, cost, margin | no | no | no | no | no | **yes** | **yes** |
| Log time for self on an openable item | yes | yes | yes | yes | yes | yes | yes |
| Log or edit time for others | no | no | own project, active members | no | no | no | only as project admin¹ |
| View a timesheet | own | own | own | own | routed weeks | own | all |
| Submit | own | own | own | own | own | own | own |
| Approve, reject, comment | no | no | no | only if approver | yes, never own | no | all, never own² |
| Reopen | no | no | no | no | no | no | yes |
| View other projects' details in a week | – | – | – | – | date, duration, billable only | – | yes |
| Rate card, exports, audit log | no | no | no | no | no | yes | yes |
| Change own rates or paid-by-the-hour | no | no | no | no | no | **no** | yes |
| Grant billing manager | no | no | no | no | no | no | yes |
| Open reports | own items | own projects | own projects | own projects | own projects | all projects | all projects |
| Change or delete a saved report | creator | creator | creator | creator | creator | creator | yes |
| Workspace time settings | no | no | no | no | no | no | yes |
| Project time settings | no | no | yes | no | no | no | yes (as for project settings today) |
| Calendar feed and suggestions | own | own | own | own | own | own | own only |
| Internal calendar servers | no | no | no | no | no | no | view only; instance operators edit |

¹ As today, a workspace admin who is a member of the project counts as its admin.
² Owners may always comment on their own week. Self-approval only in a workspace with one active member.

## Rate privacy

For anyone who is not a finance viewer, no response, notification, email, activity record, error or public API payload may contain any of these keys: `value`, `amount`, `cost`, `margin`, `bill_rate`, `cost_rate`, `currency`, `has_missing_rate`, `is_billing_manager` and `is_paid_hourly` of others, or a filter or sort derived from them. Tests walk response bodies recursively for these keys, and also search for sentinel rate amounts used in fixtures.
