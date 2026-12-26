# Contract: Web routes

If `[service_desk] ENABLED` is false, all routes below return not found. Existing requests stay visible to agents on the issue page.

## Agents: `/{owner}/{repo}`

| Route | Access | Purpose |
|---|---|---|
| `GET /desk` | agent | Queue and counters. `filter=unassigned|mine|waiting|escalated`, `state`, `labels`, `q`, `page` |
| `GET /issues/{index}` | agent | Request page: existing issue view with reporter, participants, reply address and escalation |
| `POST /issues/{index}/comments` | agent | Existing form plus required `service_desk_visibility=public|internal` for requests |
| `POST /desk/{index}/participants` | agent | Add or restore |
| `POST /desk/{index}/participants/{id}/remove` | agent | Remove |
| `POST /desk/{index}/reply-address` | agent | Replace the reply address |
| `POST /desk/{index}/held/{comment_id}/accept`, `/discard` | agent | Decide on a held message |
| `GET /desk/{index}/escalate/targets` | agent | Allowed repositories: ID, name, whether more people can see it |
| `POST /desk/{index}/escalate` | agent | `repo_id`, `title`, `summary`, `confirm_public` |

- The per-request routes under `/issues/{index}`, and the routes for labels, milestone, projects, assignees and status, accept holders of the Service Desk unit. `Issue.CanRead` and `CanWrite` then decide. Lists, creation, label and milestone management stay closed to them.
- A target that is unknown and one that is not allowed give the same error.
- "More people" means the target is public, or its organization is visible to more users than the private desk.

## Settings

| Route | Access |
|---|---|
| `GET`, `POST /{owner}/{repo}/settings/service-desk` | desk admin |
| `GET`, `POST /org/{org}/settings/service-desk` | organization owner |
| `GET`, `POST /user/settings/service-desk` | the user, for own repositories |

The owner pages set the escalation permission. The repository page shows it read-only.

## Customers: `/-/desk`

| Route | Access | Purpose |
|---|---|---|
| `GET /-/desk` | anyone | Address form, or the list of requests in a session |
| `POST /-/desk/sign-in-link` | anyone | Always the same answer. Captcha if configured |
| `GET /-/desk/sign-in` | anyone | Reads the token from the fragment and shows a button |
| `POST /-/desk/sign-in` | token | Starts a session. Failure offers a new link |
| `POST /-/desk/sign-out` | session | |
| `GET /-/desk/requests/{desk_key}/{index}` | participant | Participant view |
| `POST /-/desk/requests/{desk_key}/{index}/reply` | participant | Text and files in one form |
| `GET /-/desk/attachments/{uuid}` | participant | Only attachments of public messages |
| `GET`, `POST /-/desk/unsubscribe/{token}` | token | `GET` shows a button, `POST` opts out |
| `GET`, `POST /-/desk/new/{desk_key}` | anyone | Web form. Not found unless desk and form are enabled |
| `GET /user/service-desk/requests` and `/{desk_key}/{index}`, `POST …/reply` | signed-in user | My requests, same view |

- A participant is someone whose session address, or one of whose activated account addresses, has status active or opted out.
- The two identities are not mixed: `/-/desk` uses only the portal session, `/user/service-desk` only the account.
- Portal responses send `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Existing cross-origin protection covers the forms; the one-click unsubscribe route is exempt because mail providers call it.

## Participant view

| Shown | Not shown |
|---|---|
| Title, state, public messages, their authors' names and attachments, dates | Internal and held messages, their number, escalations, labels, assignees, milestones, projects, edit history, repository links |
| To the reporter: addresses they included | Other participants' addresses |

Read-only when the request is locked or the desk is disabled.
