# Contract: agent and lead interface

## Pages

| Path | Who | Content |
|---|---|---|
| `/t/…` on a ticket | Desk staff | Sidebar, notes between posts, held messages, macro menu |
| `/support-desk` | Desk staff | Ticket list with filters, across their desks |
| `/support-desk/:desk_id/macros` | Agents, leads | Macro library |
| `/support-desk/:desk_id/dashboard` | Agents, leads | FR-066 figures |
| `/support-desk/:desk_id/settings` | Leads | SLA, rules, hosts, branding, prefix, auto-close, conversion |
| `/admin/plugins/support-desk/desks` | Site admins | Create desks, groups, allowed macro groups, host approvals |

The sidebar uses the `topic-navigation` outlet; on narrow screens a collapsed panel uses `topic-above-post-stream`. Notes use `renderAfterWrapperOutlet("post-article", …)`. The whisper option is hidden on tickets, and "Internal note" is offered instead.

## JSON endpoints

Under `/support-desk`, for the plugin's own front end. Each action calls one service. All need a signed-in user, `requires_plugin` and CSRF.

| Method and path | Service | Who |
|---|---|---|
| `GET /tickets.json`, `GET /tickets/:id.json` | `Ticket::List`, `Ticket::Show` | staff |
| `PUT /tickets/:id` | `Ticket::Update` | staff |
| `POST /tickets/:id/notes` | `Note::Create` | staff |
| `POST /tickets/:id/macro-applications` | `Macro::Apply` | staff |
| `POST /tickets/:id/participants`, `DELETE …/:user_id` | `Participant::Add`, `::Remove` | staff |
| `POST /tickets/:id/proposals/:proposal_id/accept`, `/dismiss` | `Participant::AcceptProposal`, `::DismissProposal` | staff |
| `POST /held-messages/:id/approve`, `/publish`, `/move`, `/dismiss` | `HeldMessage::*` | staff |
| `POST /tickets/:id/transcript` | `Transcript::Export` | staff |
| `GET/POST/PUT/DELETE /desks/:id/macros` | `Macro::*` | staff |
| `GET /desks/:id/dashboard.json` | `Dashboard::Show` | staff |
| `PUT /desks/:id/settings`, SLA targets and rules, hosts | `Desk::UpdateSettings`, `SlaRule::*`, `TrustedHost::Add`, `::Remove` | leads |
| `POST /desks/:id/conversions` | `Desk::ConvertConversations` | leads |
| `POST /admin/…/desks`, `PUT /admin/…/desks/:id` | `Desk::Create`, `Desk::UpdateGroups` | admins |
| `PUT /admin/…/desks/:id/macro-groups` | `Desk::AllowMacroGroups` | admins |
| `POST /admin/…/hosts/:id/approve` | `TrustedHost::Approve` | admins |

"Staff" is the desk's agents, its leads and site admins. Site admins can do everything leads can. Other desks' records give 404. Lead-only fields sent by an agent, and admin-only fields sent by a lead, give 403; they are never silently dropped.

Macro applications carry an idempotency key made when the menu opens, so a double click applies once. The group picker lists only the desk's allowed groups.

## Live updates

MessageBus channel `/support-desk/tickets/:id`, published to the agent group, lead group and admins only. The payload is the ticket id and what kind of thing changed, never content; the client fetches the rest.

## Topic view

`TopicViewSerializer` gains `support_desk_ticket`, included only for desk staff. Customers with a forum account see an ordinary message, with no sign of desk data.
