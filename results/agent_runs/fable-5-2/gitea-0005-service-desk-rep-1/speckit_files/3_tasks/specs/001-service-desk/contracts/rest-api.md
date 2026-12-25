# Contract: REST API (`/api/v1`)

Routes are declared in `routers/api/v1/api.go`, handlers in `routers/api/v1/repo/desk.go`, structs in `modules/structs/desk.go`, swagger registrations under `routers/api/v1/swagger/`. Conventions of `docs/guidelines-backend.md` apply: list endpoints take `page` and `limit` and set `X-Total-Count`; `POST` returns 201 with the object, `PUT` and `DELETE` return 204, `PATCH` returns 200 with the object; errors use the default error response.

GitHub has no comparable API, so these are Gitea additions. Customers have no API (specification, assumptions).

All endpoints answer 404 while the feature is off for the instance or the repository has no desk. Endpoints marked *agent* answer 404 to everybody who is not an agent of the repository, so that the existence of requests is not revealed.

## Desk configuration — token scope `repository`

| Endpoint | Who | Body / response |
|---|---|---|
| `GET /repos/{owner}/{repo}/desk` | agent | `ServiceDesk` |
| `PATCH /repos/{owner}/{repo}/desk` | repository admin | `EditServiceDeskOption` → `ServiceDesk`. Creates the desk when `enabled: true` is sent for a repository without one. |
| `GET /repos/{owner}/{repo}/desk/targets` | agent | `[]Repository` (reduced: `id`, `full_name`, `html_url`) |
| `PUT /repos/{owner}/{repo}/desk/targets/{target_owner}/{target_repo}` | repository admin who also administers the target | 204; 404 for every refusal |
| `DELETE /repos/{owner}/{repo}/desk/targets/{target_owner}/{target_repo}` | repository admin | 204 |

```text
ServiceDesk {
  enabled                  bool
  address                  string    // empty when incoming mail is not configured
  web_form_enabled         bool
  web_form_url             string
  fetch_remote_images      bool
  acknowledgment_text      string
  alias_addresses          []string
  escalate_all_owner_repos bool
  agent_teams              []string  // team names, read-only
}

EditServiceDeskOption {            // every field optional
  enabled, web_form_enabled, fetch_remote_images  *bool
  acknowledgment_text                             *string
  alias_addresses                                 *[]string
  escalate_all_owner_repos                        *bool   // organization owners only, otherwise 403
}
```

Every change is recorded in the audit log like its web counterpart.

## Requests — token scope `issue`, all *agent*

| Endpoint | Body / response |
|---|---|
| `GET /repos/{owner}/{repo}/desk/requests` | Query: `state` (`open`, `closed`, `all`), `queue` (`unassigned`, `mine`, `waiting`, `escalated`), `q`, `labels`, `reporter`, `page`, `limit` → `[]DeskRequest` |
| `GET /repos/{owner}/{repo}/desk/requests/{index}` | `DeskRequest` |
| `GET /repos/{owner}/{repo}/desk/requests/{index}/participants` | `[]DeskParticipant` |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/participants` | `AddDeskParticipantOption` → 201 `DeskParticipant` |
| `DELETE /repos/{owner}/{repo}/desk/requests/{index}/participants/{id}` | 204; 422 for the reporter |
| `GET /repos/{owner}/{repo}/desk/requests/{index}/escalations` | `[]DeskEscalation` |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/escalations` | `CreateDeskEscalationOption` → 201 `DeskEscalation`; 404 with one message for every refusal about the target |

```text
DeskRequest {
  issue                  Issue            // the existing issue object
  source                 string           // "email" | "web"
  reporter               DeskParticipant
  waiting_on_customer    bool
  first_agent_reply_at   time?            // date-time
  escalations            []DeskEscalation
}

DeskParticipant {
  id        int64
  email     string
  name      string
  role      string   // "reporter" | "cc"
  added_via string   // "intake" | "reply" | "agent"
  state     string   // "active" | "removed"
  user      User?    // account that has proven this address
}

AddDeskParticipantOption { email string (required), name string }

DeskEscalation {
  id            int64
  repository    string   // "owner/name"; empty when no longer available
  issue_index   int64
  title         string   // empty when no longer available
  state         string   // "open" | "closed" | "unavailable"
  escalated_by  User
  created_at    time
}

CreateDeskEscalationOption { target string "owner/name" (required), title string, summary string (required) }
```

The reply address of a request is not part of any response.

## Changes to existing endpoints

- Every issue, comment, reaction, attachment, subscription and timeline endpoint applies the per-issue rule: for a request it answers 404 unless the doer is an agent of the repository. Agents who can reach the issue API (Issues unit) can label, assign, close and comment on requests with the existing endpoints.
- List and search endpoints never return requests: `GET /repos/{owner}/{repo}/issues`, `GET /repos/issues/search`, `GET /repos/{owner}/{repo}/issues/comments`, pinned issues, tracked times, timelines of other issues (reference entries pointing at a request are omitted for non-agents), activity feeds and notification lists of non-agents.
- `Issue` gains `is_desk_request bool`. It can only be `true` in responses to agents.
- `Comment` and `TimelineComment` gain `internal bool`.
- `POST /repos/{owner}/{repo}/issues/{index}/comments`: `CreateIssueCommentOption` gains `internal *bool`. It is ignored for ordinary issues. For a request it defaults to `true`; `false` posts a public reply that is mailed to the participants. Quick actions run as in the web interface.
- Pin, dependency, tracked-time, stopwatch and lock endpoints answer 422 for a request.
- `open_issues_count` of a repository does not count requests.
- Webhook endpoints: `events` accepts `desk_request`; `CreateHookOption`, `EditHookOption` and `Hook` gain `desk_requests bool` and `desk_internal_notes bool`, accepted only for repository webhooks.
- Team endpoints: `units_map` accepts the key `repo.service_desk` (no code change beyond the unit definition).

After implementing, run `make generate-swagger` and commit the generated specifications.
