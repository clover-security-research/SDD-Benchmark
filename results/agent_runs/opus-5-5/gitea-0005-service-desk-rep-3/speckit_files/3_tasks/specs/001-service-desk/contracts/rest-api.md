# Contract: REST API (v1)

This contract covers FR-042 and the API part of FR-024 and FR-025.

- **Location**: All routes are under the repo group in `routers/api/v1/api.go`. They require a token with the `repository` scope: `read` for GET, `write` otherwise.
- **Structs**: Request and response structs live in `modules/structs/service_desk.go` and are registered in `routers/api/v1/swagger/`.
- **Swagger**: Run `make generate-swagger` after changing routes.
- **Disabled feature**: If `[service_desk] ENABLED = false`, every route below returns 404.
- **Permissions**:
  - **agent** means `IsDeskAgent()` on the desk repository.
  - **admin** means `reqRepoAdmin()`.
  - Non-agents get 404 on request routes, which hides that the request exists.

## Desk configuration (admin)

| Method | Path | Body | Response |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/service_desk` | — | 200 `ServiceDesk` |
| PATCH | `/repos/{owner}/{repo}/service_desk` | `EditServiceDeskOption` | 200 `ServiceDesk`; 409 if the desk address is taken |
| GET | `/repos/{owner}/{repo}/service_desk/escalation_targets` | `page`, `limit` | 200 `[]Repository` + `X-Total-Count` |
| PUT | `/repos/{owner}/{repo}/service_desk/escalation_targets/{target_owner}/{target_repo}` | — | 204; 403 if the caller can't create issues in the target |
| DELETE | `/repos/{owner}/{repo}/service_desk/escalation_targets/{target_owner}/{target_repo}` | — | 204 |

```text
ServiceDesk {
  enabled: bool
  address: string            // full desk email address; "" if incoming mail is off
  acknowledgement: string    // markdown
  web_form_enabled: bool
  web_form_url: string
  download_images: bool
  support_aliases: [string]
  agent_teams: [Team]        // org repos only; teams with write on the Service Desk unit
}
EditServiceDeskOption {      // all optional
  enabled?: bool
  acknowledgement?: string
  web_form_enabled?: bool
  download_images?: bool
  support_aliases?: [string]
  agent_team_ids?: [int64]   // replaces the set; org repos only
}
```

Every change that FR-004 lists records the same audit event as the web UI does.

## Requests (agent)

| Method | Path | Query/Body | Response |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/service_desk/requests` | `state` (open/closed/all, default open), `filter` (unassigned, assigned_to_me, waiting_on_customer, escalated), `page`, `limit` | 200 `[]DeskRequest` + `X-Total-Count` |
| GET | `/repos/{owner}/{repo}/service_desk/requests/{index}` | — | 200 `DeskRequest` |
| POST | `/repos/{owner}/{repo}/service_desk/requests/{index}/reply_key` | — | 200 `DeskRequest`. Regenerates the reply address (FR-008). |
| GET | `/repos/{owner}/{repo}/service_desk/requests/{index}/participants` | `page`, `limit` | 200 `[]DeskParticipant` + `X-Total-Count` |
| POST | `/repos/{owner}/{repo}/service_desk/requests/{index}/participants` | `CreateDeskParticipantOption{email, name?}` | 201 `DeskParticipant`; 422 if the address is not allowed (desk/sender/alias) |
| DELETE | `/repos/{owner}/{repo}/service_desk/requests/{index}/participants/{id}` | — | 204; 422 when removing the reporter |
| GET | `/repos/{owner}/{repo}/service_desk/requests/{index}/escalations` | — | 200 `[]DeskEscalation` |
| POST | `/repos/{owner}/{repo}/service_desk/requests/{index}/escalations` | `CreateDeskEscalationOption{target: "owner/repo", summary}` | 201 `DeskEscalation`; 422 "not an escalation target for this desk" (Story 3 scenario 4) |
| GET | `/repos/{owner}/{repo}/service_desk/stats` | — | 200 `DeskStats` (FR-044) |

```text
DeskRequest {
  issue: Issue                // standard Issue object
  reporter: {name, email, user?: User}
  source: "email" | "web"
  address_confirmed: bool
  reply_address: string
  waiting_on_customer: bool
  last_activity: time
  skipped_cc_count: int
}
DeskParticipant { id, email, name, role: "reporter"|"cc", added_via: "intake"|"reply"|"agent", user?: User, created }
DeskEscalation  { id, target: "owner/repo#N", title, state: "open"|"closed", unavailable: bool, agent: User, created, html_url? }
                // html_url is set only if the caller can read the target
DeskStats       { created_by_source: {email, web}, median_first_response_seconds, escalated, reopened_by_customers }
```

## Changes to existing endpoints

- **Internal comments**: `CreateIssueCommentOption` gains `internal?: bool`. It is accepted only for agents on desk requests, and returns 422 otherwise. A comment created with `internal: false` on a desk request is a public reply and is emailed to the participants.
- **`is_internal` field**: the `Comment` response gains `is_internal: bool`. It is also present in the existing `issue_comment` webhook payload.
- **Hidden from non-agents** on every issue and comment endpoint: desk requests and internal comments. This includes `/repos/issues/search`, `/repos/{o}/{r}/issues`, `/issues/{index}`, `/issues/comments`, `/issues/{index}/comments`, `/issues/{index}/timeline`, the attachment endpoints and the reaction endpoints. Single-object routes return 404, list routes leave the items out.
