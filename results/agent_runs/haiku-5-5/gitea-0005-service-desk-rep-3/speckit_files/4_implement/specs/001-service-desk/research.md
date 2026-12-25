# Research: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each decision was checked against the repository at the commit this plan was written on. File references are project-relative.

## Prior art

- **GitLab Service Desk** gives each project an address with a `+%{key}` placeholder, where the key selects the project and issue, and it reads reply keys from `Delivered-To`, `References` and `To`. It keeps the service desk mailbox separate from general incoming mail, and internal notes are invisible to external users. Source: [GitLab Service Desk docs (archived 15.10)](https://archives.docs.gitlab.com/15.10/ee/user/project/service_desk.html), [Configure Service Desk](https://docs.gitlab.com/ee/user/project/service_desk/configure.html). The design follows the reply-key and header approach and keeps one IMAP mailbox per instance, as Gitea already does.
- **Gitea itself** already implements reply-by-email for issues: `services/mailer/token/token.go` (HMAC tokens keyed by the user's `Rands`) and `services/mailer/incoming/incoming.go` (IMAP loop). Desk intake extends these rather than adding a second mail path.
- `gh` is not installed in this environment, so Gitea's own pull requests and issues could not be searched. This is a gap in prior art; the design relies on the repository code above.

## R-001: Desk is a repository unit; settings live in the unit config

**Decision**: Add `unit.TypeServiceDesk` as value 11 in `models/unit/unit.go`, append it to `AllRepoUnitTypes`, and add a `Units` entry. Store the desk settings (auto-reply template, web form on/off, remote images on/off) in the unit's config JSON through a new `ServiceDeskConfig` in `models/repo/repo_unit.go`, following how `IssuesConfig` and `ActionsConfig` are stored. The desk is enabled when the repository has this unit enabled.

**Rationale**: FR-029 needs a unit whose team permission means "agent", and FR-028 needs the settings to be repository-admin only. Unit configs already give per-unit JSON storage, so no settings table or migration is needed for them. `AllRepoUnitTypes` is what team access checks use (`models/perm/access/repo_permission.go`, `routers/web/org/teams.go`), so the grant works without extra permission code.

**Alternatives rejected**:
- A separate `desk` settings table: adds a migration and a second enablement flag that can disagree with the unit.
- Reusing `TypeIssues`: would give agents access to all issues and break FR-030.
- Default-enabling the unit: rejected; `NotAllowedDefaultRepoUnits` is for units that cannot be defaults, and FR-036 requires off-by-default at the instance level, with the desk unit off unless a repository admin enables it. The unit is not added to `DefaultRepoUnits`.

## R-002: Agent access and visibility

**Decision**: An agent is a user with write or higher access to `TypeServiceDesk` through a team or direct grant (the existing permission check). Desk requests are hidden from non-agents by excluding them in `models/issues/issue_search.go` through a subquery on `desk_request`, used by the repository issue list, user dashboards and the API list. Repository watch notifications for new desk requests are sent only to agents. Internal notes are filtered in comment loading for web and API for users without agent access.

**Rationale**: FR-030 and FR-031 need hiding at every read path, not only in the Desk view. Dashboards and the issue indexer are the easy-to-miss paths: an unfiltered dashboard would show customer requests to any repository reader.

**Alternatives rejected**: Filtering only in the router: leaves the API, dashboards and search open. A separate issue type: needs changes to every issue query.

**Open risk**: The issue indexer (keyword search) also returns desk requests. The implementation must filter search results the same way; this is listed in the tasks step as a separate item.

## R-003: Desk address uses the repository ID

**Decision**: The per-repository desk address comes from `[email.incoming] DESK_ADDRESS` with a placeholder `%{desk}` replaced by the repository ID (for example `desk-%{desk}@support.example.com` → `desk-42@support.example.com`). The config check mirrors `checkReplyToAddress` in `modules/setting/incoming_email.go`.

**Rationale**: `owner-repo` names are ambiguous (owner `a-b` with repo `c` and owner `a` with repo `b-c` produce the same string), and repository names can contain `.`, `-` and `_`. The ID is unique and stable across renames. The admin can still forward a friendly support address to it. The spec says the desk address is "its own desk address" (FR-001) and does not mandate a name format.

**Alternatives rejected**: Name-based addresses: ambiguous; would require escaping or a lookup table. Storing a random address per desk: adds state for no gain, since the ID is already unique.

## R-004: HTML-to-Markdown dependency

**Decision**: Add `github.com/JohannesKaufmann/html-to-markdown/v2` for converting HTML-only mail bodies (FR-004). The module resolves through the Go module proxy (`v2.5.3` is listed), so the dependency is available. Its license and upstream commit are checked at PR time, as `docs/guidelines-backend.md` requires for `go.mod` changes.

**Rationale**: The repository's only HTML tool, `github.com/Necoro/html2text` (in `go.mod`), produces plain text, which does not meet "readable Markdown". Writing a converter for links, images, lists and tables would be a large amount of code.

**Alternatives rejected**: `html2text` (plain text output); a hand-written converter (more code and more edge cases to maintain); no conversion (inline HTML in the body, which fails "readable Markdown").

## R-005: Reply secret carried in the reply address

**Decision**: The desk reply token is a new token version in `services/mailer/token/token.go`, not the user-HMAC format. Its payload is: version byte `2`, repository ID, issue index and a 16-byte random secret, packed with `util.PackData` and encoded in base32 without padding, like the existing tokens. The reply address is `reply-<token>@<domain>` through the existing `ReplyToAddress` placeholder. The database stores only a SHA-256 of the secret (`desk_request.reply_secret_hash`). Decoding checks the version byte first; version 1 tokens keep the user-HMAC path unchanged.

**Rationale**: The existing token needs an active user and its HMAC uses `user.Rands`. Anonymous customers have no user, so the desk token must be verifiable from the database alone. Storing a hash means a database read does not reveal working reply addresses. Packing a 16-byte secret plus two integers stays under the 64-character local-part limit (about 48 characters after base32), so customers can copy the address.

**Alternatives rejected**: A server HMAC key (`SECRET_KEY`) over repo and index: rotating the key would break every outstanding reply address, and it gives no per-request secret. Plain `reply-<repo>-<index>` as in the PRD: guessable, which the spec rejects (FR-011).

## R-006: Threading and deduplication use stored Message-IDs

**Decision**: Desk mail uses a random Message-ID per message (`<desk.<22 random base32 chars>@<AppDomain>>`), stored in `desk_message` with its direction. FR-013 threading looks up the `In-Reply-To` and `References` IDs in `desk_message`. Inbound Message-IDs are inserted into the same table with a unique index, so a re-delivered message is ignored (edge case: duplicate delivery). Desk mail does not reuse `generateMessageIDForIssue` in `services/mailer/mail_issue_common.go`, because that ID is `owner/repo/issues/N`, which is guessable.

**Rationale**: Deterministic IDs would let anyone who knows a request number add themselves as a participant through threading headers, which contradicts SC-008. Random IDs are shared only with participants.

**Alternatives rejected**: Reusing the existing issue Message-IDs: guessable. Dedup by subject and sender: wrong for legitimate repeat messages.

**Security tension recorded**: FR-013 allows a threaded message to add a participant without the reply secret. Anyone who obtains a request's Message-ID, which participants already receive, can use it. SC-008 says no append or participant addition succeeds without the secret. The design implements FR-013 as written and flags the tension for the security review.

## R-007: Intake is one service with idempotent insertion

**Decision**: Email and web-form intake call one function, `services/desk.Intake`. It (1) uploads attachments through the existing attachment path, (2) fetches remote images (R-008), (3) inserts the issue, `desk_request`, reporter and `desk_message` rows in one `db.WithTx`. The unique `desk_message.message_id` index is what prevents a second request for a re-delivered email. Uploaded attachments from a failed transaction are left unlinked, the same as existing comment attachments on failure.

**Rationale**: `processMessages` in `services/mailer/incoming/incoming.go` marks a message handled only after the handler succeeds, so a failed message is retried. The transactional insert with a unique key makes the retry safe. Attachment storage is not transactional in Gitea, so orphan uploads are accepted instead of adding a cleanup job.

**Alternatives rejected**: Insert the request first and deduplicate later: creates duplicates on retry. A queue for intake: the IMAP loop already serializes intake; a queue would add delay against SC-001 without removing the need for idempotency.

## R-008: Remote images are fetched inline with a dedicated egress policy

**Decision**: Fetch remote images during intake, up to 4 at a time, each with a 10-second timeout, at most `[service_desk] REMOTE_IMAGE_LIMIT` (default 20) per message and `REMOTE_IMAGE_MAX_SIZE` (default 5 MB) per image. Requests use a dedicated `egress.NewDeskImagePolicy()` in `modules/egress/policies.go`, built with `policy.NewPolicy` and `policy.WithLocalNeedsIPAllow()` and no allow list, so private, loopback, link-local and CGNAT addresses are refused (`modules/egress/policy/policy.go:59`). A refused or failed fetch produces an `image-unavailable` attachment (URL, status, first 2 KB) and the body links to it.

**Rationale**: The egress layer already enforces address checks on every outbound dial, so FR-009 relies on code that already exists and is tested, not on a new URL parser. Four in parallel bounds worst-case intake at about 50 seconds for 20 images, which keeps the IMAP loop responsive.

**Alternatives rejected**: The webhook or migration policies: they allow operator-configured hosts and would weaken FR-009. Asynchronous download via a queue: the body must be rewritten after the request is created, which adds a second write path for no spec benefit.

## R-009: Escalation creates the issue as the desk bot, without a team grant

**Decision**: Each owner has one desk bot (`user.UserTypeBot`, `ProhibitLogin = true`), created on first use. Escalation checks that the agent can write to the desk repository, that the target has the same owner and an enabled issues unit, and then creates the issue through the existing issue service with the bot as author. The bot is not added to any team. Labels that do not exist in the target are created by the bot, and failure to create one is logged and skipped (spec edge case).

The mirror works through the existing notifier mechanism (same pattern as `services/audit/notifier.go`): when a comment is created on, or the state of, an issue that has a `desk_escalation` row changes, a matching internal note is added to the request, prefixed with the commenter's display name.

**Rationale**: FR-020 needs a write in another repository without agent access to it. The spec's option (add the bot to the owner's Owners team) gives write access to every repository of the owner, which the spec flags. The service-layer write keeps that write scoped to the single issue creation. The agent's check happens in the desk handler, where the agent's own permissions are visible.

**Trade-offs**: The bot can write to the target only through this code path; there is no ongoing access. Escalated issues show the bot as author. The mirror depends on the notifier running in the target's transaction context, which the implementation verifies in tests.

**Alternatives rejected**: The Owners team grant (spec option; too broad). An unprivileged bot per repository (more accounts and grants for the same result).

## R-010: Quick actions run only for agents

**Decision**: Quick actions are parsed from lines that consist only of a command, in an agent's public or internal comment, after the comment is saved (`services/desk/quickactions.go`). For email replies, the sender must resolve to an agent through `user_model.GetUserByEmail` (which covers activated secondary addresses, `models/user/user.go:1396`). Customers, including registered ones who are not agents, never run quick actions.

**Rationale**: FR-018 and the spec's "a customer who emails /close must not change a request". Quick actions after save mean a failed action does not block the comment.

**Alternatives rejected**: Parsing before save: a failing action would lose the comment. Allowing `/close` from the reporter: the spec forbids it.

## R-011: One escalation per request

**Decision**: A request has at most one escalation (`desk_escalation.issue_id` unique). A second `/escalate` on the same request is refused with a message that names the existing target.

**Rationale**: The spec describes a single escalation ("Escalated to owner/repo#88"), and the request view shows one state. Multiple escalations would need per-target state and mirrors. This can be added later without breaking data, since the table can drop the unique index.

## R-012: Portal sign-in links, sessions and the reserved name

**Decision**: A portal sign-in link is a random 32-byte token sent to the address by the mailer queue. The database stores its SHA-256 (`desk_portal_link.secret_hash`), an expiry (`created + 168h`, from `[service_desk] PORTAL_LINK_LIFETIME`) and `used_unix`. Redemption is one conditional update (`WHERE used_unix = 0 AND expires_unix > now`), so a second use affects zero rows. The page responds the same way for known and unknown addresses, and the mail is sent asynchronously through the queue, so response timing does not reveal whether an address has requests. A portal session stores the email in `modules/session` with a 24-hour expiry (the spec's Assumptions). The portal lives under `/desk/portal`, and `desk` is added to the reserved owner names so `/desk` cannot collide with `/{owner}/{repo}`.

**Rationale**: Conditional update gives single use without locks, as `docs/guidelines-backend.md` suggests for read-then-write logic. Reusing `modules/session` avoids a new session store.

**Alternatives rejected**: A JWT: no revocation and no single use. Storing the raw token: a database read would reveal live sign-in links.

## R-013: Metrics are derived from request rows

**Decision**: The counters in FR-034 are computed from `desk_request` and related rows, not stored as separate counters: requests by `source`, escalations from `desk_escalation`, customer reopens from `desk_request.customer_reopen_count`, and median first-response time from `first_response_unix - created_unix` computed in Go over the rows for the period. No Prometheus labels are added per desk, because labels per repository are unbounded.

**Rationale**: Gitea's metrics module is used for instance-level values; per-desk series would grow with the number of repositories. Derived values are always consistent with the requests.

**Alternatives rejected**: Counter tables: duplicate state that can drift from the requests. Per-desk Prometheus series: unbounded cardinality.

## Security review items

The spec flags four decisions for review. The design status for each:

1. **Reply address secret (FR-011)**: implemented as R-005. Needs human review of the token layout.
   Status: implemented per R-005 (version 2 token, 16-byte secret, hash stored). Open for a human decision.
2. **Sender authentication not verified (FR-003, FR-015)**: unchanged. A spoofed email can still be attributed to an account, as the spec accepts for 1.27.
   Status: unchanged; intake makes no SPF, DKIM or DMARC check. Open for a human decision.
3. **Escalation comments visible to agents (FR-021)**: unchanged; agents see mirrored content of repositories they cannot open, as the spec states.
   Status: implemented as the spec states; agents see the mirrored escalated issue. Open for a human decision.
4. **Broad Owners-team grant for the desk bot**: replaced by R-009. The bot gets no team grant; escalation writes happen in service code.
   Status: implemented per R-009 (no team grant). Open for a human decision.

One new tension (R-006, FR-013 versus SC-008) also needs a human decision before implementation of threading.

Status (FR-013 versus SC-008): threading implemented per R-006 (random Message-IDs stored in `desk_message`). Open for a human decision.
