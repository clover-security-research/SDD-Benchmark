# Research: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` markers remain. The spec left several points to implementation and nobody was available to decide them, so each choice below was made here. They are numbered so a reviewer can reverse one without touching the others.

## Prior art

- **GitLab Service Desk** (checked via public documentation search): an address per project creates an issue from each email; the requester gets an automatic acknowledgement with a ticket number; customer replies by email appear in the issue; responder comments are emailed to the customer. Sources: [Use Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/), [Service Desk overview](https://docs.gitlab.com/user/project/service_desk/). GitLab's issues are confidential by default; this spec instead gates the whole queue on a Service Desk unit, which is the main difference we keep.
- **GitHub**: not searched for this step. The spec's design follows GitLab's model, so no GitHub comparison is used to justify a decision here.
- **Gitea itself**: incoming-email reply handling already exists (`services/mailer/incoming`, `services/mailer/token`). Desk intake reuses its IMAP loop, token format and automatic-reply check rather than introducing a second mail path.

## R1. Intake routes and the desk address

**Decision**: A desk has one stable address, produced from the existing `incoming_mail.REPLY_TO_ADDRESS` template by placing a desk token in the `%{token}` placeholder. The token is a new handler type (`DeskIntakeHandlerType`) whose payload carries the repository ID. In `processMessages`, a message whose token decodes to a desk handler goes to the intake service. A message with no token but with a reply header that matches a desk message (R3) goes to threading. Any other message is dropped and logged, as today.

**Rationale**: The operator already forwards support mail to a Gitea-owned address (spec assumptions). Using the same template keeps one mailbox and one configuration. The current code already searches the To, Delivered-To and References headers for the token (`searchTokenInHeaders`), so desk addresses need no new header parsing.

**Alternatives considered**:
- *One mailbox per desk.* Rejected: multiplies IMAP configuration and polling, and the spec requires one configured incoming mailbox.
- *A plain per-desk local part, such as `support-<owner>-<repo>@`.* Rejected: a name collision or a renamed repository would silently break intake; the token approach survives renames because it encodes the repository ID.

## R2. Reply addresses for requests

**Decision**: Each outbound desk email carries a reply address built from the same template with a desk-reply token. Its payload is the request's issue ID and a handler type (`DeskReplyHandlerType`). Tokens are not bound to a user: the HMAC key is derived from `setting.SecretKey` with a fixed purpose label, not from `user.Rands`. Tokens use the existing one-year lifetime (`tokenLifetimeInYears`). Desk reply tokens are verified by a new function next to `DecodeToken`; the user-bound format is unchanged.

**Rationale**: `CreateToken` and `DecodeToken` require a user: they read `user.Rands` for the HMAC and call `GetValidDoerUserByID`. Customers without accounts have no `Rands`. A key derived from the instance secret is stable across restarts and does not need a database row per request. A one-year lifetime matches the existing reply tokens; replies to old requests still need to work, so a shorter lifetime would break the thread (spec US4).

**Alternatives considered**:
- *Create a hidden per-customer user to own the token.* Rejected: creates accounts for customers, which the spec forbids (spec US2 "no Gitea account").
- *Store a random token per request in the database.* Rejected for 1.27: more state and a lookup for every reply, with no security gain over an HMAC.

## R3. Threading and duplicate delivery

**Decision**:
- A `desk_message` row stores every Message-ID that Gitea sends or receives for a request, with a unique index on `message_id`. Receiving a message whose Message-ID is already stored is a no-op (spec edge case: same email twice).
- A message to the plain desk address is threaded when its `In-Reply-To` or `References` contains a Message-ID stored in `desk_message` for a request in this desk. Only the stored IDs match; subject lines never do (spec edge case).
- If the stored request's desk no longer exists or is disabled, the message opens a new request in the desk it was sent to (spec edge case).
- Outbound desk mail sets its own Message-ID and stores it before sending.

**Rationale**: A unique index is the only reliable way to make duplicate deliveries harmless under concurrent IMAP polling. Matching only IDs Gitea itself generated is the strongest limit against threading by subject, and FR-009 asks for exactly those headers.

**Alternatives considered**:
- *Match by subject and sender.* Rejected: explicitly excluded by the spec edge case; two requests can share a subject.
- *Dedupe in memory.* Rejected: lost on restart and not safe across instances.

## R4. Sender attribution

**Decision**: The reporter is the sender address, lowercased. If it equals the primary email or an activated secondary email of a user (existing user email tables), the request's poster is that user; otherwise the poster is the desk bot (R5) and the sender is kept as the reporter email. A threaded message from an account's address is posted as that account (FR-011). A CC that matches an account does not change the reporter (spec edge case).

**Rationale**: Matches FR-003 and FR-011 exactly. Attribution is by address only, as the spec accepts for 1.27; this is not verified and the spec asks security to review it before GA.

**Alternatives considered**: Verifying the message with DKIM or SPF. Rejected for 1.27 by the spec ("not cryptographically verified").

## R5. Desk bot and escalation rights

**Decision**:
- The desk bot is a new non-signing-in system user with ID `-6`, added next to `Ghost` (-1), `ActionsUser` (-2), `DeployKeyUser` (-3), `CliUser` (-4) and `AuthSourceUser` (-5) in `models/user/user_system.go`. It authors requests from unknown addresses and the issues created by escalation.
- Escalation is a single service function `services/desk` that, before creating the issue, checks in this order: the doer is an agent of the desk; the desk owner is an organization (FR-021); the target repository exists and has the same owner; the request is in an open state. Only then does it create the issue as the bot, with labels created in the target repository when missing.
- The bot is **not** added to any team and gets no standing permission. The bypass of the normal issue-creation permission check applies only inside this function.

**Rationale**: The spec assumes the bot needs access to create issues and labels in every repository of the organization, including later ones. Granting that through a team or a repository permission would be a standing grant across the whole organization, and it would need hooks on repository creation. A function-scoped check gives the same behavior for the feature and limits the bypass to the one action that needs it. This is a decision that the spec calls out for security review; it is deliberately narrower than the spec's assumption.

**Alternatives considered**:
- *Add the bot to an organization team with write access to all repositories.* Rejected: standing organization-wide write access, and new repositories would need to be added to the team.
- *Create the escalated issue as the agent.* Rejected: the agent has no access to the target repository (FR-018).
- *Allow escalation from personal desks.* Rejected: the spec excludes personal desks in 1.27 (no standing access to other repositories of a personal account).

## R6. Service Desk unit and access

**Decision**: Add `TypeServiceDesk` to `models/unit/unit.go` and its `Units` map. Agents are members of teams that hold a `TeamUnit` row of this type. Code, pull requests and other repositories are unaffected: repository permissions only retain units that are granted (`finalProcessRepoUnitPermission` in `models/perm/access/repo_permission.go`), and the desk unit grants no other unit. Desk checks read `CanRead(TypeServiceDesk)` on the desk repository, not `TypeIssues`.

**Rationale**: This follows how the repository already models per-team unit access, so the spec's FR-031 holds by construction and is tested rather than assumed (SC-004).

**Alternatives considered**: A separate team-to-repository grant table. Rejected: duplicates the existing `TeamUnit` mechanism.

**Risk to verify**: any code path that treats "has any unit" as "can read the repository" must be checked. This is tested in the foundation phase with a user who holds only the desk unit.

## R7. Desk configuration storage

**Decision**: The desk's settings (enabled, auto-reply template, web-form toggle, image-download toggle) live in the config of the Service Desk repository unit, following the per-unit config pattern in `models/repo/repo_unit.go`. Enabling the desk enables the unit; disabling it keeps requests and history but stops intake (spec edge case: dropped and logged).

**Rationale**: Keeps desk settings with the repository, next to the other unit settings, and needs no extra table. Only repository admins can change these settings (FR-030), using the repository settings permission check.

**Default auto-reply**: The default text from the spec's requirements, with the request number and portal link, stored as the template default in code. An empty stored template falls back to the default.

Text used in code (T018, the requirements wording is not in the repository): `Thank you for your message. We have opened request {request_number}. You can follow its progress at {portal_link}.` Replace it when the wording is decided.

Disabling sets the unit config `Enabled` to false and keeps the unit row, so the template, web form and image settings survive a toggle. Desk access checks both the flag and the agent check.

## R8. Internal notes and visibility

**Decision**: An internal note is a `Comment` with a new comment type, `CommentTypeDeskInternalNote`. Visibility is enforced in one place for all non-agent reads: comment loading for issues in a desk repository filters out this type unless the viewer is a desk agent. The same rule applies to the API (`routers/api/v1/repo/issue_comment.go`), notifications, email and the portal. Mail and portal code never receive internal notes because they only query public comment types.

**Rationale**: `CommentType` is an integer column, so a new value needs no schema migration. A new type makes internal notes part of the existing timeline, reactions and content history, which the spec wants ("visible to agents in the web interface and API").

**Alternatives considered**:
- *A boolean `internal` column on `Comment`.* Rejected: needs a migration on a large table and still needs the same filters, and it is easy to forget on a new comment query.
- *A separate notes table.* Rejected: duplicates the timeline, reactions and content history.

**Risk**: SC-003 depends on every comment query being filtered. The integration tests must include the notification, webhook, API and portal paths.

## R9. Request model and state

**Decision**: A request is an issue in the desk repository with a `desk_request` row (one per issue). The row stores the source (email or web form), reporter email, poster-account link when present, `waiting_on_customer` (set when an agent posts a public reply, cleared when a customer comments), the time of first agent response (for the median counter), and the count of customer reopens. Open and closed state is the issue's own state, so labels, milestones, search and webhooks keep working (FR-017). The title is editable by agents only (spec open question 1).

**Rationale**: Keeps the issue model unchanged and attaches desk data beside it. The counters from the spec's assumptions are read from these fields.

**Disabled desk**: Requests remain in the repository and are readable by agents only while the Service Desk unit is enabled; the portal stops listing requests of a disabled desk.

**Alternatives considered**: New columns on `Issue`. Rejected: it would add desk-only fields to every issue.

## R10. Hiding desk requests from non-agents

**Decision**: Desk requests are issues, so the normal Issues list, issue API and search must exclude them for users who are not desk agents. Add an option to the issue search options (`models/issues/issue_search.go`) that excludes issues that have a `desk_request` row, and apply it in the Issues list, issue API and global search for non-agents. Agents see desk requests through the Desk tab.

**Rationale**: Keeps requests as ordinary issues (FR-017) while satisfying spec US3.4 ("desk requests are not listed for them").

**Risk**: The issue indexer (`modules/indexer/issue`) returns IDs. The exclusion must be applied to the database query after indexed search, or the indexer must learn the desk flag. Decide in the foundation phase after reading the indexer's search path; the test is a non-agent search for a desk request title.

## R11. HTML-to-text for email bodies

**Decision**: Convert HTML-only messages to Markdown-like text that keeps paragraphs, links, lists and emphasis, then store that text as the request or comment body. Use an existing converter if the module graph already provides one; otherwise add a small converter in `modules/htmlutil`. Adding a new third-party dependency needs review and is not assumed.

**Rationale**: FR-004 requires readable text with formatting kept (spec edge case). Storing Markdown-like text lets the existing Markdown renderer and sanitizer display it safely.

**Alternatives considered**: Storing the raw HTML and sanitizing it. Rejected: the existing renderer is for Markdown, and raw HTML is harder to keep readable in the agent view.

## R12. Remote images

**Decision**: Images referenced by a message (embedded or remote) are fetched through the instance's proxy settings with a 10-second timeout, limited to 20 images and 5 MB each by default (instance settings from R18). Each fetched image is stored as an attachment on the request. A failed image is stored as a small text attachment recording the address, the HTTP status and the first bytes of the response (spec assumptions). If "Download images referenced in emails" is off, remote images are not fetched and appear as links to the original address.

**Rationale**: Stored copies mean agents' browsers do not load third-party content, and the request stays readable after the sender's links expire (FR-004). The failure rule means a bad image never blocks intake (spec edge case).

**Alternatives considered**: Using the existing image proxy (camo). Rejected: it still loads third-party content through a proxy at view time, and it does not keep the image after the link expires.

## R13. Portal sign-in links and sessions

**Decision**:
- Requesting a link stores a `desk_portal_link` row with a hash of a random token, the lowercase email, an expiry 7 days out and a used timestamp. An email with the link is sent only if the address has requests; the page response is identical either way (FR-022).
- Opening a link checks expiry and an unused flag and marks it used in the same transaction (FR-025).
- A successful sign-in creates a `desk_portal_session` row (hashed token, email, expiry 7 days) and sets a cookie. Visitors can end the session (spec assumptions). Sessions are not Gitea account sessions and do not sign anyone in.
- The portal lists requests where the email is reporter or a participant, across all desks, excluding disabled desks.

**Rationale**: Single-use, expiring state needs storage, so it lives in the database rather than in a stateless token. Hashing tokens means a database leak does not expose live links.

**Alternatives considered**: A stateless signed link (like the mail reply token). Rejected: cannot be made single-use without storage.

## R14. Web form and captcha

**Decision**: The web form is a route under the desk's web address (`/{owner}/{repo}/desk/new` in the contract) that accepts name, email, subject, description and attachments. It uses the instance's existing captcha setting (`setting.Service.CaptchaType` and the captcha middleware used by other public forms). A valid submission calls the same intake function as an email, so the result is identical (FR-027).

**Rationale**: Reuses the instance's captcha and avoids a second intake path. The spec requires identical results.

**Alternatives considered**: A form-only intake service. Rejected: the spec requires the same request creation and acknowledgement as email.

The form has no name column in `data-model.md`, so the name is the first line of the request's first comment, followed by a blank line and the description. A disabled form, or a desk with the web form off, answers with a "not available" page and status 404.

## R15. Outbound mail

**Decision**: Desk mail uses the existing mailer (`services/mailer`) with new templates in `templates/mail/desk/`. Every message carries the request's reply address (R2), a stored Message-ID (R3), a `References` chain, and the desk name as display name (spec open question 2). A public reply quotes the previous message below the new text (FR-012). Reporters and CC participants are the recipients of public replies and of close and reopen notices (FR-028). Internal notes are never passed to the mailer (FR-015).

**Rationale**: Reuses the mail queue and existing reply-address construction in `services/mailer/mail_issue_common.go`, while keeping desk-specific headers in one file.

## R16. Audit events

**Decision**: Desk enable and disable, agent team changes, web-form toggle and auto-reply edits are recorded with `services/audit` using new actions defined in `models/audit/action.go`. Action names and metadata are listed in `contracts/audit-events.md`.

**Rationale**: FR-033 requires audit events, and the audit package is the repository's pattern for recording changes.

## R17. Escalation sync

**Decision**:
- A comment on an escalated issue is copied to the request as an internal note naming the commenter (FR-020). Only comments written in the target repository are copied; internal notes on the request are never copied back, which prevents loops.
- Close and reopen of an escalated issue add an internal note to the request, and the request's escalation state reflects the target issue's state.
- The copy is triggered from the issue comment and status-change services (`services/issue`), so web, API and email paths all copy the same way.
- If the target issue or repository is deleted, the request shows the escalation as unavailable and keeps its history (spec edge case).

**Rationale**: Hooking the existing service functions covers every channel without duplicating logic. Filtering by origin prevents feedback loops.

## R18. Quick actions and instance settings

**Decision**:
- Quick actions (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) are parsed only when the comment's author is a desk agent, from lines that start with the command. They run after the comment is saved (FR-016). Non-agent text is stored as plain text.
- Instance settings are added in `modules/setting` and `custom/conf/app.example.ini`: portal link lifetime (default 7 days), maximum images per message (default 20), and maximum image size (default 5 MB). The incoming-mail settings are reused unchanged.

**Rationale**: Quick actions match the spec's explicit list and agent-only rule. Instance settings follow `docs/development.md`.

## Decisions taken without a reviewer

These choices were made because the spec left them open or because no one was available to answer. Each one is reversible by changing one section above.

1. Escalation uses a narrow, function-scoped bot path instead of a standing bot grant (R5). **Security review required** as the spec already asks.
2. Internal notes are a new comment type, not a flag (R8).
3. Desk reply tokens are keyed from the instance secret and last one year (R2).
4. A disabled desk keeps its requests and stops intake and portal listing (R7, R9).
5. Portal sessions last 7 days and are stored hashed (R13).
6. Converting HTML email to text uses the existing renderer; no new dependency is assumed (R11).
7. "My requests" is a tab on every personal dashboard page, not only when the account has requests (FR-026). The page lists requests on enabled desks only, as the portal does.
8. The agent's reporter history is limited to the request's own desk, so one desk does not show another desk's requests (US7.2).
9. The captcha template data moved from the auth router to `services/context` so the web form uses the same captcha setup (R14).
