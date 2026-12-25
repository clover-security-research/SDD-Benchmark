# Research: Service Desk

**Feature**: `001-service-desk` | **Date**: 2026-12-24

Each entry records a decision taken where the spec or the codebase left a choice open. Facts about the codebase were checked in the repository at planning time; items marked **verify** must be confirmed when the task is implemented.

## 1. Existing incoming-mail machinery is extended, not replaced

- **Decision**: Intake and threading run inside `services/mailer/incoming` (IMAP loop in `incoming.go`, handlers in `incoming_handler.go`). Desk logic lives in a new package `services/servicedesk`, called from that loop.
- **Rationale**: The loop already provides IDLE, the `Auto-Submitted` filter (`isAutomaticReply`), reply-quote stripping (`extractReply`), attachment handling, and `DeleteHandledMessage`. FR-035 (incoming mail must be enabled) is already enforced by `setting.IncomingEmail.Enabled`.
- **Alternatives considered**: A second IMAP poller for desks. Rejected: duplicate mailbox access, duplicate config, and two code paths for the same automatic-reply rules.

## 2. Reply addresses need a token that does not depend on a user account

- **Decision**: Desk reply tokens are a new token version (byte `2`) in `services/servicedesk/token.go`. The payload is the desk repository ID, the request index and a purpose label. It is authenticated with HMAC-SHA256 keyed by `setting.SecretKey` and does not expire. The existing `services/mailer/token` package is not changed.
- **Rationale**: `services/mailer/token.DecodeToken` requires a valid `user_model.User` (`GetValidDoerUserByID`) and uses that user's `Rands` as HMAC key, and its tokens expire after one year. FR-007 requires that the reply address works without an account and that reporters can keep and reuse it, so neither property holds for the existing token. Version byte `2` lets `incoming.go` tell the two kinds apart by the first decoded byte.
- **Alternatives considered**: (a) Reuse `CreateToken` with the desk bot as the user. Rejected: the reply would then depend on the bot account, the token would expire after a year, and a bot that cannot sign in would fail `GetValidDoerUserByID`. (b) Store a random token per request in a table. Rejected for now: it adds a lookup and a table for no security gain over an HMAC; revisit only if revocation is needed.
- **Consequence**: Rotating `SECRET_KEY` invalidates all desk reply addresses. This matches how user reply tokens already behave and goes into the admin docs.

## 3. Threading uses the same signed token in Message-ID and References

- **Decision**: Every desk outbound message carries `Message-ID: <reply-<token>@<AppDomain>>`. Its `References` contain the same identifier. Intake extracts candidates from `References` and `In-Reply-To` with the existing `extractToken(…, "reply-", "@"+AppDomain)` helper and verifies each one with the desk token decoder.
- **Rationale**: This matches the existing convention in `searchTokenInHeaders` (`reply-` prefix in `References`). GitLab Service Desk uses the same reply-key-in-References pattern (prior art, verified online: GitLab docs describe a `%{key}` placeholder added to References; GitLab issue 195372 lists threading gaps when someone other than the original sender replies, which FR-010 addresses by adding that sender as a CC participant).
- **Consequence**: `searchTokenInHeaders` currently returns only the first candidate. It has to return all candidates so that a desk token in `References` is not hidden by a user token in `To`. A small refactor, covered by the existing `incoming_test.go` tests.
- **Alternatives considered**: A `service_desk_message` table mapping each sent Message-ID to a request. Rejected: the token already encodes the request; the table adds writes on every send and a lookup on every intake.

## 4. Plain desk address is derived from the reply address template

- **Decision**: The desk address replaces `%{token}` in `IncomingEmail.ReplyToAddress` with `desk.<owner>.<repo>` in lowercase, for example `incoming+desk.acme.helpdesk@host`. A reply token always starts with `a` (version byte 2 encodes to a leading `A` in base32), and it never contains a dot, so the two forms cannot collide. Intake matches the plain address first, before any user-token decoding, because the current loop logs an invalid-token message and leaves the mail unseen when the token does not decode.
- **Rationale**: Owner and repo names are unique and derive the address directly from the spec (FR-001). Owner and repo names may contain dots, so intake resolves the local part by trying each dot as the separator and checking that both parts exist. Desks are rare, so the extra lookups are cheap.
- **Alternatives considered**: Encoding the repository ID. Rejected: the address would not be recognizable to the administrator, and FR-001 asks for owner and name.
- **Verify**: The lookup order and the case-folding behavior with the existing `ReplyToAddress` checks in `modules/setting/incoming_email.go`.

## 5. Internal notes and quick actions use existing comment and issue machinery

- **Decision**: A public reply is a plain `CommentTypeComment`. An internal note is a new `CommentType` value appended after the last existing value in `models/issues/comment.go`. Quick actions are parsed only from lines that the agent wrote in the new part of the message, with `extractReply` applied to email bodies. They run after the comment is saved, and only for agent authors.
- **Rationale**: `CommentType` is stored as an integer, so a new value needs no migration. Hiding internal notes then depends on one check in the comment-list code paths.
- **Alternatives considered**: A boolean column on comments. Rejected: needs a migration on a large table for a flag that only matters on desk issues.
- **Verify**: Every read path that lists comments (web issue view, `GET .../comments` API, webhooks, notifications, search) must filter internal notes for non-agents. Tests cover each path.

## 6. Non-agent visibility in the Issues list uses an indexed issue flag

- **Decision**: Add `is_service_desk_request` (boolean, indexed) to the `issue` table through a migration. The issue search adds `is_service_desk_request = false` for every viewer who is not an agent of that repository.
- **Rationale**: FR-034 needs the filter on the shared issue query. A flag is the cheapest filter. A subquery against a request table would run on every issue list.
- **Alternatives considered**: `NOT IN (SELECT issue_id FROM service_desk_request)`. Rejected for cost on large instances.

## 7. Agents, access and the Service Desk unit

- **Decision**: Add `TypeServiceDesk` as a new repository unit type in `models/unit/unit.go`, appended after `TypeActions` so existing numeric values stay the same. It is in `AllRepoUnitTypes` but not in the default unit lists, so it is opt-in per desk. Its unit config is a new struct (`ServiceDeskConfig`) with `AutoReply`, `WebFormEnabled` and `DownloadImages`, stored in the existing `repo_unit.config` column. A desk is a repository with this unit enabled.
- **Agent rule** (FR-033): an agent is a user with write on the ServiceDesk unit through a team, or with write on issues in the desk repository.
- **Permission rule** (FR-032, SC-003): the ServiceDesk unit grants read and write on that repository's issues and the desk's own pages. It grants nothing on code, pull requests or other repositories. The permission code in `models/perm/access` must be changed so that the unit does not imply code access.
- **Verify**: how `GetDoerRepoPermission` and the team unit logic (`models/organization/team_unit.go`) combine units. This is the most sensitive change in the feature and needs a permission-matrix integration test.

## 8. Desk bot account and escalation writes

- **Decision**: Enabling a desk for an owner creates one bot user per owner (`UserTypeBot`, `ProhibitLogin = true`). The bot's name is derived from the owner. For organization owners, the bot is a member of a hidden team with `IncludesAllRepositories = true` and issue write, so it can act on later-created repositories (FR-036). For user owners, the bot is added as a collaborator on the escalation target the first time it is needed.
- **Rationale**: Organization teams can cover all repositories without per-repository setup. User owners have no teams, so the lazy collaborator grant is the only option that does not require the owner to set up each repository. This is an open point for review, listed in the final notes.
- **Verify**: `UserTypeBot` handling in login and API paths, and that `ProhibitLogin` blocks every sign-in method.

## 9. Outbound mail: one message per recipient, computed quoting

- **Decision**: Each public reply, close and reopen notice sends one message per reporter or CC participant, not one message with all addresses. Each message sets `Reply-To` to the desk reply address, `Message-ID` and `References` as in section 3, and quotes the previous public message only. Internal notes and quoted text from earlier internal notes are excluded.
- **Rationale**: One message per recipient keeps customer addresses from being shown to each other and avoids a mail-client reply-all to the whole list. The quoting rule is a strict allow-list: only public comments are quoted (FR-025, SC-002).
- **Alternatives considered**: Reusing the existing `mail_issue_common.go` flow. Rejected: it targets repository watchers and users, not address-only participants, and it would need a second path anyway.

## 10. Escalation sync through the notifier

- **Decision**: Comments on escalated issues and their close events are mirrored by a notifier implemented in `services/servicedesk`, registered in `services/notify`. It looks up the escalation link by target issue ID and returns early when there is none.
- **Rationale**: Gitea's notifier interface is the existing extension point for issue events, so no polling is needed. SC-005 asks for one minute, which a synchronous hook after save meets.
- **Verify**: the notifier interface methods in `services/notify/notify.go` used for new comments and status changes, and whether they run in the request or in a queue.

## 11. Remote images: egress policy transport with size and count limits

- **Decision**: Remote image downloads use `egress.NewSecurityPolicy("service-desk-image")`. It applies the instance egress mode, the security allow-list, local-address rules and `proxy.Proxy()`. The 10 s timeout, 20 images per message and 5 MB per image are set in the new `service_desk` settings. A download that fails or returns a non-image writes a placeholder attachment (FR-030).
- **Rationale**: The policy already covers proxy settings and private/loopback addresses for other outbound fetches (`services/migrations`, `routers/web/auth/oauth.go`), so FR-029 reuses existing controls. Verify the local-address rule for this mode in tests.
- **Alternatives considered**: A new HTTP client with its own dialer checks. Rejected: duplicates a security control.

## 12. HTML to Markdown

- **Decision**: Add `github.com/JohannesKaufmann/html-to-markdown/v2` (v2.5.3). Checked at planning time through the Go module proxy and the GitHub API: MIT license, not archived, last pushed 2026-12-24.
- **Rationale**: The repository has no HTML-to-Markdown converter. `github.com/Necoro/html2text` is already in `go.mod`, but it produces plain text, and FR-005 requires Markdown. An HTML-to-Markdown library is the only option that meets FR-005 without writing a converter.
- **Alternatives considered**: `html2text` for plain-text bodies. Rejected: breaks FR-005. A hand-written converter. Rejected: a converter for email HTML is error-prone and is exactly the kind of code the project avoids.
- **Action**: `go get` the module, then `make tidy` (AGENTS.md: after `go.mod` edits). Recorded in the implementation PR.

## 13. Metrics without new infrastructure

- **Decision**: FR-042 counters are derived from data the feature already stores: `service_desk_request` (source, first public reply time, customer reopen count) and `service_desk_escalation` rows. They are shown on the desk settings page and in the desk configuration API response. No Prometheus metric is added.
- **Rationale**: Per-desk labels would produce high-cardinality Prometheus series, and median time to first reply needs per-request data. Storing the timestamps once on the request is simpler.
- **Alternatives considered**: Prometheus counters and histograms with a desk label. Rejected for cardinality.

## 14. Portal sign-in and session

- **Decision**: A sign-in link is 32 random bytes encoded in the URL. Only its SHA-256 hash is stored in `service_desk_portal_signin` (spec: "only a hash of the link is stored"). Consuming it sets `used_unix` with a conditional update (`WHERE used_unix = 0`) so it is single-use. Consuming it also sets a signed session cookie holding the address and an expiry equal to the configured link lifetime.
- **Rationale**: The conditional update makes single use hold under concurrent clicks.
- **Verify**: the cookie helpers in the existing web context and the `SECRET_KEY` usage for signing.

## 15. Web form and captcha

- **Decision**: The desk web form is a route under the repository (`/{owner}/{repo}/desk/new`). Captcha uses the instance's existing captcha settings in `modules/setting/service.go` and the existing captcha verification in `services/context` / `routers/web/auth` (verify the exact helper). A failed captcha re-renders the form with the input kept (spec US6).
- **Alternatives considered**: A separate public domain or route. Rejected: the spec asks for one URL per desk.
