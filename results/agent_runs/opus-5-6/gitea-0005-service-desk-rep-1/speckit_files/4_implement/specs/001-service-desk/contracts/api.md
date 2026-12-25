# Contract: API v1

Types go in `modules/structs/service_desk.go`, with annotations in `routers/api/v1/swagger`; the specification is generated with `make generate-swagger`. Errors use the standard `error` response. "Agent", "desk admin" and "owner" are checked as in the web UI. Anyone below the required role gets `404`, as does every call while the feature is off for the instance. Request endpoints also return `404` for a repository that never had a desk; the configuration endpoints work there, so that a desk admin can enable one.

## Token scopes

| Endpoints | Scope |
|-----------|-------|
| Requests, participants, escalations | `read:issue` or `write:issue` |
| Configuration, teams, approval | `read:repository` or `write:repository` |

Repository-restricted and public-only tokens keep their limits. For an escalation they must allow the target too. Actions job tokens never have agent rights.

## Configuration

| Method and path (under `/repos/{owner}/{repo}`) | Role | Success |
|---|---|---|
| GET `/service_desk` | Desk admin | 200 `ServiceDesk` |
| PATCH `/service_desk` | Desk admin | 200 `ServiceDesk` |
| PUT, DELETE `/service_desk/teams/{team}` | Desk admin | 204 |
| PATCH `/service_desk/escalation` | Owner | 200 `ServiceDesk` |

```json
{
  "enabled": true,
  "address": "incoming+desk-halvard-support@example.com",
  "incoming_email_enabled": true,
  "agent_teams": ["support"],
  "acknowledgement": "We answer within one working day.",
  "support_addresses": ["support@halvard.example"],
  "web_form_enabled": false,
  "image_download_enabled": true,
  "escalation": { "mode": "selected", "repositories": ["halvard/firmware-ota"] }
}
```

- PATCH accepts `enabled`, `acknowledgement`, `support_addresses`, `web_form_enabled` and `image_download_enabled`, all optional.
- The first PATCH with `enabled: true` creates the desk. Before that, GET returns the defaults with `enabled: false`.
- `mode` is `none`, `all` or `selected`. Repositories must have the same owner (`422`).
- PUT for a team without the Service Desk unit returns `403` unless the caller is an owner, in which case the unit is granted.

## Requests

| Method and path (under `/repos/{owner}/{repo}/service_desk`) | Role | Success |
|---|---|---|
| GET `/requests` | Agent | 200 list of `DeskRequest` |
| GET `/requests/{index}` | Agent | 200 `DeskRequest` |
| GET `/requests/{index}/participants` | Agent | 200 list of `DeskParticipant` |
| POST `/requests/{index}/participants` | Agent | 201 `DeskParticipant` |
| DELETE `/requests/{index}/participants/{id}` | Agent | 204 |
| GET `/requests/{index}/escalations` | Agent | 200 list of `DeskEscalation` |
| POST `/requests/{index}/escalations` | Agent | 201 `DeskEscalation` |
| GET `/escalation_targets` | Agent | 200 list of names |

Lists take `page` and `limit` and return `X-Total-Count`. `/requests` also takes `state` and `filter` (`unassigned`, `mine`, `waiting`, `escalated`).

```json
{
  "issue": { "number": 412, "title": "Update stalls at 80%", "desk_request": true },
  "source": "email",
  "reporter": { "name": "Mara Lind", "email": "mara@customer.example", "verified": false, "user": null },
  "reply_address": "incoming+desk-halvard-support-412-…@example.com",
  "waiting_on_customer": true,
  "customer_reopen_count": 0
}
```

`issue` is the full existing `Issue` object, shortened here.

**DeskParticipant**: `id`, `name`, `email`, `role` (`reporter`, `cc`), `added_via`, `added_by`, `created_at`, `user`. Adding an active participant again returns `422`; adding a removed one restores it.

**Escalate**

```json
{ "repository": "halvard/firmware-ota", "title": "OTA update stalls", "summary": "Seen on 4.2", "confirm_public": false }
```

| Response | When |
|----------|------|
| 201 | `reference`, `title`, `state`, `sharing`, `agent`, `created_at` |
| 403 | Repository not approved, or does not exist. The message is the same. |
| 409 | Public target and `confirm_public` is not true |
| 422 | Invalid title, or target archived or without issues |

## Existing endpoints

| Endpoint | Change |
|----------|--------|
| All issue endpoints | Requests are returned to agents and treated as missing for others, in lists, counts, search, comments, attachments, reactions and timeline |
| `Issue` | New read-only `desk_request` |
| POST issue comment | New optional `internal`, default `false`. **A public comment on a request is emailed to its participants.** `internal: true` on an ordinary issue returns `422`. |
| `Comment` | New read-only `internal`; new `quick_action_errors` list in the create response, omitted if empty |
| Create or edit issue | Cannot create a request or change `desk_request` |
| Pin, dependency, time tracking and stopwatch on a request | `422` for agents |
| Edit issue on a request | Agents only; assignees must be agents |
| Create token for a desk bot | `403` |
| Notifications | Notifications about requests only while the person is an agent |

Customer names and addresses appear only in the `service_desk` endpoints.
