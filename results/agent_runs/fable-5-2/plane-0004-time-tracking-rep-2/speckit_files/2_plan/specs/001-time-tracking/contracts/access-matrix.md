# Contract: Access Matrix

Who may do what. This table is the source for the role-by-role contract tests; every row maps to at least one allow test and one refuse test. All decisions are made from current database state on each request (research B3).

## Terms

| Term | Definition |
|---|---|
| **Member / Guest / WS admin** | active `WorkspaceMember` with role 15 / 5 / 20 |
| **Billing manager (BM)** | active workspace member with a `WorkspaceBillingManager` row |
| **Money viewer** | WS admin or BM |
| **Can open** a work item | active member of its project, and — for a project guest where the project does not let guests see everything — they created it (same rule as the work-item detail page) |
| **Project admin** | project role 20, or WS admin who is an active member of that project |
| **Author** | the person whose timesheet / time it is |
| **Approver** | the user stored on the submitted week; when routed to admins, any WS admin |

"—" means refused. Refusals of the form "not visible" are `404`; refusals for lack of a role are `403`.

## Time entries and timer

| Action | Allowed when |
|---|---|
| See a work item's Time tab (people, dates, durations, descriptions, billable) | caller can open the work item |
| See `value` on entries | money viewer **and** can open the work item |
| Log own time / start timer / convert suggestion / add row | caller can open the work item; project has tracking on; project not archived; target week not approved |
| Edit or delete own entry | week not approved (access to the work item not required) |
| Move own entry | both weeks not approved; target passes "log own time" |
| Log, edit, delete for **another** person | caller is project admin of the entry's project; for create, the person is an active member of that project; week not approved |
| Anything on entries in another workspace | — (404) |

## Timesheets

| Action | Author | Anyone else |
|---|---|---|
| View / edit grid, rows, import, submit | yes | — |
| See approver preview | yes | — |
| See week activity, comments, rejection reason | yes | approver, WS admin (through Approvals) |

## Approvals

| Action | Approver (not author) | WS admin (not author) | Author, in any role | Other members, BM without admin role |
|---|---|---|---|---|
| See week in queue / open card | yes | yes | not as approvable | — |
| Approve / reject / bulk approve | yes (status submitted) | yes (status submitted) | — (`self_approval`) | — |
| Reopen approved week | — | yes, unless in a sent export | — | — |
| See entry detail for a project | only projects they can open; rest is one total | same | n/a | — |

## Rates, money and designation

| Action | WS admin | BM | Member | Guest | Project admin / lead (not BM) |
|---|---|---|---|---|---|
| Grant / revoke billing manager | yes | — | — | — | — |
| View / change rate card, rate history | yes | yes | — | — | — |
| Receive any rate, value, cost, margin or amount | yes | yes | — | — | — |

## Reports

| Action | WS admin / BM | Member | Guest (not BM) |
|---|---|---|---|
| Run built-in and custom reports | all projects | only projects where project role ≥ member | — |
| Value, Cost, Margin; Profitability report | yes | — | — |
| List saved reports / open a report link | yes | yes (content limited, flagged `limited`) | — |
| Rename, change, delete a saved report | creator or WS admin | creator only | — |
| Filter options | all | only own projects and their members | — |

## Exports

| Action | WS admin / BM | Everyone else |
|---|---|---|
| Preview, run, list, download, mark as sent | yes — checked on every request, including download | — |

## Calendar

| Action | Allowed when |
|---|---|
| Connect, view panel, sync, see suggestions, convert, disconnect | own feed only; workspace has calendar suggestions on |
| See another person's feed, host, status, excerpt or suggestions | — (no endpoint takes a user id) |
| List own-network calendar servers for the workspace | WS admin, and only while the instance admin permits own-network servers |
| Permit own-network servers and set address ranges | instance admin (self-managed only) |

## Settings

| Action | Allowed when |
|---|---|
| Instance time-tracking switch | instance admin |
| Workspace default approver, rounding, calendar on/off | WS admin |
| Project tracking on/off, client name, billable by default | project admin |
| Read `client_name` | project admin of that project, or money viewer |

## Outbound fetch policy (calendar feeds)

Applied to the first request and to every redirect hop separately (research C1).

| Destination of this hop | Instance permits own-network + address in permitted ranges + host listed by workspace | Otherwise |
|---|---|---|
| Public internet address, `http`/`https` | fetched | fetched |
| Private / internal address | fetched | **not contacted** → `address_not_allowed` |
| Loopback, link-local (incl. metadata services), unspecified, multicast, broadcast, or an IPv6 form embedding one of these | **not contacted** | **not contacted** |
| Any other scheme; name that does not resolve | **not contacted** | **not contacted** |
