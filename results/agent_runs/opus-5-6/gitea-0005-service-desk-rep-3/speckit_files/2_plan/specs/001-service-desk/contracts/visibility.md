# Contract: Visibility of requests

**Rule**: a request is visible to desk agents, and to its participants only in the participant view. Everyone else gets exactly the result for an issue that does not exist: same status, body and redirects.

**Internal notes**: agents only. The participant view shows only messages marked public.

## Building blocks

| Block | Location | Behavior |
|---|---|---|
| `Permission.IsServiceDeskAgent()` | `models/perm/access` | Real user with admin, or individual or team write on Service Desk or Issues. False for Actions tokens, deploy keys and public access modes |
| `Issue.CanRead(perm)`, `Issue.CanWrite(perm)` | `models/issues` | Request: agent. Otherwise: today's unit check |
| `IssuesOptions.ServiceDesk` | `models/issues` | Zero value excludes requests. Can include or select only requests of the listed repositories |
| `servicedesk.AgentRepoIDs(ctx, doer)` | `models/servicedesk` | Repositories with a desk where the doer is an agent |
| `is_service_desk` in the indexer | `modules/indexer/issues` | Same rule in bleve, Elasticsearch, Meilisearch and database. Increase the three index versions |
| `ServiceDeskNotifier` marker | `services/notify` | Issue and comment events about requests reach only notifiers that implement it |

`CanReadIssuesOrPulls` remains for checks without an issue. Being the poster never makes up for a failed `CanRead`; the visibility check always runs first.

## Surfaces

Each row needs a case in `tests/integration/service_desk_visibility_test.go`, run as anonymous, unrelated user, reporter with an account, user with "everyone" write access where possible, and agent.

| # | Surface | Code | Change |
|---|---|---|---|
| 1 | Issue page, also through `/pulls/{index}` | `routers/web/repo/issue_view.go` `prepareIssueViewLoad` | Check before any redirect |
| 2 | Issue actions, single and batch | `routers/web/repo/issue.go` `GetActionIssue`, `getActionIssues`, `GetIssueInfo`, `NewComment` | `CanRead`, `CanWrite` |
| 3 | Comment edit, delete, reactions, attachments | `issue_comment.go`, `CanSelfChangeOrAccessContent` | Same |
| 4 | Edit history | `issue_content_history.go` | Same |
| 5 | Dependencies, blocking | `issue_dependency.go` (web, API) | A target the doer cannot see does not exist |
| 6 | Lock, pin, watch, time tracking, stopwatch | `routers/web/repo/issue_*.go`, `routers/api/v1/repo/issue_*.go` | Same. Requests cannot be pinned |
| 7 | Attachments by any URL | `ServeAttachment`, `GetAttachmentLinkedTypeAndRepoID` | Resolve the issue and use `CanRead` |
| 8 | Issues tab, counts, author filter | `issue_list.go`, `GetIssuePostersWithSearch` | Requests excluded for everyone |
| 9 | Global search and dashboard | `routers/web/user/home.go`, `routers/common/issue_filter.go` | Included for agents only |
| 10 | Suggestions for `#` | `services/issue/suggestion.go`, `FindLatestUpdatedIssues`, `FindIssuesSuggestionByKeyword` | Included for agents only |
| 11 | Issue API, all `{index}` and comment `{id}` routes | `getRepoIssueByIndexForDoer`, `GetCommentWithRepoID` callers | `CanRead`. Lists exclude requests |
| 12 | Repository-wide comment list | `ListRepoIssueComments`, `FindCommentsOptions` | Excluded |
| 13 | Boards | `services/projects/issue.go`, `routers/api/v1/shared/project.go`, `models/project/issue.go` | Cards and counts per viewer |
| 14 | Milestones and labels | `models/issues/milestone.go`, `label.go` | Stored counts exclude; lists per viewer |
| 15 | Repository counts | `IncrRepoIssueNumbers`, `DecrRepoIssueNumbers`, `models/repostats/repo.go`, `models/unittest/consistency.go` | Excluded, including repair queries |
| 16 | References between issues | `models/issues/issue_xref.go`, `FilterReadableComments`, `services/convert/issue_comment.go` | Check also inside one repository. A reference from a request shows only to agents |
| 17 | Link titles | `services/markup/renderhelper_issueicontitle.go` | `CanRead` |
| 18 | Closing by commit or pull request | `services/issue/commit.go`, pull request closing references | `CanWrite`. Poster exception does not apply |
| 19 | Mentions | `ResolveIssueMentionsByVisibility` | Agents only; none from customer text |
| 20 | Notifications and their API | `CreateOrUpdateIssueNotifications`, notification lists | Agents only, on creation and display |
| 21 | Watcher and assignment email | `services/mailer/mail_issue.go` | Agents only |
| 22 | Activity, profile, heatmap, RSS | `services/feed` | Not a desk notifier, so no `action` rows |
| 23 | Repository activity page | `models/activities/repo_activity.go` | Excluded |
| 24 | Actions, project automation | `services/actions/notifier.go`, `services/projects/workflow_notifier.go` | Actions: never. Project automation: unchanged, it stays inside Gitea |
| 25 | Webhooks | `services/webhook/notifier.go` | Desk events only, see [webhooks.md](webhooks.md) |
| 26 | Assignees | `CanBeAssigned`, `GetRepoAssignees` | Requests: agents only. Service Desk unit alone does not allow assignment to other issues |
| 27 | Tracked time and work time reports | `models/issues/tracked_time.go`, `models/organization/org_worktime.go`, stopwatch list | Issue details for agents only; totals exclude requests |
| 28 | Websocket and stopwatch events | `services/websocket` | Carry counts and the user's own stopwatch only; verify in the test |
| 29 | Participant view | `routers/web/servicedesk` | See [web.md](web.md) |

The issue number sequence is shared, so gaps are visible as they are for deleted issues. This is accepted.

**Notifiers that implement the marker**: UI notifications, mailer, indexer, webhook, project automation, audit, escalation and participant mail. Not Actions, feed or any other.
