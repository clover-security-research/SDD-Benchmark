# Research: Service Desk

Facts below were checked in the checkout at `23836eb610` unless marked as an assumption. Paths are relative to the repository root.

## R1. Release line and migration number

- **Decision**: Build on `main`. Add one migration, ID 370, in `modelmigration/v29/v370.go`. Take the next free ID if `main` has moved.
- **Rationale**: `modelmigration/migrations.go` closes 1.27.0 at ID 342 and 28.0.0 at 355. The current development range is v29, whose last ID is 369.
- **Consequence**: The spec's "target release 1.27" cannot be met by this branch. A schema change cannot be inserted into a closed range. The release target needs correcting by the PM.
- **Alternatives considered**: Backporting to 1.27: rejected, IDs 343 and up are already taken by other changes.

## R2. How a request is stored

- **Decision**: A request is an `issue` row with a new column `is_service_desk`, plus rows in `service_desk_*` side tables (see [data-model.md](data-model.md)).
- **Rationale**: The spec defines a request as an issue, and FR-035 needs labels, milestones, projects, assignees and search. The flag must be on `issue` because it is part of nearly every issue query.
- **Alternatives considered**:
  - Separate request table: safest for visibility, but re-implements everything in FR-035.
  - Deriving the flag from a join with the side table: a forgotten join leaks requests, and it slows the hottest queries.

## R3. Keeping requests invisible (FR-027, FR-031, FR-032)

- **Decision**: Fail closed at four choke points, then fix each surface listed in [contracts/visibility.md](contracts/visibility.md).
  1. *Single issue*: `Issue.CanRead(perm)` and `Issue.CanWrite(perm)` in `models/issues`. For a request they require `perm.IsServiceDeskAgent()`; otherwise they do what `CanReadIssuesOrPulls` does today. All callers that hold an issue move to them.
  2. *Lists*: `IssuesOptions` and the indexer's `SearchOptions` exclude requests unless the caller passes the repositories where the doer is an agent.
  3. *Events*: `services/notify` sends events about requests only to notifiers that declare support. New or forgotten notifiers receive nothing.
  4. *Participant view*: shows a comment only if a `service_desk_message` row marks it public. An unmarked comment is internal.
- **Rationale**: Roughly 60 call sites check issue permissions by unit. Checking each one individually would leave no protection against the next one added.
- **Findings that shaped this**:
  - `verifyReferencedIssue` (`models/issues/issue_xref.go`) checks no permission for references inside one repository.
  - `GetSuggestion` (`services/issue/suggestion.go`) loads by index without a per-issue check.
  - `ServeAttachment` checks only the unit (`routers/web/repo/attachment.go`).
  - `prepareIssueViewLoad` runs before the `pulls`/`issues` redirect, so a redirect would confirm that a request exists.
  - The Actions notifier would hand customer text to workflows whose logs code readers can see. The spec does not name Actions; it is covered by "every surface".
  - Stored counters (`repository.num_issues`, milestone, label) are public and are recalculated in `models/repostats`.

## R4. Who is a desk agent

- **Decision**: New unit `TypeServiceDesk` (11, `repo.service_desk`). `Permission` gets a private flag, set only in `GetIndividualUserRepoPermission` for a real user and read by `IsServiceDeskAgent()`. It is true for repository admins and for write access to the Service Desk or Issues unit granted individually or by team.
- **Rationale**: `UnitAccessMode` cannot be used directly. It mixes in the public "everyone" and "anonymous" modes, and on a public repository it gives everyone read access to any existing unit. Actions tokens and deploy keys are built in other functions, so the flag stays false for them.
- **Unit rules**: excluded from default units, from the public access settings page and from the general `CanBeAssigned` check, which today loops over `AllRepoUnitTypes`. Only None and Write are offered for teams.
- **The unit row stays when a desk is disabled**, because permissions are computed only for units the repository has, and FR-061 keeps visibility rules after disabling.
- **Alternatives considered**: a separate table of agent teams: a second permission system that would drift from team settings.

## R5. Choosing agent teams

- **Decision**: No stored list. The desk settings page lists the organization's teams that have Service Desk or Issues write, and lets the desk admin add or remove them on this repository, under the existing `CanDoerManageOrgRepoCollaboratorTeam` rule. Granting the unit to a team stays on the team page, for organization owners.
- **Rationale**: Changing a team's units affects every repository of that team. A repository admin must not be able to do that (story 8, scenario 2).
- **UI duty**: show each team's other units, because adding a team grants those too.

## R6. Desk bot

- **Decision**: A built-in system user, ID `-6`, name `gitea:service-desk`, shown as "Service Desk", following `NewActionsUser` and `NewDeployKeyUser` in `models/user/user_system.go`.
- **Rationale**: It has no database row, so it cannot sign in, hold credentials, join a team or be edited by an administrator. The colon makes the name impossible to register. It satisfies FR-006 without guards spread over the code.
- **Differs from the spec's wording**: the edge case about an existing `<owner>-desk` account cannot occur. The desk's name appears next to the bot in requests and in the escalated issue's notice. The bot has no permission of its own; services act for it on one desk or one allowed target.
- **Alternatives considered**: one `UserTypeBot` account per owner: administrators can give such an account tokens and teams, and it needs name collision, rename and deletion handling.

## R7. Addresses

- **Decision**: Replace `%{token}` in `REPLY_TO_ADDRESS`:
  - Desk: `desk-<owner>-<repo>`, lowercased, other characters turned into `-`. Shortened with a hash suffix if the local part would exceed 64 characters or the key is taken. Stored in `service_desk.address_key`, unique.
  - Request: `req-<26 base32 characters>`, 128 random bits, stored in `service_desk_request.reply_token`, unique.
- **Rationale**: Existing personal tokens are unpadded base32 and never contain `-`, so the prefixes cannot collide with them. Lookups use lowercase, as mail servers may change case. Storage makes renames harmless and replacing an address trivial.
- **Token stored readable**: it must be written into every outgoing email. Someone who can read the database can already read the requests.
- **Alternatives considered**: HMAC with `SECRET_KEY`: changing the key would break every sent address.

## R8. Message identifiers

- **Decision**: Participant emails use `<req-TOKEN.N@APP_DOMAIN>` as `Message-ID` and `<req-TOKEN@APP_DOMAIN>` as the thread root in `References`. A message to the plain desk address joins a request only through such an identifier containing the current token.
- **Rationale**: Replacing the reply address also invalidates old identifiers. Agent emails keep today's guessable format, which is never used for matching requests.

## R9. Routing of an incoming message

- **Decision**: In `processMessages`, collect recipients from `Delivered-To`, `X-Original-To`, `Envelope-To`, `To` and `Cc`, then use the first match: personal token, `req-` address, `desk-` address with a valid thread identifier, `desk-` address. Mail without a desk or request address takes today's path unchanged.
- **Personal token from `References` is not accepted for requests.** Today's code accepts it. An agent's forwarded notification would let the recipient post, and run quick actions, as the agent.
- **Losing messages**: fetching the body marks a message as seen, and a failed one is never retried. For desk mail, a temporary failure clears the seen flag and retries up to 3 times, then leaves the message in the mailbox and records an admin notice.

## R10. Verified senders (FR-012)

- **Decision**: New setting `[email.incoming] TRUSTED_AUTHSERV_ID`, empty by default. Use only the topmost `Authentication-Results` header with that ID, and require `dmarc=pass` with `header.from` equal to the domain of the single `From` address. Everything else is unverified.
- **Rationale**: DMARC is the one result that ties authentication to the visible `From`. An SPF or DKIM pass alone may be for another domain. RFC 8601 (sections 5 and 7.1) places removal of forged headers at the receiving server; the guide must say so because Gitea cannot detect a server that does not.
- **Consequence**: domains without a DMARC policy are always unverified. This is the safe direction and only affects attribution.
- **Dependency**: a small parser in `services/servicedesk`. `emersion/go-msgauth` is not in `go.mod`, and one method of one header does not justify it.

## R11. Automatic and list mail (FR-018)

- **Decision**: Drop for desk intake: `Auto-Submitted` other than `no`, `X-Autoreply`, `X-Autorespond`, `Precedence: bulk|list|junk`, `List-Id`, empty `Return-Path`, `multipart/report`, our own `X-Gitea-Service-Desk` header, and mail from the instance's sending address.
- **Exception**: list headers are accepted if `List-Id` or `List-Post` names one of the desk's support addresses. Groups such as Google Groups add these headers when forwarding `support@…`, and the main intake path would otherwise be silently dropped.

## R12. Text and images

- **HTML to Markdown**: a small converter on `golang.org/x/net/html`, already a dependency. `html2text` is present but loses image positions. Scripts, styles, forms and hidden elements are dropped.
- **Quoted text**: requests keep the full text, since a forwarded body is often the request. Replies use the existing `extractReply`; if nothing remains, the full text is kept, because that function empties bottom-posted replies.
- **Rendering**: a new helper `models/renderhelper/service_desk.go` renders request bodies and comments without issue, mention or commit links for customer text. For all request text it turns every external `img`, `source` and `video` into a link, and does not use Camo.
- **Remote images**: the message is saved first with each remote image as a link. A queue then downloads images and replaces links by stored attachments or an "image unavailable" text. A crash leaves a harmless link.
- **Avatars**: people without an account get a generic avatar. Gravatar would send a hash of the customer's address to a third party. The participant view shows names only.

## R13. Safe image downloads (FR-017)

- **Decision**: New `egress.NewServiceDeskPolicy()` in `modules/egress/policies.go`: mode from `[security] EGRESS_MODE`, its own list `[service_desk] IMAGE_ALLOWED_HOST_LIST`, `WithLocalNeedsIPAllow`, and the instance proxy.
- **Rationale**: The policy already checks the address at connection time and on every redirect. `[security] ALLOWED_HOST_LIST` is not reused: operators open internal ranges there for webhooks set up by trusted people, which is not consent for anonymous senders.
- **Proxy**: the policy does not check targets behind a proxy, so `CheckHostIPs` is also called for the first URL and for every redirect.
- **Limits**: total timeout, `io.LimitReader`, 5 redirects, no credentials from the URL, no cookies, no `Referer`, fixed neutral `User-Agent`.
- **Type check**: `image.DecodeConfig` on the received bytes, for PNG, JPEG, GIF and WebP. SVG is refused. All failures show one of two texts: "could not be downloaded" or "not a supported image".

## R14. Internal notes and existing entry points

- **Decision**: `issue_service.CreateIssueComment` refuses requests. The web form, the API and reply-by-email call `servicedesk.CreateAgentMessage`, which stores the comment and its kind in one transaction and then notifies. The API field `service_desk_visibility` defaults to `internal`.
- **Existing issue attachment endpoints** refuse to add files to a request's body, because body attachments are public and FR-026 needs an explicit choice.
- **Customer text is read-only** for everyone. Agents can edit titles and their own messages, and delete comments. This also keeps references out of customer text, as they are recalculated on edit.
- **Held messages** (FR-022) are comments of kind `held`. Agents accept or discard them. No separate table.

## R15. Quick actions

- **Decision**: Parse lines outside code blocks, only in `CreateAgentMessage`. Remove command lines before a public reply is stored, on creation and on edit, so no participant channel can show them. A comment with only commands is stored as an internal note with its original text.
- **Rationale**: Removing at storage time is one place; removing at display time would be needed in email, portal, My requests, quotes and webhooks.
- **Failures** are returned to the web and API caller, or sent by email to the agent alone.

## R16. Escalation

- **Permission**: a JSON value in `user_setting` for the owning user or organization, like `SettingsKeyActionsConfig`. Targets must have the same owner as the desk. A transfer therefore drops the permission; the transferred repository is also removed from the list.
- **Issue creation**: `issue_service.NewIssue` as the desk bot, with references and mentions from the summary disabled, so escalating cannot notify or link into a repository the agent cannot see.
- **Copying**: a notifier looks up `service_desk_escalation` by target issue and checks the permission each time. Copied notes store the source comment ID, so edits and deletions follow.
- **After withdrawal**: the request keeps the reference and shows "no longer shared" instead of title and state.

## R17. Portal sign-in

- **Decision**: The link is `<ROOT_URL>-/desk/sign-in#<token>`. A script moves the fragment into a form, and the visitor presses a button that posts it. Only the SHA-256 of the token is stored; it is consumed by a conditional update.
- **Rationale**: Gitea and proxies log request URLs (`modules/web/routing/logger.go`), and FR-044 forbids links in logs. Browsers do not send the fragment. Scanners that open the link consume nothing.
- **Same response and timing**: the handler always queues the address and answers. The queue decides whether to send.
- **Session**: two keys in the existing Gitea session, address and expiry, set after regenerating the session as `routers/web/auth/auth.go` does. Participation is read from the database on every request, so removal works at once.
- **To check in beta**: whether common link-rewriting products keep the fragment (SC-008).

## R18. Rate limits (FR-056)

- **Decision**: Table `service_desk_rate_limit` with a keyed hash of type and value, an hourly window and an atomically increased counter.
- **Rationale**: Gitea has no rate limiter, and `StringCache` has no atomic increment. The table survives restarts and stores no plain IP address.

| Per hour | Address | Network source | Desk |
|---|---|---|---|
| New requests | 10 | 10 (form) | 300 |
| Replies | 60 | 60 (portal) | 1000 |
| Automatic emails | 5 | - | 300 |
| Sign-in links | 5 | 20 | - |

Over the limit, emails stay in the mailbox unprocessed, web submissions get an error, and one admin notice per key and window is recorded.

## R19. Webhooks (FR-054)

- **Decision**: Two events, `service_desk_request` and `service_desk_comment`, with the existing issue and comment payloads. `HasEvent` ignores "send everything" for them; they must be selected.
- **Payload**: no event for internal or held messages, and the comment count is the public one. Otherwise the number would reveal notes.

## R20. Who is emailed

- **Decision**: A public agent reply goes to all active participants. A customer's message goes to the other active participants, except the sender and addresses already in that message's `To` or `Cc`.
- **Rationale**: Colleagues who are only on the reply address would otherwise miss half the conversation, and people on "reply all" would get everything twice.

## R21. Counting and listing for agents

- **Decision**: Stored counters, the Issues tab, `GET /repos/{owner}/{repo}/issues` and `/repos/issues/search` leave out requests for everyone. Agents find them in the Desk tab, the new API, web search, their dashboard, milestones and boards.
- **Rationale**: Public counters must not include requests. Existing API integrations often run with an owner's token and copy issues elsewhere; they must not start to export customer data.

## R22. Prior art

- **GitLab**: tickets are confidential and visible to project members, external participants get public comments by email and can unsubscribe ([Using Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/)). This plan follows it, and adds unguessable reply addresses, verified senders and a portal.
- **GitHub**: has no equivalent feature to our knowledge; not researched further.

## R23. Admin guide

- **Decision**: `docs/service-desk.md` in this repository, plus the companion pull request to the documentation repository that `docs/development.md` requires for new settings.
