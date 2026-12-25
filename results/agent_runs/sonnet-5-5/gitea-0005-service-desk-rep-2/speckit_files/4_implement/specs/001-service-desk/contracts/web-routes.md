# Contract: Web routes

All desk routes return 404 when `[service.desk] ENABLED` is false or the repository has no desk unit.

## Repository (signed-in agents)

| Method and path | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk` | Agent | Queue with filters `unassigned`, `mine`, `waiting`, `escalated` |
| `GET /{owner}/{repo}/desk/{index}` | Agent | Request view (reporter, participants, notes, escalation) |
| `POST /{owner}/{repo}/desk/{index}/reply` | Agent | Public reply or internal note (`internal=true`); quick actions parsed after save |
| `POST /{owner}/{repo}/desk/{index}/escalate` | Agent | Escalate to a permitted target |
| `GET /{owner}/{repo}/desk/people` | Agent | One person's requests across desks the agent serves (FR-016) |
| `GET/POST /{owner}/{repo}/settings/desk` | Repo admin | Settings (enable, teams, template, form, images, targets) |
| `GET /user/desk` | Signed-in user | **My requests** (FR-028) |

The repository Issues list hides desk requests from non-agents; direct `/{owner}/{repo}/issues/{index}` links for a desk request show 404 to non-entitled users.

## Public

| Method and path | Purpose |
|---|---|
| `GET/POST /-/desk/portal` | Enter an address. The response is identical for known and unknown addresses. |
| `GET /-/desk/portal/link/{token}` | Consume a single-use link and start a portal session |
| `GET /-/desk/portal/requests` and `/{id}` | Requests of the session address (public content only) |
| `POST /-/desk/portal/requests/{id}/reply` | Public reply and uploads |
| `GET/POST /{owner}/{repo}/desk/new` | Public web form when enabled (captcha, rate limits) |

Every state-changing route is CSRF-protected. Portal routes use a cookie-scoped session independent of Gitea login.
