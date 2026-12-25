# Phase 0 Research: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions during planning. Every choice below was made from the specification, the code in this checkout and prior art; the ones a human should look at again are collected in [Decisions to confirm](#decisions-to-confirm). File and line references were read in this checkout on the date above.

## Findings about the codebase

These facts shape the design and were verified in the code, not assumed.

| Area | Finding |
|---|---|
| Issue visibility | There is no per-issue visibility. Every read is gated per repository unit (`Permission.CanReadIssuesOrPulls`). No single function is passed by all issue or comment reads. |
| Issue lists | Two condition builders: `applyConditions` (`models/issues/issue_search.go`) and `applyIssuesOptions` (`models/issues/issue_stats.go`). Keyword search goes through `modules/indexer/issues` (bleve, elasticsearch, meilisearch, db); `SearchOptions` carries no doer. Results are hydrated with the unfiltered `GetIssuesByIDs`. |
| Single issue | Web: `prepareIssueViewLoad`, `GetActionIssue`, `getActionIssues`, `GetIssueInfo` and a handful of direct `GetIssueByIndex` callers in `routers/web/repo`. API: `getRepoIssueByIndexForDoer` (36 callers) plus reactions, dependencies and projects. |
| Comments | `FindComments` with `Type: CommentTypeComment` backs the API lists and the indexer text; the timeline loads every type and is filtered by `issue_service.FilterReadableComments` (two call sites). |
| Attachments | `ServeAttachment` (`routers/web/repo/attachment.go`) derives permission from the linked issue's unit; `CommentID` is not consulted. User content is served by `httplib.ServeUserContentByFile` with `nosniff`, a CSP sandbox and text types forced to `text/plain`. |
| Event fan-out | `services/notify` dispatches to twelve notifiers (feed, webhook, mailer, uinotification, indexer, actions, audit, project workflows, websocket, automerge, mirror, merge ref). Recipients are computed in `CreateOrUpdateIssueNotifications` and `mailIssueCommentBatch`, both filtered by `access_model.CheckRepoUnitUser`. |
| Units and teams | Unit types are `1..10` in `models/unit/unit.go`; the next free value is 11. A team holding one unit on a private repository gets `None` on the others, can enter the repository and is redirected to its first readable unit. On a public repository everybody has `Read` on every enabled unit, so only `Write` can distinguish agents. |
| System users | IDs `-1..-5` (`models/user/user_system.go`), registered in `models/user/user.go`. They have no database row, cannot sign in and cannot hold team or collaborator access. They can be posters of issues and comments. |
| Incoming mail | One IMAP mailbox; the address pattern is `[email.incoming] REPLY_TO_ADDRESS` with `%{token}`. Tokens are base32 and bound to a user (`services/mailer/token`). Recipients are searched in `To`, `Delivered-To` and `References`. `extractReply` strips quotes and signatures from plain text. |
| Outgoing mail | `sender.Message` has one recipient, `ReplyTo`, HTML body and free headers. `X-Auto-Response-Suppress: All` is always set; `Auto-Submitted` is never set. Issue mail IDs follow `<owner/repo/issues/N/comment/ID@domain>`. |
| Email proof | `email_address.is_activated` is set without confirmation in many paths (default configuration, admin-created users, external sign-ins, `ReplacePrimaryEmailAddress`). Nothing records that an address was confirmed through a link. |
| Rate limiting | No request rate limiter exists. The precedent is a cache key with a TTL (`MailResendLimit_<name>`). The cache has no atomic increment; `modules/globallock` provides locks backed by memory or Redis. |
| Captcha | `context.VerifyCaptcha` is generic; the template data is prepared by an unexported helper in `routers/web/auth`. |
| Outbound HTTP | `modules/egress` replaces the older host matcher. `Policy.NewHTTPTransport` checks the resolved address at connect time, which covers redirects and DNS rebinding for direct connections; connections to a configured proxy are exempt. The only download-to-storage precedent is the OAuth2 avatar download. |
| HTML and markup | No HTML-to-Markdown library is present. `golang.org/x/net/html` is a direct dependency. `markup.RenderOptions` cannot switch off the mention, issue and commit processors. Cross-references are created inside the models (`AddCrossReferences`), mentions in the services (`FindAndUpdateIssueMentions`); plain issue text never closes anything. |
| Quick actions | None exist. |
| CSRF | There are no CSRF tokens; `http.NewCrossOriginProtection` guards state-changing requests. |
| Sessions | Every web request has a server-side session. Non-user state is carried in session keys (`twofaUid`, `linkAccount`). |
| Audit | 172 actions declared with `define(id, message)` in `models/audit/action.go`; recorded with `audit.Record(ctx, action, scope, key, value...)`. A test requires every action to have a message. Team unit changes are recorded only as `organization:team:update` without the units. |
| Webhooks | Event types in `modules/webhook/type.go`; the selection is JSON in `webhook.events` (`HookEvent`); nine flavour convertors implement `payloadConvertor`. |
| Migrations | Latest is 369 in `modelmigration/v29`; the next is 370. |
| Tests | Integration tests call the incoming-mail handlers directly; mail is captured by mocking `mailer.SendAsync`. The e2e instance has no mailer. |

## Prior art

AGENTS.md asks for prior art in GitHub and GitLab before designing behaviour.

- **GitHub** has no service desk; its closest features (issue forms, discussions) need an account. The API guideline "model on GitHub" therefore has nothing to follow; the new endpoints are Gitea additions.
- **GitLab Service Desk** (docs read 2026-12-24):
  - Address is the incoming-mail pattern with a project key, `<path-slug>-<project_id>-issue-`, optionally an alias with a suffix.
  - Tickets are created by a Support Bot; the sender is shown as the external author.
  - Tickets are confidential by default and always confidential in public projects.
  - Replies use a 32-character reply key that belongs to the ticket.
  - Thank-you and new-note mails are Markdown templates with placeholders, including the ticket description.
  - Spam is left to Akismet; no rate limits are documented.

The design follows GitLab for the bot author, the confidentiality default and the per-request reply key. It departs where the specification demands more: the acknowledgment cannot carry the request text (FR-005), intake is rate limited (FR-017), and the address key is stored instead of parsed (see R5).

## Decisions

### R1. Marking requests and notes

- **Decision**: A request is an `issue` row with a new column `is_desk_request`, plus a `desk_request` row with the desk data. An internal note is a `comment` with a new type `CommentTypeDeskNote`. System entries on a request (participant joined, recipients over the cap, dropped files, held message, escalation) are a second new type `CommentTypeDeskEvent`.
- **Rationale**: The column lets every list, count and raw query exclude requests with one indexed condition. A new comment type is fail-closed: every existing query that asks for `CommentTypeComment` (API comment lists, the repository-wide comment list, indexer text, the database search, participant queries) leaves notes out without being touched, and every customer-facing surface can use a whitelist of one type.
- **Alternatives considered**: A side table joined into every query (more joins in two condition builders and a dozen raw queries); a boolean `is_internal` on `comment` (fail-open: every existing `type = comment` query would return notes); storing requests outside `issue` (contradicts FR-030).

### R2. Confidentiality on every surface (FR-031, FR-033)

- **Decision**: Three layers.
  1. **Lists exclude by default.** `IssuesOptions` and the indexer `SearchOptions` get a desk-request selector whose zero value means "exclude". Both condition builders, the three external index backends and the raw queries (pinned issues, suggestions, repository activity, dependencies, posters, tracked-time lists, project counters) add `is_desk_request = false`. Only the Desk queue, behind the agent check, asks for requests. The stored counters (`repository.num_issues`, label and milestone counters) leave requests out.
  2. **Object access is per issue.** A single predicate decides read and write: a request needs the doer to be an agent of the repository; anything else keeps today's unit rule. It replaces the unit check in the single-issue and single-comment helpers of web and API, in `ServeAttachment`, in the reference renderer, in `verifyReferencedIssue`, in `FilterReadableComments` (drops reference entries whose source is a request the viewer cannot read), in the reply-by-email handler, and in the three recipient functions (UI notification, mail, mentions).
  3. **Event fan-out is decided per notifier**, see the table below.
- **Rationale**: No existing choke point covers all reads, so one layer cannot be enough. Default exclusion makes a forgotten list show nothing instead of everything. The per-issue predicate keeps one definition of "may see this".
- **Alternatives considered**: Hiding requests only from the Issues list (rejected in the specification, decision 4); a relaxed route middleware that lets desk-only agents into the whole `/issues` group (fail-open: every handler without its own check would expose ordinary issues); a second repository per desk holding the requests (breaks G2).

| Notifier | Behaviour for a request |
|---|---|
| feed (`action` table) | Nothing is written. This covers dashboards, profiles, RSS/Atom and the heatmap. |
| webhook | Skipped unless the webhook is a repository webhook of the desk repository and opted in (R14). |
| actions | Never triggered; a workflow payload would copy the request to runners and logs. |
| mailer, uinotification | Recipients are filtered with the per-issue predicate, so only agents are notified. |
| indexer | Indexed with `is_desk_request`; index versions are bumped so existing indexes are rebuilt. |
| audit | Unchanged; audit events carry references, not content, and are visible to administrators only. |
| project workflows, websocket, automerge, mirror, merge ref | Unchanged; they publish nothing about the issue's content. |

Consequences recorded here so they are not rediscovered:

- Requests appear only in the Desk tab, in agents' notifications and, for participants, in the portal and My requests. They are not shown in the Issues list, on milestone pages, on project boards or on dashboards, also not to agents. Labels, milestones, projects and assignees can be set on a request and used as filters of the Desk queue.
- Pinning, dependencies, time tracking and locking are not offered on requests in this release; each would publish a title or a counter outside the desk.
- Issue numbers are shared with ordinary issues. A gap in the numbering is indistinguishable from a deleted issue.
- Internal notes are not part of the search index, so agents cannot find a request by the text of a note.
- With `[service_desk] ENABLED = false` the exclusions stay in force; requests are then hidden from everybody until the feature is switched on again.

### R3. Agents and the Service Desk permission (FR-003, FR-004)

- **Decision**: New unit `unit.TypeServiceDesk = 11` (`repo.service_desk`, `/desk`). A doer is an agent of a repository when `Permission.CanWrite(TypeServiceDesk) || Permission.CanWrite(TypeIssues)`. `Read` on the unit grants nothing. The unit cannot be given public (anonymous or everyone) access and is not a default unit. The repository unit row is created when a desk is first enabled and stays when the desk is disabled; "enabled" is a field of the unit's configuration.
- **Rationale**: Teams already carry per-unit access (`team_unit`), and the team form and API enumerate units automatically, so agent teams need no new storage. `Write` is required because public repositories grant `Read` on every unit to everyone. Keeping the row lets agents of a disabled desk still open existing requests, as the specification requires.
- **Alternatives considered**: A list of agent teams in the desk configuration (duplicates `team_unit` and contradicts FR-003); treating `Read` as agent (would make every visitor of a public repository an agent).
- **Routes**: Agents who hold only this unit cannot pass the `/issues` route group. Requests are therefore worked under `/{owner}/{repo}/desk/...`, a separate group that lists each handler explicitly and requires the agent check. `/issues/{index}` of a request redirects agents there and answers "not found" to everybody else.
- **Agent teams in settings**: The desk settings page lists the agent teams read-only, with links to where they are changed (team settings, repository collaboration). The audit record for a team update is extended with the changed units so that "which teams are agents" is traceable (FR-006).

### R4. Desk identity (FR-009, FR-038)

- **Decision**: System user `ServiceDeskUserID = -6`, name `gitea-service-desk`, added to the system user registry and to the reserved user names. It is the poster of customer messages and of escalated issues and the uploader of their attachments. It never receives a permission: intake and escalation are service functions that authorise against the desk (enabled, target listed) and then write through the model layer.
- **Rationale**: A negative-ID system user has no row, cannot sign in, cannot be adopted from an existing account and cannot be added to a team. "No standing access" holds by construction.
- **Alternatives considered**: A real bot account in the Owners team (the PRD's mechanism, rejected in the specification); one bot account per desk (needs credentials management and can be adopted or misconfigured).
- **Author display**: The customer's name is taken from the participant of the message (`desk_message`), shown as "Name via Service Desk". `OriginalAuthor`/`OriginalAuthorID` are not reused, because the migration poster-remap task rewrites `PosterID` from those fields and would turn customer messages into posts of a Gitea account.

### R5. Addresses (FR-007, FR-018, edge cases "ambiguous addresses" and "renames")

- **Decision**:
  - Desk address: the instance pattern with token `desk-<key>`. The key is stored in `desk_address` and is unique. It is `<owner>-<repo>` in lower case when that is free and the local part stays within 64 characters, otherwise `<owner>-<repo>-<repo id>` or, when too long, `r<repo id>`. It is assigned when the desk is first enabled and does not change on rename or transfer.
  - Request reply address: the instance pattern with token `deskreply-<token>`, where the token is 128 random bits in lower-case base32 (26 characters), stored in `desk_request.reply_token` with a unique index.
  - Tokens are matched case-insensitively. Existing account-bound tokens are pure base32 without `-`, so the three kinds cannot be confused; desk prefixes are tested first and everything else is passed to the existing decoder unchanged.
  - The addressed desk is taken from `Delivered-To` when present, otherwise from the first matching address in `To`, then `Cc`.
- **Rationale**: Looking keys up instead of parsing them removes the hyphen ambiguity entirely and makes both address kinds survive renames. A separate prefix for replies means no owner or repository name can collide with a reply address. The random token is the unguessable component demanded by FR-018; it is stored in clear because it has to be put into every mail.
- **Alternatives considered**: `desk-<owner>-<repo>-<index>` (guessable and ambiguous, rejected in the specification); an HMAC over the issue ID (no storage, but cannot be replaced for one request if it leaks); a separator character that names cannot contain (works for parsing but breaks on rename).

### R6. Intake pipeline (FR-008 to FR-017, FR-019 to FR-024)

- **Decision**: `services/mailer/incoming` keeps reading the mailbox and hands messages addressed to a desk token to `services/desk`. Order of checks, each ending in a silent drop with a debug log line and no reply:
  1. automatic reply (existing header test, extended with `Precedence: bulk|junk|list`);
  2. sent by this instance (`From` is the instance sender, or the `Message-ID` is one of ours);
  3. sender is an alias address of the desk or matches the instance's incoming pattern;
  4. feature off, desk unknown or desk disabled;
  5. duplicate `Message-ID` for this desk (unique index on a hash) — this happens whenever a customer replies to all and the support alias forwards a second copy;
  6. rate limits.
  Then routing: a reply token appends to its request; a desk token with `In-Reply-To`/`References` naming one of our message IDs for a request of the same desk appends to that request if the sender is an active participant; otherwise a new request is created.
- **Sender**: the `From` address only. It is never resolved to a Gitea account for authorship or rights.
- **Removed participants**: a message from a removed address to the reply address is stored as a held message (desk event) that agents accept or discard; the address is not re-added.
- **New address on the reply address**: added as CC participant if the cap allows, with a desk event; otherwise the message is still appended and the event says the sender was not added.
- **Closed request**: a participant's message reopens it as the desk identity and counts as "reopened by customer".
- **Rationale**: One ordered list of drop rules is testable as a table. Deduplication by `Message-ID` is needed for the forwarding set-up the admin guide prescribes.

### R7. Customer text is inert (FR-015)

- **Decision**:
  - Saving: content whose poster is the desk identity creates no cross-references (`createCrossReferences` returns early) and resolves no mentions (`FindAndUpdateIssueMentions` returns early). This also holds when an agent later edits the title of a request.
  - Rendering: a new `markup.RenderOptions` switch makes `PostProcessDefault` skip the mention, issue-reference and commit-reference processors. It is used for customer-authored content in the agent view, the portal and mails.
  - Quick actions are parsed only in comments created by a signed-in agent or through an account-bound reply token (R9); the decision depends on how the comment was authenticated, never on its text or `From` header.
- **Rationale**: Two early returns keyed on the poster cover every save path, including future ones. Rendering needs the switch because "kept as plain text" excludes links to users and issues.
- **Alternatives considered**: Escaping `@` and `#` in stored text (changes what agents read and quote); `NewRenderContextSimpleDocument` (still links `@user`, `owner/repo#1` and issue URLs).

### R8. HTML mail and images (FR-011 to FR-013)

- **Decision**:
  - Conversion: a small converter on `golang.org/x/net/html` walks the HTML part and writes Markdown for an allow-list of elements (paragraphs, line breaks, emphasis, links with `http`, `https` or `mailto`, lists, quotes, code, headings, tables, images). Everything else contributes only its text. Plain-text parts keep using `extractReply`.
  - Inline images (`cid:` parts and `data:` URIs) are stored as attachments of the message and referenced by attachment link.
  - Remote images, when the desk allows it: at most 20 per message, 5 MiB each, 10 s each (operator settings), five at a time, the whole step bounded by four times the per-download timeout so that the acknowledgment stays within SC-001.
  - HTTP client: `http`/`https` only, at most three redirects, no cookies, fixed user agent, transport from a new egress policy that applies the instance's mode, allow and block lists and additionally refuses every non-public address even if the allow list names it. Each hop is also pre-checked with `CheckHostIPs`, which keeps the rule in force when a proxy is configured.
  - Validation: the body is read through a size limit and must decode as PNG, JPEG, GIF or WebP by `image.DecodeConfig`; the stored file name gets the extension of the detected format. The declared content type is ignored. SVG is not accepted.
  - Failure of any kind: the image becomes the text marker "image unavailable" followed by the original address as code text. No part of the response and no reason is stored, shown or logged; the debug log counts stored and unavailable images.
  - Serving: unchanged `httplib.ServeUserContentByFile` (sandbox CSP, `nosniff`, HTML as `text/plain`); the portal additionally sends everything that is not one of the four raster formats as a download.
- **Rationale**: The converter emits only what the allow-list names, which is what a security review wants to read, and adds no dependency (AGENTS.md and the backend guide discourage `go.mod` changes that are not essential). A "public only" rule is stricter than the generic policy because operators list internal hosts there for webhooks.
- **Alternatives considered**: An HTML-to-Markdown library (new dependency, broader output than needed); keeping sanitised HTML inside the Markdown body (fragile block parsing, harder to keep inert); the existing HTML-to-text conversion of enmime (loses formatting and image positions); `egress.NewSecurityPolicy` as is (would reach allow-listed internal hosts); fetching images in a background queue after the request exists (the body would change after agents were notified).

### R9. Agent comments, quick actions and reply by email (FR-026 to FR-029)

- **Decision**: One service function creates an agent's comment on a request with an explicit kind (public reply or internal note). It removes quick-action lines from the stored text, saves the comment if text or attachments remain, then runs the actions with the agent as doer through the existing services, each under the check the web interface applies. Quick-action lines are recognised only at the start of a line outside code blocks: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`. Unknown or refused actions are reported to the agent and change nothing.
  - Web: the composer has two separate submit buttons, "Reply to customer" and "Add internal note"; there is no default kind.
  - API: the existing comment endpoint accepts `internal`; on a request it defaults to `true`.
  - Mail: the existing account-bound reply handler creates a note when the referenced comment is a note, otherwise a public reply.
- **Rationale**: Stripping at save time means no later surface (mail, quote, portal, webhook) has to remember to strip. The API default is the safe direction: an unintended note is visible to colleagues, an unintended public reply reaches the customer.
- **Alternatives considered**: Keeping the lines in the stored comment and stripping on output (fail-open); a generic quick-action framework for all issues (out of scope).

### R10. Mail to customers (FR-005, FR-016, FR-018, FR-034, FR-045, FR-049)

- **Decision**: A desk notifier reacts to events on requests: a public comment by a Gitea user sends the reply mail; a status change by a Gitea user sends the closed or reopened mail. Intake sends the acknowledgment. All use new templates under `templates/mail/desk/`.
  - From: display name is the repository's full name, address is the instance sender. Reply-To is the request's reply address. `Auto-Submitted: auto-generated` on every desk mail.
  - `Message-ID` is `<desk/{issue id}/{comment id}/{unix ms}@{domain}>`; `In-Reply-To` and `References` name the customer's last message and our first one, so threads hold in mail clients and survive renames.
  - The reply mail shows the agent's display name, never the agent's address, and quotes the previous `CommentTypeComment` of the thread (or the request body).
  - The acknowledgment is the desk's plain text with the placeholders `%{request_number}`, `%{desk_name}` and `%{portal_url}` replaced by string substitution. Unknown placeholders stay as written. It contains no request content, and its subject is fixed text with the request number instead of the sender's subject, which would otherwise be delivered to the `Cc` addresses of a forged message.
  - Attachment links in mails point to the portal, which asks for sign-in. No mail contains a link that signs in, except the sign-in mail the recipient asked for.
- **Rationale**: Hooking the notifier means a public comment or status change reaches customers whichever path created it. String substitution cannot execute template logic.
- **Alternatives considered**: Go templates for the acknowledgment (arbitrary logic, FR-005); attaching files to mails (size handling and a second delivery path; the portal already serves them) — see [Decisions to confirm](#decisions-to-confirm).

### R11. Rate limits (FR-017, FR-041)

- **Decision**: Fixed one-hour windows counted in the cache under `modules/globallock`, keyed by scope and a hash of the subject: sender address and desk for intake, origin address for the web form, address and origin for sign-in links. Limits are operator settings. Exceeding a limit drops mail silently and answers the web form with a generic "try again later"; the sign-in page keeps showing its usual confirmation.
- **Rationale**: Follows the existing precedent (cache key with TTL), works across several Gitea processes when the cache and lock are shared, needs no table and no dependency.
- **Alternatives considered**: `golang.org/x/time/rate` (per process, and a direct dependency); counting rows in the desk tables (cannot count attempts that create no row, such as link requests for unknown addresses).

### R12. Portal and My requests (FR-041 to FR-047)

- **Decision**:
  - Routes live under `/-/desk`, outside any repository context, so they work for private desk repositories, need no reserved user name and are not subject to `REQUIRE_SIGNIN_VIEW`.
  - Sign-in link: 32 random bytes, stored as SHA-256 in `desk_portal_token` with purpose, expiry (7 days, operator setting) and a `used` timestamp. Opening the link shows a page with a button; only the POST consumes the token with a conditional update, so link scanners do not use it up. Expired rows are deleted when new links are created.
  - A link is mailed only when the address is an active participant of at least one request; the page answer is the same either way.
  - Portal session: the address and an expiry (24 hours) in the web session after regenerating the session ID. It is not a user session; `ctx.Doer` stays empty.
  - The pages under `/-/desk/requests` serve both audiences: the viewer's addresses are the portal session address plus the proven addresses of the signed-in account. The navigation bar shows "My requests" to signed-in users when the feature is on.
  - Proven address: new table `desk_verified_email`. A row is written when the user confirms an address through a desk link (purpose "verify") and when an address is confirmed through Gitea's own activation links. An address counts only while it is also an activated address of the same account.
  - Account link (FR-010): derived by joining participant addresses with proven addresses when shown; nothing is stored on the request.
  - Portal content: request body and `CommentTypeComment` entries, their attachments, the reply form. Attachment links inside rendered text are rewritten to the portal's attachment route, which checks that the file belongs to a public message of a request the viewer is part of. Request IDs that are unknown and requests the viewer is not part of give the same "not found".
- **Rationale**: One set of pages guarantees that My requests shows exactly what the portal shows. Session keys follow the two-factor precedent and cannot be mistaken for a sign-in. A dedicated proof table is the only way to tell a confirmed address from one that was merely marked active.
- **Alternatives considered**: A separate cookie and session table (more code for the same guarantees); `/requests` at the root (needs a reserved name and breaks an existing user of that name); trusting `is_activated` (rejected in the specification, decision 10).

### R13. Escalation (FR-036 to FR-040)

- **Decision**:
  - Targets: table `desk_escalation_target`; adding one requires the doer to administer the target and the target to have the desk repository's owner. The desk configuration has "all repositories of the owner", which only an organization owner (or the owning user) can set. Both are checked again at escalation time. A transfer of the desk repository removes the list and the switch.
  - Escalating: authorised against the list, then the desk identity creates the issue with the agent's title, summary and the request's labels (matched by name, created with the same colour when missing). No participant data and no attachments are copied. A `desk_escalation` row links both issues.
  - On the request: a sidebar section lists escalations with reference, title and state, or "no longer available" when the issue is gone.
  - On the escalated issue: a banner says it is linked to a desk request and that its comments are shared with that desk's agents. The banner links to `/{owner}/{repo}/issues/{index}/desk-request`, which redirects agents to the request and tells everybody else that it is a desk request they cannot open. The issue text itself contains only the agent's summary.
  - Mirror: the desk notifier turns new comments and status changes on an escalated issue into internal notes on the request, authored by the desk identity and naming the engineer through the comment's reference fields.
  - Refusals use one message for "not a target", "does not exist" and "not visible".
- **Rationale**: The identity holds no access; the list is the access. An opaque link keeps the desk repository's request out of text that engineers and integrations of the target repository can read.
- **Alternatives considered**: Owners-team bot and "any repository of the owner" (rejected in the specification, decision 7); writing the back-link into the issue body (shows a request URL to everyone who can read the target, and to its webhooks).
- **Limits of this release**: edits and deletions of an engineer's comment are not propagated to the note; attachments of engineers' comments are not copied.

### R14. Webhooks and API (FR-051, FR-052)

- **Decision**:
  - New event `desk_request` with actions `created`, `replied` and `escalated` and its own payload.
  - Two new fields in the webhook's stored event selection: "include desk requests" and "include internal notes". Without the first, a webhook receives nothing about requests, neither the new event nor the existing issue and comment events, also when it is set to send everything. Internal notes need the second and carry `"internal": true`. Only repository webhooks of the desk repository can be opted in; organization, user and system webhooks never receive request content.
  - API under `/repos/{owner}/{repo}/desk` for configuration, escalation targets, requests, participants and escalation, with the `issue` token scope for request operations and `repository` for configuration. The existing issue endpoints apply the per-issue rule, so agents with issue access can keep using them on requests.
- **Rationale**: The selection is already JSON, so the opt-in needs no migration. Reusing token scopes avoids a new scope category for one feature.
- **Alternatives considered**: Delivering through the existing events only (a desk admin could not tell requests and issues apart in a channel); a new token scope category.

### R15. Queue and counters (FR-025, FR-053)

- **Decision**: `desk_request` carries who wrote the latest public message and when, the time of the first agent reply and the number of customer reopenings; they are updated where public messages and reopenings are created. The queue is the issue list restricted to requests with the filters unassigned, assigned to me, waiting on customer and escalated, plus the usual label, milestone, project, assignee and keyword filters. The counters are computed from `desk_request` and `desk_escalation`; the median is read with an ordered query at the middle offset.
- **Rationale**: "Waiting on customer" and the median would otherwise need a scan of all comments per request.

### R16. Settings and operator switch (FR-001, FR-012, FR-017, FR-042)

- **Decision**: New section `[service_desk]` in `modules/setting`, documented in `custom/conf/app.example.ini`: `ENABLED` (default `false`), the three image limits, the link lifetime and the five rate limits. When `ENABLED` is `false` the unit counts as globally disabled, which hides the tab and settings, closes the routes and makes intake drop mail. Email intake additionally needs `[email.incoming] ENABLED`; the web form and the portal need only the mailer.
- **Rationale**: Reusing the "globally disabled unit" mechanism switches off every permission check at once.

## Decisions to confirm

These were decided without a human because nobody was available. None blocks the plan; each can be changed with limited rework.

1. **The specification's own list** "Decisions that differ from the PRD" asks for confirmation by the PM and engineering lead before planning is finalised. The plan implements the specification as written.
2. **Target release**: the specification names Gitea 1.27; this checkout's migration series is `v29` (latest 369). The plan targets the current development branch.
3. **Requests are not shown in the Issues list, milestone pages or project boards, also not to agents** (R2). FR-030 is met through the Desk queue's filters.
4. **Pinning, dependencies, time tracking and locking are unavailable on requests** (R2).
5. **API comments on a request default to internal** (R9).
6. **Sign-in links are mailed only to addresses that are participants** (R12), which reads acceptance scenario 6.1 as "never to another address".
7. **Files of agent replies are linked to the portal instead of attached to the mail** (R10).
8. **Edits and deletions of engineers' comments and their attachments are not mirrored** (R13).
9. **The desk's name in mails is the repository's full name** (`owner/name`), as the specification excludes a display-name override.
10. **A reply to the notification of a new request is a public reply** (FR-029 as written); agents who want to discuss internally reply to a note or use the web interface.
11. **Admin guide**: the user documentation lives in the separate documentation repository; the guide and the configuration cheat-sheet entries are delivered as the companion change that `docs/development.md` requires.
