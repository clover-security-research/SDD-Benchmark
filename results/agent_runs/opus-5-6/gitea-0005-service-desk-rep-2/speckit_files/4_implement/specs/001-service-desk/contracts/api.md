# Contract: REST API

Base path `/api/v1/repos/{owner}/{repo}/desk`. Definitions go to `modules/structs/service_desk.go` and are registered for Swagger and OpenAPI. Rules match the web interface.

| Method and path | Token scope | Who | Success |
|---|---|---|---|
| `GET /requests` | `read:issue` | agents | 200, list |
| `GET /requests/{index}` | `read:issue` | agents | 200 |
| `GET /requests/{index}/participants` | `read:issue` | agents | 200, list |
| `POST /requests/{index}/participants` | `write:issue` | agents | 201 |
| `DELETE /requests/{index}/participants/{id}` | `write:issue` | agents | 204 |
| `GET /requests/{index}/escalations` | `read:issue` | agents | 200, list |
| `POST /requests/{index}/escalations` | `write:issue` | agents | 201 |
| `GET /settings` | `read:repository` | repository admins | 200 |
| `PATCH /settings` | `write:repository` | repository admins | 200 |
| `GET /settings/escalation_scope` | `read:repository` | repository admins | 200 |
| `PUT /settings/escalation_scope` | `write:repository` | owners | 200 |

Agent teams are changed with the existing repository team endpoints.

`GET /requests` accepts `state`, `filter` (as on the web), `q`, `labels`, `page` and `limit`, and returns `X-Total-Count`.

## Objects

**DeskRequest**: `number`, `title`, `body`, `state`, `html_url`, `labels`, `assignees`, `created_at`, `updated_at`, `closed_at`, `source`, `reporter` (`name`, `email`, `verified`, `user` or null), `waiting_on_customer`, `reopened_by_customer_count`.

**DeskParticipant**: `id`, `name`, `email`, `role`, `added_via`, `added_by`, `created_at`. Removed participants are not listed.

**DeskEscalation**: `id`, `repository`, `number`, `title`, `state`, `escalated_by`, `created_at`, `available`. If `available` is false, `title` and `state` are empty.

**CreateDeskEscalationOption**: `repository` (required), `title` (required), `summary` (required), `confirm_public`.

**DeskSettings**: `enabled`, `address` (read-only), `confirmation_text`, `public_addresses`, `form_enabled`, `form_url` (read-only), `download_images`. All writable fields are optional in `PATCH`.

**DeskEscalationScope**: `mode` (`none`, `selected`, `all`), `repositories` (names, for `selected`).

## Errors

| Status | When |
|---|---|
| 403 | Token scope missing; an admin who is not an owner changes the escalation scope |
| 404 | Request does not exist, is an ordinary issue, or the caller is not an agent; desk not available; token limited to public resources; Actions token |
| 409 | Address is already a participant |
| 422 | Invalid field. Escalation target unknown, outside the scope, archived or without issues: always `target repository is not available`. Public target without `confirm_public` |

Escalation refusals are the same for repositories that do not exist and those outside the scope. The public-target error is returned only for repositories inside it.

Reply addresses, internal notes and message contents other than the request body are not part of these responses. Existing issue endpoints return 404 for requests.
