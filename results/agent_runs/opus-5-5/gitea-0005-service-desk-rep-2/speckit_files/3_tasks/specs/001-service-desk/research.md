# Phase 0 Research: Service Desk

All Technical Context unknowns are resolved below. No questions could be asked; every choice is a decision made from the spec, the codebase and prior art.

## Prior art

- **GitLab Service Desk**: email to a project address creates a confidential issue authored by a "Support Bot"; external participants are kept in a separate table (`issue_email_participants`); internal notes are a boolean on notes; replies thread through a per-notification random `reply_key` stored in `sent_notifications`; quick actions `/add_email`, `/remove_email`, `/convert_to_ticket`. We follow the bot-authored, separate-participant-table, internal-flag and random-reply-secret patterns. Unlike GitLab, we do not rely on a "confidential" flag visible to all project members; visibility is limited to desk agents.
- **GitHub**: no service-desk feature; Issues API compatibility only matters for the existing issue/comment endpoints, which we extend with new fields (`is_internal`) instead of changing shapes.

## R1. Where requests and desk data live

- **Decision**: Requests are ordinary `issue` rows with a new indexed `issue.is_desk_request` bool. Desk-specific data lives in new tables (`service_desk`, `service_desk_request`, `service_desk_participant`, `service_desk_message`, `service_desk_escalation`, `service_desk_escalation_target`, `service_desk_portal_token`, `service_desk_rate_limit`). Comments get a new `comment.is_internal` bool.
- **Rationale**: FR-036 requires labels, milestones, projects, assignees, references and webhooks to keep working, which only happens if requests are issues. A column on `issue` lets every list/search/count query filter with a cheap `WHERE` instead of a join or subquery on every surface (FR-024). A column on `comment` is needed for the same reason on comment lists.
- **Alternatives**: a separate request entity (loses FR-036); visibility only through a side table (every issue query needs a join, easy to miss one); a whole-repository rule "all issues in a desk repo are private" (spec allows non-request issues in the same repository).

## R2. Permission model ("Service Desk" unit)

- **Decision**: Add `unit.TypeServiceDesk = 11` (`repo.service_desk`, `MaxAccessMode` Write). In `GetIndividualUserRepoPermission`, the public/anonymous/everyone floor and the org-public `minAccessMode` never apply to this unit; it is only granted by team units, collaborator mode, repo admin/owner and site admin. A user is a **desk agent** of repository R when `perm.CanWrite(TypeServiceDesk) || perm.CanWrite(TypeIssues)` (FR-004). "Agent teams" in desk settings are the organization teams that have Service Desk write; choosing one adds the repository to that team (existing team-repo link), removing one removes it. No separate agent-team table.
- **Rationale**: Reuses team/unit infrastructure and the team UI, which iterates `unit.Units` automatically. A support team with only Service Desk = Write gets repository access without code, PR or other units (FR-003). Excluding the public floor is essential: otherwise every visitor of a public repo would be an agent reader.
- **Alternatives**: a stored agent-team list checked separately from repository permission (agents would lack repository access and every repo middleware would need special-casing); reusing Issues write only (fails FR-003).
- **Edge case recorded**: in user-owned repositories collaborators get one mode for every unit, so a Write collaborator is an agent. This is consistent with FR-004 (they have issue write).

## R3. Hiding requests and internal notes on every surface (FR-021, FR-024)

- **Decision**: One rule, implemented once per layer:
  - `models/issues`: `DeskRequestCond(doer)` builder: `is_desk_request = false OR repo_id IN (repos where doer is agent)`; site admins skip it. Applied in `applyConditions` of `IssuesOptions`, issue counts, `GetIssueByIndex`-based handlers via a service check, and comment lists (`is_internal = false OR agent`).
  - `services/issue`: `CanSeeIssue(ctx, doer, issue)` / `CanSeeComment` used by web and API handlers that load a single issue or comment, and by `FilterReadableComments` (cross-reference comments whose `RefIssueID` is a desk request are dropped for non-agents of the source desk). Also apply `FilterReadableComments`-style checks in the API comment list endpoints that currently skip it.
  - Issue indexer: add `IsDeskRequest` to `IndexerData` and `SearchOptions` (bump bleve, elasticsearch, meilisearch versions); search excludes desk requests unless the repo is in the doer's agent repo list.
  - Activity feeds/RSS/dashboards: the feed notifier does not create `action` rows for desk requests or internal notes. Agents follow work in the desk queue and notifications instead.
  - Notifications (UI and mail): recipients for desk requests are filtered to agents (FR-025); customer mail goes through the desk mailer only (R6).
  - Webhooks: existing issue/comment events still fire (FR-036/FR-038); payloads include `is_internal` and `is_desk_request` so receivers can filter. Webhooks are configured by repository admins, who are agents.
- **Rationale**: Gitea has no per-issue visibility today; every surface filters by repository and unit only. Central helpers minimise the number of places that can be forgotten, and an integration test per surface backs SC-003.
- **Alternatives**: storing desk requests in a hidden sibling repository (breaks escalation links, labels, and "desk repository" model in the spec).

## R4. Desk address and request reply address (FR-007, FR-014, FR-015)

- **Decision**: Reuse the single `[email.incoming] REPLY_TO_ADDRESS` with its `%{token}` placeholder. Existing tokens are base32 starting with `A` (version byte 1) and never contain `-`, so new token forms are unambiguous:
  - Desk address token: `desk-<owner>-<repo>` (lowercase). Resolution tries each hyphen split, resolving names through the existing user/repo redirect tables so renamed/transferred repositories keep working; if more than one split resolves to an enabled desk the message is rejected. Enabling a desk is refused if its token resolves to another enabled desk.
  - Request reply token: `deskr-<request id base36>-<secret>` where `secret` is 16 random bytes in lowercase base32 stored on `service_desk_request.reply_secret`, compared case-insensitively in constant time.
  - Desk Message-IDs: `<desk/<request id>/<secret>/<kind>/<unix nanos>@<AppDomain>>`. Header threading at the plain desk address only trusts `In-Reply-To`/`References` identifiers of that shape whose secret matches the request and whose request belongs to that desk.
  - `searchTokenInHeaders` is extended to also check `Cc` for desk tokens; the first desk or reply token found wins, existing user tokens keep priority.
- **Rationale**: no new configuration, existing reply/unsubscribe addresses untouched (FR-007). Random per-request secret meets FR-014/SC-006 (GitLab's `reply_key` pattern); existing HMAC tokens are bound to a user's `Rands` and cannot represent an anonymous customer.
- **Alternatives**: a separate `[service_desk] ADDRESS` with its own mailbox (extra IMAP config for admins); PRD's `desk-<owner>-<repo>-<index>` (guessable, rejected in spec).

## R5. Intake pipeline

- **Decision**: In `services/mailer/incoming`, recognise desk and request tokens before user-token decoding and hand the full `*enmime.Envelope` to `services/servicedesk` (`HandleIncoming`). Processing order: loop/auto-reply filter → resolve desk/request → build body → create request or comment in one transaction → enqueue remote image jobs → send acknowledgement/notifications.
  - **Auto-reply/bounce/bulk** (FR-013): extend `isAutomaticReply` with `Precedence: bulk|list|junk`, `List-Id` + `List-Unsubscribe` on intake to desks, `Content-Type: multipart/report`, empty `Return-Path`, sender local part `mailer-daemon`/`postmaster`, and senders equal to any instance incoming/desk address.
  - **Body**: if `env.Text` is non-empty use it (through existing `extractReply` for replies only). For HTML-only mail, convert `env.HTML` to Markdown with a small converter in `services/servicedesk/htmltomd` built on `golang.org/x/net/html` (already a dependency): paragraphs, line breaks, emphasis, links, lists, quotes, code, headings, tables as plain rows; `<img>` becomes an attachment link or placeholder (R7). No new dependency.
  - **Attachments/inline images**: `env.Attachments` and `env.Inlines` uploaded with `attachment_service.UploadAttachmentForIssue` and the existing limited uploader; over-limit or forbidden files are skipped and listed in a note appended to the body (edge case). `cid:` references are rewritten to the stored attachment.
  - **Title**: subject; empty subject → first non-empty body line truncated to 255 runes, else "(no subject)".
- **Rationale**: Reuses the existing IMAP loop, size limit and attachment limits; Markdown keeps formatting renderable by Gitea's markup pipeline.
- **Alternatives**: enmime's `env.Text` for HTML-only mail (loses links/structure and image positions); a new html-to-markdown module (dependency cost for little gain).

## R6. Outgoing desk mail

- **Decision**: New `services/servicedesk/mail.go` composes `sender.Message` for plain addresses (existing issue mail only targets users). Templates `templates/mail/servicedesk/{ack,reply,state,portal_link}.tmpl` (+ `.devtest.yml`). From display name = repository name (Assumption OQ2), From address = `setting.MailService.From`, `Reply-To` = request reply address, `Message-ID`/`In-Reply-To`/`References` per R4, `Auto-Submitted: auto-replied` on acknowledgements, `Auto-Submitted: auto-generated` on state mails. Public replies quote the most recent earlier public message (`is_internal = false`, ordered by `created_unix, id`). Acknowledgement contains only number, desk text and portal link (FR-012). Participants with a linked account still get the public-only desk mail, never the agent notification mail.
- Agent notifications reuse existing `MailParticipants*`/UI notification paths, with recipients filtered to agents (FR-025) and the existing per-user reply token so agents can reply/quick-act by email (FR-017, FR-022).
- **Acknowledgement rate limit**: at most `ACK_PER_ADDRESS_PER_HOUR` (default 5) per address, via R9.

## R7. Remote and inline images (FR-009, FR-010, SC-005)

- **Decision**: Remote `<img>`/Markdown image URLs in intake content are replaced by a marker `![…](placeholder)` text at creation; if the desk allows downloads, one job per message is pushed to a new unique queue `service_desk_images`. The worker fetches with `http.Client{Timeout: 10s, Transport: egress.NewSecurityPolicy("service-desk-image").NewHTTPTransport()}` (the transport checks every dialed IP including after redirects and honours the instance proxy), allows only `http`/`https`, reads at most `IMAGE_MAX_SIZE + 1` bytes, accepts only responses detected as images by `modules/typesniffer`, stores them as attachments and rewrites the marker in the issue/comment content. Failures become `[image not retrieved: <url> (<reason>)]`, reason ∈ `not an image`, `too large`, `not allowed`, `timeout`, `HTTP <status>`; never the body. Images beyond `IMAGE_MAX_COUNT` are placeholdered without fetching.
- **Render-time guard**: a new render option on `markup.RenderContext` (used for desk request issue and comment content, and portal views) turns any remaining external `<img>` into a link, so content typed by customers (e.g. Markdown `![](http://…)`) never loads third-party resources (SC-005). Camo is not sufficient because it still fetches remotely on view.
- **Rationale**: egress policy already implements the outbound rules the spec requires; a queue keeps intake under SC-001 and survives restarts.

## R8. Identity, authorship and the desk bot (FR-017, FR-028)

- **Decision**: One bot user per owner, `UserTypeBot`, `ProhibitLogin`, name `<owner>-service-desk` (numeric suffix if taken), created lazily on first desk enable and recorded in `service_desk.bot_id` for all desks of that owner. Email and portal messages, and anonymous form submissions, are posted with the bot as `Poster`; the sender is stored in `service_desk_message` and shown as "Name &lt;address&gt; via email" to agents. Escalated issues are authored by the bot with "Escalated by @agent".
- **Bot access**: the bot gets **no** repository permission. The escalation and mirroring services perform issue, label and comment creation directly with the bot as poster after checking the target is in `service_desk_escalation_target`; reading escalated issues happens in-process through the notifier. Bots already cannot sign in (`services/auth` rejects non-individual users).
- Only exception to "email is not identity": a reply to an agent's own Gitea notification mail (existing user-HMAC token) is posted as that agent and may run quick actions.

## R9. Rate limiting (FR-013, FR-031, FR-034)

- **Decision**: New table `service_desk_rate_limit(key, window_start, count)` with a unique `key`; increment with a conditional `UPDATE … SET count = count + 1 WHERE key = ? AND window_start = ? AND count < ?`, inserting/resetting the row when the window changed. Keys: `ack:<address>`, `portal:addr:<address>`, `portal:ip:<ip>`, `form:ip:<ip>`. Limits in `[service_desk]`. Expired rows purged by a cron task.
- **Rationale**: Gitea has no per-key limiter; the cache has no atomic increment; a DB row works across multiple instances and follows the backend guideline of guarding read-then-write with a conditional `UPDATE`.

## R10. Portal (FR-031–FR-033)

- **Decision**: Routes under `/-/service-desk/portal` outside repository middleware (customers have no repository access). Sign-in link token: 32 random bytes, only its SHA-256 stored in `service_desk_portal_token` with address and expiry (`PORTAL_LINK_LIFETIME`, default 168h); consumed with a conditional `UPDATE … WHERE used_unix = 0`. A portal session stores the verified address under a dedicated session key, independent of user sign-in, ending on sign-out or the normal session lifetime. Same response for known and unknown addresses; email only sent when the address participates.
- Portal attachments are served through a portal route that checks the attachment belongs to a public message of a request the session's address participates in; requests outside that set return the same 404.

## R11. Web form (FR-034)

- **Decision**: `/-/service-desk/{owner}/{repo}/new` (outside repository middleware so private desk repos work). 404 when instance, desk or form is disabled. Uses `context.VerifyCaptcha` and `prepareCommonAuthPageData` captcha data, plus `form:ip` rate limit. Signed-in users: request poster is the user; anonymous: poster is the bot and the entered address is the reporter.

## R12. Quick actions (FR-022)

- **Decision**: New `services/servicedesk/quickaction.go` parses lines matching `^/(close|reopen|label|assign|escalate)\b(.*)$` in comments on desk requests only, after save, when the comment came from the web UI, API or a user-token email reply by an agent. Each action calls the normal service function as the author (so permissions apply). Failures are reported in the web response flash/JSON and as an agent-only internal note for API/email. Command lines stay in the comment text.
- **Rationale**: no quick-action support exists in Gitea; limiting to desk requests keeps scope as specified.

## R13. Escalation (FR-027, FR-029)

- **Decision**: `service_desk_escalation(request_issue_id, target_issue_id, escalated_by, created_unix, last_state, last_title)` keyed by target **issue ID**, so transfers keep working. Mirroring via a notifier implementing `CreateIssueComment` and `IssueChangeStatus`: if the issue is an escalation target issue, add an internal note on each linked request authored by the bot ("@engineer commented: …" / "closed"/"reopened"). Mirroring skips comments posted by the desk bot. Deleted targets keep the last known title/state. Target admin rule (FR-005) checked at add time: org owner → any org repo; otherwise repo admin of target.

## R14. Configuration

- **Decision**: New `[service_desk]` section (`modules/setting/service_desk.go`): `ENABLED=false`, `IMAGE_MAX_COUNT=20`, `IMAGE_MAX_SIZE=5MB`, `IMAGE_TIMEOUT=10s`, `PORTAL_LINK_LIFETIME=168h`, `ACK_PER_ADDRESS_PER_HOUR=5`, `PORTAL_LINKS_PER_ADDRESS_PER_HOUR=5`, `PORTAL_LINKS_PER_IP_PER_HOUR=20`, `FORM_SUBMISSIONS_PER_IP_PER_HOUR=10`. Documented in `custom/conf/app.example.ini` and a companion docs PR (cheat sheet).

## R15. Observability (FR-039)

- **Decision**: `service_desk_request` stores `source`, `first_response_unix`, `customer_reopen_count`, `escalated`. `modules/metrics` collector gains `gitea_service_desk_requests{desk,source}`, `gitea_service_desk_first_response_seconds_median{desk}`, `gitea_service_desk_escalated{desk}`, `gitea_service_desk_customer_reopened{desk}` gauges, computed from these columns like the existing statistics gauges. Intake logs `log.Debug("service desk intake: desk=%s request=%d attachments=%d images=%d", …)`.

## R16. Audit (FR-006)

- **Decision**: New actions in `models/audit/action.go`: `repo:service_desk:enable`, `repo:service_desk:disable`, `repo:service_desk:agent_team_add`, `repo:service_desk:agent_team_remove`, `repo:service_desk:web_form`, `repo:service_desk:remote_images`, `repo:service_desk:escalation_target_add`, `repo:service_desk:escalation_target_remove`, recorded with `audit.Record` and repository scope.

## R17. Migration placement

- **Decision**: One migration `modelmigration/v29/v370.go` ("Add service desk tables and columns") creating all new tables and adding `issue.is_desk_request` and `comment.is_internal` with indexes, appended after migration 369 in `modelmigration/migrations.go`.
