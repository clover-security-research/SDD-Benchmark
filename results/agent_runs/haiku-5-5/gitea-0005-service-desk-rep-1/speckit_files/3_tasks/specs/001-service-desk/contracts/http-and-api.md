# Contract: Web, portal, web form and REST API

**Feature**: `001-service-desk` | **Traces**: FR-012 to FR-023, FR-031, FR-034, FR-035, FR-041, US2, US5, US6

Routes follow the existing repository routes (`routers/web/web.go`) and the existing API layout (`routers/api/v1/api.go`). The portal uses the `/-/` prefix, which Gitea already reserves for routes that are not owner-scoped.

## Web: desk pages (per repository)

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/{owner}/{repo}/desk` | Agents | Queue: open requests with reporter, last activity, assignee, labels. Filters: unassigned, mine, waiting on customer, escalated (FR-012). |
| GET | `/{owner}/{repo}/issues/{index}` | Agents see the request; non-agents do not get the desk request | Existing issue view, extended with the desk sidebar: reporter, participants, escalation link (FR-017). Internal notes are rendered for agents only. |
| POST | `/{owner}/{repo}/issues/{index}/comments` | Agents | Existing comment endpoint. An **Internal note** checkbox sets the internal comment type (FR-013). Quick actions run after save (FR-014). |
| GET, POST | `/{owner}/{repo}/desk/new` | Anyone when `web_form_enabled` | Web form: name, email, subject, description, attachments, captcha (FR-023, US6). Other states: "not available" (US6 scenario 2). Captcha failure re-renders with input kept. |
| POST | `/{owner}/{repo}/issues/{index}/escalate` | Agents with desk access | Body: target repository name under the same owner, agent summary. Refused with a clear message when the target does not exist or the agent may not act on the request (FR-018). |
| GET, POST | `/{owner}/{repo}/settings/desk` | Desk admin only | Enable or disable the desk, auto-reply text, web form toggle, agent teams, image download setting (FR-031). Each change is audited (FR-037). |

Non-agents who open a desk request URL get the same "not found" response as for a missing issue (FR-034).

## Web: portal (across desks)

| Method | Path | Purpose |
|---|---|---|
| GET, POST | `/-/desk/portal` | Enter an address. Always responds with "check your email", whether or not the address has requests, so the page does not reveal which addresses are customers (FR-019). |
| GET | `/-/desk/portal/signin/{secret}` | Consumes a sign-in link. Valid when unused and unexpired: sets the portal session and redirects to the list. Otherwise refuses and offers a new link (US5 scenario 5). |
| GET | `/-/desk/portal` (signed in) | Lists every request where the session address is reporter or CC participant, across all desks (FR-020). |
| GET | `/-/desk/portal/requests/{request_id}` | Public replies and attachments only (US5 scenario 3). |
| POST | `/-/desk/portal/requests/{request_id}/comments` | Reply, with optional attachments. Added as a public comment from the session address (FR-021). |

## Web: dashboard

| Path | Purpose |
|---|---|
| `/` (user dashboard) | **My requests** tab listing requests where the user's account is the reporter (FR-022). |

## REST API (`/api/v1`)

All endpoints require the same permissions as the web interface (FR-041). Responses use the existing paging and error conventions.

| Method | Path | Purpose |
|---|---|---|
| GET | `/repos/{owner}/{repo}/service-desk/requests` | List desk requests. Query: `state`, `assigned`, `waiting_on_customer`, `escalated`, `page`, `limit`. |
| GET | `/repos/{owner}/{repo}/service-desk/requests/{index}/participants` | List participants (role, address, `added_by`, linked user). |
| POST | `/repos/{owner}/{repo}/service-desk/requests/{index}/participants` | Add a CC participant (agent action, `added_by = agent`). |
| POST | `/repos/{owner}/{repo}/service-desk/requests/{index}/escalate` | Escalate. Body: `target_repo`, `summary`. Returns the escalated issue reference. |
| GET | `/repos/{owner}/{repo}/service-desk/config` | Desk configuration and FR-042 counters: requests by source, median first public reply, escalations, customer reopens. |
| PATCH | `/repos/{owner}/{repo}/service-desk/config` | Update `auto_reply`, `web_form_enabled`, `download_images`. Desk admin only. |

Internal note comments are excluded from `GET /repos/{owner}/{repo}/issues/{index}/comments` for non-agents (FR-013).

The `service-desk` path segment is a sub-resource of the repository and does not replace any existing route. Swagger is regenerated with `make generate-swagger` after the change.

## Instance settings

Section `[service_desk]` in `app.ini` (FR-035):

| Key | Default | Meaning |
|---|---|---|
| `ENABLED` | `false` | Feature switch for desks, web form and portal. |
| `PORTAL_LINK_LIFETIME` | `168h` | Sign-in link lifetime (7 days). |
| `MAX_REMOTE_IMAGES` | `20` | Per message. |
| `MAX_REMOTE_IMAGE_SIZE` | `5MB` | Per image. |

Email intake has no new key: it stays on `[email.incoming]` and must be enabled there (FR-035). The admin page for these settings is part of the instance admin settings (`routers/web/admin`).
