# Research: Service Desk

**Feature**: `001-service-desk` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md)

Each section records a decision, why it was made, and what else was considered. Code references point at the current tree and were checked during planning.

## Prior art

- **GitLab Service Desk** is the closest model ([configure](https://docs.gitlab.com/ee/user/project/service_desk/configure.html), [external participants](https://docs.gitlab.com/user/project/service_desk/external_participants/), [incoming email](https://docs.gitlab.com/administration/incoming_email/)).
  - It routes mail through one `%{key}` placeholder address and authors tickets as an internal "Support Bot" user.
  - Tickets are confidential by default and comments can be internal notes. External participants get only public comments.
  - It adds at most 10 external participants per ticket, and a per-issue reply key identifies the ticket.
  - This plan follows the same shape: a system bot author, confidential requests, internal notes, a 10-participant cap and a per-request reply key.
- **GitHub** has no service desk. Its only related concept is issue visibility tied to repository access, which this feature deliberately does not rely on.
- **Gitea today** has no confidential issues and no internal comments. GitLab migration drops both: `services/migrations/gitlab.go:405` skips confidential issues and `:497` skips internal notes. Incoming mail only accepts per-user signed tokens (`services/mailer/token/token.go`).

## R1. Where the desk configuration lives

- **Decision**: A new table `service_desk`, one row per repository, with a unique `address_token` column. A new repo unit `TypeServiceDesk = 11` (`models/unit/unit.go`) carries the permissions only.
- **Rationale**:
  - FR-007 needs a desk address that is unique across the instance. That requires a uniquely indexed column, which a `repo_unit.config` JSON blob cannot provide.
  - The unit is still needed so teams can be granted Write on it (FR-005). It also shows up in the team UI without template changes (`templates/org/team/new.tmpl` loops over `unit.Units`).
- **Alternatives considered**: storing the config in a `ServiceDeskConfig` on `repo_unit` was rejected because it can't enforce uniqueness or look up an address in O(1).

## R2. Who is a desk agent

- **Decision**: `access_model.Permission.IsDeskAgent()` returns `CanWrite(unit.TypeServiceDesk) || CanWrite(unit.TypeIssues)`. "Choose agent teams" in desk settings writes `team_unit` rows with `TypeServiceDesk`/`AccessModeWrite`, so there is no separate agent-team table.
- **Rationale**:
  - FR-006 lists three sources of agents. Team membership and team unit write collapse into one if the settings page just edits the team's unit mode.
  - Read on any unit is granted automatically on public org repos (`repo_permission.go:487`, `minAccessMode`). So agent status must be keyed on Write, never Read.
- **Public access**: the unit must never be exposed through anonymous or everyone access.
  - `routers/web/repo/setting/public_access.go` has a hard-coded unit list, and `TypeServiceDesk` is not added to it.
  - `applyPublicAccessPermission` only ever grants Read, so it can never grant agent status.
- **Alternatives considered**: a `service_desk_team` table. It duplicates the team-unit mechanism and would need its own permission path.

## R3. Marking requests and internal notes

- **Decision**:
  - Add `issue.is_desk_request` (bool, indexed) and `comment.is_internal` (bool).
  - Request metadata lives in a new table `desk_request`, keyed by issue ID.
- **Rationale**:
  - Every visibility filter (issue search, dashboards, feeds, indexer, notifications) already joins or loads the `issue` and `comment` rows.
  - A column lets a single SQL condition hide desk requests: `issue.is_desk_request = false OR issue.repo_id IN (agentRepoIDs)`. The same goes for internal comments: `comment.is_internal = false` unless the viewer is an agent.
  - A side table alone would force a join into dozens of queries.
- **Alternatives considered**: a side table only, rejected for the reason above. Reusing `OriginalAuthor*` fields to mark email content was rejected because that field means "migrated from another forge".

## R4. Computing the agent condition for list queries

- **Decision**: `servicedesk.AgentRepoIDs(ctx, doer)` loads every repository that has a `service_desk` row and is readable by the doer. For each it calls `access_model.GetUserRepoPermission(...).IsDeskAgent()`, and the result is memoized in the request context cache. List queries then use `builder.In("issue.repo_id", ids)`.
- **Rationale**:
  - Desk repositories are few, typically a handful per instance.
  - Reusing the canonical permission computation avoids a second, hand-written SQL notion of "write on unit X". That second notion would be a likely source of leaks, given owners, admin teams and collaborator modes.
  - The existing `userOrgTeamUnitRepoBuilder` (`models/repo/repo_list.go:304`) only checks for access above None.
- **Alternatives considered**: a pure SQL condition extending `userOrgTeamUnitRepoBuilder` with a mode threshold. It could be added later if instances with hundreds of desks appear. That is not a realistic 1.27 scale, so it is noted, not built.

## R5. Visibility enforcement surfaces

- **Decision**: Enforce at these choke points rather than per handler, and add one integration test that walks every surface (SC-003).

| Surface | Choke point | Change |
|---|---|---|
| Single issue (web) | `routers/web/repo/issue.go` `GetActionIssue` / `getActionIssues`, `ViewIssue` | 404 when `issue.IsDeskRequest && !perm.IsDeskAgent()` |
| Single issue (API) | `routers/api/v1/repo/issue*.go` getters, `services/convert/issue.go` | same, via helper `issue_service.CanViewIssue(ctx, doer, perm, issue)` |
| Issue lists, dashboards | `models/issues/issue_search.go` `applyConditions` | new `IssuesOptions.DeskAgentRepoIDs` → condition from R3 |
| Indexer | `modules/indexer/issues/internal/model.go` | `IndexerData.IsDeskRequest`; internal comments excluded from indexed comment text (`util.go:32-40`); `SearchOptions.DeskAgentRepoIDs`; bump the Elasticsearch and Meilisearch index versions |
| Comments | `services/issue/comments.go:205` `FilterReadableComments` | drop `IsInternal` for non-agents; drop cross-reference comments whose source issue is a desk request the doer can't see |
| Comment API | `routers/api/v1/repo/issue_comment.go` repo-wide list | `FindCommentsOptions.ExcludeInternal`, plus the desk issue filter |
| Attachments | `services/repository/repository.go:214` `GetAttachmentLinkedTypeAndRepoID`, `routers/web/repo/attachment.go` | also consider `CommentID`; deny for internal comments and desk requests to non-agents; portal and My-requests have their own serving path |
| Feeds / RSS / profile | `services/feed/feed.go:37` `notifyWatchers` | for desk requests, insert action rows only for agents and never for the org or public actor profile; the internal flag makes the comment invisible to non-agents |
| UI notifications | `models/activities/notification_list.go:73` | filter receivers to agents for desk requests and internal comments |
| Gitea mail | `services/mailer/mail_issue.go:147` | per-recipient `IsDeskAgent` check for desk requests; internal comments never mailed to non-agents (covers a registered reporter who is the poster) |
| Mentions | `models/issues/issue_update.go:575` `ResolveIssueMentionsByVisibility` | only agents can be mentioned on desk requests |
| Markdown issue refs | `services/markup/renderhelper_issueicontitle.go` and `GetIssueInfo` | treat desk requests as unreadable for non-agents |
| Webhooks | `services/webhook/notifier.go` | existing events still fire (FR-043); `api.Comment` gets `is_internal`; webhooks are admin-configured, so they are trusted |
| Projects, timeline helpers | `services/projects/issue.go`, `routers/common/issue_filter.go` | use the same issue condition |

- **Rationale**: The research found no existing per-issue visibility. The table lists every surface found to read issues or comments. Most surfaces funnel through `FilterReadableComments`, `IssuesOptions` and the indexer.
- **Independent of the instance toggle**: Filtering always applies to `is_desk_request` rows, even when `[service_desk] ENABLED = false`, so disabling the feature never exposes requests (Story 7 scenario 5).

## R6. Desk bot identity

- **Decision**: A new in-memory system user `gitea-service-desk` (ID `-6`, `UserTypeBot`). It sits next to `ActionsUserID = -2` and the other system users in `models/user/user_system.go:50-53`. Its permission is computed contextually in `access_model`:
  - Issue write in repositories with an enabled desk.
  - Issue and label write in a repository only during an escalation call for a configured target of the desk being escalated.
  - Nothing anywhere else.
- **Rationale**:
  - The spec's entity says "a non-login account per owner". A per-owner database user would consume user names, could collide with existing ones, and could have passwords or tokens added to it.
  - A system user cannot sign in, owns nothing, and has no grants that could be widened by mistake. That meets the security goal of the spec (deviation #4) better.
  - Actions uses the same pattern (`GetDoerPermissionUser`, `user_system.go:118`).
  - This deviates from the "per owner" wording but not from its intent. The display name in issues remains "Service Desk".
- **Alternatives considered**: a per-owner `UserTypeBot` database row, rejected because of name collisions and the risk of extra privileges being granted to it. Making the bot an org owner was rejected by the spec.

## R7. Email-originated authorship

- **Decision**: Email, web-form (signed-out) and portal content is posted with `poster_id = -6` (the desk bot). A new table `desk_message` records, per issue or comment: `from_email`, `from_name`, `linked_user_id`, `source` (email/web/portal), and the inbound `Message-ID`. The UI shows "received by email from `name <address>`" (plus the linked account, for agents).
- **Rationale**:
  - FR-010 and FR-020 forbid posting as the account.
  - A side table keeps addresses out of the core `comment` table and makes the Message-ID available for outgoing `References` (FR-040).
  - Signed-in web-form submissions are authored by the user (FR-037), so they get no bot authorship.
- **Alternatives considered**: `OriginalAuthor` fields, rejected because they carry migration semantics and would show on non-desk surfaces.

## R8. Address formats and routing

- **Decision**: All desk addresses reuse `[email.incoming] REPLY_TO_ADDRESS` with its single `%{token}` placeholder (`modules/setting/incoming_email.go`).
  - **Desk address token**: `desk-<owner>-<repo>`, lower-cased. It is stored in `service_desk.address_token` when the desk is enabled. Uniqueness is enforced by a unique index, and the stored value is not re-derived after renames.
  - **Request reply token**: `req-<key>`, where `<key>` is 26 lower-case base32 characters (128 bits from `crypto/rand`). It is stored in `desk_request.reply_key` with a unique index. Regenerating replaces it (FR-008).
  - **Per-user tokens**: unchanged. They are base32 with no `-`, so `extractToken` results containing `-` never reach `token.DecodeToken`. This keeps FR-007's "existing addresses keep working".
- **Routing**: In `services/mailer/incoming/incoming.go`:
  1. `searchTokenInHeaders` is extended to also scan `Cc` for desk tokens only (edge case "desk address only on Cc / Delivered-To").
  2. A token with prefix `desk-` or `req-` is dispatched to `servicedesk.HandleIncoming`. Otherwise the existing per-user path runs.
  3. Mail to unknown or disabled desk tokens is marked handled and dropped, with a debug log. Today it stays unread forever.
- **Why the reply key is stored in plain text**: Outgoing mail must embed the reply address, so the key cannot be hashed. Its sensitivity equals the thread contents it gives access to, which are already in the same database.
- **Alternatives considered**:
  - HMAC-derived keys (secret + issue ID + generation) were rejected because they need a key-rotation story for no real gain.
  - `desk-<owner>-<repo>-<index>` (as in the PRD) was rejected by the spec.

## R9. Threading from the plain desk address

- **Decision**:
  - Desk mail Message-IDs reuse `generateMessageIDForIssue` (`services/mailer/mail_issue_common.go:280`, `<owner/repo/issues/N[/comment/ID]@domain>`).
  - On inbound mail to a desk address, `In-Reply-To`/`References` are parsed with the same format. If they point to a desk request in the same desk *and* the sender (lower-cased, display name ignored) is already a participant, the message is threaded. Otherwise a new request is created (FR-018).
  - Inbound Message-IDs stored in `desk_message` are also matched, since customers reply to their own thread.
- **Rationale**: Header threading is useful for mail clients that drop `Reply-To`, and the participant check closes the forgery path.

## R10. Outgoing desk mail

- **Decision**: A new `services/servicedesk/mail.go` builds customer mail separately from `mailIssueCommentToParticipants`:
  - **Sender**: `From: "<repo name>" <FROM_EMAIL>`, `Reply-To` and `List-Post` set to the request reply address.
  - **Threading headers**: `Message-ID`/`In-Reply-To`/`References` from R9, with `References` also listing the first inbound Message-ID.
  - **Auto-reply marking**: acknowledgements carry `Auto-Submitted: auto-replied`. No outgoing mail sets this header today.
  - **Quoting**: only the previous *public* message is quoted (FR-039).
  - **Quick actions**: quick-action lines are stripped from customer copies (FR-026).
  - **Sending**: through the existing `mailer.SendAsync` queue.
  - **Gitea notification mail**: normal Gitea mail to agents (watchers) still goes through the existing path, filtered by R5.
- **Rationale**: Customer mail has different recipients, headers and content rules. Mixing them into the per-user batch path would be harder to verify for leaks.

## R11. HTML-only email to Markdown

- **Decision**: Add `github.com/JohannesKaufmann/html-to-markdown/v2` (MIT) as a dependency, used only for HTML-only messages. The result is rendered through the normal Markdown sanitizer.
  - `cid:` images are resolved against `env.Inlines` (enmime) and stored as attachments.
  - The converted `![](url)` references are rewritten to attachment links.
- **Rationale**:
  - `go.mod` has `Necoro/html2text` only, and it produces plain text. It would lose links, lists and images, which FR-013 and FR-014 need.
  - Writing a converter on `golang.org/x/net/html` is more code than the feature warrants.
- **Alternatives considered**: `html2text`, rejected because it is lossy. Rendering raw sanitized HTML was rejected because comments are Markdown.
- **Dependency rule**: The `go.mod` change must be justified in the PR (docs/guidelines-backend.md).

## R12. Remote image download (SSRF-safe)

- **Decision**: A unique queue `service_desk_images` (`modules/queue.CreateUniqueQueue`) processes one item per comment after the request is created (SC-002 asks for images within 2 more minutes).
  - **Transport**: an `http.Client` whose transport comes from `egress.NewSecurityPolicy("service-desk-images")` (`modules/egress/policies.go:107`).
    - It honours `[security] EGRESS_MODE`/`ALLOWED_HOST_LIST`.
    - Private and loopback addresses are refused unless they are allow-listed.
    - The dial-time IP check covers redirects and DNS rebinding (`policy.go:200-242`).
  - **Limits**:
    - The timeout is 10s.
    - Bodies are read through `io.LimitReader` capped at `MAX_REMOTE_IMAGE_SIZE + 1`.
    - At most `MAX_REMOTE_IMAGES` images are downloaded per message.
    - Content is sniffed with `modules/typesniffer` and only `image/*` (excluding SVG) is kept.
  - **Failures**: they become `> Image not downloaded: <url> (<reason>)`, with reasons `timed out`, `not an image`, `too large`, `HTTP <code>`, `blocked by host policy` or `limit reached`.
  - **Proxy**: with an HTTP proxy configured, destination filtering is left to the proxy (spec deviation #8 notes this).
- **SVG**: SVG is excluded because it can carry scripts and is not needed for screenshots.

## R13. Portal sign-in links and sessions

- **Decision**: A new table `desk_portal_token` with columns (id, `lower_email`, `token_hash` sha256, `expires_unix`, `used_unix`).
  - The link is `/-/desk/portal/login?token=<id>:<secret>`, with a 32-byte secret, following `services/auth/auth_token.go` (`CheckAuthToken`, `generateTokenAndHash`).
  - Redemption is a conditional `UPDATE ... SET used_unix = now WHERE id = ? AND used_unix = 0`, which makes the link single-use without `ForUpdate` (works on all DBs; guidelines-backend.md "Guard read-then-write logic").
  - The session stores `serviceDeskPortalEmail` and `serviceDeskPortalSeen`. On every request, a `serviceDeskPortalSeen` older than 24h ends the portal session. The session is regenerated on sign-in. Storing anonymous keys follows the precedent at `routers/web/auth/2fa.go:38`.
  - Signing in confirms the address: `desk_request.address_confirmed` is set for requests where the address is the reporter (FR-036).
- **Rate limiting**: there is no rate limiter in the tree. Link requests use the cache-counter pattern of `MailResendLimit_` (`routers/web/auth/auth.go:754`), with keys `DeskPortalLinkEmail_<sha256(email)>` and `DeskPortalLinkIP_<ip>`. Allowance: 3 links per address per hour and 20 per client IP per hour. The same pattern is used for web-form submissions per IP (10 per hour). These values are constants, not settings.
- **Alternatives considered**: stateless HMAC time-limit codes (`GenerateUserTimeLimitCode`), rejected because they cannot be single-use (there is a TODO in `modules/base/tool.go`).

## R14. Quick actions

- **Decision**: A new parser in `services/servicedesk/quickaction.go` recognizes whole lines matching `^/(close|reopen|label|assign|escalate)\b(.*)$`. Lines inside fenced code blocks are ignored.
  - Actions run after the comment is saved, as the agent, through the existing services: `issue_service.ChangeStatus`, `issue_service.AddLabels`, `issue_service.ChangeAssignees`, and `servicedesk.Escalate`.
  - Failures are reported back to the agent as a flash message (web) or an internal note (email path).
  - Quick-action lines are stripped from customer copies only. The stored comment keeps them for the audit trail.
  - Scope: comments by agents on desk requests, from the web UI or the per-user reply address (FR-033). The per-user reply path is authenticated by `token.DecodeToken`'s HMAC.
- **Rationale**: Nothing like this exists in the tree. Limiting it to desk requests keeps the change from affecting all issues.

## R15. Escalation

- **Decision**: `servicedesk.Escalate(ctx, agent, request, targetRepo, summary)`:
  1. Check that `targetRepo` is in `service_desk_escalation_target` for the request's desk.
  2. As the desk bot, create the issue. The title is the request title. The body is the summary, "Escalated by @agent from <request link>", and labels found or created by name in the target.
  3. Insert a `desk_escalation` row (target repo ID, issue ID, `last_title`, `last_is_closed`).
- **Target state changes**: A `servicedesk` notifier (embedding `notify.NullNotifier`) implements `IssueChangeStatus`, `IssueChangeTitle` and `DeleteIssue`. For an issue that is the target of an escalation, it updates the `last_*` fields and posts an internal note as the bot on the request (FR-029). Target deletion sets `target_unavailable`.
- **Comments**: Comments on the target are never copied.
- **Back-link**: The link in the target issue points to the request URL. Engineers who are not agents get a 404 there, which is expected.
- **Adding targets**: FR-028 is checked with the admin's own `GetUserRepoPermission(target).CanWrite(TypeIssues)`. The issues unit is checked as well, since the bot needs it enabled.

## R16. Metrics (FR-044)

- **Decision**: `desk_request` stores `first_response_unix`, `customer_reopen_count`, `waiting_on_customer` and `last_activity_unix`. These are updated on each message in the same transaction.
  - The stats page computes source counts, the escalated count and the reopen total with `COUNT`/`SUM`.
  - The median first response is computed in Go over the `first_response_unix - created_unix` values of the last 1000 responded requests. The cap keeps the query bounded; a median over the most recent window is what agents care about.
- **Customer replies on closed requests**: A customer message on a closed request reopens it and increments `customer_reopen_count`. The spec measures "requests reopened by customers" but describes no mechanism. GitLab does the same for external participants (MR 137540). This is recorded here as a planning decision.

## R17. Configuration

- **Decision**: A new `[service_desk]` section in `modules/setting/service_desk.go`, loaded from `LoadSettings()`, and documented in `custom/conf/app.example.ini` (plus a docs-repo cheat-sheet PR):

| Key | Default | Requirement |
|---|---|---|
| `ENABLED` | `false` | FR-001 |
| `PORTAL_LINK_VALIDITY` | `168h` | FR-002, FR-031 |
| `MAX_REMOTE_IMAGES` | `20` | FR-002 |
| `MAX_REMOTE_IMAGE_SIZE` | `5 MiB` (`5 * 1024 * 1024`) | FR-002 |

- **Support aliases are per desk**: they are a `service_desk.support_aliases` column, edited in desk settings. Each organization forwards its own public address, so an instance-wide list doesn't fit multi-tenant instances.
- **Email intake**: it also requires `[email.incoming] ENABLED`. Settings show the desk address greyed out with a hint when incoming mail is off.

## R18. Webhooks and API

- **Webhook**: The new event `desk_request` follows the 13-step checklist from the infra research (`modules/webhook/type.go`, forms, templates, `modules/structs/hook.go`, `services/webhook/payloader.go`, and all provider converters).
  - Actions: `created`, `replied`, `escalated`.
  - `api.Comment` gains `is_internal`. Existing issue and comment events keep firing for desk requests (FR-043).
- **REST API**: Routes go under `/repos/{owner}/{repo}/service_desk` in the repo scope group (`routers/api/v1/api.go:1254`). The API reuses `IsDeskAgent` and `reqRepoAdmin`. `CreateIssueCommentOption` gains an optional `internal` field so API clients can write internal notes. See [contracts/rest-api.md](contracts/rest-api.md).

## R19. Web routes for unauthenticated pages

- **Decision**: The web form and portal live under `/-/desk/...`, outside `context.RepoAssignment`.
- **Rationale**: Desk repositories are usually private, and `RepoAssignment` returns 404 to anonymous visitors. The web form loader resolves `{owner}/{repo}` and requires an enabled desk with the web form on, otherwise it returns 404 (Story 6 scenario 5). It exposes only the desk name.

## R20. Testing approach

- **Unit tests** (in-package `_test.go`):
  - Address and token parsing.
  - Quick-action parser.
  - Participant normalization and the 10-cap.
  - Auto-reply detection on desk paths.
  - HTML-to-Markdown with `cid:` rewriting.
  - Image downloader against `httptest` servers: redirect to loopback, non-image, oversize, timeout via a short test timeout.
  - Portal token single-use.
  - Metrics.
- **Integration tests** (`tests/integration/service_desk_*_test.go`):
  - Inbound mail is driven by calling the incoming handler with a parsed envelope, not an IMAP server, as the existing `incoming_test.go` does.
  - Coverage: Stories 1–7, plus one leak test walking every R5 surface as a non-agent, a registered reporter and an anonymous visitor (SC-003, SC-006).
  - Fixtures go in `models/fixtures/` (new YAML for desk tables).
- **E2E** (`tests/e2e/service-desk.test.ts`): one test for agent queue → internal note → public reply, and one for portal sign-in → reply.
- **Migration test**: `modelmigration/v29/v370_test.go`.

## R21. Agent replies by email

- **Decision**: An agent's reply to a desk request through their per-user reply address is always stored as an internal note. Quick actions in it still run (FR-033).
- **Rationale**: Agents get notification mail for internal notes. If replying to one posted a public comment, an internal discussion could reach customers by accident, which breaks G4. The spec doesn't require public replies by email. The web UI and the API remain the way to answer customers.
- **Alternatives considered**:
  - Public by default, rejected because of the leak risk.
  - Inheriting public or internal from the comment being replied to, rejected as too easy to misread in a mail client.
