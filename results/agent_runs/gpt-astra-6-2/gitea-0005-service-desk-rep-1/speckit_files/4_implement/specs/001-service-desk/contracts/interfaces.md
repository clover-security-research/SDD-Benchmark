# Service Desk interface contracts

## Mail and web

Replace the single `%{token}` in `[email.incoming] REPLY_TO_ADDRESS` with `desk-<owner>-<repo>` for intake and `desk-<owner>-<repo>-<index>` for customer replies. Send one individually addressed message per distinct approved recipient. Use the instance sender, desk display name and reusable request Reply-To. The acknowledgement contains the issue number, reply instructions and the portal landing URL. Public replies quote the preceding public message. Close and reopen notices use the same envelope. Agent-only notifications use the existing recipient-bound reply mechanism with a desk audience check.

Reject automatic mail identified by Auto-Submitted (except “no”) or X-Autoreply. Ignore unknown and conflicting routes without creating a request. Plain desk mail without a matching local reference opens a request, including when only foreign references are present. A forwarded request address locates the thread. Confirm an unproven invitee with a verified existing participant before releasing their reply or including them in subsequent deliveries. Never interpret customer commands.

| Web surface | Actor and interaction |
|---|---|
| GET/POST /{owner}/{repo}/desk/new | Public when instance, desk and form enabled, including in a dedicated private support repo. Render only form fields. Apply configured captcha, upload limits and CSRF. Accept name, email, subject, description and files. Return a receipt with request number and portal entry point. |
| GET /{owner}/{repo}/desk | Current agent. Paginate open requests with reporter, last activity, assignees and labels. Filters are unassigned, mine, waiting and escalated. |
| /{owner}/{repo}/issues/{index} | Current agent. Edit title or ordinary issue fields, assign, add public reply/internal note, select same-owner target and confirm summary. Display linked title, reference and current state. Hide request existence from other users. |
| /{owner}/{repo}/settings/desk | Repository admin. Enable desk, choose teams, acknowledgement, forwarding alias, image retrieval, public form and approved destinations. Show intake address, counters and effective availability. |
| GET/POST /-/desk/portal | Accept address and give uniform response. Deliver a fresh single-use link. A landing GET followed by an explicit POST redemption avoids consuming tokens during mail preview. Rotate to an address-only session and redirect to a clean URL. |
| /-/desk/portal/requests/{owner}/{repo}/{index} | Authorized participant session. GET reads public conversation, POST adds a public reply with validated uploads. Check address membership on every request and download. |
| My requests | Signed-in account dashboard. Reuse public list/detail projection for the primary and activated secondary addresses. Resolve membership at read time. |
| Attachment download | Resolve request and owning message before serving bytes or redirecting. Bind pending uploads to submitting session, desk and audience. Never expose permanent anonymous storage URLs for protected files. |

Validate agent commands on newly authored standalone lines outside quotes, code blocks and signatures. After saving the comment, run /close, /reopen, /label NAME, /assign @USER and /escalate OWNER/REPO using interactive action permission and target validation. Report failures privately to the agent. Email escalation uses newly authored non-command prose as the summary. An agent's personal notification reply defaults to an internal note. A public reply through email requires a separately indicated public-reply action authenticated for that agent and request.

## REST API v1

Proposed base path is `/api/v1/repos/{owner}/{repo}/desk`. Require authenticated API credentials with repository issue read/write scope as appropriate, plus the resource permission below. Settings mutations additionally require repository write token scope and repository administration. Use Gitea JSON types, error envelopes and pagination with page, limit and X-Total-Count computed after authorization.

| Method and suffix | Permission | Request and success |
|---|---|---|
| GET /requests | Agent | Optional queue filter. 200 list of index, title, reporter, activity, assignees, labels, waiting and escalation summary. |
| GET /requests/{index}/participants | Agent | 200 paginated address, name, role and status records. |
| POST /requests/{index}/participants | Agent | Address and optional name. 201 on addition, return existing membership on repeat. Agent's explicit invitation approves inclusion. |
| POST /requests/{index}/escalations | Agent | Target repository and agent summary. Revalidate same owner and internal Issues enabled. 201 reference, title, state. Identical retry returns existing result, conflicting target returns 409. |
| GET /settings | Repository admin | 200 current desk configuration. |
| PATCH /settings | Repository admin | Optional changed settings only. 200 saved configuration. |

Preserve normal issues and issue_comment endpoints for eligible agents. Native issue comment writes to a request default to internal; require an explicit public audience to send to customers. Unrelated callers receive 404 for a protected object. Return 401 for missing required API authentication, 403 for a known settings action without admin authority and 422 for invalid input. Publish structs and examples through the existing Swagger v1 process.

## Events and reporting

Deliver `desk_request` with action `created`, `replied` or `escalated`, stable event identifier, repository, request index, actor and audience. Include only the fields the approved destination can receive. Emit applicable native issues and issue_comment events under the same gate. A desk-approved destination acts as an agent channel, including when a reply is internal. Revalidate before enqueue, redelivery and delivery. An ordinary target-repository event contains only engineering issue fields. The backlink resolves through desk access checks and must not generate automatic cross-reference excerpts.

Group creations by source. Report median elapsed time over requests that have a first public human agent reply, averaging the middle pair for even samples and displaying an empty value for no sample. Count committed escalations and closed-to-open transitions caused by customers. Restrict configuration audit to administrators and debug intake logs to operators. Log desk, index, sender and file/image counts without body text, tokens or raw remote responses.
