# Contract: Who can do what

**Feature**: `001-time-tracking` | Source of truth for the permission tests in `apps/api/plane/tests/contract/app/test_time_*_app.py` and `apps/api/plane/tests/contract/api/test_time_entries*.py`. Every cell is a test case; "no" means the server refuses, not that the UI hides.

Roles: **G** guest (workspace guest, project guest) · **M** member · **PA** admin of the project concerned · **PL** stored approver of the week concerned · **BM** billing manager (any workspace role) · **WA** workspace admin · **IA** instance admin. "Own" = the caller's own data.

## Operations

| Operation | G | M | PA | PL | BM | WA | Notes |
|---|---|---|---|---|---|---|---|
| View Time tab / log own time on a work item they can open | yes | yes | yes | — | — | yes¹ | Guest rule on work items they did not create applies |
| Same, on a work item they cannot open | 404 | 404 | 404 | — | 404 | 404 | Workspace admin and BM get no extra work-item access |
| Log / edit / delete time for another person | no | no | yes² | no | no | no³ | |
| Change anything in an approved week | no | no | no | no | no | no | Only Reopen unlocks |
| See own timesheet, rows, timer, feed, suggestions | own | own | own | — | own | own | Other people's: 404 |
| See a submitted week | author | author | no | yes | no | yes | PA and BM as such: 404 |
| Approve / reject a week | no⁴ | no⁴ | no⁴ | yes | no | yes | Never the author, in any role |
| Reopen an approved week | no | no | no | no | no | yes | Refused when in a sent export |
| Comment on a week | author | author | no | yes | no | yes | |
| See rate card, rate history | no | no | no | no | yes | yes | |
| See value / cost / margin anywhere | no | no | no | no | yes | yes | Keys absent for others |
| Grant / revoke billing manager | no | no | no | no | no | yes | Not for BM, not for oneself unless WA |
| Run reports (hours) | no | member projects | member projects | — | all projects | all projects | A guest with BM: all projects |
| Profitability report | no | no | no | no | yes | yes | |
| Rename / change / delete a saved report | creator | creator | creator | — | creator | yes | |
| Run / list / download / mark sent exports | no | no | no | no | yes | yes | Checked again at download |
| Workspace time settings | read | read | read | — | read | write | |
| See calendar-server list | no | no | no | no | no | read | Write: IA only |
| Project time settings (toggle, client, billable default) | no | no | write | — | no | no⁵ | |
| Instance switch, calendar-server list | — | — | — | — | — | — | IA only |

¹ Only in projects they are a member of. ² Only for active members of a project they administer, only on that project's work items; recorded as on behalf; the person is notified. ³ Unless also PA of that project. ⁴ Unless they are the stored approver or a WA, and not the author. ⁵ Unless also PA, as with other project settings today.

## Cross-cutting cases every suite covers

| Case | Expected |
|---|---|
| Any id belonging to another workspace, used under the caller's workspace slug | 404, identical to a random id |
| Caller is a member of workspace A; URL names workspace B | 403/404 as for any other route today; no time data of B |
| Deactivated workspace member with a valid session or API key | Refused |
| Former approver (lost lead role, project membership or workspace membership) approving | Refused |
| Billing-manager flag removed, then: open rate card, run profitability, download an old export link, open a report run earlier | All refused / hours-only on the next request |
| Body contains `source`, `approval_state`, `timesheet`, `user` (non-admin), `workspace` | 400, nothing written |
| Report request with `projects[]` outside the caller's scope or `workspace` in the body | Outside projects contribute nothing; no error text naming them |
| Guest pastes link / identifier / id of a work item in another client's project | Same 404 as a non-existent identifier |
| Instance switch off | 404 everywhere; no background reads |
