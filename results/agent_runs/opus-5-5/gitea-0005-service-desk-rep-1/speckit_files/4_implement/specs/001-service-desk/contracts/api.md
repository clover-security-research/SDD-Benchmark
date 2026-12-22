# Contract: REST API v1

These endpoints follow `docs/guidelines-backend.md`:

- Request and response structs go in `modules/structs/service_desk.go` and are registered in `routers/api/v1/swagger/`.
- Errors use `default: #/responses/error`.
- Lists take `page`/`limit` and set `X-Total-Count`.
- Every endpoint returns 404 when `[service_desk] ENABLED = false`, when the desk is not enabled, or when the caller is not an agent (no existence leak). The `PATCH` endpoint returns 404 to non-agents and 403 to agents who are not repository admins.

## Desk settings

### `GET /repos/{owner}/{repo}/desk` (agents) → 200 `ServiceDesk`

```json
{
  "enabled": true,
  "address": "incoming+desk-halvard-support@example.com",
  "ack_text": "We usually answer within one business day.",
  "web_form_enabled": false,
  "web_form_url": "https://gitea.example.com/-/desk/desk-halvard-support/new",
  "download_remote_images": true,
  "agent_teams": [{ "id": 7, "name": "support" }],
  "escalation_targets": [{ "id": 42, "full_name": "halvard/firmware-ota" }],
  "stats": {
    "requests_by_source": { "email": 120, "web": 8 },
    "median_first_response_seconds": 5400,
    "escalated": 17,
    "reopened_by_customer": 4
  }
}
```

`address` is empty when incoming email is disabled.

### `PATCH /repos/{owner}/{repo}/desk` (repo admin) → 200 `ServiceDesk`

Body `EditServiceDeskOption`. Every field is optional:

```json
{
  "enabled": true,
  "ack_text": "…",
  "web_form_enabled": true,
  "download_remote_images": false,
  "agent_team_ids": [7],
  "escalation_target_ids": [42],
  "regenerate_address": false
}
```

- `agent_team_ids` replaces the set. Each team must belong to the owner and give write on Service Desk, else 422. It requires the same right as managing repository teams.
- `escalation_target_ids` replaces the set. The caller must be able to create issues in every newly added target, else 403. Removals need only desk admin.
- `enabled: true` creates the owner's desk bot on first use.
- Each change records the corresponding audit event.

## Requests

### `GET /repos/{owner}/{repo}/desk/requests` (agents) → 200 `[]ServiceDeskRequest`

Query parameters:

- `state=open|closed|all` (default open)
- `filter=unassigned|assigned_to_me|waiting_on_customer|escalated`
- `q` (keyword)
- `labels`
- `page`, `limit`

Sorted by last activity, descending, with `id` as tiebreaker.

```json
{
  "issue": { "...": "Issue with desk_request=true" },
  "source": "email",
  "reporter": { "email": "jane@nordpeak.no", "name": "Jane Doe", "user": null },
  "waiting_on_customer": true,
  "last_public_at": "2026-12-12T10:00:00Z",
  "escalations": [{ "target": "halvard/firmware-ota#88", "title": "OTA update fails", "state": "open", "available": true }]
}
```

### `GET /repos/{owner}/{repo}/desk/requests/{index}` (agents) → 200 `ServiceDeskRequest`

### Participants (agents)

- `GET /repos/{owner}/{repo}/desk/requests/{index}/participants` → 200 `[]ServiceDeskParticipant`

  ```json
  { "email": "mei@nordpeak.no", "name": "Mei", "role": "cc", "added_by": "thread", "user": null }
  ```

- `POST /repos/{owner}/{repo}/desk/requests/{index}/participants`, body `{ "email": "…", "name": "…" }` → 201 `ServiceDeskParticipant`.
  - 422 for an invalid address, or an instance or desk address.
  - 409 when the address is already a participant.
- `DELETE /repos/{owner}/{repo}/desk/requests/{index}/participants/{email}` → 204. Returns 422 for the reporter.

### `POST /repos/{owner}/{repo}/desk/requests/{index}/escalate` (agents) → 201 `ServiceDeskEscalation`

Body `{ "target": "halvard/firmware-ota", "summary": "…" }`:

- Returns 403 when the target is not in the desk's allow-list, and no issue is created.
- The response contains `target_issue` with `full_name#index`, `title`, `state` and `html_url`.

## Changes to existing issue API

- `Issue` gains `desk_request: bool`.
- `Comment` and `TimelineComment` gain `internal: bool`. It is true for comments on desk requests that are not public messages.
- `CreateIssueCommentOption` gains `public: *bool`. It is ignored on normal issues, and on desk requests it defaults to **internal**. When public, the comment is mailed to participants.
- Quick-action lines in an agent's comment body are applied after the comment is saved. Each action is checked against the agent's permissions, and failures are returned in a `quick_action_errors: []string` response field. The comment itself stays 201.
- For non-agents, every issue and comment endpoint returns 404 for desk requests and their comments: search, list, get, timeline, reactions, attachments, subscriptions, dependencies and pins. `GET /repos/issues/search`, `GET /repos/{o}/{r}/issues` and `GET /repos/{o}/{r}/issues/comments` never include desk requests for anyone. Agents use `/desk/requests`.
- Agents with only the Service Desk unit can use the per-issue endpoints, but only on desk requests.
- `POST /repos/{o}/{r}/issues` cannot create desk requests. Requests come only from email and the web form.
