# Research: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (Go module `gitea.dev`) and from GitLab's Service Desk documentation. Nobody was available to answer questions, so every choice below was made here. The ones that change behavior a stakeholder may care about are collected under [Decisions needing sign-off](#decisions-needing-sign-off).

## Prior art

- **GitLab Service Desk** (docs.gitlab.com, `user/project/service_desk/using_service_desk`): tickets are confidential issues "only visible to project members"; customer messages "are shown as coming from the special Support Bot user"; external participants "receive Service Desk emails for any public comment on the ticket and can reply to these emails". This matches the spec's bot authorship (FR-003), restricted visibility (FR-025) and public/internal split (FR-020).
- **GitHub** has no service desk; nothing to align with. The new API follows the repository's GitHub-style conventions (`docs/guidelines-backend.md`).

## What the codebase provides

| Area | Finding | Location |
|---|---|---|
| Incoming mail | One IMAP mailbox; a token is cut out of `To`/`Delivered-To` using `REPLY_TO_ADDRESS` (`prefix%{token}suffix`); the token is base32 (A–Z, 2–7) and carries user ID + HMAC with the user's secret | `services/mailer/incoming/incoming.go`, `services/mailer/token/token.go`, `modules/setting/incoming_email.go` |
| Automatic replies | Only `Auto-Submitted`, `X-Autoreply`, `X-Autorespond` are checked | `incoming.go` `isAutomaticReply` |
| Mail parsing | `enmime` gives text, HTML, inlines and attachments; only text is used today | `incoming.go` `getContentFromMailReader` |
| Outbound mail | One message per recipient, `Message-ID` is `<owner/repo/issues/N/comment/ID@domain>` (predictable), per-user reply token in `Reply-To` | `services/mailer/mail_issue_common.go` |
| Units and team permissions | Units are an enum with per-unit team access; collaborators get their repo mode on every unit; public repos give read on every unit | `models/unit/unit.go`, `models/perm/access/repo_permission.go` |
| Per-unit config | JSON in `repo_unit.config`, one struct per unit type | `models/repo/repo_unit.go` |
| System users | Negative IDs, no DB row, `UserTypeBot`; `GetDoerPermissionUser` rejects all but Actions and deploy-key users | `models/user/user_system.go` |
| Issue visibility | **No per-issue check exists.** Every check is repo/unit level and there is no single choke point: `GetIssueByIndex` (17 call sites), `GetIssueByID` (28), `GetCommentByID` (12), plus list queries through `applyConditions` | `models/issues/issue.go`, `issue_search.go` |
| Comment types | Enum up to 38; the comments API, the indexer and mail only handle `CommentTypeComment` | `models/issues/comment.go`, `routers/api/v1/repo/issue_comment.go`, `modules/indexer/issues/util.go` |
| Outbound requests | `modules/egress` policy: dial-time address check (covers redirects and DNS rebinding), classes public / restricted / reserved; restricted targets pass when an allow entry names them | `modules/egress/policy/policy.go` |
| Content sniffing | `typesniffer.DetectContentType(...).IsImage()` / `IsSvgImage()` | `modules/typesniffer` |
| File serving | Attachments are served with `nosniff` and a sandbox CSP | `modules/httplib/serve.go` |
| Email addresses | `email_address.is_activated` is set to `!RegisterEmailConfirm` for added addresses and to `user.IsActive` at registration, so it is not proof of control | `services/user/email.go`, `models/user/user.go` |
| Audit | `audit.Record(ctx, action, scope, key, value…)`, actions registered with `define(id, template)`; issue create/delete events include the title | `services/audit`, `models/audit/action.go` |
| Webhooks | Event selection is JSON in `webhook.events`; every hook type implements `payloadConvertor` | `modules/webhook`, `services/webhook/payloader.go` |
| Rate limiting | None exists. The cache offers only `Get`/`Put` with TTL | `modules/cache` |
| Captcha | `context.VerifyCaptcha` with the instance's captcha type | `services/context/captcha.go` |
| HTML to text | `html2text` (plain text only); no HTML-to-Markdown library; `golang.org/x/net` is already a dependency | `go.mod` |
| Migrations | `modelmigration/`, latest is 369 in `v29` | `modelmigration/migrations.go` |
| Non-user routes | Mounted under `/-/…` so they cannot collide with user names | `routers/web/web.go` |

## Decisions

### D1. A request is an issue row with a flag; desk data lives in side tables

- **Decision**: Add `issue.is_desk_request`. Reporter, participants, per-message sender and the reply secret live in new `desk_*` tables ([data-model.md](data-model.md)).
- **Rationale**: G2 requires labels, milestones, projects, assignees and search to work unchanged, which they do on an issue row. The flag on `issue` lets every list query exclude requests without a join.
- **Alternatives**: A separate request table with its own comments (loses G2). A reserved label (anyone with label rights could expose or hide a request).

### D2. Visibility fails closed

There is no choke point to hook, so enforcement is layered so that code which is *not* touched hides requests rather than shows them.

- **Lists**: `IssuesOptions` and the indexer `SearchOptions` get a desk mode whose zero value excludes requests. Every existing caller (repository list, dashboards, global search, subscriptions page, milestone pages, org projects, suggestions) therefore stops returning requests without being edited. Only the desk queue asks for requests, and repository project boards include them for agents.
- **Single issue by index**: the four router helpers (`GetActionIssue`, `getActionIssues`, `prepareIssueViewLoad`, API `getRepoIssueByIndexForDoer`) and `getRepoIssueComment`/`getIssueCommentSafe` call one function, `issue_service.CheckIssueVisible`. On the web, a request is reachable only inside the `/desk` route group, which requires agent rights; elsewhere it answers like a missing issue, and an agent opening `/issues/N` is redirected to `/desk/N`. In the API, existing issue endpoints serve a request to agents and answer 404 to everyone else.
- **By ID and direct loads**: the remaining direct call sites found in the inventory (dependencies, pins, project card moves, content history, reactions, comment endpoints using `GetCommentWithRepoID`, issue info popup, mention list, deadline) call the same function.
- **Fan-out**: each notifier decides explicitly (D10).
- **Internal notes** are separate comment types (D3), so code that handles only `CommentTypeComment` never sees them.
- **Rationale**: FR-025 lists surfaces that span ~60 handlers; an allow-list of surfaces is the only way a missed handler is safe.
- **Alternatives**: Filtering in `GetIssueByID`/`GetIssueByIndex` (services such as mail, indexer and mirroring need unrestricted loads). A check in each handler only (a missed handler leaks).

Features switched off for requests in this release because they would otherwise need their own visibility rules: pinning, dependencies, time tracking and stopwatch, closing by commit message, and cross-reference comments created *from* request content.

Accepted residual: label and milestone issue counters include requests, so a count (never content) is visible to people who can read the Issues unit. Repository issue counters exclude requests.

### D3. Internal notes and desk events are new comment types

- **Decision**: `CommentTypeDeskInternalNote` (39) and `CommentTypeDeskEvent` (40). Public messages stay `CommentTypeComment`. A note's type is never changed after posting (FR-020).
- **Rationale**: The comments API (`Type: CommentTypeComment`), the issue indexer and the mail composer enumerate types, so unknown types are invisible there by default. A boolean on `comment` would be shown wherever it is forgotten.
- **Alternatives**: `comment.is_internal` flag (fail-open).
- **Consequence**: Internal notes are not keyword-searchable in this release.

### D4. Agents are users with write on the new Service Desk unit or on Issues

- **Decision**: New unit `TypeServiceDesk` (11), not in any default unit list. Enabling the desk is enabling this unit on the repository; its settings are the unit's JSON config. `IsDeskAgent = CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)`. Inside the `/desk` route group the request's permission is raised to Issues write, and the loaders in that group return only requests, so the existing issue handlers can be mounted there unchanged for agents who hold nothing but the desk unit.
- **Agent teams** use the existing team-unit model: a team is an agent team of a desk when it is attached to the repository and has write on the Service Desk unit. The desk settings page lists these teams and lets a repository admin attach or detach a team (existing collaboration rules, `CanDoerManageOrgRepoCollaboratorTeam`); unit rights of a team are edited in the organization's team settings.
- **Rationale**: US2.7 and FR-048 are phrased in units and teams; a second, desk-specific membership table would create two permission systems. Read on the unit carries no rights, because public repositories give everyone read on every unit.
- **Alternatives**: `desk_agent_team` table per desk (parallel permission model).
- **Note**: instance administrators and repository owners are agents of every desk they administer, as with every other unit.

### D5. Desk bot is a system user without permissions

- **Decision**: `DeskUserID = -6`, name `gitea-desk`, registered with the other system users. It has no database row, so it cannot sign in, join a team or hold a permission (FR-034); `GetDoerPermissionUser` already refuses such IDs. Escalation is a service function that checks `desk_escalation_target` and then calls the issue service directly.
- **Alternatives**: A real bot account per organization (needs standing permissions; PRD decision 10 rejects it).

### D6. Address formats

`REPLY_TO_ADDRESS` stays the single template. Existing tokens are base32 and cannot contain `-` or the digits 0, 1, 8, 9, so tokens with a `desk-` or `deskreq-` prefix can never be mistaken for them, and they are checked first (FR-001).

- **Desk address token**: `desk-<repoID>-<slug>`. The repository ID is authoritative; the slug (lower-cased `owner-repo`, limited to `[a-z0-9._-]`, cut to 30 characters) is for humans and ignored on receipt. It identifies one desk whatever the names contain, the address shown in settings follows renames, and addresses handed out before a rename keep working.
- **Request reply token**: `deskreq-<secret>`, where the secret is 32 random base32 characters (160 bits) stored on the request. It contains neither desk name nor number (FR-014) and is the same for all participants, so it survives forwarding and pasting.
- **Recipient lookup**: `Delivered-To` and `X-Original-To` are searched as well as `To` and `Cc`, because the documented setup forwards a `support@` address to the desk address and forwarding keeps the original `To`.
- **Threading at the desk address**: `In-Reply-To`/`References` are matched against the desk's outbound `Message-ID` pattern and against stored inbound IDs, and honored only when the sender is an active participant of that request (FR-016). Reply secrets never appear in `Message-ID` or `References`.
- **Removed participants**: kept as a `removed` row so mail from that address to the reply address is dropped instead of re-adding them. Agents can also reset a request's reply address, which generates a new secret.
- **Alternatives**: HMAC-derived reply tokens (nothing stored, but rotating `SECRET_KEY` breaks every thread and one request cannot be reset alone). `desk-<owner>-<repo>` (ambiguous, spec decision 4).

### D7. Intake pipeline

1. Drop automatic and bulk mail: existing checks plus `Precedence: bulk|list|junk`, `List-Id`, `X-Auto-Response-Suppress`, empty `Return-Path`, `multipart/report`, and `mailer-daemon`/`postmaster` senders (FR-011).
2. Resolve the desk or request from the token; stop silently when Service Desk or the desk is off (US1.6).
3. Skip a message whose `Message-ID` was already stored for this desk (IMAP redelivery after a failed run).
4. Rate limits (D12).
5. Body: `text/plain` when present, otherwise HTML converted by a small converter on `golang.org/x/net/html` that emits Markdown for paragraphs, line breaks, headings, lists, links, emphasis, code and block quotes, and plain text for everything else. Quoted reply text is stripped for replies with the existing `extractReply`.
6. Inline (`cid:`) images are stored as attachments when their content sniffs as PNG, JPEG, GIF or WebP, and the body points at the stored copy. Remote images become plain links and, when the desk allows it, are queued for download (D8).
7. Create the request or public message as the desk bot through `issue_service`, then the participant, message and (for new requests) request rows in the same transaction.
8. Attachments go through `attachment_service.UploadAttachmentForIssue`; skipped files are recorded as a desk event agents can see (US1.3).

The form calls the same function with the same structure (FR-042).

- **Alternatives for HTML**: adding `html-to-markdown` (new dependency for a narrow need); storing sanitized HTML in the Markdown body (fragile inside Markdown blocks).

### D8. Remote images

- **Decision**: A unique queue `desk_remote_image` downloads each reference with a client built on a new `egress.NewServiceDeskPolicy()`: the instance's `[security]` egress mode and allow list apply, and a new policy option `WithPublicOnly()` refuses restricted and reserved address classes even when an allow entry names them. The check runs at dial time, so it covers every redirect and DNS rebinding (FR-008). Only `http`/`https`, at most 3 redirects, 10 s timeout, body read through a limit of the configured size plus one byte.
- A download is stored only when the first bytes sniff as PNG, JPEG, GIF or WebP; the stored name and type come from the sniffed type, never from the response (FR-009). On success the link in the body is replaced by the stored image. On any failure the link stays and the row keeps a reason code from a fixed set (`refused`, `failed`, `too_large`, `not_image`); nothing else from the response is stored or logged.
- **Rendering**: request bodies and messages are rendered with a new render option that turns any image or media element whose source is not a stored attachment into a link. This also covers Markdown image syntax typed into a plain-text mail, the form or the portal, so opening a request never loads third-party content (US1.4).
- **Proxy caveat**: when the instance sends outbound requests through `[proxy]`, the proxy resolves the name and only the host name can be screened; IP-literal hosts are refused in that case.
- **Alternatives**: `NewSecurityPolicy` as is (an administrator's allow entry for an internal webhook target would also open it to image references chosen by anonymous senders).

### D9. Portal, sign-in links and My requests

- **Routes** under `/-/desk` (cannot collide with a user name).
- **Sign-in link**: 32 random bytes; only the SHA-256 is stored (FR-037). The link is `…/-/desk/signin#<token>`: the token is in the URL fragment, so it never reaches access logs, and opening the link sends nothing to the server. The page's **Continue** button posts the token, which is the confirm step and the single use; mail scanners that fetch the link consume nothing.
- **Entry page**: always the same confirmation. A link is mailed only when the address is an active participant somewhere and the per-address limit allows it.
- **Session**: the address and an expiry are stored in the existing session store under their own keys, separate from account sign-in; checked on every portal request.
- **Customer view**: one implementation serves the portal (identity = one address) and **My requests** (identity = the account's verified addresses). It selects the request body and `CommentTypeComment` rows only, and attachments linked to those; anything else is indistinguishable from missing (FR-036, FR-038). Attachments are served through a portal route that repeats the participant check; attachment links in rendered bodies are rewritten to that route.
- **Replies** from the portal are authored by the desk bot with the participant recorded; replies from **My requests** are authored by the signed-in account (FR-040). Neither runs quick actions.
- **Unsubscribe**: every customer mail carries a link and `List-Unsubscribe` header with a token derived by HMAC from the request's reply secret and the participant ID; a `GET` shows a confirm page and a `POST` sets the participant to `unsubscribed` (FR-018).

### D10. What each notifier does for a request

| Notifier | Behavior |
|---|---|
| Desk (new) | Sends acknowledgement, public-reply, close and reopen mail to active participants; mirrors comments and state of escalated issues; fires `desk_request` webhooks; updates counters |
| Mail, UI notifications | Recipients are filtered to current agents at send time; the notification list hides request rows from users who are no longer agents (FR-028) |
| Mentions | Resolved only to agents |
| Webhooks | Delivered only to hooks with desk data switched on (D11) |
| Actions | Never triggered: workflow logs are readable by people who are not agents |
| Activity feed | No rows are written, so dashboards, RSS and heatmaps cannot expose requests |
| Indexer | Indexed with the desk flag; excluded unless the search asks for requests |
| Audit | `issue:create`/`issue:delete` are recorded without the title |
| Project workflows | Unchanged |

Agents are notified through repository watching and issue watching as today (FR-046).

### D11. Webhooks

- **Decision**: `HookEvent` (the JSON in `webhook.events`) gets `desk_data` (default false) and the `desk_request` event. No migration. For a request, `issues`, `issue_comment` and `desk_request` deliveries go only to hooks with `desk_data` set — including hooks set to "send everything" — and the flag is editable wherever the hook itself is (repository admin, organization owner, instance admin). Payloads carry `is_desk_request` and, for messages, `internal` (FR-051). Each chat payload convertor gets a `DeskRequest` method.

### D12. Limits

No rate-limit infrastructure exists. Address-based limits count rows that are stored anyway; client-based limits use a fixed-window counter in the instance cache (`modules/cache`), which is approximate across restarts and sufficient here.

| Limit | Default | Source |
|---|---|---|
| CC participants added per message | 10 | setting |
| New requests per sender address per desk | 10 / hour | setting |
| New requests per desk | 300 / hour | setting |
| Form submissions per client | 5 / hour | constant |
| Sign-in links per address | 3 / hour | constant |
| Sign-in link requests per client | 10 / hour | constant |
| Portal replies per identity | 20 / hour | constant |
| Remote images per message / size | 20 / 5 MiB | setting |

Mail over a limit is dropped and logged with desk and sender only.

### D13. Verified addresses

- **Decision**: New column `email_address.is_verified`, false for all existing rows. It is set when the holder confirms an address through the mailed activation code, when an administrator sets the address, when it comes from an authentication source, and when a signed-in user completes a portal sign-in link for one of their own addresses. Account settings offer **Verify** for unverified addresses using the existing activation mail. The account link of a participant is computed at read time by joining on verified addresses, so it cannot go stale when an address is removed.
- **Rationale**: `is_activated` cannot distinguish proven from claimed addresses (FR-041), and past configuration is unknown, so no existing row can be trusted.
- **Alternatives**: Trust `is_activated` when `REGISTER_EMAIL_CONFIRM` is on today (the setting may have been off when the address was added).

### D14. Escalation and mirroring

- **Targets**: `desk_escalation_target` rows, added only by a desk admin who administers the target, same owner only (FR-029). A transfer of either repository to another owner removes the target.
- **Escalate**: checks the target row, creates the issue as the desk bot with title, the agent's summary, a back-link line and the request's labels (created in the target when missing). No attachments, no participant data (FR-027, FR-030). Unknown, unavailable and unreadable targets all produce the same error (FR-031).
- **Banner**: the escalated issue shows a banner driven by the `desk_escalation` row, not by editable body text (FR-033). The back-link leads to the desk URL, which answers like a missing page for non-agents (US4.5).
- **Mirroring**: a notifier copies each new plain comment on an escalated issue to the request as an internal note authored by the desk bot, with the engineer and source comment in the note's metadata; close and reopen add a desk event (FR-032). Edits and deletions of the source comment are not propagated.
- **Ending**: removing the target, deleting the escalated issue or deleting its repository marks the escalation `ended`.

### D15. Quick actions

- **Decision**: A parser in `services/desk` recognises the five commands on their own line. It runs at exactly three entry points — the desk web comment handler, the desk API message endpoint and the incoming-mail `ReplyHandler` (per-user token) — after the doer was verified as an agent. Executed lines are removed from the saved text; a comment that consists only of commands creates no comment. Results are returned as a flash message, an API field, or a desk event for mail. Nothing else in the system parses commands, so bot-authored, customer, portal, form and mirrored content can never trigger one (FR-023).
- An agent's mail reply to a notification about an internal note is stored as an internal note; otherwise as a public reply (US3.7). Mail to a request's reply address is always a customer message, whoever the sender claims to be (US3.6).

### D16. Configuration and documentation

- New `[service_desk]` section in `modules/setting/service_desk.go` and `custom/conf/app.example.ini` ([contracts/config.md](contracts/config.md)). With `ENABLED = false` the unit is globally disabled, which hides the tab and settings and makes every desk route, form, portal and API answer as missing; the incoming handler drops desk mail.
- Per-desk **support addresses** (the public addresses forwarded to the desk) are part of the desk config and are never added as participants, otherwise the forwarded `To` address would join every request.
- Guide `docs/service-desk.md` ("Setting up Service Desk", FR-056). The configuration cheat sheet needs the companion change in the documentation repository described in `docs/development.md`.

### D17. Counters

Created-by-source, escalated and customer-reopened counts are `COUNT` queries; first response time is stored per request and the median is read with an ordered offset query. They are shown on the desk settings page and returned with the desk configuration in the API. No Prometheus series: a per-repository label would be unbounded.

A customer message on a closed request reopens it (as the desk bot) and counts as a customer reopen.

## Decisions needing sign-off

The spec's 15 departures from the PRD still await confirmation by Ilse Varga and Tomás Brandt; this plan follows the spec. In addition, planning decided the following without input:

1. Agent teams use existing team units rather than a per-desk team list (D4).
2. Existing email addresses start unverified; holders verify once to see **My requests** (D13).
3. Actions workflows and activity feeds never see requests (D10).
4. Pinning, dependencies, time tracking and closing by commit are unavailable on requests; requests appear in the Desk tab and repository project boards, not in the Issues list or dashboards, even for agents (D2).
5. Label and milestone counters include requests (D2).
6. Internal notes are not keyword-searchable (D3).
7. Edits and deletions of an engineer's comment are not propagated to its mirrored note (D14).
8. A customer reply reopens a closed request (D17).
9. Per-desk support addresses are a new desk setting (D16).
10. Rate-limit defaults (D12).
