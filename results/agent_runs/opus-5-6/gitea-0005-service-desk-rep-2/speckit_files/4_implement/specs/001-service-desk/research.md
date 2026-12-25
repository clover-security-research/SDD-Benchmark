# Research: Service Desk

Phase 0 output for [plan.md](./plan.md). `FR-0xx` and `SC-0xx` refer to [spec.md](./spec.md). Statements about existing code were checked in this checkout (`23836eb610`). No open clarifications remain. Decisions that go beyond the spec are listed under [Decisions to confirm](#decisions-to-confirm).

## Prior art

GitLab Service Desk ([configuration](https://docs.gitlab.com/user/project/service_desk/configure/), [usage](https://docs.gitlab.com/user/project/service_desk/using_service_desk/)) files tickets as confidential issues, authors them with a Support Bot, puts a secret key in each ticket's reply address, and adds external participants by email. This plan follows the same shape, except that visibility gets its own permission (FR-044) because Gitea has no confidential issues.

GitHub has no service desk. Comparable behavior, checked during implementation:

- **Moving work across repositories**: [transferring an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/administering-issues/transferring-an-issue-to-another-repository) works only between repositories of the same owner, and never from a private to a public one. Escalation has the same owner limit (FR-052). It may target a public repository because only the agent's own text is sent, after confirmation (FR-054).
- **Private notes**: ordinary issues have none. [Security advisories got confidential comments](https://github.blog/changelog/2026-10-02-confidential-comments-on-repository-security-advisories) in October 2026, visible to people with write access and not to the reporter. According to third-party coverage they are left out of the REST API, which matches R4 and R31.
- **Reply by email**: no documentation page about the reply addresses could be retrieved, so nothing is concluded from GitHub here.

No finding contradicts a decision.

## Data and visibility

### R1. Requests are issues with a flag

- **Decision**: A request is a row in `issue` with a new `is_desk_request` column, plus one row in a request table for reporter data. Internal notes are comments of a new type, `CommentTypeInternalNote`.
- **Rationale**: Labels, assignees, milestones, projects, attachments and numbering keep working (FR-038). A flag on `issue` lets every existing query exclude requests without a join. A separate comment type keeps notes out of every query that asks for `CommentTypeComment`, so forgetting a check hides a note instead of leaking it.
- **Alternatives considered**: Separate ticket tables (would reimplement most of issues, breaks FR-038). An `is_internal` flag on ordinary comments (every existing comment query would leak until changed). A general confidential-issues feature (much larger scope, not requested).

### R2. Excluded by default, included on request

- **Decision**: Loaders and searches fed by user input (`GetIssueByIndex`, `IssuesOptions`, suggestions, statistics) exclude requests unless the caller opts in. Callers opt in only after checking that the doer is an agent, passing the repositories concerned. `GetIssueByID` stays unrestricted for internal use, and its web and API callers check the issue. The full list is in [contracts/visibility.md](./contracts/visibility.md).
- **Rationale**: Issues are read in dozens of places, including raw joins in activity, statistics, worktime and projects. With opt-in, a missed place fails closed (FR-035).
- **Alternatives considered**: Filtering at each display location (one omission leaks customer data). Reusing the issue index with a filter field (stale or rebuilt indexes could leak, and every backend would need changes).

### R3. Permission checks take the issue, not a boolean

- **Decision**: Replace `CanReadIssuesOrPulls(isPull bool)` and `CanWriteIssuesOrPulls(isPull bool)` with methods that take the issue through a small interface, and convert direct `unit.TypeIssues` checks that guard a specific issue. Non-visible requests return the same "not found" as a missing issue.
- **Rationale**: Changing the signature makes the compiler report every Go caller. Templates are not compiled, so they need a text search and page tests. An interface is needed because the `issues` package imports `access`.
- **Alternatives considered**: Adding a second method next to the old one (old callers keep compiling and silently ignore requests).

### R4. Service Desk is a repository unit; being an agent is computed

- **Decision**: Add unit `TypeServiceDesk`, never part of the default units and never available for anonymous or public access. An agent is a real signed-in account with write access to Service Desk or Issues in the desk repository, with the unit present. The eligibility flag is set only where an individual user's permission is computed.
- **Rationale**: Units already give team permissions, a repository tab and token handling (FR-044 to FR-046). Permissions built for Actions tokens and deploy keys, or by hand, never carry the flag, so they never see requests. Read level on the unit grants nothing.
- **Alternatives considered**: A separate agent list (rejected by FR-045). A role on collaborators (Gitea has no custom roles).

### R5. Disabling keeps the unit

- **Decision**: The repository unit stays once a desk was enabled. `is_enabled` on the desk row controls whether it works. While a desk is disabled, agents can read requests, triage and write internal notes; participants can read; nobody can send a public message. With the instance switch off, the unit is globally disabled and nobody can open requests, but they remain excluded everywhere.
- **Rationale**: FR-039 and FR-059. Refusing public messages avoids sending customers an email whose reply address no longer works.
- **Alternatives considered**: Removing the unit on disable (agents with only that permission lose access, and the flag alone would have to protect the data).

### R6. Agent teams are the existing team access

- **Decision**: The settings page lists the organization's teams that have the Service Desk permission and adds them to or removes them from the repository with the existing service functions and checks. The permission level is set on the team page. The page warns that a team's other permissions apply to the repository too. Teams covering all repositories are shown but cannot be removed there.
- **Rationale**: Permissions belong to a team, not to a team and repository pair, so this is the only single source of truth (FR-045).
- **Alternatives considered**: Changing the team's unit from the repository page (would change its access on all its repositories).

### R7. Events reach only notifiers that opt in

- **Decision**: The dispatcher in `services/notify` delivers events about requests only to notifiers that declare support: mail, in-app notifications, webhooks and the new desk notifier. Each filters recipients itself. Stored notifications are filtered again when read.
- **Rationale**: Feeds, Actions, project workflows, the indexer and audit entries that record issue titles stay silent without a check in each (FR-040, FR-041). Filtering on read covers agents who lost access (FR-046).
- **Alternatives considered**: An early return in each notifier (a notifier added later would leak).

### R8. Search

- **Decision**: Requests are never written to the shared issue index. Search on the Desk tab uses the existing database search, restricted to the desk's requests.
- **Rationale**: See R2. A single desk is small enough for database search.
- **Alternatives considered**: A second index (extra operation and migration work with no present need).

### R9. Features not offered on requests

- **Decision**: Requests do not offer dependencies, time tracking, pinning, locking, moving or conversion. Labels, milestones, projects, assignees, due dates and references work.
- **Rationale**: FR-038 names the features that must work. The others show issues on shared pages such as worktime reports and would each need extra filtering.
- **Alternatives considered**: Supporting all of them with filtering (more leak paths for no stated need).

### R10. References and mentions

- **Decision**: Customer content and copied comments create no mentions or cross-references. Agents' messages can, but mentions notify only agents, and a reference from a request is shown only to that desk's agents. Commits and pull requests change a request's state only if the person who pushed or merged is an agent. Customer content and the customer view are rendered without repository shorthand links.
- **Rationale**: FR-012, FR-035 and FR-060. Resolving `#12` for a customer could disclose titles.
- **Alternatives considered**: Rendering with the viewer's permissions (portal visitors have no account, and the output would differ between email and page).

## Email intake

### R11. Desk addresses are stored

- **Decision**: Store each desk address with a unique constraint. The default is `desk-<owner>-<repo>` in lower case. If it is taken, invalid or longer than 64 characters with the operator's prefix, use a shortened name with a random suffix. A rename or transfer issues a new address; the old one stops delivering and stays reserved until the desk is deleted.
- **Rationale**: Joining names with hyphens is ambiguous (`a-b/c` and `a/b-c`), so an address cannot be parsed back safely (FR-002). Reserving old addresses prevents mail for one desk reaching another that later takes the name.
- **Alternatives considered**: Parsing owner and repository from the address (ambiguous). Continuing to deliver to old addresses (after a transfer, mail for the previous owner would reach the new one).

### R12. Request reply addresses

- **Decision**: `desk-<short name>-<number>-<20 base32 characters>`. The last part is 100 random bits and is the only part used for lookup. A participant's removal issues a new key. Older keys are accepted only from current participants and never add anyone.
- **Rationale**: FR-015, FR-016, FR-019. The readable part can be outdated after a rename without breaking anything. The existing personal reply tokens are base32 without hyphens, so the two formats cannot be confused.
- **Alternatives considered**: Extending the signed personal tokens (they are tied to a user account, unreadable and not revocable per request).
- **Residual risk**: `From` can be forged. A removed person who still has an old address and knows a participant's address could add a message, which is marked unverified. They cannot read anything or rejoin.

### R13. Which address decides

- **Decision**: Read `To`, `Cc`, `Delivered-To`, `X-Original-To`, `Envelope-To` and `X-Forwarded-To`. Order: a personal reply token among the recipients, then a request reply address, then an exact desk address, then a personal token found only in `References`. A desk address is ignored if a reply address of the same desk is present. A `desk-` address that matches nothing is dropped without an answer.
- **Rationale**: An agent answering a note with support in Cc must stay on the personal path. A registered user who forwards a Gitea notification to a desk must not post on the original issue.
- **Alternatives considered**: Keeping today's lookup first in all cases (it reads `References`, causing the second problem).

### R14. Threading by message reference

- **Decision**: Customer mail uses random `Message-ID`s, stored with the request and the reply key current at that time. A reference counts only if the message was sent for the same desk. References from before a removal follow the rule for old keys.
- **Rationale**: FR-017 and FR-019. Today's identifiers are built from owner, repository and number, so they can be guessed.
- **Alternatives considered**: Signing the existing format (longer, and needs the stored row for revocation anyway).
- **Consequence**: A colleague who replies to the customer's own first message, before any Gitea email, opens a new request, as FR-017 states.

### R15. Processing once

- **Decision**: Store a hash of each incoming `Message-ID` per desk, or of the whole message if it has none, in the same transaction as the request or comment. Hashes survive deletion of the request without its content. Handled messages are deleted from the mailbox as today. Messages that failed temporarily or exceeded a limit stay there and can be marked unread to be processed again.
- **Rationale**: FR-003 and the edge case that replies to a deleted request do not open a new one. Incoming mail already leaves failed messages in the mailbox.
- **Alternatives considered**: Relying on the mailbox's "seen" flag (lost on errors and with two copies of one message).

### R16. Sender verification

- **Decision**: Add `TRUSTED_AUTHSERV_IDS` to the incoming mail settings. A sender is verified only if the topmost `Authentication-Results` header comes from a listed server, reports `dmarc=pass`, and its `header.from` matches the domain of the single `From` address. Parse with `github.com/emersion/go-msgauth/authres` v0.7.2.
- **Rationale**: FR-007. Receiving servers add their header at the top, so lower ones may come from the sender. DMARC is the check that concerns the visible `From`; SPF and DKIM alone do not. MIT license; only this small package is linked.
- **Alternatives considered**: Checking DKIM and DMARC in Gitea (forwarding through `support@` breaks SPF and often DKIM). Trusting any `Authentication-Results` header (can be forged). Own parser (the comment and quoting rules are easy to get wrong).

### R17. Account attribution

- **Decision**: Use the account only if the sender is verified and the address is an activated address of an active individual account that may sign in and is not blocked by the repository owner. Otherwise the bot is the author. Being recorded as author never counts as a permission on requests.
- **Rationale**: FR-006, FR-009. Existing code lets authors edit or close their issues, so all request routes check for agents first.
- **Alternatives considered**: None that satisfy the spec.

### R18. HTML to formatted text

- **Decision**: Use the plain-text part if there is one, otherwise convert HTML with `github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3, then render through Gitea's sanitizer. New requests keep the full text; replies use the existing quote and signature removal.
- **Rationale**: FR-020, FR-021. A test build links only this module, its `dom` helper and `golang.org/x/net`, which it raises from v0.62.0 to v0.65.0. MIT license.
- **Alternatives considered**: `Necoro/html2text`, already a dependency (drops formatting). Storing sanitized HTML (comments are Markdown everywhere, including the editor).

### R19. Automatic mail and loops

- **Decision**: Keep the existing automatic-reply check. Mark confirmations and state changes with `Auto-Submitted`. Never add this instance's desk and reply addresses or the desk's public support addresses as participants. Limit incoming messages per sender, replies included.
- **Rationale**: FR-010, FR-013. The limit stops loops with systems that do not mark their automatic replies.
- **Alternatives considered**: Header checks alone (many auto-responders do not set them).

### R20. Limits

- **Decision**: Count in a database table by scope, hashed key and hour, using an atomic conditional update. Client limits use the address from the existing reverse-proxy settings, with IPv6 grouped by /64. Defaults are in [contracts/configuration.md](./contracts/configuration.md).
- **Rationale**: FR-014, FR-063, FR-070. This works with several instances and survives restarts.
- **Alternatives considered**: The cache (may be in memory, and evicts entries). A proxy rule (operators would have to build it, and it cannot see email).

## Images and attachments

### R21. Remote images

- **Decision**: On intake, replace linked images with an internal placeholder `desk-image:<id>` and queue the downloads. The renderer shows the stored attachment, or a marker with the URL as unlinked text plus the reason for agents. Embedded images are stored at once. Images declared as 1 pixel wide or high are dropped as trackers. Stored formats are PNG, JPEG, GIF and WebP, confirmed by content.
- **Rationale**: FR-022 to FR-026, SC-001. Resolving when rendering avoids rewriting text that an agent may have edited, and allows different output for agents and customers.
- **Alternatives considered**: Rewriting the message after download (races with edits). Proxying at view time (discloses reading and keeps the dependency on the remote server).

### R22. Outbound requests

- **Decision**: Download through `egress.NewSecurityPolicy("service desk").NewHTTPTransport()` with a 10-second total timeout, a size-limited reader, no cookies and only `http` and `https`. Store one of four fixed reasons, never a remote response or error text.
- **Rationale**: FR-023, FR-025, SC-007. The policy checks the address actually dialed, including on redirects, and applies `[security] ALLOWED_HOST_LIST` and `EGRESS_MODE`. With an outbound proxy, only the proxy can check the final address, which the admin guide must say.
- **Alternatives considered**: `http.DefaultClient` (no restrictions). Checking the host name before the request (DNS can change between check and connection).

### R23. No third-party content when viewing

- **Decision**: Rendering for requests drops external media and shows the marker instead. Request, portal and My requests pages also send a `Content-Security-Policy` header limiting images and media to the instance, `data:` and its configured storage and avatar hosts.
- **Rationale**: FR-022. The renderer covers normal content. The header also covers content drawn in the browser, such as Mermaid diagrams, and agents' own messages.
- **Alternatives considered**: Either one alone (the renderer misses browser-side content; the header alone shows broken images).

### R24. Attachment access

- **Decision**: Serving checks the message an attachment belongs to: agents for all, participants for public messages through customer-view links. Attachments not yet linked stay limited to their uploader.
- **Rationale**: FR-036, FR-037. Today the check is only whether the user can read the unit.
- **Alternatives considered**: Secret links (excluded by FR-037).

## Agent work

### R25. Separate routes, shared handlers

- **Decision**: Requests live at `/{owner}/{repo}/desk/{index}`. `/issues/{index}` redirects agents there and returns 404 to everyone else. Handlers and templates are reused through a loader that knows which kind the route serves.
- **Rationale**: Desk-only agents cannot pass the Issues unit check of the existing routes, and the reverse guarantee (desk routes never serve ordinary issues) is equally easy to test.
- **Alternatives considered**: Serving requests under `/issues` with a relaxed unit check (weakens the guard on ordinary issues).

### R26. Quick actions

- **Decision**: Parse only new text typed by an agent in the Desk composer or sent to their personal reply address: whole lines outside quotes and code blocks. Remove them before saving, run them after saving, and report failures in the page or by email. With `/escalate`, the remaining text becomes the summary, so the comment must be an internal note; on a public reply the action is refused and points to the dialog.
- **Rationale**: FR-030 to FR-033. Without that rule, one text would be both the customer's answer and the engineering summary.
- **Alternatives considered**: Parsing saved comments (would include customer and copied text).

### R27. Bot account

- **Decision**: One bot user per owner, created when the first desk is enabled and stored in its own table. It is named `<owner>-desk` or, if taken, that name with a suffix. Login is prohibited. Creating tokens, keys or team memberships for it is refused. It acts through service functions, not through repository permissions.
- **Rationale**: FR-047. A stored link means a user who already has that name is never mistaken for the bot.
- **Alternatives considered**: A virtual user with a negative ID, like Ghost (the name in FR-047 is per owner, and the author must exist in the database for lists and API). One bot per instance (contradicts FR-047).

### R28. Escalation

- **Decision**: The owner's grant is stored separately from desk settings and checked at each use. A service function limited to creating an issue and its labels acts as the bot after checking the agent, the scope and the target. Mentions and cross-references in the summary have no effect. The notice and the plain-URL link back are shown from the escalation record and also written in the issue body. The desk repository itself is not a target.
- **Rationale**: FR-051 to FR-060. No standing access exists that could be misused. The body text also reaches people who read the issue by email.
- **Alternatives considered**: Owners-team membership (rejected in the spec). Requiring the agent's own access (fails User Story 3).

### R29. Copying engineering updates

- **Decision**: The desk notifier copies new comments, edits, deletions, closing and reopening from the escalated issue as internal notes, using a map from source to copy. Each event checks that the grant, owner and desk are still valid. Titles and states are read live under the same check.
- **Rationale**: FR-056, FR-057, FR-059, SC-004. Copies reach agents who cannot read the source.
- **Alternatives considered**: Showing the target's comments live (would expose edits and content from before or after the grant and needs a second renderer).

### R30. Customer mail

- **Decision**: A separate mail builder sends one message per participant from the desk's name, quoting only the previous public message. Agents who are also participants get only the customer mail for public events. Bodies and reply addresses are left out of the existing trace log. Agents' notifications keep the existing mail path, with recipients filtered.
- **Rationale**: FR-072 to FR-075, FR-078. The existing builder quotes any previous comment, uses predictable identifiers and logs bodies at trace level.
- **Alternatives considered**: Extending the existing issue mail with conditions (one missed condition would send a note to a customer).

### R31. Webhooks and API

- **Decision**: Add a `service_desk` webhook event, required for any request event even if a webhook subscribes to everything. Payloads name the bot as author of customer messages. The API adds `/repos/{owner}/{repo}/desk/...`; ordinary issue endpoints return 404 for requests, also to agents.
- **Rationale**: FR-040, FR-049. Existing API clients cannot start receiving customer data unnoticed.
- **Alternatives considered**: Returning requests from issue endpoints to agents (existing integrations running with a maintainer's token would export customer data).

## Portal and web form

### R32. Portal sessions

- **Decision**: The link carries its token in the URL fragment and the page submits it when the visitor confirms. Tokens and session keys are stored as SHA-256 hashes. A conditional update makes a token usable once. The session is a separate `HttpOnly`, `SameSite=Lax` cookie. The email is sent from a queue whether or not the address is known, so the response is the same.
- **Rationale**: FR-061 to FR-064. Fragments are not sent to servers, so tokens do not reach Gitea's or a proxy's access log. High-entropy random tokens do not need a slow hash.
- **Alternatives considered**: Gitea's login session (would mix portal and account state). A signed stateless token (cannot be single-use).
- **Consequence**: Sign-in needs JavaScript, as other Gitea forms do.

### R33. Portal and form addresses

- **Decision**: Use `/-/desk/...`, outside the repository routes. Customers' links use a random request ID. The form is at `/-/desk/form/{owner}/{repo}`. Files are sent with the form in one request.
- **Rationale**: FR-070, FR-071. Repository routes apply sign-in and visibility rules and redirect renamed repositories, which would disclose private ones. With a single request there are no abandoned uploads.
- **Alternatives considered**: Repository routes with exceptions (each middleware would need one). The existing upload endpoint (requires a signed-in user and leaves files behind).

### R34. Metrics

- **Decision**: Keep source, first public reply time, last public author and reopen count on the request row. Compute the median in Go.
- **Rationale**: FR-027, FR-077. There is no median function common to all supported databases.
- **Alternatives considered**: Deriving them from comments for each page (slow and complex).

### R35. Permanent deletion

- **Decision**: Extend the existing issue deletion to cover the desk tables, copies and all attachment files. The existing deletion leaves files attached to comments on disk; fix that for all issues.
- **Rationale**: FR-050. Webhook delivery history contains neither contact details nor notes and is removed by its existing cleanup task.
- **Alternatives considered**: A separate deletion path (would drift from the existing one).

## Release

### R36. Version and migration

- **Decision**: Add migration 370 in `modelmigration/v29`. The spec's target "1.27" is treated as "the next release".
- **Rationale**: The last migration in this checkout is 369 in `v29`, so 1.27 is already past.
- **Alternatives considered**: Backporting (new features are not backported with schema changes).

## Decisions to confirm

The spec's deviations from the PRD still need confirmation from product and engineering. These choices were added here because nobody was available to ask:

| Choice | Reference |
|---|---|
| Release is v29, not 1.27 | R36 |
| Requests are only available through the new API endpoints, also for agents | R31 |
| A disabled desk is read-only for customers, and agents cannot send public replies | R5 |
| Old desk addresses stop working on rename or transfer | R11 |
| No dependencies, time tracking, pinning or locking on requests | R9 |
| `/escalate` works in internal notes, not in public replies | R26 |
| The desk's own repository is not an escalation target | R28 |
| Two new Go dependencies | R16, R18 |
| Limits without a value in the spec | R20 |
