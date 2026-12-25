# Research: Service Desk

Each item lists the decision, why, and what was rejected. No NEEDS CLARIFICATION remain.

## R1. Marking requests and internal notes
- **Decision**: Add `issue.is_service_desk` (indexed bool) and `comment.is_internal` (bool). Request metadata lives in `service_desk_request` (1:1 with the issue).
- **Rationale**: Visibility must be enforced inside list queries (pagination, counts, dashboards). A column on `issue` allows a plain SQL condition without joins.
- **Alternatives**: join-only on `service_desk_request` (every issue query would need a join; easy to miss); a comment type for internal notes (comment types drive rendering and cannot also be public/internal).

## R2. Permission model and agent definition
- **Decision**: New repo unit `TypeServiceDesk = 11`. Team unit access mode `write` on it makes the team an agent team. Agent status is evaluated live: `perm.CanWrite(TypeServiceDesk)` or `CanWrite(TypeIssues)` on the desk repo, with the desk enabled.
- **Rationale**: Reuses team-unit permissions, so the "only Service Desk permission" team gets no other unit. Matches FR-032 and live evaluation (spec edge case: agent loses status immediately).
- **Notes**: In a public repository anyone can already read code; "no code access" is guaranteed for private repos and for teams in orgs. Document this in the admin guide. The unit is repo-level, is hidden from the repo unit settings of repos without an enabled desk, and is not in `DefaultRepoUnits`.
- **Alternatives**: a separate agent table (second permission system, drift risk); reusing `TypeIssues` write (would give agents no isolation from issues of other kinds).

## R3. Single choke-point visibility
- **Decision**: One Go check `servicedesk.CanSeeRequest(ctx, doer, issue)` and one SQL helper `issues_model.DeskVisibilityCond(doer)` (`is_service_desk = false OR repo_id IN agent repos`). Every surface in [contracts/visibility-surfaces.md](contracts/visibility-surfaces.md) calls one of them, and each has an integration test row. Internal comments use the same agent check via `comment.is_internal`.
- **Rationale**: SC-003/SC-004 need an auditable list rather than ad-hoc filters. Desk requests are **not indexed** in Bleve/Elasticsearch/Meilisearch, which removes the biggest leak surface; agent keyword search in the Desk tab uses a DB `LIKE` query scoped to the desk.
- **Alternatives**: add the flag to all indexer backends (three backends to change and keep consistent); post-filtering results (breaks pagination and counts).

## R4. Desk and request mail addresses
- **Decision**: Reuse `[email.incoming] REPLY_TO_ADDRESS` by substituting `%{token}`. Existing tokens are base32 (`A-Z2-7`) with no `-`, so a `desk-` prefix is unambiguous:
  - Desk address: `desk-r-<repoID>`
  - Request address: `desk-q-<base32(16 random bytes)>`, stored in `service_desk_request.reply_secret` (unique index), in plain form because outgoing mail must reproduce it.
- **Rationale**: FR-001 (existing addresses keep working), FR-010 (secret component). Using repo ID avoids breakage on rename.
- **Routing**: before `token.DecodeToken`, check To/Delivered-To/envelope for a `desk-` local part; request address wins over desk address when both appear.
- **Alternatives**: `desk-<owner>-<repo>-<index>` (guessable, rejected by FR-010); a separate mailbox per desk (new IMAP config per desk, over-complex).

## R5. Threading, dedupe, auto-reply loops
- **Decision**: `service_desk_message` stores every inbound and outbound Message-ID with request, comment and participant. Outbound mail sets `Message-ID: <desk-<id>@AppDomain>` plus `In-Reply-To/References`. Inbound dedupe: unique `(message_id)`; second delivery is a no-op (FR-007). Header threading on the plain desk address looks up `In-Reply-To`/`References` in this table and appends only when the sender is already a participant (FR-012), else opens a new request with an agent-visible note.
- **Auto-reply guard**: reuse `isAutomaticReply` and add `Precedence: bulk|junk|list`, `X-Auto-Response-Suppress`, empty `Return-Path` / `MAILER-DAEMON` senders, and our own `X-Gitea-Service-Desk` header and own domain. Outgoing desk mail sets `Auto-Submitted: auto-generated` for auto-replies.
- **Alternatives**: parsing only References for our domain (no lookup, cannot validate that Gitea sent it).

## R6. HTML-only mail → text
- **Decision**: Convert `env.HTML` to Markdown-ish text with a maintained HTML→text/Markdown library already in `go.mod` if one exists (check `go.mod` for `html-to-markdown`/`goldmark`-adjacent options during implementation); otherwise add one small well-maintained dependency. Remote `<img>` and `cid:` parts are rewritten to attachment links by the image pipeline.
- **Rationale**: Hand-rolled HTML conversion is error-prone and security-relevant. The result is rendered through the existing Markdown renderer (which sanitizes).

## R7. Remote images (SSRF and active content)
- **Decision**: Queue `service_desk_image` (`modules/queue`). Worker fetches with a client built on a new `egress.NewServiceDeskImagePolicy()` (blocks loopback/private/link-local by default, honours `[proxy]`), 10 s timeout, size limit by `io.LimitReader`, max count per message. Content is sniffed with `http.DetectContentType`; only `png|jpeg|gif|webp` accepted (SVG rejected). Anything else stores a placeholder attachment row (URL + reason only). Served through the existing attachment handler with `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox`.
- **Rationale**: FR-036–038. The request body is first saved with placeholders and then updated when images resolve, so intake stays fast.
- **Alternatives**: synchronous fetch (blocks intake); proxying images at view time (still lets third parties see agent views).

## R8. Sender verification
- **Decision**: Verified if (a) the message came through a reply address issued to that account (existing `token` mechanism: Gitea sent that address to that user), or (b) an `Authentication-Results` header whose authserv-id equals `[service_desk] TRUSTED_AUTHSERV_ID` contains `dmarc=pass` or both `spf=pass`/`dkim=pass` aligned with the From domain. Unconfigured authserv-id means (b) never applies. Request reply addresses are shared secrets, not account bindings, so they do not verify.
- **Rationale**: Spec Assumptions require positive authentication from the receiving server; trusting any header would be forgeable. Only the first matching header (topmost, added by our MTA) is read.
- **Effect**: Unverified messages always become participant comments; no internal notes, no quick actions, no account attribution (FR-014, FR-017, FR-018).

## R9. Service identity
- **Decision**: A `user_model.User` with `Type = UserTypeBot`, `Name = <owner>-desk`, `ProhibitLogin = true`, random unusable password, hidden from explore. Services create issues and comments as this user through internal service calls, so the identity gets **no** org team, no tokens, no collaborator rows (least privilege = zero grants). Creation happens when the first desk of an owner is enabled; if the name belongs to another account, enabling fails with an error.
- **Rationale**: Gitea already models non-human principals as users (Actions user is a virtual user with a negative ID). A real row is needed here because the identity is `poster_id` for many issues and must survive in user joins. Escalation permission is checked against the **agent** (owner-repo, issues enabled, not archived), then the issue is created as the identity.
- **Alternatives**: org team with write on all repos (visible, grows with repos, needs membership maintenance); the doing agent as poster (needs access the agent lacks).

## R10. Escalation mirroring
- **Decision**: `service_desk_escalation(request_issue_id, target_issue_id, target_repo_id)`. Notifier hooks on issue comment created, issue closed/reopened and issue deleted look up the target issue in the table. A mirrored comment is created as internal note by the service identity with body `**@name** commented on owner/repo#N:` + text. Loop guard: the hook ignores comments whose issue `is_service_desk` or whose poster is a service identity.
- **Escalation content**: title, agent summary, request labels (created in target if missing via existing label service with the identity as doer), and link to request. Never reporter fields (FR-021).
- **Request page** renders escalated issue reference/title/state from the table + live issue load, with "unavailable" if deleted.

## R11. Quick actions
- **Decision**: Parsed in `services/servicedesk/quickaction.go` after the comment is saved, only if the comment is by an agent, via web/API or verified email. Supported: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`. Executed with the author as doer through the existing services (`issue_service.CloseIssue`, label/assignee services), so permissions apply naturally. Lines are stripped from the stored comment body (an empty remainder is allowed). Failures add a flash (web) or an internal note naming the failed action (email).
- **Alternatives**: keep the command lines in the stored text and hide on render (they would be emailed unless every consumer filters).

## R12. Prior art
- GitLab Service Desk: email-to-issue, per-project incoming address with project key, confidential issues, internal notes, custom email templates, a portal-less model. Informs confidential issues and internal notes. Differences here: per-request secret addresses, escalation to other repos, portal with magic links.
- GitHub: no equivalent first-party feature. Third-party apps exist.
- Existing Gitea: reply-by-email, `ReplyHandler`, unsubscribe handler, org teams, webhooks, audit log; reused.

## R13. Portal and sessions
- **Decision**: `service_desk_portal_link` stores `SHA-256(token)`, email (lowercased), expiry, `used_at`. Link creation always returns the same page; mail is sent only for known addresses (reporter/CC anywhere). Opening a valid link marks it used and sets a signed cookie `gitea_desk_portal` (HMAC with `SECRET_KEY`, 24 h, bound to the email). Rate limits per address and per client IP with `modules/cache` counters. Not a Gitea login session; the portal routes ignore Gitea auth.
- **Alternatives**: Gitea login sessions for guests (risk of privilege mixing); long-lived bearer links (not single-use).

## R14. Rate limiting and caps
- **Decision**: Cache-based fixed-window counters: per sender per desk (`SENDER_RATE`, default 5 requests / 10 min), per desk (default 200 / 10 min), and auto-replies per sender and per desk. When the limit is hit, the message is dropped with a log entry and no reply. Defaults give SC-010 bounded output. CC cap 20.
- **Alternatives**: DB counters (extra writes in the flood case).

## R15. Web form and captcha
- **Decision**: Public route `/{owner}/{repo}/service-desk/new` rendered outside login requirements, using the existing `VerifyCaptcha` flow and the instance `[service].ENABLE_CAPTCHA`. If captcha is not enabled the form is protected by the per-sender and per-IP rate limits only. Submitted email is unverified: registered accounts do not get account attribution (spec Assumptions).

## R16. Counters
- **Decision**: Computed on demand by SQL in `models/servicedesk/stats.go`: created by channel, escalations, customer reopens (`service_desk_request.reopen_count`), and median first response (first public agent comment time minus created time, median calculated in Go over a bounded recent window of 1000 requests to stay DB-portable).

## R17. Customer reply on closed requests
- **Decision**: A customer message on a closed request reopens it and increments `reopen_count` (needed for the reopen metric, FR-028 close/reopen emails).

## R18. Disabled desk and instance toggle
- **Decision**: `[service_desk] ENABLED=false` (default) short-circuits routes, nav, mail routing, API and notifier hooks. A disabled desk keeps existing requests readable and the portal working, but intake and the form return not found/dropped silently.
