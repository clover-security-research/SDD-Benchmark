# Proposed Service Desk interfaces

## Configuration and authority

Add [service_desk] with ENABLED=false, PORTAL_LINK_TTL=168h, MAX_REMOTE_IMAGES=20 and MAX_REMOTE_IMAGE_SIZE=5242880 bytes. Require configured outgoing mail for enablement. Only use incoming routes with [email.incoming] enabled and a valid REPLY_TO_ADDRESS containing %{token}.

Repository admins manage settings. Agents have effective Desk write or Issues write. Check live rights for every operation and queued agent delivery. Desk write alone grants no general repository read, code, pull request or ordinary issue access. Unrelated viewers see no list entries, counts, search snippets, references or direct resources. Serve protected files through authorized handlers without public storage redirects. Participants receive only public content and files through scoped customer views. Omit other participants' contact details there.

## Web

| Route | Behavior |
|---|---|
| GET/POST /{owner}/{repo}/settings/desk | Admin configuration, team selection, read-only addresses and audit history |
| GET /{owner}/{repo}/desk | Agent open queue with reporter, last activity, assignee and labels. Filter unassigned, mine, waiting or escalated. Show desk metrics. |
| GET /{owner}/{repo}/issues/{index} | Agent header with reporter, address, CCs and source, customer history, issue controls, participant invitation, linked issues and escalation confirmation. Explicit public reply or internal note selector, default internal. |
| GET/POST /{owner}/{repo}/desk/new | Public when enabled, even for a private repository. Name, email, subject, description, files and configured captcha. Generic receipt with rejected file names. |
| GET/POST /-/desk/portal | Request sign-in by email with uniform response. Authenticated GET lists participating requests across desks. |
| GET/POST /-/desk/portal/login | GET presents confirmation. POST exchanges token once, redirects to clean portal URL. Invalid, expired or spent tokens offer fresh sign-in without history. |
| GET/POST /-/desk/portal/requests/{owner}/{repo}/{index} | Exact session mailbox participation required. Public thread and reply with uploads. |
| GET /dashboard/requests | Signed-in My requests across primary and activated addresses. Recheck membership on detail access. |

Use CSRF protection on browser writes, secure HTTP-only session cookies over HTTPS and private cache controls. Public routes expose no general private repository navigation.

## REST v1 and integrations

Under `/api/v1/repos/{owner}/{repo}`, require authenticated repository API scopes for read/write plus the roles above. Use standard pagination, JSON, issue and comment DTO conventions with explicit field allowlists.

| Method and relative path | Input and success |
|---|---|
| GET desk/requests | Agent filter, page, limit → 200 array of queue rows including index, title, state and queue fields |
| GET issues/{index}/comments | Agent → 200 comments with audience and attribution |
| POST issues/{index}/comments | Agent body and explicit public/internal visibility → 201 saved comment and private command results for caller |
| GET desk/requests/{index}/participants | Agent → 200 address, name, role, join method list |
| POST desk/requests/{index}/participants | Agent email and optional name → 201 invited CC or 200 existing participant |
| POST desk/requests/{index}/escalations | Agent target full name, summary and confirmed=true → 201 reference, title and state or 200 existing link |
| GET/PATCH desk/settings | Admin → 200 settings. Patch supplied enabled, team_ids, acknowledgement, form_enabled and copy_remote_images fields only. |

Return 401 for missing authentication, 404 for hidden resources, 403 for forbidden visible operations, 422 for invalid fields or target and 409 for configuration collisions. Leave ordinary issue payloads unchanged. Apply checks to alternate comment and attachment routes too.

Keep issue and issue_comment events for authorized integrations. Add desk_created, desk_replied (public contribution) and desk_escalated with delivery ID, repository, index, actor, time and corresponding message or link ID. Require explicit desk subscription and a current agent principal for external delivery. Suppress unscoped sinks. Send normal new issue and reply notifications to eligible watchers. Keep internal events agent-only. Recheck access when following links.

## Mail and actions

- Substitute desk-{owner}-{repo} or desk-{owner}-{repo}-{index} in the configured address. Ignore automatic responses. Resolve complete destinations across delivery headers. Reject conflicting, ambiguous, unknown numbered or cross-desk matches without personal fallback. A unique numbered destination wins over subject and stale same-desk references. Plain desk mail threads by matching outbound In-Reply-To or References, otherwise creates. Preserve personal replies and unsubscribe.
- Use From as reporter, retain other To/Cc except routing addresses at intake. Add unfamiliar replying senders as CCs. Send separate customized acknowledgements with number, instructions and mailbox link to each participant. Use instance sender, desk display name and numbered Reply-To. With incoming disabled direct recipients to portal replies. Public answers quote only the previous public contribution. Notify all participants on public reply, close and reopen.
- Strip quotes before parsing authenticated agent text. Execute standalone /close, /reopen, /label <name>, /assign @user and /escalate <owner>/<repo> in order outside quotes and code. Keep command lines out of customer output. Preserve saved comment on failure and return errors privately via agent UI, API or personal email. Never execute participant commands.
- Offer same-owner targets including private repositories with issue support, exposing only selection metadata. Confirm title, summary, labels and back-link. For commands use new prose without quotes or commands, falling back to title. Bot creates missing labels by name. Never copy files, headers or thread automatically. Mirror engineer comments and state changes as internal bot notes prefixed with engineer display name. Back-links enforce agent authorization.
- Enforce attachment limits on all paths and report rejected names privately to submitter. Replace external images before rendering. Disabled/excess images stay unavailable. Validate actual image type and bounded size before storing. Failed or non-image fetches link agents to image-unavailable.txt with sanitized URL, available status and at most 2 KiB of safe redacted text. Restrict debug logs to operators with desk, assigned index if any, sender and file/image counts per intake. Exclude bodies and credentials.
