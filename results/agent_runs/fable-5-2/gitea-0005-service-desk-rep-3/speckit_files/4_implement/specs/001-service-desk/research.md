# Research: Service Desk

Phase 0 output for [plan.md](plan.md). Nobody was available for questions, so every open point was decided here. Each entry states what was verified in this repository (paths are given so it can be re-checked) and what was chosen.

## 0. Inputs and standing decisions

- **Constitution**: `.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The repository's `AGENTS.md` and `docs/guidelines-*.md`, `docs/development.md`, `docs/testing.md` are used as the binding rules instead.
- **Spec confirmation**: the spec lists nine departures from the PRD that "should be confirmed with the PM and engineering lead before planning". No confirmation could be obtained. **Decision**: plan against the spec as written — all nine remove ways of breaking G3–G5 and none removes a user outcome. They remain flagged for review in the plan's open items.
- **Prior art** (required by `AGENTS.md`): GitHub has no equivalent feature. GitLab Service Desk was read at docs.gitlab.com (`user/project/service_desk/`, `…/configure/`, `…/using_service_desk/`). Relevant points: the project address is the instance's `incoming+%{key}@…` pattern with a project key; tickets are confidential, always so in public projects; tickets are authored by a "Support Bot" and comments show the sender's address; replies use an address with a 32-character reply key; external participants interact only by email and get only public comments; reopening on an external reply is an option; the docs describe no sender verification (they warn that strict DKIM breaks forwarding) and recommend Akismet against spam. This plan follows the same shape (pattern-derived address, bot author, reply key, confidential by default) and is deliberately stricter on sender identity and participant joining, as the spec requires.

## 1. How a desk and its settings are stored

- **Verified**: repository features are units (`models/unit/unit.go`), enabled per repository by a `repo_unit` row whose `config` column holds a typed JSON struct (`models/repo/repo_unit.go`, e.g. `IssuesConfig`). Team permissions are per unit type (`team_unit`), and the team form iterates `AllRepoUnitTypes` (`routers/web/org/teams.go:330`). Units are switched off instance-wide through `DisabledRepoUnitsSet`; Actions does this from its own `ENABLED` key (`modules/setting/repository.go:350`).
- **Decision**: add unit `TypeServiceDesk`. A desk exists when the repository has that unit; its settings are a `ServiceDeskConfig` in `repo_unit.config`; `[service_desk] ENABLED = false` adds the unit to the globally disabled list.
- **Rationale**: FR-028 demands a repository permission that teams can hold on its own; a unit is how this codebase expresses that, and it gives the instance switch, the team UI and the permission maths for free. No separate "desk" table means one source of truth for "enabled".
- **Alternatives**: a `desk` table plus a unit (two things to keep in sync); a `desk` table with its own agent list (would not be "a repository permission", and duplicates team access).
- **Consequence handled**: unit rows are replaced when settings are saved, so the handler must carry `EscalationAllowed` over, and repository transfer must reset it.

## 2. Who is an agent

- **Verified**: `access_model.Permission.CanWrite(unit)` includes admin/owner override and team unit modes; public (anonymous/everyone) access can only ever grant *read* on Issues (`routers/web/repo/setting/public_access.go`), and anonymous or signed-in strangers on a public repository get read on every unit (`GetIndividualUserRepoPermission`).
- **Decision**: agent = repository has the desk unit and the doer can **write** `TypeServiceDesk` or `TypeIssues`. Desk admin = repository admin. The Service Desk unit is not offered in public-access settings.
- **Agent teams (FR-046, US9-3)**: "choosing agent teams" in desk settings manages which teams *that have Service Desk write* are assigned to the repository, through the existing `repo_service.TeamAddRepository` / `RemoveRepositoryFromTeam` and the existing rule for who may do so (`CanDoerManageOrgRepoCollaboratorTeam`). The page lists only teams with that unit permission and links to organization team settings to create one. A team set to "all repositories" is an agent team of every desk of the organization; the page says so.
- **Alternatives**: a per-desk team list independent of repository assignment — rejected, it would create a second access path outside the permission system.

## 3. How requests stay invisible (FR-020) — the central design decision

- **Verified** (full inventory in the appendix): every existing check is at repository-unit level; nothing is per issue. Issues are loaded by many handlers directly (`GetIssueByIndex`, `GetIssuesByIDs`), listed through `IssuesOptions` / the issue indexer `SearchOptions`, and read by raw queries in a few places (`models/activities/repo_activity.go`, suggestions, pinned, posters, counters).
- **Decision**: three mechanisms, each default-deny.
  1. **Lists** — `issue.is_desk_request` column. `IssuesOptions` (and the indexer's `SearchOptions` and document) exclude requests unless the caller sets an explicit include after an agent check: `OnlyDeskRequests` for the queue, `DeskRequestRepoIDs` for surfaces that mix both (project boards, milestone issue lists). The zero value excludes. Raw readers get the same condition added explicitly.
  2. **Single issue** — `access_model.Permission.ForIssue(isDeskRequest)` returns the permission that applies to *one* issue: unchanged for ordinary issues; for a request, Issues-unit access becomes the doer's agent access (write) or none. A route middleware on every web and API route carrying an issue `{index}` or comment `{id}` loads the flag, replaces the request-scoped permission with the projected one and answers `404` to non-agents. Non-HTTP paths that check per recipient or per reference (notification and mail recipients, incoming reply handler, cross-reference filter, issue-title rendering in markup, notification read side) call the same method.
  3. **Side effects** — requests write no activity-feed rows; repository, milestone and label counters do not count them; notifications and mails go only to recipients who pass (2); attachments are served through (2) with the attachment's own issue.
- **Rationale**: there are too many call sites of the unit-level checks to rewrite them; projecting the agent's access onto the Issues unit for exactly one request lets the whole issue page and API work for agents — including teams holding *only* the Service Desk unit (G5) — while every unmodified path keeps failing closed for everyone else. A flag on `issue` is needed anyway for the indexer backends and for cheap exclusion in every list query.
- **Alternatives**: a separate `desk_request` content table and UI (breaks G2, "requests are issues"); filtering only in handlers (the inventory shows that would miss feeds, counters, suggestions, activity page and attachments); making the desk repository private (the spec requires public repositories to work).
- **Scope choices recorded**:
  - The repository **Issues list never shows requests**, for agents too; the Desk tab is their list (as in the PRD).
  - **Cross-repository lists** (user/organization dashboards, global search, `/repos/issues/search`) do not include requests in 1.27. Computing "repositories where I am an agent" inside those queries is a larger change; agents use the Desk tab and notifications. My requests is a separate query.
  - **Counters** exclude requests, so milestone progress and label counts do not reflect them. The alternative leaks their existence on public repositories.
  - **Dependencies and pinning are disabled on requests**: both show one issue's title on another issue or to all repository readers.
  - Issue numbers are shared with issues and pull requests, so a gap in numbering is observable; it does not distinguish a request from a deleted issue.
  - The audit notifier puts issue titles into audit metadata (`services/audit/notifier.go:89`); for requests the title is left out.

## 4. Internal notes (FR-022, FR-024)

- **Verified**: public comments are `CommentTypeComment`. API comment listings, mail composition, the indexer document and conversation counts select that type explicitly. But the notifier fan-out (`services/notify/notify.go`) and its webhook, Actions, UI-notification, feed and mail consumers do **not** filter by type on `CreateIssueComment` / `UpdateComment` / `DeleteComment`.
- **Decision**: a new comment type `CommentTypeDeskNote`. Notes are created, edited and deleted by `services/desk` without emitting the generic comment events, and the fan-out functions in `services/notify/notify.go` additionally drop any comment of this type. Agents are told about notes by a direct UI notification from `services/desk`. Everything customer-facing builds the conversation from an allow-list of types (comment, close, reopen).
- **Rationale**: a distinct type fails closed in every place that already selects comments; the single guard in the fan-out covers the places that do not. A boolean column on `comment` would fail open everywhere.
- **Alternatives**: `comment.is_internal` column (rejected above); storing notes outside `comment` (loses editing, attachments, reactions and timeline rendering).
- **Quoting (FR-044)**: the quoted "previous message" is selected from the public conversation, so a note can never be chosen.

## 5. Desk identity (FR-036)

- **Verified**: system users are virtual (`models/user/user_system.go`): negative ID, no row, cannot sign in; `GetDoerPermissionUser` refuses them as permission subjects except Actions and deploy keys. IDs -1 to -5 are taken. `gitea-actions` is in `reservedUsernames`.
- **Decision**: one instance-wide system user `gitea-service-desk` (ID -6), reserved name. It authors requests and comments from unconfirmed senders, escalated issues and mirrored notes. It holds **no** permissions; `services/desk` performs those writes itself after checking the desk's own rules (desk enabled; escalation allowed, same owner, target accepts issues).
- **Departure from the spec's entity list**: the spec describes the identity as "one per owner". A stored bot account per owner would need a row, a unique name, membership or collaborator grants in every escalation target, and cleanup — and grants are exactly what FR-036 wants minimised. A virtual identity cannot sign in, owns nothing and is a member of nothing, which satisfies FR-036 more strongly. Where the owner matters to a reader, the desk's `owner/repo` is shown next to the identity. Flagged for review.

## 6. Addresses and threading (FR-002, FR-003, FR-014–FR-016)

- **Verified**: `REPLY_TO_ADDRESS` must contain `%{token}` in the local part (`modules/setting/incoming_email.go`); existing tokens are unpadded base32 (`services/mailer/token`), expire after a year and are bound to an account's secret; the poller looks for the token in `To`, `Delivered-To` and `References` (`services/mailer/incoming/incoming.go`). User and repository names match `[A-Za-z0-9._-]` (`modules/validation/helpers.go`), so neither can contain `=`.
- **Decision**: `desk=<owner>=<repo>` (fallback `desk=<repo id>` beyond the 64-character local-part limit) and `req=<160-bit random token>`; see [contracts/email.md](contracts/email.md). Outgoing `Message-ID`s carry an HMAC keyed by the request's token, so a reference is verifiable without a lookup table and not derivable from owner, repository and number.
- **Rationale**: `=` is legal in a local part, absent from both name alphabets and from base32, so the three token families cannot collide and `a-b/c` cannot be confused with `a/b-c`. A stored random token lives as long as the request and works for people without accounts, which the existing account-bound, expiring token cannot.
- **Alternatives**: `-` separators as GitLab uses (ambiguous with hyphens in names without an ID suffix); `+` (works, but nests sub-addressing delimiters); reusing the existing token format with the desk identity as subject (expires; one shared secret for all requests).
- **Joining (FR-016)**: only the *sender* of a message that proves knowledge of the token or of a valid reference joins as CC. Addresses merely listed on a reply are not added, so a participant cannot subscribe third parties, and intake caps CC addresses (section 9).
- **Removed participants**: kept as a row with `removed = true`. Without the tombstone a removed address could rejoin by replying, since it still holds the reply address — contradicting US4-4.

## 7. Sender confirmation (FR-011)

- **Verified**: nothing in the repository evaluates SPF, DKIM or DMARC; the poller reads from an IMAP mailbox, after the operator's mail server accepted the message.
- **Decision**: trust the operator's receiving server, not the message. New key `[service_desk] TRUSTED_AUTHSERV_ID`; a message is confirmed only when an `Authentication-Results` header with that authserv-id, in the header block added by the receiving server, reports `dmarc=pass` for the `From` domain and the address is activated on an active account. Default empty: nothing is confirmed by email, exactly the fallback the spec describes. A trusted `dmarc=fail` drops the message.
- **Rationale**: verifying DKIM ourselves needs a new dependency and DNS access from the application, and still could not do SPF (no envelope). RFC 8601 defines the authserv-id for precisely this hand-off. DMARC (not bare SPF/DKIM) is required because only it ties the authenticated domain to the visible `From`.
- **Alternatives**: in-process DKIM verification (new dependency, partial); trusting `From` when it matches an account (the hole the spec closes).
- **Web**: a signed-in account is confirmed for its own activated addresses; the web form's email field alone never confirms (US8-4). A portal session proves control of an address, not of an account, so portal replies are attributed to the address.

## 8. Remote images (FR-008, FR-009)

- **Verified**: outbound HTTP goes through `modules/egress` policies. `NewSecurityPolicy` applies `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` at dial time (rebinding-safe, redirects included) but (a) lets through non-public addresses that the operator allowed for webhooks, and (b) exempts requests sent through a configured proxy, as `app.example.ini` documents. `modules/typesniffer` sniffs content; `golang.org/x/image` is already a dependency.
- **Decision**: a dedicated policy `egress.NewServiceDeskImagePolicy()`: the security mode and allow-list, **no proxy**, and a new `policy.WithPublicOnly()` option that rejects restricted addresses whatever the allow-list says. `http`/`https` only, at most 3 redirects, per-image timeout and size cap via a limited reader. A body is kept only if it decodes as PNG, JPEG, GIF or WebP; name and type come from the decoder. Any failure yields one fixed placeholder; the reason is logged at debug level only.
- **Rationale**: the sender is anonymous, so "the operator allowed this internal host for webhooks" must not carry over; and only a direct connection lets the address check see the real destination. Instances that reach the internet solely through a proxy get placeholders — a documented limitation, preferable to an unverifiable fetch.
- **Alternatives**: reuse the security policy as is (reaches allowed internal hosts; unchecked via proxy); resolve-then-proxy (the proxy resolves again, so rebinding defeats it); a setting to allow the proxy (deferred until someone needs it).
- **HTML to Markdown (FR-007)**: `github.com/Necoro/html2text` (already used by the mail sender) drops images, so a small converter on `golang.org/x/net/html` is written in `services/desk` that keeps paragraphs, line breaks, links, lists, quotes, emphasis, code and images. No new dependency.

## 9. Abuse limits (FR-019, FR-042)

- **Verified**: there is no general rate limiter in the repository; `modules/cache` offers `Get`/`Put` with TTL on memory, Redis or memcache; captcha verification exists as `context.VerifyCaptcha`.
- **Decision**: fixed one-hour windows counted in `modules/cache`, keyed by a hash of (limit name, subject). Defaults: 10 new requests per sender address, 200 per desk, 5 form submissions per IP, 3 sign-in links per address, 10 per IP, 10 CC addresses per message — all in `[service_desk]`. The web form uses the instance captcha when enabled.
- **Rationale**: no new dependency or table, works across processes when the cache is shared, and precision is not needed. The per-desk cap bounds acknowledgement backscatter when sender addresses are forged per message.
- **Alternatives**: `golang.org/x/time/rate` (per process only, new direct dependency); counting rows (cannot count by IP without storing IPs).

## 10. Portal and My requests (FR-037–FR-041)

- **Decision**: one handler set under `/-/desk/portal` resolves the viewer to a set of addresses — the portal session's address, or the signed-in account's activated addresses — and every query goes through that set. Sign-in tokens are 256 random bits, stored hashed, reusable until expiry (the spec fixes validity at 7 days and does not ask for single use); the session ID is regenerated at sign-in; the link response sets `Referrer-Policy: no-referrer`. The portal is addressed by request ID and answers one indistinguishable `404`.
- **Rationale**: a single code path makes "My requests shows what the portal would show" (FR-041) true by construction and gives one place to test FR-040. The `/-/` prefix avoids reserving a user name.
- **Alternatives**: showing registered reporters the normal issue page (it carries notes, participants and agent tooling); a separate cookie-based portal session (a second session mechanism to secure).
- **Consequence**: a registered reporter never uses the issue page, so issue-author abilities do not apply to requests; they reply through My requests like any reporter.

## 11. Quick actions (FR-027)

- **Decision**: parsed in `services/desk` when an agent's comment is submitted (web, API, or confirmed email). Recognised lines are removed **before** the comment is stored and applied afterwards through the existing services with the agent as doer (close/reopen, label by name, assign with `CanBeAssigned`, escalate). A comment consisting only of actions stores no comment. Messages from anyone who is not a confirmed agent are never parsed.
- **Rationale**: removing the lines at save time means no later channel (email, portal, webhook, API) can show them; GitLab does the same.

## 12. Escalation (FR-029–FR-035)

- **Decision**: `desk_escalation` links request and target issue and snapshots reference, title and state. `services/desk` creates the target issue as the desk identity (title, agent's summary, labels matched by name and created with the same colour when missing, link back). Candidates are the non-archived repositories of the same owner with the internal issue tracker on. A notifier in `services/desk` mirrors new comments and close/reopen on a target issue to the request as internal notes naming the engineer, and refreshes the snapshot. The agent view renders only the snapshot. Target issues show a banner (FR-033).
- **Allowing escalation**: stored in the desk config, changeable only by the owning user or an organization owner, audited, reset on transfer. The same rule is applied to user-owned desks (the owner is the user), which the spec leaves implicit.
- **Note**: the candidate list shows the owner's repository names, private ones included. The spec accepts this as the purpose of the owner's consent (assumption 8).

## 13. Customer email (FR-043–FR-045)

- **Decision**: separate templates under `templates/mail/desk/` and a composer in `services/mailer/mail_desk.go`, one message per recipient, queued on the existing mail queue. Agent comments reach customers through the `services/desk` notifier; customer messages are relayed by `services/desk` itself so the sender and the addresses already on the customer's email are skipped. The existing issue mail path is used only for agents.
- **Desk name**: `owner/repo`; no per-desk override in 1.27 (spec).

## 14. Webhooks, Actions, API (FR-024, FR-048)

- **Decision**: new `HookEventDesk` with three actions; payload without contact details ([contracts/webhook-events.md](contracts/webhook-events.md)). Existing issue and comment events fire for requests and public replies. New API routes under `/repos/{owner}/{repo}/desk` in the `issue` token-scope category ([contracts/rest-api.md](contracts/rest-api.md)); a notes route is added so integrations can write without emailing the customer.

## 15. Documentation (FR-051)

- **Verified**: `docs/` here holds contributor guides; the administrator documentation and the config cheat sheet live in the separate documentation repository (`docs/development.md`).
- **Decision**: write `docs/service-desk.md` ("Setting up Service Desk") in this repository and note the companion cheat-sheet change that `docs/development.md` requires for new `app.example.ini` keys.

## 16. Testing approach

- **Verified**: Go unit tests beside the code with fixtures; integration tests in `tests/integration` (an incoming-mail test exists: `incoming_email_test.go`); Playwright e2e in `tests/e2e`; migration tests under `modelmigration`.
- **Decision**: unit tests for the pure parts (address grammar, `Authentication-Results` parsing, HTML conversion, quick-action parsing, image validation, permission projection, list conditions); integration tests driving the mail handler directly with crafted envelopes and asserting on the test mailer's captured messages; **one table-driven visibility test** that walks every surface in the appendix as anonymous, signed-in non-agent, watcher, reporter and agent (SC-003, SC-004); one e2e test for the reply/note choice. Image download tests use a local `httptest` server and assert that loopback is refused.

## Appendix: surfaces that expose issues, and the control for each

Inventory taken from this checkout. "Guard" = the single-issue middleware of section 3.2; "list default" = section 3.1.

| Surface | Where | Control |
|---|---|---|
| Web issue page and all `{index}` sub-routes (info popup, attachments list, content history, reactions, watch, times, labels, assignees…) | `routers/web/web.go` issue groups; loaders `GetActionIssue`, `getActionIssues`, `prepareIssueViewLoad` in `routers/web/repo/issue*.go` | Guard; `getActionIssues` (IDs from a form) checks each issue |
| Web comment routes | `getRepoIssueComment*` in `routers/web/repo/issue_comment.go` | Guard by the comment's issue |
| Repository Issues list, stats, posters | `routers/web/repo/issue_list.go`, `issue_poster.go` | List default; poster query excludes requests |
| `#` suggestions, dependency picker, repository and global search JSON | `services/issue/suggestion.go`, `issue_list.go` `SearchRepoIssuesJSON` / `SearchGlobalIssues` | List default, added to the raw suggestion queries |
| Mention candidates | `routers/web/repo/mention.go` | Guard on the issue index parameter |
| Pinned issues | `GetPinnedIssues` | Requests cannot be pinned |
| Dependencies | `issue_dependency.go` (web, API), sidebar | Disabled on requests |
| Milestone and label pages, counters | `routers/web/repo/milestone.go`, `issue_label.go`; `UpdateMilestoneCounters`, `updateLabelCols`, `Incr/DecrRepoIssueNumbers`, `models/repostats` | Counters exclude requests; milestone issue list includes them for agents only |
| Project boards (repository, organization, user) and project API | `services/projects/issue.go`, `routers/web/*/projects.go`, `routers/api/v1/shared/project.go` | List default; `DeskRequestRepoIDs` for repositories where the viewer is an agent; card moves check each issue |
| Repository Activity page | `models/activities/repo_activity.go` (raw queries) | Condition added |
| User and organization dashboards, notification subscriptions page | `routers/web/user/home.go`, `notification.go` | List default |
| API issue routes, comments, timeline, attachments, reactions, subscriptions, times, stopwatches, labels, assignees | `routers/api/v1/api.go` issue group; `getRepoIssueByIndexForDoer` and comment loaders | Guard; list default for `ListIssues` and `/repos/issues/search`; tracked-time listings filter per issue |
| Attachments | `routers/web/repo/attachment.go` `ServeAttachment` (checks only the unit, ignores the comment) | Uses the attachment's issue with the projected permission; portal has its own route that also checks the comment type |
| Activity feeds, RSS/Atom, heatmap | written in `services/feed/notifier.go` | No rows written for requests |
| UI notifications | `models/activities/notification_list.go` recipients; read side in `routers/web/user/notification.go` and API | Recipient and read-side checks use the projected permission |
| Notification email | `services/mailer/mail_issue.go` `mailIssueCommentBatch` | Same check; customers are mailed only by the desk composer |
| Reply-by-email (existing tokens) | `services/mailer/incoming/incoming_handler.go` | Same check |
| Webhooks and Actions | `services/webhook/notifier.go`, `services/actions/notifier.go` | Fire for requests and public replies; notes dropped in `services/notify/notify.go` |
| Cross-references and timeline | `models/issues/issue_xref.go`, `issue_service.FilterReadableComments`, `services/convert/issue_comment.go` | Reference comments are hidden unless the viewer passes the projected permission for the referencing issue |
| Markup issue title summaries | `services/markup/renderhelper_issueicontitle.go` | Projected permission |
| Issue indexer | `modules/indexer/issues` (document, `SearchOptions`, bleve/elasticsearch/meilisearch/db backends) | New `is_desk_request` field, excluded by default; index versions bumped. Notes are not indexed (the document takes `CommentTypeComment` only) |
| Audit metadata | `services/audit/notifier.go` | Title omitted for requests |
| Admin statistics / metrics | `models/activities/statistic.go` | Unchanged: instance administrators, counts only |
