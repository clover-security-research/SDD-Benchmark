# Contract: REST API v1 (Service Desk)

All endpoints live under `/api/v1`, are documented with swagger comments, use request/response structs in `modules/structs/service_desk.go`, and return 404 when the instance setting is off, the desk does not exist, or the caller is not allowed to know about it. Lists support `page`/`limit` and set `X-Total-Count`. Errors use `#/responses/error`.

Roles: **agent** = desk agent of the repository (research R2); **desk admin** = repository admin; **org owner** = owner of the repository's organization.

## Desk settings

| Method & path | Role | Body / response |
|---|---|---|
| `GET /repos/{owner}/{repo}/service_desk` | agent | 200 `ServiceDesk` |
| `PATCH /repos/{owner}/{repo}/service_desk` | desk admin | `EditServiceDeskOption` → 200 `ServiceDesk`; audit-logged |
| `GET /repos/{owner}/{repo}/service_desk/escalation_targets` | agent | 200 `[]ServiceDeskEscalationTarget` (names shown even without access to the targets) |
| `PUT /repos/{owner}/{repo}/service_desk/escalation_targets/{target_owner}/{target_repo}` | org owner, or desk admin who is admin of the target | 204; 403 otherwise; 422 if not same owner / archived / Issues disabled; audit-logged |
| `DELETE /repos/{owner}/{repo}/service_desk/escalation_targets/{target_owner}/{target_repo}` | same as PUT | 204; audit-logged |

```text
ServiceDesk {
  enabled: bool
  address: string              // desk email address, "" when incoming mail is not configured
  web_form_url: string         // "" when form disabled
  web_form_enabled: bool
  remote_images_enabled: bool
  ack_text: string
  agent_teams: []Team          // teams with Service Desk write linked to the repo
}

EditServiceDeskOption {        // all optional
  enabled?: bool
  web_form_enabled?: bool
  remote_images_enabled?: bool
  ack_text?: string
  agent_team_ids?: []int64     // replaces the set; each team must belong to the org and have Service Desk write
}

ServiceDeskEscalationTarget { repository: { full_name: string, html_url: string }, added_at: time }
```

## Requests

| Method & path | Role | Notes |
|---|---|---|
| `GET /repos/{owner}/{repo}/service_desk/requests` | agent | Query: `state` (open/closed/all), `filter` (`unassigned`, `assigned_to_me`, `waiting_on_customer`, `escalated`, `customer_replied`), `page`, `limit`. 200 `[]ServiceDeskRequest` |
| `GET /repos/{owner}/{repo}/service_desk/requests/{index}` | agent | 200 `ServiceDeskRequest` |
| `GET /repos/{owner}/{repo}/service_desk/requests/{index}/participants` | agent | 200 `[]ServiceDeskParticipant` |
| `POST /repos/{owner}/{repo}/service_desk/requests/{index}/participants` | agent | `{email, name?}` → 201 `ServiceDeskParticipant`; 422 for desk/incoming addresses |
| `DELETE /repos/{owner}/{repo}/service_desk/requests/{index}/participants/{email}` | agent | 204; reporter cannot be removed (422) |
| `POST /repos/{owner}/{repo}/service_desk/requests/{index}/escalations` | agent | `{target: "owner/repo", summary: string}` → 201 `ServiceDeskEscalation`; 422 when target not configured |
| `GET /repos/{owner}/{repo}/service_desk/requests/{index}/escalations` | agent | 200 `[]ServiceDeskEscalation` |

```text
ServiceDeskRequest {
  issue: Issue                 // existing Issue struct, includes is_desk_request: true
  source: "email" | "web_form"
  reporter: ServiceDeskParticipant
  waiting_on_customer: bool
  customer_replied: bool
  escalated: bool
  last_activity: time
}

ServiceDeskParticipant {
  email: string
  name: string
  role: "reporter" | "cc"
  added_via: "intake" | "thread" | "agent" | "portal" | "web_form"
  added_by_comment_id?: int64
  user?: User                  // linked account (FR-030)
}

ServiceDeskEscalation {
  issue: { full_name_ref: string, title: string, state: "open"|"closed", html_url: string }
  escalated_by: User
  created_at: time
}
```

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `Issue` response struct | adds `is_desk_request: bool` |
| `Comment` response struct | adds `is_internal: bool` |
| `POST /repos/{owner}/{repo}/issues/{index}/comments` | `CreateIssueCommentOption` adds optional `is_internal: bool` (only accepted on desk requests by agents; 422 otherwise). Non-internal comments on desk requests by agents are public replies and are emailed. Quick actions run as the token's user (FR-022); failures returned in an `X-Gitea-Quick-Action-Errors` header and as an internal note. |
| All issue, comment, search, timeline, attachment, reaction and notification endpoints | desk requests and internal notes are filtered for non-agents (404 for direct access, omitted from lists) — FR-021/FR-024 |
| `PATCH /repos/{owner}/{repo}/issues/{index}` | title edits on desk requests require agent (FR-035) |

## User endpoint

| Method & path | Role | Notes |
|---|---|---|
| `GET /user/service_desk/requests` | signed-in user | Requests where any activated email of the user is a participant (FR-030); returns public-only `ServiceDeskPortalRequest { number, title, state, desk: full_name, updated_at }` |
