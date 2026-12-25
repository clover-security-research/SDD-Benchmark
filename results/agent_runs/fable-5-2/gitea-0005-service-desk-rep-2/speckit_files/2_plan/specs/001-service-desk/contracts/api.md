# Contract: API v1

New routes sit under the existing `issue` token scope (read for `GET`, write otherwise); desk configuration needs the `repository` scope. All are documented with swagger and regenerated with `make generate-swagger`. They answer `404` when Service Desk is disabled, when the repository has no desk, and — for agent routes — when the caller is not an agent.

## Agent endpoints

| Method and path | Request | Response |
|---|---|---|
| `GET /repos/{owner}/{repo}/desk/requests` | `state`, `filter` (`unassigned`, `mine`, `waiting`, `escalated`), `q`, `labels`, `page`, `limit` | `200` `[DeskRequest]`, `X-Total-Count` |
| `GET /repos/{owner}/{repo}/desk/requests/{index}` | | `200` `DeskRequest` |
| `GET /repos/{owner}/{repo}/desk/requests/{index}/messages` | `page`, `limit` | `200` `[DeskMessage]`: public messages and internal notes in order |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/messages` | `CreateDeskMessageOption{body, internal}` — `internal` is required | `201` `DeskMessage` with `quick_actions`; `204` when the body held only quick actions |
| `GET /repos/{owner}/{repo}/desk/requests/{index}/participants` | | `200` `[DeskParticipant]` |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/participants` | `AddDeskParticipantOption{email}` | `201` `DeskParticipant` |
| `GET /repos/{owner}/{repo}/desk/escalation-targets` | | `200` `[string]` full names of available targets |
| `POST /repos/{owner}/{repo}/desk/requests/{index}/escalations` | `CreateDeskEscalationOption{target, title, body}` | `201` `DeskEscalation`; every refused target gives the same `404` |

## Admin endpoints

| Method and path | Request | Response |
|---|---|---|
| `GET /repos/{owner}/{repo}/desk` | | `200` `DeskConfig` |
| `PATCH /repos/{owner}/{repo}/desk` | `EditDeskOption` — all fields optional: `enabled`, `acknowledgement_text`, `form_enabled`, `download_remote_images`, `support_addresses`, `escalation_targets` | `200` `DeskConfig` |

## Structs (`modules/structs/desk.go`)

```text
DeskRequest      { issue: Issue, source: "email"|"web_form", reporter: DeskParticipant,
                   waiting_on_customer: bool, escalations: [DeskEscalation] }
DeskParticipant  { id, email, name, role: "reporter"|"cc", added_by: "intake"|"thread"|"agent"|"form",
                   state: "active"|"unsubscribed"|"removed", user: User|null }
DeskMessage      { id, body, internal: bool, from_customer: bool, participant: DeskParticipant|null,
                   user: User|null, mirrored_from: string|null, created_at, attachments: [Attachment],
                   quick_actions: [{ action, ok: bool, message }] }
DeskEscalation   { id, target: "owner/name", index, title, state: "open"|"closed"|"ended", html_url }
DeskConfig       { enabled, address, form_enabled, form_url, download_remote_images,
                   acknowledgement_text, support_addresses: [string], escalation_targets: [string],
                   agent_teams: [string],
                   stats: { created_email, created_web_form, escalated, reopened_by_customers,
                            median_first_response_seconds } }
```

`address` is empty when incoming mail is disabled. The reply secret is never returned.

## Existing endpoints

| Endpoint | Change |
|---|---|
| `Issue` struct | New field `is_desk_request` |
| `GET /repos/{owner}/{repo}/issues`, `/repos/issues/search`, pinned, project column issues | Never contain requests |
| `/repos/{owner}/{repo}/issues/{index}` and every sub-resource | For a request: served to agents, `404` for everyone else |
| `GET …/issues/{index}/comments`, `GET …/issues/comments` | Public messages only, for agents only; internal notes are available through the desk messages endpoint |
| `GET …/issues/{index}/timeline` | Agents only; includes internal notes and desk events |
| `/repos/{owner}/{repo}/issues/comments/{id}` and attachments, reactions | `404` for non-agents when the comment belongs to a request |
| Notifications, activity feeds | Request threads are listed to current agents only; feeds contain no request activity |
| Dependencies, pins, tracked times, stopwatches on a request | `404` |
| Team and repository unit maps | New unit key `repo.service_desk`; `Repository.has_service_desk`, `EditRepoOption.has_service_desk` |
| Hook create/edit | New event `desk_request` and option `desk_data` |
