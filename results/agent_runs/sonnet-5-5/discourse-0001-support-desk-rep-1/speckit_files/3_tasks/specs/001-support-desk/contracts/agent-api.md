# Contract: Agent/Lead API (FR-040)

Built on the existing JSON:API Kit (`JsonApiKit::BaseController`, `JsonApiKit::Resource`); no Kit changes. Base path `/support-desk/api/` (final path is a planning choice; the PRD paths are design inputs). Requires plugin enabled and the caller to be an agent or lead of the desk (or admin); others get 403/404 per Guardian. API-key scopes: `support_desk:read`, `support_desk:write`.

| Method & path | Purpose | Success | Errors |
|---|---|---|---|
| GET `/desks/:desk_id/tickets` | List tickets (filter by status, priority, assignee; sort; paginate) | 200 | 403, 404 |
| GET `/tickets/:id` | Read ticket (reference, status, priority, assignee, requester, participants, SLA due, tags) | 200 | 403, 404 |
| PATCH `/tickets/:id` | Update status, priority, assignee | 200 | 403, 404, 422 |
| POST `/tickets/:id/notes` | Add internal note | 201 | 403, 404, 422 |
| POST `/tickets/:id/macro-applications` | Apply a macro (same `ApplyMacro` service as composer/email/SLA) | 200 with per-action results | 403, 404, 422 |
| GET/POST/PATCH/DELETE `/desks/:desk_id/macros[/:id]` | Macro CRUD; group action requires lead/admin | 200/201/204 | 403, 422 |

Rules: results equal in-app behaviour; timeline actor is the API user; DELETE returns 204; validation errors use the Kit's validation error document. Portal data and internal notes are never exposed here to non-agents. Any need the Kit cannot meet is escalated to `@discourse/dev-xp` (research D-3), not implemented.
