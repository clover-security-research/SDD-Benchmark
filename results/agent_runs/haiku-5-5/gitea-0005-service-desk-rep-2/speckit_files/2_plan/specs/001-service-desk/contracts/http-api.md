# Contract: Web routes, portal, web form and REST API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R5–R14](../research.md)

Paths are proposals. They follow Gitea's conventions: repository routes under `/{owner}/{repo}`, and REST under `/api/v1/repos/{owner}/{repo}`. Status codes follow `docs/guidelines-backend.md`: GET 200, POST 201, PATCH 200 with the changed object, DELETE 204.

Permissions:

- **Agent**: a desk agent (member of a team holding the Service Desk unit, or a user with write access to issues in the desk repository, per the spec's Assumptions).
- **Repository admin**: settings and enable/disable.
- **Anonymous / portal**: no Gitea account.

## Web (repository)

| Method | Path | Who | Purpose | Notes |
|---|---|---|---|---|
| GET | `/{owner}/{repo}/desk` | Agent | Desk tab: queue | Filters: `unassigned`, `mine`, `waiting`, `escalated`. Columns: reporter, last activity, assignee, labels. |
| GET | `/{owner}/{repo}/desk/{index}` | Agent | Request view | Shows public and internal comments, participants, escalation. |
| POST | `/{owner}/{repo}/desk/{index}/comments` | Agent | Post public reply or internal note | Form field `kind`: `public` or `internal`. Quick actions in the body apply after save. Refused if access was removed since the form loaded. |
| POST | `/{owner}/{repo}/desk/{index}/escalate` | Agent | Escalate to `owner/repo` | Form fields: `target`, `summary`. Error if target missing or not in the same owner. |
| GET, POST | `/{owner}/{repo}/settings/desk` | Repository admin | Enable/disable, agent teams, auto-reply template, web form, image download | POST changes write audit events. |
| GET | `/{owner}/{repo}/desk/new` | Anyone | Web form | 404-style "not available" message when the form is disabled (US8.3). Captcha per instance settings. |
| POST | `/{owner}/{repo}/desk/new` | Anyone | Submit web form | Fields: `name`, `email`, `subject`, `description`, attachments. Creates a request exactly as an email (FR-027). Captcha required when enabled. |
| GET | `/{owner}/{repo}/desk/…` non-agent | Non-agent | Denied | Non-agents cannot open the Desk tab (US3.4). |

## Portal (anonymous)

| Method | Path | Purpose | Response |
|---|---|---|---|
| GET | `/desk/portal` | Email entry form | Form. |
| POST | `/desk/portal/link` | Request a sign-in link for an email address | Always the same confirmation page, whether or not the address has requests (FR-022). Sends the link only if there are requests. |
| GET | `/desk/portal/signin/{token}` | Open a sign-in link | Sets a 7-day session cookie and redirects to the list. Expired or used links show "request a new link" and no requests (US6.5). |
| GET | `/desk/portal` (signed in) | List of requests | Every request where the email is reporter or participant, across all desks, with public replies and attachments (FR-023). |
| POST | `/desk/portal/requests/{id}/comments` | Reply | Adds a public comment; visible to agents (FR-024). Accepts attachments (FR-024). |
| POST | `/desk/portal/signout` | End the session | Deletes the session row. |

Portal pages never show internal notes, desks that are disabled, or the desk's agents.

## Dashboard

| Method | Path | Purpose |
|---|---|---|
| GET | `/` (dashboard) with a My requests tab | Registered reporters' requests (FR-026, US7.1). Same history agents see for the reporter (US7.2 for agents). |

## REST API

Endpoints follow `docs/guidelines-backend.md`: list endpoints support `page` and `limit` and set `X-Total-Count`; every request and response body is a struct in `modules/structs/desk.go` and registered in `routers/api/v1/swagger/options.go`.

| Method | Path | Who | Success | Purpose |
|---|---|---|---|---|
| GET | `/repos/{owner}/{repo}/desk/requests` | Agent | 200 | Queue, with the same filters as the Desk tab. |
| GET | `/repos/{owner}/{repo}/desk/requests/{index}` | Agent | 200 | Request with participants, escalation and comments, including internal notes. |
| PATCH | `/repos/{owner}/{repo}/desk/requests/{index}` | Agent | 200 | Edit title (agents only, spec open question 1). |
| POST | `/repos/{owner}/{repo}/desk/requests/{index}/comments` | Agent | 201 | Body `{ "body": "...", "internal": true or false }`. |
| POST | `/repos/{owner}/{repo}/desk/requests/{index}/escalations` | Agent | 201 | Body `{ "target": "owner/repo", "summary": "..." }`. |
| GET | `/repos/{owner}/{repo}/issues/comments` (existing) | Any | 200 | Unchanged for non-desk issues. For desk requests, internal notes are omitted for non-agents (FR-015, SC-003). |
| GET | `/repos/{owner}/{repo}/issues` (existing) | Any | 200 | Desk requests omitted for non-agents (US3.4). |

Desk settings, if exposed through the API, use the repository settings pattern. They are not required by the spec, so 1.27 can ship without them.

## Response shape: request (proposed)

```json
{
  "index": 42,
  "title": "Cannot log in after upgrade",
  "state": "open",
  "source": "email",
  "reporter": { "email": "customer@example.com", "user": null },
  "waiting_on_customer": true,
  "assignee": { "login": "agent1" },
  "labels": [{ "name": "bug" }],
  "escalations": [
    { "repo": "org/engineering", "index": 7, "title": "Login loop", "state": "open" }
  ],
  "participants": [
    { "email": "cc@example.com", "role": "cc", "added_by": "intake" }
  ]
}
```

The `escalations[].state` value is `unavailable` when the target issue or its repository is gone (spec edge case).

## Errors

- A non-agent calling any `/desk` route gets 404 (not 403), so the desk's existence is not revealed.
- A request refused because the agent lost access mid-reply returns 403 with the message "You no longer have access to this desk" and posts nothing.
- Escalation to a repository that does not exist, or whose owner differs from the desk owner, returns 422 with a message naming the target, and no issue is created (spec edge case).
