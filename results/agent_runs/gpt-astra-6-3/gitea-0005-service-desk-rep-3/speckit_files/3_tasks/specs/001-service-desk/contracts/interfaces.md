# Service Desk interface contracts

## Operator and browser surfaces

Proposed settings in `[service_desk]` are `ENABLED=false`, `MAX_REMOTE_IMAGES=20`, `MAX_REMOTE_IMAGE_SIZE=5242880` bytes and `PORTAL_LINK_LIFETIME=168h`. Validate nonnegative limits and positive lifetime. Instance off stops intake across desks. Require admin rights for repository settings. Preserve records and existing audience checks while disabled.

| Route | Contract |
|---|---|
| GET/POST /{owner}/{repo}/settings/desk | Admin reads or changes enablement, teams, receipt, form and remote images. Show forwarding address and audit changes. |
| GET/POST /{owner}/{repo}/desk/new | Enabled form only, multipart name, email, subject, description, attachments and configured captcha. Validate before writing. Generic acknowledgement without history. |
| GET /{owner}/{repo}/desk | Agent-only open queue with reporter, activity, assignees and labels. Unassigned, Mine, Waiting on customer and Escalated filters. |
| GET/POST /{owner}/{repo}/desk/{index} | Agent conversation, sender, CC, source, assignment, labels, title, status, participant controls, customer history and handoff preview. Require Public reply or Internal note with files. Show engineering reference, title and state only plus mirrored notes. |
| GET/POST /-/desk/portal | Request link with uniform response and rate limit. Redeem via confirmation POST after link GET to avoid mail scanner consumption. Expired or reused links offer replacement. List open and closed matches. |
| GET/POST /-/desk/portal/requests/{owner}/{repo}/{index} | Active participant reads public history or posts public text and files. Child /attachments/{id} checks message ownership and visibility. Child /participants/{id}/confirm accepts POST from active participants. |
| GET /-/desk/requests | Signed-in My requests across eligible addresses. Use the same detail projection even for agents. |

Use CSRF protection for browser writes, secure HTTP-only session cookies over HTTPS and no token logging. Return indistinguishable 404 for hidden resources. Never include private data in HTML, client state or customer downloads.

## REST v1 and events

Under `/api/v1/repos/{owner}/{repo}/desk`, require authenticated repository token scopes for read/write plus live actor permissions. Use Gitea pagination and JSON errors. Return 401 for missing authentication, 404 for hidden resources, 403 for insufficient mutation privileges on visible resources, 422 for invalid inputs and 409 for conflicting operations.

| Method and suffix | Audience, input and success |
|---|---|
| GET requests | Agent, page/limit and optional filter=unassigned/mine/waiting/escalated, state=open/closed/all. 200 array of index, title, reporter, source, updated_at, assignees, labels, state, waiting and escalation references. |
| GET requests/{index}/participants | Agent, 200 array of id, name, email, role, origin and status. |
| POST requests/{index}/participants | Agent, email and optional name. Activate or confirm CC, 201 participant or 200 existing. |
| POST requests/{index}/escalations | Agent, target owner/repo and reviewed summary. 201 reference, title and state. Reject foreign owners before lookup. |
| GET config / PATCH config | Repository admin, 200 settings with enabled, team_ids, receipt, form_enabled and copy_remote_images. Partial updates preserve omitted fields. |

Extend normal issue/comment schemas for authorized agents with desk marker and explicit comment visibility. Generate Swagger. Emit service_desk actions created, replied (public only) and escalated alongside applicable issue/comment events. Include delivery ID, repository, request index, actor and relevant message or target reference. Require explicit desk subscription and a live authorized principal for each sensitive destination, including ordinary hooks. Suppress unscoped hooks. Recheck normal agent watchers on new requests and replies. Never forward engineering notes to customers.

## Mail, files and actions

- Substitute `desk-<owner>-<repo>` or `desk-<owner>-<repo>-<index>` for `%{token}` in incoming_mail.REPLY_TO_ADDRESS. Enumerate valid owner/repo splits and optional positive index against actual repositories. Reject multiple interpretations, conflicting envelope recipients, missing indexed requests and foreign/conflicting thread matches. Ignore automated mail and duplicates. Leave personal and unsubscribe tokens intact.
- Direct index wins without headers or subject continuity unless evidence conflicts. At the plain desk address resolve In-Reply-To and References against stored outgoing IDs in that desk. Reject unresolved reply references. Unthreaded mail creates a report. Deduplicate To/Cc excluding sender and delivery aliases. Keep new threaded addresses pending until confirmed.
- Send individual receipts from instance sender with desk display name, configured text, number, instructions, portal link and indexed Reply-To when configured. Send public replies above the preceding public text, starting with the report. Send close/reopen changes. Never quote notes, diagnostics or private files.
- Parse standalone unquoted agent lines outside code blocks after reply extraction. Apply /close, /reopen, /label <name>, /assign @user and /escalate <owner>/<repo> sequentially under live rights. Return failures privately. Use accompanying unquoted prose or title for command summary. Share only reviewed title, summary, matching labels created if needed and a permission-checked backlink. Mirror comments and state with engineer attribution as bot notes, without recursive delivery.
- Apply existing upload limits, naming omitted files. Rewrite remote images before rendering on every channel, including Markdown. Use placeholders for disabled or excess copies. Enforce operator proxy and destination policy on redirects and resolved connections, forbid private destinations and credentials, bound reads and enforce 10 seconds per image. Validate image bytes and retain safe MIME types. On failure attach agent-only image-unavailable.txt with sanitized URL, available status and up to 2 KiB of safe diagnostic text. Omit sensitive query data and unsafe bodies. Restricted debug logs include desk, index, sender, attachment and image counts per processed message.
