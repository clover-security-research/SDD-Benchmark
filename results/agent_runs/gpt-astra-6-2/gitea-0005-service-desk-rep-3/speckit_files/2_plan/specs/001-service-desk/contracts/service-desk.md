# Service Desk interface contracts

These proposed interfaces share the [request and participant model](../data-model.md). “Agent” means an issue writer or a member of a designated, repository-assigned team with desk write permission. The portal always uses the confirmed mailbox audience, including for people who are agents elsewhere.

## Email

Replace the configured reply address token with `desk-<owner>-<repo>` for intake and `desk-<owner>-<repo>-<index>` for every customer Reply-To. Check routed recipient metadata supplied by the trusted receiving server and To/Cc against configured routes; operators must preserve an identifiable recipient during forwarding. Maintain a per-desk exclusion list of support forwarding aliases in settings. Ignore automatic responses, duplicate addresses and the instance's own routing addresses. Leave ordinary signed reply and unsubscribe handling in place for non-desk recipients.

A numbered route selects exactly one existing request. At a plain address, resolve In-Reply-To and References within that desk. Consistent known references select their request, unmatched headers allow new intake, conflicting known references or a missing explicit target stop processing. Redelivery of an accepted input returns its prior outcome. Mail to a known request from a new address stays pending until invited or approved and mailbox-confirmed. A forwarded invitation carries a revocable, one-use request-scoped invitation reference; the new correspondent must separately confirm control of their own address. An ordinary forwarded acknowledgement without an invitation follows the approval path.

Use the From mailbox for attribution. For untrusted mail, use a challenge bound to the specific pending submission before posting under an account or applying agent authority. Present the authored content/action in the confirmation view. Mail from a confirmed participant is customer input by default; applying agent commands requires positive authentication of the specific message and current agent rights. Initial customer acknowledgements use the desk display name, instance sender, number, reply instructions and portal URL. Public replies quote only the immediately preceding public message. Send closure and reopening messages to the reporter and participating CCs. Use private, per-recipient mail for staff-only content and failures.

Apply existing attachment enablement, type, size and count limits. Resolve CID references locally. Remote image processing honors desk and instance settings; enforce the byte cap on streamed content, validate the actual image type and recheck egress rules on redirects. Keep an inert placeholder during processing. On failure attach a text diagnostic with permitted public URL stripped of credentials and sensitive query values and safe status; use status alone for blocked destinations. Permit at most 2 KiB of safe diagnostic text. Never render unresolved remote image sources or active HTML.

## Web

| Route or control | Audience and result |
|---|---|
| `/<owner>/<repo>/desk` | Agent queue defaults to open requests; rows show reporter, last activity, assignees and labels. Provide Unassigned, Mine, Waiting on customer and Escalated filters. |
| Repository request detail | Agent can edit title, manage native issue metadata, view reporter name/address/source, see related verified-address history, add CCs, reply publicly or write an internal note. Display failures beside the saved comment for agents. |
| Agent commands | Process standalone authored lines only: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`. Exclude quotes, forwarded history, code and customer input. Validate each argument and assignee. Web escalation previews the fields and target for confirmation; authenticated email command confirms using the newly authored prose or request title as summary. |
| `/<owner>/<repo>/desk/new` GET/POST | With desk and form enabled, accept multipart name, email, subject, description and files without repository access. Enforce configured captcha and upload limits on POST. Return a receipt without private history. |
| `/-/desk/portal` | Email submission gives a uniform response. Email a one-use link (default seven days). Link GET displays a confirmation page so mail scanners cannot consume it; POST atomically redeems it, rotates the session and redirects to the mailbox list. |
| `/-/desk/portal/requests/<owner>/<repo>/<index>` | Check current reporter/confirmed CC membership for every read, download and reply. Serve public messages and their files; accept reply and uploads together. Use CSRF protection for browser writes and session-bound uploads. |
| Dashboard My requests | Signed-in account sees the distinct union of requests involving its verified mailboxes; open a customer projection. |
| Repository settings | Repository admins configure enablement, agent teams, acknowledgement text, form, remote downloads, forwarding alias exclusions and authorized hooks. Show generated intake address. |
| Desk reporting | Agents see per-desk creation counts by source, median first public human reply time, escalation count and customer reopen count. Operators can inspect restricted message diagnostics with desk, index, sender, attachment count and remote image count. |

## REST and events

Under `/api/v1/repos/{owner}/{repo}/desk`, apply the usual Gitea authentication, token scope, pagination and error envelopes alongside live object authorization. Indices are local to the addressed repository. These are proposed extensions.

| Method and suffix | Input and response |
|---|---|
| GET `requests` | Agent. Optional state and queue filter, page/limit. Return 200 with request index, title, reporter, source, labels, assignees, waiting/escalated flags and last activity. |
| GET / POST `requests/{index}/participants` | Agent. GET returns role, display name, mailbox and confirmation status. POST accepts email and optional name, returns the added CC (201), or existing participant (200) on repeat. |
| POST `requests/{index}/escalations` | Agent. Target owner/repo and confirmed summary. Return 201 with target reference, title and state, or 200 for the existing link. Recheck target ownership and native issue capability; reject unavailable targets without revealing unrelated private repository details. |
| GET / PATCH `settings` | Repository admin. Return 200 with current settings; PATCH validates supplied fields together and audits changes. |
| Existing issue and comment resources | Apply agent policy to desk IDs including edit, delete, attachment and list operations. Authorized integrations may post public comments (default) or explicitly set internal visibility. Authorize before expanding related entities. |

Return 404 for concealed objects, 401 for missing credentials on authenticated API routes, 403 for an authenticated agent lacking settings authority, and 422 for invalid inputs or ineligible targets visible to the caller. An escalation failure rolls back the target creation, label changes and link together.

Emit `desk_request` with actions `created`, `replied` and `escalated` alongside applicable issue and issue-comment events. Payload includes repository identity, request index, actor, action, event identifier and visibility; include the relevant comment or escalation projection for authorized destinations only. Require an explicitly admin-authorized repository hook for desk payloads, including ordinary issue events about a desk. Recheck authorization before preparing and sending queued deliveries or redeliveries. Global and owner hooks do not implicitly inherit access. Apply equivalent checks to subscriptions, activity feeds, mentions and existing issue integrations. Engineering destinations receive only the reviewed ordinary engineering issue and its restricted back-link.

## Operator settings

Add `[service_desk]` keys `ENABLED` (false), `PORTAL_LINK_LIFETIME` (168h), `MAX_REMOTE_IMAGES` (20 per message) and `MAX_REMOTE_IMAGE_SIZE` (5 MiB per image). Enforce a ten-second total deadline per fetch. Reject negative limits and nonpositive lifetimes during configuration validation. Validate the configured reply address template for enabled desks even when IMAP polling is off. In form-only mode include the numbered Reply-To and direct customers to the portal for working replies. Apply the instance outbound policy and lower attachment limits wherever they further restrict intake.
