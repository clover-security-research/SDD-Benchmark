# Contract: REST API

Base `/api/v1/repos/{owner}/{repo}`. Scopes: `issue` for requests, `repository` for settings. Not found if Service Desk is off, the repository has no desk, or the caller lacks access. Structs go in `modules/structs/service_desk.go`.

| Method and path | Access | Success |
|---|---|---|
| `GET /service_desk` | desk admin | 200 `ServiceDesk` |
| `PATCH /service_desk` | desk admin | 200 `ServiceDesk` |
| `GET /service_desk/requests` | agent | 200 `[]ServiceDeskRequest`, `X-Total-Count` |
| `GET /service_desk/requests/{index}` | agent | 200 `ServiceDeskRequest` |
| `GET /service_desk/requests/{index}/participants` | agent | 200 `[]ServiceDeskParticipant`, `X-Total-Count` |
| `POST /service_desk/requests/{index}/participants` | agent | 201 `ServiceDeskParticipant` |
| `DELETE /service_desk/requests/{index}/participants/{id}` | agent | 204 |
| `POST /service_desk/requests/{index}/escalations` | agent | 201 `ServiceDeskEscalation` |

List parameters: `state`, `filter` (`unassigned`, `mine`, `waiting`, `escalated`), `page`, `limit`.

```yaml
ServiceDesk:            # PATCH accepts all but address; every field optional
  enabled: bool
  address: string       # read-only, empty if incoming email is off
  support_addresses: [string]
  auto_reply: string
  form_enabled: bool
  fetch_remote_images: bool
  agent_teams: [string] # team names; changing them needs the right to manage repository teams

ServiceDeskRequest:
  issue: Issue
  source: email | form
  reporter: ServiceDeskParticipant
  verified: bool
  waiting_on_customer: bool
  escalations: [ServiceDeskEscalation]

ServiceDeskParticipant:
  id: int64
  name: string
  email: string
  role: reporter | cc
  added_via: message | reply_recipient | thread | agent
  status: active | opted_out | removed | over_limit

ServiceDeskEscalation:
  repository: string
  index: int64
  title: string         # empty when no longer shared or available
  state: open | closed | unavailable
```

`POST …/escalations` takes `repository`, `title`, `summary` and `confirm_public`. Without `confirm_public`, a target visible to more people than the desk returns 422. An unknown and a disallowed repository return the same 422.

## Existing issue API

| Operation | For a request |
|---|---|
| Any `{index}` or comment `{id}` route | 404 unless agent |
| `GET /issues`, `/repos/issues/search`, `/issues/comments` | Requests left out |
| `POST /issues/{index}/comments` | New field `service_desk_visibility`: `internal` (default) or `public`. Quick actions run; failures are in `service_desk_errors` |
| Comment responses for agents | Include `service_desk_visibility` |
| Changing the body or a customer's comment | 422 |
| Adding files to the body | 422 |
