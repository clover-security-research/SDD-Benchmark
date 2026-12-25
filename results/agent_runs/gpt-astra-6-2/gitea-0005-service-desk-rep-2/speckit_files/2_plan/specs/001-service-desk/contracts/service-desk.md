# Service Desk interface contracts

Paths and configuration keys below are proposed for Gitea 1.27. Relative web paths respect the instance sub-URL.

## Principals and views

| Principal | Allowed projection and operations |
| --- | --- |
| Anonymous visitor | Enabled public form, portal sign-in request and link redemption. Direct submission works at the explicitly published form of a private desk without repository browsing rights. |
| Participating address or signed-in participating account | Request title, number, state, public history and bound public files, ability to reply/upload and confirm a new correspondent. A mailbox session spans only desks where that address participates. Account dashboard spans its primary and activated secondary addresses. |
| Agent | Full request, reporter and CC details, assignment, labels, milestone, projects, internal files/notes, escalation snapshot, scoped customer history and reports. Require issue write, write on the Service Desk unit, or membership in a designated team for that desk. Check task-specific grants on ordinary engineering issues. |
| Repository admin | Agent operations and configuration, selection of authorized integrations and same-owner teams. Instance operators manage global settings and intake logs. |
| Other viewer | Ordinary issues retain normal visibility. Protected objects give an indistinguishable missing-object response, and lists, counts, notification titles and previews omit them. |

For all projections, check access before rendering Markdown, expanding references, returning cached files, creating notifications or exposing integration delivery logs. Prevent shared caching of protected responses. Apply identical rules to list, detail, edits, attachments, revisions, reactions, repository archives of issue data and programmatic access. Issue participation grants no ordinary code or repository rights. Agent/participant overlap grants the agent view only through an authorized agent entry point.

## Browser interactions

| Route | Behavior |
| --- | --- |
| `GET /{owner}/{repo}/desk` | Open queue showing reporter, last activity, assignee and labels. Filters: unassigned, mine, waiting, escalated. Request composer explicitly selects public reply or internal note. |
| `GET/POST /{owner}/{repo}/desk/new` | When enabled, render admin instructions and accept name, email, subject, description, optional allowed files and instance captcha. Validate before writes and return neutral submission receipt. Disabled form rejects GET and POST. |
| `GET/POST /-/desk/portal` | Render sign-in or submit an address. Respond identically whether requests exist. Email a time-limited single-use link. GET on the link presents confirmation, POST consumes it and rotates the session. Expired/used links allow a fresh sign-in request. |
| `GET /-/desk/portal/requests/{owner}/{repo}/{index}` | Require current participation, show public history with locally served files. POST on the same route accepts a public reply and optional multipart files. |
| Dashboard → My requests | Signed-in customer history combines eligible account addresses. Agent-side history for that account is limited to desks the agent can work. |
| Repository settings → Service Desk | Admin enables desk, selects agent teams, enters the acknowledgement template and form instructions, toggles form and remote image import. Show generated address and allow listing support forwarding aliases excluded from CC. |

Use ordinary session/CSRF protection for web writes. Recheck all file count, size and type limits during intake and attach files only to the authorized message. Require existing portal participation to approve a held conversation join. A GET of an approval link only displays the decision.

## REST v1

Base path `/api/v1/repos/{owner}/{repo}/desk`. Apply authentication, repository token scope (read/write as appropriate), then the desk principal check independently of code permission. Ordinary issue endpoints retain their route-specific requirements and additionally enforce request/message visibility.

| Method and suffix | Input | Success |
| --- | --- | --- |
| GET `/requests` | page, limit, queue filter, search | 200 array of request summaries with index, title, state, reporter, activity, assignees, labels, waiting and escalation indicator |
| GET `/requests/{index}/participants` | page, limit | 200 array with name, address, role, join source and linked account if visible |
| POST `/requests/{index}/participants` | email, optional name | 201 CC participant, or 200 existing participant. Normalize and validate address and exclude delivery aliases. |
| POST `/requests/{index}/escalations` | target owner/repo and nonblank summary | 201 with target reference, title and state, or 200 for an existing handoff |
| GET `/config` | repository admin | 200 current repository settings |
| PATCH `/config` | optional enabled, agent teams, form enabled, instructions, forwarding aliases, acknowledgement, download-images fields | 200 validated settings, omitted fields preserved |

Lists return scoped `X-Total-Count` and normal pagination links. Return 401 for unauthenticated API calls, 404 for inaccessible objects, 403 for an insufficient operation grant on a visible object, 422 for invalid settings, target, summary or participant, and 409 for an alias/bot identity conflict. API title edits and note mutations require agent authority. Validate writes again inside the service so API, UI and commands agree.

## Mail and commands

- Replace `%{token}` in the instance reply-address pattern with `desk-<owner>-<repo>` or `desk-<owner>-<repo>-<index>`. Require a usable pattern for inbound delivery. For form-only deployments configure the same reply pattern independently of starting IMAP and give portal reply instructions. Keep the legacy reply/unsubscribe handler reachable for ordinary account notifications.
- Filter automatic mail (including Auto-Submitted other than “no” and X-Autoreply indicators) before writes. Prefer a uniquely resolved request recipient over references. At a plain address try In-Reply-To then References against same-desk outbound IDs. If no match, create a new request. An unresolved explicit desk/request destination or conflicting destinations never fall back to another desk. Deduplicate To and Cc, exclude reporter, request/desk address and configured support aliases.
- Address matching controls attribution only. New correspondents presenting a valid forwarded public delivery reference can join. Otherwise hold their mail for an existing participant’s approval before appending or sending history. Newly copied addresses from accepted correspondence join as CC. Agent notification credentials stay out of all public messages, quoted history and participant forwards.
- Send acknowledgements from the instance sender address with the desk display name. Use the stable request Reply-To, request number, configured acknowledgement, portal URL and reply instructions. Public replies, closure and reopening reach reporter and CCs. Quote only the immediately previous public message on replies. Mark machine-generated messages for loop suppression. Templates accept a limited set of escaped desk/request variables.
- After saving an authenticated agent comment, process standalone lines in the author's new text: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`. Strip quoted lines, reply chains and forwarded blocks for parsing. Leave customer commands inert. Validate labels and eligible assignees. Confirm the summary in the web handoff dialog. Email escalation uses accompanying authored prose and privately asks the agent for a summary if empty.

## Events, settings and diagnostics

Retain issue and issue-comment events for authorized consumers and add `desk_request_created`, `desk_request_replied` and `desk_request_escalated`. Each payload includes event ID, desk repository, request index, actor/origin, timestamp and audience. Include only fields permitted for that destination. Internal notes and engineering updates go exclusively to agent-authorized deliveries. Participant email uses public templates. Record target issue comments and state changes once as attributed internal notes, refresh target title/state and leave support state independent. Repository watchers receive normal issue notifications only within their allowed audience. Before emitting or redelivering data, check the destination and the live grants of its recipient or authorizing admin.

Proposed `[service_desk]` settings are `ENABLED = false`, `PORTAL_LINK_LIFETIME = 168h`, `MAX_REMOTE_IMAGES = 20`, `MAX_REMOTE_IMAGE_SIZE = 5242880` (bytes), and an operator public image source allowlist. An empty allowlist permits no remote imports. Per-desk downloading defaults on subject to that policy. Use the instance proxy, a ten-second total deadline and the lower of attachment and remote limits. Report desk, issue index, sender address, accepted attachment count and image count in operator-only debug intake records. Keep token material and remote response bodies out of diagnostics. Audit changes to enablement, teams and form publication through the existing audit service.
