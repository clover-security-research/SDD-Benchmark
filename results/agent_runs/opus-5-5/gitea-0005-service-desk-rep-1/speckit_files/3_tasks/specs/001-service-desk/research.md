# Research: Service Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-12

No questions could be asked during planning, so every open point below is settled as a decision with its reason. Items marked **(decision)** go beyond what the spec states and should be confirmed at the 2026-12-17 design-partner review.

## Prior art

- **GitLab Service Desk**: requests are issues authored by an internal "support bot" user. Each issue has a random reply key used in the reply address. External participants are stored per issue and get every public comment by email. Internal notes are never emailed, and replies to an internal note are internal too. Reopening an issue when an external participant replies is an opt-in project setting (<https://docs.gitlab.com/user/project/service_desk/external_participants/>, <https://gitlab.com/gitlab-org/gitlab/-/merge_requests/137540>).
- **GitHub**: has no service desk. Its closest pattern is the GitHub Support portal (magic-link sign-in) and Discussions, so GitHub offers no API shape to follow for desk endpoints. Desk endpoints follow Gitea's own API conventions (`docs/guidelines-backend.md`).
- **Zendesk/Freshdesk**: "public reply" and "internal note" are two distinct, explicit composer actions. Requests reopen when the requester replies. Sign-in links in email are protected against link scanners with an interstitial confirmation.

## R1. Where requests live and how they are recognised

- **Decision**: A desk request is a normal `issue` row in the desk repository with a new `issue.is_desk_request` column. Desk-specific data lives in a side table, `service_desk_request`.
- **Rationale**: Reusing issues gives labels, assignees, attachments, comments, notifications, webhooks and the issue API for free (spec assumption "existing systems are reused"). A column on `issue` is needed because every generic read path must cheaply exclude requests (R3), the same way `is_pull` separates pulls.
- **Alternatives**: (a) a join-only marker, which needs a join in every query builder and the db indexer; (b) a separate entity, which would reimplement comments, attachments and labels.

## R2. Permission unit and who is an agent

- **Decision**: Add `unit.TypeServiceDesk` (value 11, name key `repo.service_desk`, URI `/desk`), not in `DefaultRepoUnits`. Its `repo_unit` row exists only while the desk is enabled. An **agent** is a user whose repository permission has `CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)` on an enabled desk repository. The unit is marked globally disabled when `[service_desk] ENABLED=false`. It is excluded from public-access settings (anonymous/everyone access is always None).
- **Rationale**: Public repositories give every signed-in user read on all units (`finalProcessRepoUnitPermission`), so read must never mean "agent". Basing agents on write means teams, collaborators, org owners and admins all work through the existing permission engine with no new ACL code.
- **"Choose agent teams" (FR-002)**: the desk settings page lists the owner's teams whose `team_unit` gives write on Service Desk. Selecting or deselecting one adds or removes the team on the repository (the existing `team_repo` mechanism, governed by `CanDoerManageOrgRepoCollaboratorTeam`). A team configured with only the Service Desk unit gets no code, pull or other-repository access (FR-003). For user-owned repositories, agents are added as collaborators instead, and the team picker is hidden.
- **Alternatives**: a `service_desk_agent_team` table checked separately. Rejected because it would bypass the permission engine and every unit check.

## R3. Hiding requests on every surface (FR-022, SC-003)

There is no single chokepoint today (inventory below), so the design combines **fail-closed defaults in list queries** with **one per-issue check helper** used by every loader.

1. **Lists, search and stats exclude requests by default.** `IssuesOptions` gains `DeskRequests DeskRequestFilter` (zero value `DeskRequestsExclude`, plus `DeskRequestsOnly`). `applyConditions` adds `issue.is_desk_request = false` unless the value is Only. Only the desk queue and the portal set Only, after their own access check. This covers repo and global issue lists, the dashboard, stats, the subscriptions page, `#` suggestions, posters, pins, the repo activity page, milestone pages and the db indexer backend.
2. **Code-search indexers skip requests**: `getIssueIndexerData` returns "delete" for desk requests, so bleve, Elasticsearch and Meilisearch never hold their content. No index version bump is needed. The desk queue's keyword search uses the DB issue search.
3. **Single-issue loaders** call the new `issue_service.CanDoerReadIssue(ctx, doer, perm, issue)`. For normal issues it keeps the unit check. For desk requests it requires an agent. It replaces the unit checks in:
   - web: `GetActionIssue`, `getActionIssues`, `prepareIssueViewLoad`/`ViewIssue`, `GetIssueInfo`, `getRepoIssueComment`, `issue_dependency.go`, `issue_pin.go`, `mention.go`, `issue_content_history.go`, `ChangeCommentReaction`, `GetCommentAttachments`;
   - API: `getRepoIssueByIndexForDoer`, `GetIssueComment`, `issue_reaction.go`, `issue_dependency.go getFormIssue`;
   - markup: `renderRepoIssueIconTitle`.
   The issue route groups are gated with `reqRepoIssuesReaderOrDeskAgent` in web and `mustEnableIssuesOrDeskAgent` in the API, so agents with only the Service Desk unit reach `/issues/{index}`. The loader then refuses them on non-request issues.
4. **Comments**: comments only exist on requests the reader can already see (agents), so no per-comment filter is needed on agent surfaces. `ListRepoIssueComments` (repo-wide API) excludes comments of desk requests for non-agents.
5. **Attachments**: `ServeAttachment` uses `CanDoerReadIssue` for issue-linked attachments. Portal downloads use their own participant-checked route.
6. **Feeds**: `services/feed` records no `action` rows for desk requests or their comments (no RSS, Atom, dashboard or profile exposure).
7. **Notifications**: for desk requests, `CreateOrUpdateIssueNotifications` and `mailIssueCommentBatch` replace `CheckRepoUnitUser` with the agent check. Mentions and assignments are restricted to agents. The web notification list re-checks agent status for desk-request threads.
8. **Cross-references**: no xref comments are created whose source is a desk request or its comment (they would show the request title on the target issue). References into a request are fine, because only agents see the request.
9. **Actions**: `services/actions/notifier.go` does not trigger workflows for desk-request events. Run payloads are readable by anyone who can read Actions, which on public repositories means everybody. **(decision)**
10. **Repo counters**: `num_issues`/`num_open_issues` exclude desk requests, so the Issues tab count does not reveal them.

- **Milestones and projects (decision)**: they are not offered on desk requests in 1.27. Project boards and milestone pages are shared with non-agents and would need per-card filtering. Labels and assignees are fully supported.
- **Pins and dependencies (decision)**: blocked for desk requests, because they appear on non-agent surfaces.
- **Participants never use the agent issue page.** Their only views are the portal and My requests, which render public messages from an allow-list (R6). This keeps FR-016 fail-closed.

## R4. Addresses, secrets and threading (FR-005, FR-012)

- **Decision**: Reuse the single IMAP mailbox and the `[email.incoming] REPLY_TO_ADDRESS` `%{token}` placeholder. The token slot carries one of three kinds, told apart before any decoding:
  - existing user tokens: base32, unchanged;
  - `desk-<key>`: the desk address;
  - `req-<secret>`: the request reply address.
  A hyphen never occurs in base32, so the kinds cannot collide.
- **Desk key**: stored in `service_desk.address_key` (unique) and generated once as `desk-<lowerowner>-<lowerrepo>`. If that is taken (the hyphen ambiguity `a-b/c` vs `a/b-c`) or longer than the local-part budget (64 chars minus the placeholder's surroundings), a truncated form plus `-` and 6 random base32 chars is used. Because it is stored, renames and same-owner transfers don't change it. Regenerating issues a new random-suffixed key, and the old key stops working.
- **Transfer to another owner (decision)**: the desk is disabled (settings kept, agent teams dropped, audit event). Its address key stays reserved so mail is not misrouted. The new owner's admin can re-enable it.
- **Request secret**: 26 lowercase base32 chars from `crypto/rand` (130 bits), unique column, never rotated (stable for the life of the request). Lookups are case-insensitive, because MTAs may lowercase local parts.
- **Message-IDs of desk mail**: `<desk.<secret>.<random>@AppDomain>`. A message to the plain desk address threads onto a request only if an `In-Reply-To`/`References` id matches that pattern, the secret resolves to a request, **and** that request belongs to the addressed desk. Gitea's existing `<owner/repo/issues/N@domain>` ids are guessable and are never trusted for desk threading.
- **Recipient headers searched**: To, Cc, Delivered-To, X-Original-To. Forwarding from a vendor alias often leaves the desk address only in the delivery headers.
- **Priority when several match**: request reply address > personal user token > desk address. Each message is handled exactly once.
- **Unknown or disabled targets**: when a key or secret is unknown, the desk is disabled or the request is deleted, the message is marked handled and dropped with an info log. Nothing is replied (spec: no backscatter).

## R5. Identity and authorship (FR-007, FR-008, FR-014, FR-017)

- **Decision**: messages identified only by From are authored by the owner's **desk bot**. A `service_desk_message` row records the sender address and name, and the agent UI shows "Jane Doe <jane@x>" in place of the bot. If the address is an activated email of an account (`user_model.GetEmailAddressByEmail` + `IsActivated`), the participant row gets `user_id` (My requests, one history), but authorship stays the bot. Quick-action lines are kept as plain text.
- **Authenticated channels**: a signed-in user submitting the web form or replying in My requests authors as themselves, and the reporter email is fixed to their primary email. Agents replying through their personal reply token (existing `ReplyHandler`) author as themselves and may use quick actions.
- **Agent replies by email are internal notes (decision)**: a reply to a notification is too easily sent without noticing the customer would see it. GitLab likewise keeps replies to internal notes internal. Agents publish customer replies from the web UI or API.
- **Desk bot**: `UserTypeBot`, `ProhibitLogin=true`, no password, no tokens, private visibility, email `<name>@<NoReplyAddress>`. Preferred name `<owner>-desk-bot`, falling back to `<owner>-desk-bot-<n>` up to 2..99 and then a random suffix. Created with a uniqueness check inside the transaction and never adopted from an existing account. Stored in `service_desk_bot` per owner.
- **Bot has no standing grants (FR-020)**: escalation and mirroring are performed by `services/servicedesk` calling issue and label service functions directly, with the bot as doer. Authorization is the desk's allow-list (R7) plus the acting agent's desk permission. The bot is never added as a collaborator or team member, so it has no admin or owner rights anywhere.

## R6. Public vs internal messages (FR-016)

- **Decision**: a comment on a desk request is public **only if** a `service_desk_message` row references it. Everything else (internal notes, mirrored engineering notes, label and assign events, xrefs) is internal. The portal, My requests, customer emails, the "previous public message" quote and "waiting on customer" all read from `service_desk_message` (allow-list). No `is_internal` column exists, so a forgotten filter can't leak.
- **Composer**: two explicit buttons on desk requests, "Reply to customer" and "Add internal note", with no default toggle. Internal notes get an "Internal" badge and a distinct background.
- **API**: `CreateIssueCommentOption` gains `public *bool`. On desk requests it defaults to internal (fail-closed), and on other issues it is ignored. `Comment` gains `internal` (always false on non-desk issues). `Issue` gains `desk_request`.
- **Customer reply to a closed request reopens it (decision)**: this is the behaviour of Zendesk and Freshdesk, and the spec's "reopened by customers" counter implies it. GitLab makes it optional. To keep 1.27's settings small it is always on, and the reopen is attributed to the desk bot and counted.

## R7. Escalation (FR-019 to FR-021)

- **Allow-list**: `service_desk_escalation_target(repo_id, target_repo_id, added_by_id)`. Adding requires desk admin on the desk repository **and** `perm.CanRead(TypeIssues)` on the target with issues enabled and the target not archived. Removal needs desk admin only. Both are audited.
- **Escalate**: the agent provides a summary. In one transaction the bot creates an issue in the target with title = request title and body = summary plus a back-link (`<desk repo>/issues/<n>`, which non-agents get a 404 on). Labels are matched by name and missing ones created with the source colour. A `service_desk_escalation` row is stored. A request can be escalated more than once, to different targets.
- **Mirroring**: notifier hooks on target issues (`CreateIssueComment`, `IssueChangeStatus`) look up escalations by `target_issue_id` and post an internal note on the request as the bot: "**{display name}** commented on owner/repo#88:" plus the quoted text, or "closed/reopened owner/repo#88". Attachments are not copied.
- **Status shown**: loaded live from the target issue on the request page, so state changes appear on the next view (SC-004: "within 1 minute"). If the target issue is gone (`DeleteIssue` notifier) or its repository changed, `is_unavailable` is set and mirroring stops.
- **Quick action `/escalate <owner>/<repo>`**: uses the comment text without the command lines as the summary.

## R8. Email intake and HTML conversion (FR-006, FR-009, FR-011)

- **Pipeline**: `services/mailer/incoming` keeps IMAP polling. After `isAutomaticReply` (extended for desk mail with `Precedence: bulk|junk|list|auto_reply`, `Return-Path: <>`, `multipart/report` bounces and `X-Autoreply`/`X-Autorespond`) it classifies the token (R4) and hands desk messages to `servicedesk.HandleIncoming(ctx, env)`. The `enmime.Envelope` is passed, because desk intake needs headers, HTML, inlines and Cc.
- **Body**: the text part is preferred when it is not empty. Text is **markdown-escaped** (bare URLs still autolink), so customer-typed markdown such as `![](http://tracker)` never renders as a remote image. HTML-only mail goes through a small converter built on `golang.org/x/net/html` (already a dependency), allow-listing p, br, strong/b, em/i, a, ul/ol/li, blockquote, pre/code, h1-h6 and img. `img` with `cid:` becomes the stored inline attachment. A remote `img` becomes a placeholder link (R9). Everything else is reduced to text. No new Go dependency.
- **Quoted history**: stripped with the existing `extractReply` only for threaded replies. New requests keep the full text (forwarded threads need it).
- **Attachments**: stored through `attachment_service` under `setting.Attachment` limits (size, types, count). Skipped files are listed in a visible note appended to the request body or comment.
- **Participants**: To and Cc addresses minus anything matching `REPLY_TO_ADDRESS`'s prefix/suffix pattern, `[mailer] FROM` and other desk keys. Lowercased and unique per request.
- **Logging (FR-034)**: one `log.Debug` per message with desk, request index, sender, attachment count and image count.

## R9. Remote images (FR-010)

- **Decision**: intake writes each remote image as a link placeholder plus a marker. When the desk toggle is on, it enqueues `{issueID, commentID}` on a new unique queue `service_desk_images` (`queue.CreateUniqueQueue`), so intake isn't delayed. The worker downloads at most 20 images, 5 MB each (read limit + `Content-Length`), with a 10 s timeout per download. It sniffs the content (`http.DetectContentType`, allow-listing png, jpeg, gif and webp; SVG is excluded because it can carry script), stores the image as an attachment and rewrites the marker to the attachment link, or to `_(image not downloaded: <url> — <reason>)_`. Reasons: `HTTP <status>`, `timeout`, `too large`, `not an image`, `blocked host`, `limit reached`. Response bodies are never included.
- **Egress**: new `egress.NewServiceDeskPolicy()` built on `security.ALLOWED_HOST_LIST`/`EGRESS_MODE` with a new `policy.WithDenyNonPublic()` option that blocks loopback, private, link-local, CGNAT and special-use ranges **even when an allow entry names them**. Spec: "never fetched". When `proxy.Proxy()` selects a proxy, the selector first runs `CheckHostIPs` and **fails closed** if the name does not resolve locally (the existing `CheckHostIPs` falls back to a name-only check, which is not enough here). `CheckRedirect` re-validates each hop (max 3). Without a proxy, the dial-time check also defeats DNS rebinding.
- **Residual risk (documented)**: through a proxy, the proxy re-resolves the name, so DNS rebinding between the local check and the proxy's lookup can't be fully excluded. Operators who need a hard guarantee configure the proxy itself to refuse private ranges. This is noted in the admin docs.
- **Toggle off**: placeholders stay plain links, and nothing is fetched at view time.

## R10. Portal and sign-in links (FR-024 to FR-026)

- **Routes**: `/-/desk/portal` sits outside repo assignment and stays reachable when `REQUIRE_SIGNIN_VIEW` is on, because customers have no accounts.
- **Link**: a `service_desk_portal_token` row (id, lowercase email, SHA-256 of a 32-byte random secret, expiry, used flag). `GET /-/desk/portal/login/{token}` shows a "Continue" page and `POST` consumes it with a conditional `UPDATE … WHERE used = false AND expires_unix > now`, so mail link scanners can't burn the single use. Lifetime `[service_desk] PORTAL_LINK_LIFETIME = 168h`. The session stores `desk_portal_email`, lasting the normal session lifetime.
- **Response**: always "If this address has requests, we sent a link", and the mail is sent only when participant rows exist.
- **Rate limits**: there is no generic limiter in Gitea. Use `ctx.Cache` keys as in `MailResendLimit_`: per address, 1 link per 3 minutes; per client IP, 10 requests per hour (cache counter with TTL). The web form uses the same IP limit (10 submissions per hour) plus captcha when `[service] ENABLE_CAPTCHA` is on (`context.VerifyCaptcha`).
- **My requests**: `/requests` dashboard tab for signed-in users, listing requests where a participant row has `user_id = doer` (linked at intake). The views are shared with the portal: the viewer is either a portal email or an account.
- **Portal attachments**: uploads are stored with the desk bot as uploader. Downloads go through `/-/desk/portal/requests/{id}/attachments/{uuid}` with a participant check. Images in public messages are rewritten to that route at render time.

## R11. Outgoing desk mail (FR-028 to FR-030)

- Sent through the existing mail queue (`sender_service.Message`). From is `"<owner>/<repo>" <[mailer] FROM address>`: the desk name is the repository full name, with no override (open question 2). Reply-To is the request reply address. Headers: `Auto-Submitted: auto-generated` (`auto-replied` for acknowledgements), `X-Auto-Response-Suppress: All`, the secret Message-ID, and `In-Reply-To`/`References` pointing to the customer's first message id and the previous desk id. Each recipient gets a separate message (existing behaviour).
- **Templates**: `templates/mail/desk/{ack,reply,status,portal_login}.tmpl` with `.devtest.yml` fixtures. The acknowledgement contains the request number, the reply address, the portal link and the admin's ack text only (FR-028, no sender text). The reply mail contains the rendered public reply and the previous public message quoted. Images are embedded with the existing `mailAttachmentBase64Embedder`.

## R12. Webhooks, API and metrics (FR-032 to FR-034)

- **Webhook**: new `HookEventServiceDeskRequest = "service_desk_request"` with actions `created`, `replied` and `escalated`, and a `ServiceDeskRequestPayload`. Existing issue and comment payloads gain `issue.desk_request` and `comment.internal`. The event is added to `HookEvents` and the webhook settings UI. Repository webhooks are managed by repo admins, who are agents, so payload content doesn't leak beyond agents.
- **API**: new endpoints in [contracts/api.md](./contracts/api.md). Swagger structs go in `modules/structs/service_desk.go`.
- **Counters**: per desk, computed from the tables on demand: requests by `source`, median of `first_response_unix - created_unix`, escalated count, and `customer_reopen_count`. They are shown on the desk settings page and in `GET /repos/{o}/{r}/desk`. No Prometheus metrics: per-desk labels would be unbounded cardinality, and the spec only asks for the listed counters.

## R13. Audit (FR-004)

New actions in `models/audit/action.go`, recorded with `audit.Record(ctx, action, repo, …)`:

- `repository:service_desk:enable`
- `repository:service_desk:disable`
- `repository:service_desk:agent_team:add`
- `repository:service_desk:agent_team:remove`
- `repository:service_desk:escalation_target:add`
- `repository:service_desk:escalation_target:remove`
- `repository:service_desk:web_form` (metadata: enabled)
- `repository:service_desk:address:regenerate`

## R14. Configuration and migration

- `[service_desk]` gets `ENABLED = false` and `PORTAL_LINK_LIFETIME = 168h`. Both go into `modules/setting/service_desk.go` and `custom/conf/app.example.ini`, plus a companion docs PR for the cheat sheet (`docs/development.md`). The fixed limits (20 images, 5 MB, 10 s, rate limits) are constants, not settings, because the spec fixes them.
- Migration `v343` in `modelmigration/v1_27` (next after `v342`): adds `issue.is_desk_request` (`NOT NULL DEFAULT false`, indexed with `repo_id`) and creates the new tables. Indexes are declared on the model structs too, since `SyncAllTables` drops undeclared ones.
- Repository and user deletion paths delete desk rows (the `service_desk*` tables listed in [data-model.md](./data-model.md)).
