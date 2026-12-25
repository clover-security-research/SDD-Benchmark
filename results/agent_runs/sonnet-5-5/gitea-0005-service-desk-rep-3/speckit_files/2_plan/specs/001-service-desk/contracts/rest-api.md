# Contract: REST API (`/api/v1`)

All routes return 404 when the instance switch is off or the desk is disabled (except reads on existing requests, see spec). Existing issue endpoints stay and apply the visibility rules in [visibility-surfaces.md](visibility-surfaces.md). Request type: `ServiceDeskRequest` in `modules/structs/service_desk.go`.

| Method & path | Who | Description |
|---------------|-----|-------------|
| `GET /repos/{owner}/{repo}/service-desk` | desk admin | Read configuration |
| `PATCH /repos/{owner}/{repo}/service-desk` | desk admin | Change `enabled`, `agent_team_ids`, `auto_reply_text`, `web_form_enabled`, `download_images` (audit events recorded) |
| `GET /repos/{owner}/{repo}/service-desk/requests` | agent | List requests; query `filter=unassigned\|mine\|waiting_customer\|escalated`, `state`, `q`, `page`, `limit` |
| `GET /repos/{owner}/{repo}/service-desk/requests/{index}/participants` | agent | List participants with `added_via`, `added_at` |
| `POST /repos/{owner}/{repo}/service-desk/requests/{index}/participants` | agent | Body `{email, name}`; adds CC participant (409 over cap) |
| `DELETE /repos/{owner}/{repo}/service-desk/requests/{index}/participants/{id}` | agent | Remove CC participant (reporter cannot be removed, 422) |
| `POST /repos/{owner}/{repo}/service-desk/requests/{index}/escalate` | agent | Body `{target: "owner/repo", summary}`; 201 returns the escalation (`issue_url`, `index`, `state`); 422 for invalid target |
| `GET /repos/{owner}/{repo}/service-desk/stats` | agent | Counters (FR-039) |

Existing comment creation endpoints gain an optional `internal` boolean (agents only; 403 otherwise). Comment objects expose `internal` only to agents; internal comments are absent from responses for everyone else. Run `make generate-swagger` after implementing.
