# Contract: Web Routes and UI

Pages are server-rendered Go templates. Interactive bits use vanilla TS in `web_src/js/features/repo-service-desk.ts`, with no new Vue components. Locale keys go in `options/locale/locale_en-US.json` only, under the prefixes `repo.service_desk.*`, `service_desk.portal.*` and `user.dashboard.my_requests*`.

All routes return 404 when `[service_desk] ENABLED = false`, except the request visibility rules, which always apply.

## Repository (inside `context.RepoAssignment`)

| Route | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/desk` | agent | Queue (FR-022). Lists open requests with reporter, last activity, assignee and labels. Filter tabs: all, unassigned, assigned to me, waiting on customer, escalated. Paginated and sorted by last activity. |
| `GET /{owner}/{repo}/desk/stats` | agent | Metrics (FR-044) |
| `GET /{owner}/{repo}/issues/{index}` | agent | The normal issue page. For desk requests it adds: the header block, a "received by email from …" label on desk-bot-authored entries, a participants sidebar section (add and remove), an escalations sidebar section (escalate form, target state, unavailable marker), the unconfirmed-address and skipped-CC notices, and a Public reply / Internal note toggle on the comment form. The toggle defaults to Internal note so agents don't send to customers by accident. Internal notes have a distinct background and an "Internal" badge. |
| `POST /{owner}/{repo}/issues/{index}/desk/participants` and `…/participants/{id}/delete` | agent | FR-021 |
| `POST /{owner}/{repo}/issues/{index}/desk/escalate` | agent | FR-027, using `target` and `summary` |
| `POST /{owner}/{repo}/issues/{index}/desk/reply_key` | agent | FR-008 |
| `GET/POST /{owner}/{repo}/settings/service_desk` | repo admin | FR-003. Fields: enable toggle; desk address (read-only, with a hint when incoming mail is off); agent teams (org repos); acknowledgement text; web form toggle with its URL; image downloading; support aliases; escalation targets (add by `owner/repo`, remove). A navbar entry is added in `templates/repo/settings/navbar.tmpl`. |
| Repo header tab "Desk" | agent | `templates/repo/header.tmpl`. Shown when the desk exists and the viewer is an agent, with the open request count. |
| Issues list | everyone | Desk requests are never listed for non-agents. For agents they appear in the Issues list too, with a "Desk" label chip. |

The comment form on a desk request also accepts quick actions (FR-026). After the comment is saved, skipped actions are shown as a flash warning.

## Unauthenticated desk pages (outside `RepoAssignment`, research R19)

| Route | Purpose |
|---|---|
| `GET/POST /-/desk/{owner}/{repo}/new` | Web form (FR-035). Fields: name, email, subject, description, attachments, and a captcha (`templates/user/auth/captcha.tmpl` and `context.VerifyCaptcha`) if enabled. The submission is rate-limited per IP. Signed-in users get name and email prefilled and read-only (FR-037). Returns 404 when the desk or its form is disabled. On success it shows a confirmation with the request number. |
| `GET/POST /-/desk/portal` | Email entry (FR-031). Always shows the same confirmation message. |
| `GET /-/desk/portal/login?token=` | Redeems a sign-in link, then redirects to `/-/desk/portal/requests`. An invalid, expired or used link shows an "expired" page with the email form. |
| `GET /-/desk/portal/requests` | Every request where the session address is a participant, across all desks |
| `GET /-/desk/portal/requests/{owner}/{repo}/{index}` | Public view: title, description, public comments and public attachments. Disabled desks are read-only. Returns 404 if the address is not a participant. |
| `POST /-/desk/portal/requests/{owner}/{repo}/{index}/comment` | Reply with attachments (FR-032), authored by the desk bot with `desk_message.source = portal` |
| `GET /-/desk/portal/attachments/{uuid}` | Serves only attachments on the description or on non-internal comments of a request the session can see |
| `POST /-/desk/portal/logout` | Ends the portal session |

The portal uses a minimal layout: no repository navigation and no links to issue pages.

## Dashboard: My requests (FR-034)

| Route | Purpose |
|---|---|
| `GET /requests` (`reqSignIn`) | Lists requests linked to the signed-in account. The tab is added to `templates/user/dashboard/navbar.tmpl` and is shown only if the account has at least one linked request. |
| `GET /requests/{owner}/{repo}/{index}` | The same public view and reply as the portal, authorized by `linked_user_id`. A reply from here is authored by the account (it is authenticated) but is still public-only. |
| `GET /requests/attachments/{uuid}` | Same rule as the portal attachment route |

## Team and permission UI

The Service Desk unit appears automatically in the team unit permission table (`templates/org/team/new.tmpl` loops over `unit.Units`). It has a description key `repo.service_desk.desc` explaining that Write makes members desk agents with no code access.
