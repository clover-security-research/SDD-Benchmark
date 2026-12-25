# Research: Service Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from reading this checkout. Items marked *(prior art)* rest on general knowledge of GitHub and GitLab and were not looked up during planning; the GitLab ones were checked later, see [Prior art](#prior-art-checked-during-implementation).

## Contents

- [Visibility](#visibility): R1–R6
- [Permissions and accounts](#permissions-and-accounts): R7–R10
- [Email intake](#email-intake): R11–R18
- [Images and content](#images-and-content): R19–R21
- [Outgoing mail](#outgoing-mail): R22–R23
- [Agent workspace](#agent-workspace): R24–R26
- [Escalation](#escalation): R27–R29
- [Portal, My requests and form](#portal-my-requests-and-form): R30–R32
- [Limits, integrations and lifecycle](#limits-integrations-and-lifecycle): R33–R39
- [Points for reviewers](#points-for-reviewers)

---

## Visibility

### R1. Requests are issues with a marker that queries exclude by default

**Decision**: Add `issue.is_desk` and `comment.is_internal`. The zero value of `IssuesOptions` (`models/issues/issue_search.go`), its statistics counterpart (`issue_stats.go`) and the indexer `SearchOptions` (`modules/indexer/issues`) excludes desk requests. A caller opts in by passing `DeskRepoIDs`, the desk repositories in which the current user is an agent. Requests match only if their `repo_id` is in that list.

**Rationale**: G2 wants labels, milestones, projects and search to work, which separate tables would lose. FR-040 covers dozens of surfaces, so a query nobody updated must hide requests rather than leak them. The set of desk repositories is small, which keeps the list cheap to compute.

**Alternatives considered**:
- *Separate request tables*: safest, but reimplements issues and contradicts G2.
- *An "include all, filter afterwards" approach*: breaks counts and paging, and leaks when forgotten.
- *A confidential flag for all issues* (GitLab's model, prior art): larger scope than the spec, and its rules differ.

### R2. Permission checks take the issue, not just "is it a pull request"

**Decision**: Replace `Permission.CanReadIssuesOrPulls(isPull)` and `CanWriteIssuesOrPulls(isPull)` with `CanReadIssue(issue)` and `CanWriteIssue(issue)`. They accept a small interface (`IsPullRequest() bool`, `IsDeskRequest() bool`), because `models/perm/access` cannot import `models/issues`. For a request, both return `IsDeskAgent()`. Direct `CanRead`/`CanAccess(mode, util.Iif(issue.IsPull, …))` calls on a concrete issue are converted too. Non-agents get the existing not-found response.

**Rationale**: Changing the signature makes the compiler list every helper caller. The direct calls do not go through the helper and must be found by search. The "poster may…" shortcuts (`CanSelfChangeOrAccessContent`, `IsLockedForDoer`, close by commit) run only after the read check, because a verified reporter is the poster of their request but may only see the customer view.

**Call sites to convert**:

| Area | Files |
|------|-------|
| Web | `routers/web/repo/`: `issue.go`, `issue_view.go`, `issue_list.go`, `issue_comment.go`, `issue_dependency.go`, `issue_content_history.go`, `issue_timetrack.go`, `issue_stopwatch.go`, `issue_page_meta.go`, `issue_pin.go`, `projects.go`, `attachment.go`, `mention.go`, `compare.go`; `routers/web/shared/project` |
| API | `routers/api/v1/repo/issue*.go`, `routers/api/v1/shared/project.go`, `routers/api/v1/api.go` |
| Services | `services/issue/`: `issue.go`, `comments.go`, `commit.go`, `label.go`, `suggestion.go`; `services/convert/issue*.go`; `services/markup/renderhelper_issueicontitle.go`; `services/mailer/mail_issue.go`; `services/mailer/incoming/incoming_handler.go` |
| Models | `models/activities/notification_list.go`; `models/issues/`: `issue_label.go`, `issue_update.go`, `issue_xref.go` |

### R3. Surfaces that do not use the issue search

**Decision**: Handle each of these explicitly and cover it in the visibility test (SC-005).

| Surface | Handling |
|---------|----------|
| Counters on repository, label, milestone and project (`issue_update.go`, `milestone.go`, `label.go`, `models/repostats/repo.go`, `models/unittest/consistency.go`) | Never count requests. The queue shows its own counts. |
| Poster and assignee filters (`models/repo/user_repo.go`) | Exclude posters who appear only on requests. |
| Activity page (`models/activities/repo_activity.go`) | Exclude requests for everyone. |
| Feeds, dashboard feed, heatmap | Write no `action` rows for requests. |
| Notifications list, API and unread count | Join the issue and re-check current agent status. `filterNotificationsByRepoAccess` checks only the repository today. |
| Project boards (`services/projects/issue.go`) and milestone lists | Pass `DeskRepoIDs`. Organization projects span repositories. |
| Suggestions (`services/issue/suggestion.go`), which looks up by index directly | Issue-aware check on every result. |
| Repository-wide comment list in the API | Join the issue and apply the same condition. |
| Attachments (`routers/web/repo/attachment.go`), which check only the unit | Load the issue and check it. |
| Issue icon/title rendering of pasted links | Issue-aware check. A failing check renders the plain link. |
| Repository migration from another Gitea (`services/migrations/gitea_downloader.go`) | Skip requests; see R38. |

**Accepted residue**: requests share the issue number sequence, so a reader of the repository can see gaps in numbering. Deleted issues leave the same gaps. No title, content or person can be learned. This is documented in the admin guide.

### R4. Cross-references

**Decision**: Text on a request creates no reference comments on other issues. References *to* a request from elsewhere are recorded on the request, and existing filtering (`FilterReadableComments`) hides those whose source the agent cannot read. In the other direction, the link to a request renders as plain text for non-agents.

**Rationale**: A reference comment on an ordinary issue would reveal the request's title to its readers. Customer text must not reference anything at all (FR-020).

### R5. Pins, dependencies, time tracking and moving

**Decision**: Not available on requests: the controls are hidden and the endpoints refuse.

**Rationale**: Each one shows titles or totals on surfaces shared with non-agents. The spec asks for labels, milestones, projects, assignees, references, search and webhooks only.

### R6. Requests stay hidden when the desk is off

**Decision**: The marker is on the issue, so hiding does not depend on the desk being enabled. Disabling keeps the `repo_unit` row and team grants and sets `service_desk.is_enabled = false`. When the feature is off for the instance, desk pages, settings and API return not found, and existing requests remain readable only by agents as ordinary issue pages.

---

## Permissions and accounts

### R7. The Service Desk unit

**Decision**: Add `unit.TypeServiceDesk = 11`. It is not a default unit, and only "no access" and "write" are offered in the team form. `Permission.IsDeskAgent()` is true when the user has **write** on that unit or on issues. It is always false for Actions job tokens and deploy keys.

**Rationale**: On a public repository everyone has read access to every unit, so read can never mean "agent". Job tokens are excluded because FR-044 keeps requests out of automation.

### R8. Choosing an agent team (FR-005)

**Decision**: An agent team is derived, never stored: a team that has the repository and write on the Service Desk unit. Adding a team in the desk settings adds the repository to a team that already has the unit. Granting the unit to a team that lacks it needs an organization owner, with a warning naming the other desk repositories the team will reach. Removing a team removes its repository link if Service Desk is its only unit. Otherwise the settings page explains that an owner must change the team's units. Owner and admin teams are shown as agents and cannot be removed.

**Rationale**: `team_unit` grants apply to all of a team's repositories. A repository admin must not be able to widen a team's rights in other repositories. Existing rules (`CanDoerManageOrgRepoCollaboratorTeam`) still apply to adding and removing.

**Alternatives considered**: a per-desk team table could disagree with the unit grant, which FR-005 forbids.

### R9. Desk bot

**Decision**: One `UserTypeBot` account per owner, created on first need and recorded in `desk_bot`. The name is `<owner>-desk`, or `<owner>-desk-2` and so on if taken. It has a non-routable address, a random unusable password, and the owner's visibility. Token creation for a bot listed in `desk_bot` is refused in the web admin page and the API, including for site admins. It joins no team and is never a collaborator; desk services check their own rules and then write as the bot.

**Rationale**: Sign-in paths already require `IsIndividual()`, but site admins can create tokens for bots today (`routers/web/admin/users.go`), which FR-053 rules out.

### R10. Which account authors a message

**Decision**: Look up `email_address` by lower-case address with `is_activated = true`, then require an active individual account that may sign in. Do not use `GetUserByEmail`, which also resolves no-reply addresses. If the repository owner has blocked the account, the bot authors the message.

**Rationale**: Blocking acts on an account, not on an address, and silently losing customer mail would be worse than an unlinked request. Linked accounts are always derived at read time, so activating or removing an address takes effect at once (FR-058).

---

## Email intake

### R11. Routing

**Decision**: One mailbox and one IMAP loop, as today. For each message, in this order:

1. A per-user reply or unsubscribe token in `To` or `Delivered-To`: existing behavior.
2. Desk addresses in `To`, `Cc`, `Delivered-To`, `X-Original-To` and `Envelope-To`: desk intake. A valid request address wins over a plain address of the same desk. Different desks are each processed once.
3. A per-user token in `References`: existing behavior.

Desk tokens are recognized by the `desk-` prefix before token decoding.

**Rationale**: Existing tokens use base32, which has no hyphen, so the two can never be confused (FR-009). Delivery headers cover `Bcc` and forwarding.

### R12. Address format

**Decision**:
- Desk: `desk-<owner>-<repo>`, lower case, stored in a table with a unique key.
- Request: `desk-<owner>-<repo>-<index>-<secret>`, where the secret is 16 lower-case base32 characters (80 random bits).
- If the desk key is taken by another desk or the local part exceeds 64 characters, a random 10-character key is assigned (`desk-<key>`). It contains no further hyphen, so it can never equal a standard form.
- If only the request address is too long, it becomes `desk-<index>-<secret>`.

Resolution: look up the secret and compare the index; otherwise look up the exact desk key; otherwise drop and log. The name part of a request address is not used, so request addresses survive renames.

**Rationale**: The unique constraint, not parsing, decides ambiguous names such as `a-b/c` and `a/b-c`. 80 bits cannot be guessed over email. The shortened request form departs from FR-026's literal prefix only where the prefix cannot fit, following FR-008's rule for long names.

### R13. Renames and transfer

**Decision**: On rename the new key becomes current and the old one stays valid while Gitea's own redirect for the old name exists. A desk that later claims the name takes the key over. The owner rename path (`services/user/user.go`) has no notification, so it calls the desk service directly. Transfer disables the desk, clears escalation approval and removes its keys.

### R14. Verified senders

**Decision**: New setting `TRUSTED_AUTHSERV_ID`. A sender is verified only if the **topmost** `Authentication-Results` header has exactly that server name, reports `dmarc=pass`, and its `header.from` equals the domain of the single `From` address. An empty setting means no emailed sender is verified.

**Rationale**: Only DMARC ties the result to the visible `From`. A sender can write lower headers, and headers with the right name if the operator's server does not strip them. The setting's documentation therefore requires a server that always adds its own header and removes forged ones. Forwarding commonly breaks SPF, so SPF or DKIM alone is not accepted.

**Alternatives considered**: verifying DKIM and DMARC inside Gitea needs DNS and a new dependency, and forwarded mail would often fail.

### R15. What is dropped

**Decision**: Drop and log: automatic replies (`Auto-Submitted` other than `no`, `X-Autoreply` and the existing checks), bounces (empty `Return-Path`, `multipart/report`, `mailer-daemon`), mail from the instance's sending address, and a missing, malformed or repeated `From`. `Precedence: list` alone is not a reason to drop.

**Rationale**: Google Groups and similar forwarders for `support@` add list headers to real customer mail.

### R16. Duplicates and failures

**Decision**: Each message gets a key: a hash of `Message-ID` and `From`, or of the content if there is no `Message-ID`. It is unique per desk and inserted in the same transaction as the request or comment. The acknowledgement is queued after commit. On a temporary error the message is marked unread again and retried up to five times, at most one minute apart. After that it is logged as an error and left in the mailbox. Handled and duplicate messages follow `DELETE_HANDLED_MESSAGE`.

**Rationale**: Fetching the body marks a message as read, so a failure today loses the mail. Including `From` stops a stranger from blocking someone else's message by reusing its identifier.

### R17. Threading without the request address

**Decision**: Desk emails use `Message-ID: <desk.<request>.<message>.<code>@domain>`, where the code is an HMAC keyed with the request's secret. `In-Reply-To` and `References` are checked against it. A valid match on the same desk threads the message; anything else is ignored and a new request is opened.

**Rationale**: No table of sent identifiers is needed, and replacing the reply address also invalidates old references. Some mail services rewrite `Message-ID`; the reply address still works there, so references are only the fallback.

### R18. Participants

**Decision**: A sender or addressee becomes a CC participant under FR-015 and FR-029, with at most 20 added per message and 100 per request. A removed participant keeps a row marked as removed, which blocks both re-adding and appending. A locked request accepts nothing and sends one automatic notice, limited like acknowledgements.

---

## Images and content

### R19. HTML to Markdown

**Decision**: Add `github.com/JohannesKaufmann/html-to-markdown/v2` (latest at planning time: v2.5.3, requires Go 1.26), wrapped in `modules/htmltomarkdown`. Before conversion, remove `script`, `style`, `head`, hidden elements and 1×1 images, and for replies the quoted blocks of common clients (`gmail_quote`, `blockquote[type=cite]`, Outlook's reply header). If the message has a real text part, that part is used. Licence, maintenance and output quality must be reviewed when it is added.

**Rationale**: The current dependency (`html2text`) produces plain text only. Correct Markdown escaping, lists and tables are more work than a small converter justifies. Output still passes through goldmark and the sanitizer, so the library is not a security boundary.

**Alternatives considered**: an in-house converter on `golang.org/x/net/html` (already a dependency) is the fallback if review rejects the library. The wrapper keeps callers unchanged.

### R20. Remote images

**Decision**: At intake, every remote image in HTML, Markdown or plain text is replaced by a unique placeholder and recorded in `desk_remote_image`. A queue downloads them afterwards:

- transport from `egress.NewSecurityPolicy(...)` (`modules/egress`), not the shared `httplib` client;
- `http` and `https` only, no cookies or credentials, at most 5 redirects, each checked at connection time;
- 10 seconds in total per image, a size cap enforced while reading, and the configured count per message;
- the actual bytes must be PNG, JPEG, GIF or WebP. SVG is not accepted.

The placeholder is then replaced by a link to the stored image or to `image-unavailable.txt`, using `content_version` to avoid overwriting an agent's edit. Images over the limit, or with downloads turned off, get the unavailable file immediately. The file holds the URL and one of a fixed set of reasons, never response text.

**Rationale**: The shared client has no destination limits. The egress transport checks the address it actually connects to, which covers DNS rebinding and redirects.

### R21. Rendering customer text

**Decision**: Requests render with a mode that (a) removes any `img`, `source`, `picture` or `video` address that is not on this instance, and (b) turns off mention, issue and commit linking for customer messages. The default sanitizer stays in place. In the customer view, attachment links are rewritten to portal or **My requests** routes, and a link to an unavailable-image file becomes plain text.

**Rationale**: Rewriting at intake covers known syntax. Blocking at render time also covers later edits and syntax the rewrite missed, so FR-021 does not depend on one step.

---

## Outgoing mail

### R22. Participant mail is a separate path

**Decision**: `services/servicedesk/mail.go` builds participant mail itself, from templates in `templates/mail/servicedesk/`, and sends it through the existing mail queue. One message per recipient, From name `owner/repo`, the instance's address, and the request address as `Reply-To`. If incoming mail is not configured there is no `Reply-To`, and the text points to the portal. The existing issue mailer sends requests to agents only.

`services/mailer/sender/message.go` logs message bodies at trace level; desk mail sets a flag that suppresses this.

**Rationale**: The issue mailer includes participants, mentions, unsubscribe tokens and agent-facing links. Adding exceptions there would risk G4. A separate path can only send what it is given: one public message and the previous public one.

### R23. Reply and state change together

**Decision**: When an agent replies and closes or reopens in one submission, participants get one email covering both. Images in mail appear as a named link to the portal, since repository attachment links would not open for them.

---

## Agent workspace

### R24. Public reply or internal note

**Decision**: `internal` is set at creation and cannot be changed. The editor has two clearly different modes, **Reply to customer** and **Internal note**. In the API, `internal` defaults to `false`, and setting it on an ordinary issue is an error.

**Rationale**: A default of public matches GitLab's notes API *(prior art)* and what existing issue integrations do. The API documentation states that the comment is emailed to customers.

### R25. Quick actions

**Decision**: Recognize actions only on their own line, outside code blocks and quotes. They are removed from the stored text. A comment consisting only of actions is saved as an internal note. Actions run after saving, one by one, with the agent's own permissions. Failures are returned to the agent: in the page, in the API response, or by email if the comment came by email. Editing a comment never runs actions.

A web UI, API or notification reply counts as an agent's comment. For email, the token must belong to the agent **and** `From` must be an activated address of that account; otherwise nothing is posted and the account owner is told. Customer messages never reach the parser.

### R26. Queue and metrics

**Decision**: The queue is a dedicated page over a new index on `(repo_id, is_desk, is_closed, updated_unix)`, with `id` as tiebreaker. "Waiting on customer", "escalated", first-reply time and customer reopen count are stored on `desk_request` and updated in the same transaction. The median uses an ordered query with an offset.

**Rationale**: SC-009 needs one index range scan at 50,000 requests. Deriving "last public message" per row would not scale. Median functions differ between the four supported databases.

---

## Escalation

### R27. Creating the issue

**Decision**: The desk service checks the rules, then creates the issue as the desk bot. The rules are: the doer is an agent; the target has the same owner, is approved, is not the desk itself, is not archived and has the internal issue tracker enabled; and an API token's own repository limits also allow the target. The target's "who may create issues" setting is not applied, because the owner's approval replaces it.

Labels match by name among the target's repository and organization labels; missing ones are created in the target repository with the same color.

**Approval** can be changed only by an organization owner, the owning user, or a site admin.

### R28. Public targets

**Decision**: A target counts as public when its issues can be read by people beyond the owner's members: a public or internal (limited-visibility) repository, or one with anonymous or everyone access to issues. The web UI and API require explicit confirmation, checked again on submit. `/escalate` refuses. Individually invited collaborators do not make a target public.

### R29. Mirroring

**Decision**: A notifier watches escalated issues and queues work to create, update or delete an internal note, linked to the source comment in `desk_mirrored_comment`. Notes contain the author's display name and the comment text, with no attachments, mentions or references. Before each copy the service checks that sharing is on, the target is still approved and the desk is enabled.

When sharing stops or approval is withdrawn, the last known title and state stay as a frozen snapshot. Anyone with write access to issues in the target can stop sharing from the escalated issue.

**Rationale**: A queue keeps engineers' comments fast and retries failures. A snapshot avoids showing new information after consent ends.

---

## Portal, My requests and form

### R30. Sign-in link and session

**Decision**: The link is `/-/desk/portal/signin#<token>`. The page reads the token from the fragment and submits it when the visitor presses **Sign in**. Tokens are 32 random bytes; only a SHA-256 hash is stored. Use is a conditional update, so a link works once even if submitted twice at the same time. The session is a separate cookie (`HttpOnly`, `SameSite=Lax`, `Secure` on HTTPS), also stored as a hash and valid for 24 hours. The page always gives the same response, and the lookup and the mail run in the background.

**Rationale**: A fragment is not sent to servers or in `Referer`, so the link stays out of access logs (FR-069). Mail scanners that open the link do not press the button. Hashing without a slow function is fine for random tokens of this length. Existing cross-origin protection covers the POST routes.

**Changed during implementation**: The cookie was planned to be limited to the portal path. The browser would then not send it to `/{owner}/{repo}/desk/new`, which needs it to verify the sender (FR-012). It has the path of Gitea's other cookies, and only the portal and the form read it.

### R31. One customer view

**Decision**: The portal and **My requests** share one service that returns an allow-listed structure: title, state, public messages, their attachments, and participants. Templates never receive the issue itself. Access is checked for every request and attachment. Files are served through dedicated routes that also confirm the file belongs to a public message.

**Rationale**: New issue features cannot leak into a structure that lists what it contains.

### R32. Web form and access without sign-in

**Decision**: `/{owner}/{repo}/desk/new` and `/-/desk/portal` are registered outside the repository permission and `REQUIRE_SIGNIN_VIEW` middleware. The form handler resolves the repository itself and returns the same not-found page for a missing repository, a disabled desk and a disabled form. It shows only the desk's name. It uses the existing captcha check and posts files together with the form, so there is no anonymous upload endpoint.

---

## Limits, integrations and lifecycle

### R33. Rate limits (FR-018, FR-054)

**Decision**: Fixed one-hour windows held in the instance cache, updated under `modules/globallock`:

| Limit | Value |
|-------|-------|
| New requests per sender address | 20 per hour |
| Comments per sender address | 60 per hour |
| Acknowledgements and locked notices per recipient | 10 per hour |
| Emails to one recipient caused by other participants' messages | 60 per hour |
| New requests per desk | 500 per hour |
| Participant comments per desk | 2,000 per hour |
| Acknowledgements per desk | 2,000 per hour |
| Web form submissions per visitor | 10 per hour |
| Sign-in links per address | 5 per hour |
| Sign-in link requests per visitor | 20 per hour |

A visitor is an IPv4 address or an IPv6 /64 network. Agents' replies are not limited. Messages above a request or comment limit are dropped and logged; above a mail limit, only the mail is skipped. The form shows a "try again later" message; the portal page keeps its usual response.

**Rationale**: SC-009's desk of 50,000 requests is far below these rates in normal use. The per-recipient limits protect third parties, since a forged `From` or `Cc` costs an attacker nothing. The values are constants: no need for configuration is known, and each new option is permanent.

**Alternatives considered**: a database table for counters adds writes on every message. With the in-memory cache a restart resets the windows, which is acceptable. Instances with several processes need the shared cache and lock they already configure.

### R34. Which integrations see requests

**Decision**: The dispatcher in `services/notify` asks each notifier whether it handles desk requests, and the default is no. Opted in: mailer, notifications, webhooks, indexer, audit, project workflows and websocket. Not opted in: Actions, activity feed, and every future notifier until someone decides.

**Rationale**: FR-044 and FR-040 again need a default that hides.

### R35. Webhooks

**Decision**: New event `desk_request` with actions `created`, `replied` and `escalated`. "Send everything" does not include it. Existing issue events are sent for a request only if the hook also chose `desk_request` explicitly. Internal notes send nothing. Payloads contain no participant addresses.

**Rationale**: FR-066 says *explicitly subscribe*, and "send everything" hooks predate the feature.

### R36. Logging and audit

**Decision**: One debug line per processed message with the fields in FR-069. Request addresses are logged with the secret replaced by `***`. Audit actions are defined in `models/audit/action.go` for the events in FR-068. Team changes on the desk page also keep their existing audit events.

### R37. Deletion

**Decision**: Desk rows join the existing cleanup in `services/issue/issue.go` and `services/repository/delete.go`. Deleting an owner deletes its bot. Expired links and sessions are removed by a cron task. If an escalated issue is deleted, the escalation remains and shows "no longer available"; if a request is deleted, the engineering issue remains.

### R38. Repository migration

**Decision**: API issues carry `desk_request: true`. When migrating from another Gitea, the downloader skips issues with that marker. The SDK type (`gitea.dev/sdk`) needs the field first; until then the downloader must decode it itself.

**Rationale**: Existing issue endpoints return requests to agents (FR-065). Without this, an agent who migrates a repository would turn requests into ordinary, visible issues.

### R39. Database migration

**Decision**: One migration, next free number (370 at planning time), in `modelmigration/v29`, adding two columns, one index and the new tables with `SyncWithOptions` and `IgnoreDropIndices`. No data is changed. Issue indexer versions are raised, so indexes rebuild on first start.

---

## Prior art checked during implementation

Read on 2026-12-25, for T001:

| Topic | GitLab today | Here |
|-------|--------------|------|
| Who sees requests ([Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/), [confidential issues](https://docs.gitlab.com/user/project/issues/confidential_issues/)) | Tickets are confidential. Members from Planner or Reporter up see them, and so do assignees; others do not find them in lists, boards or search. A ticket can be made public. | Same model with a fixed marker (R1). Two differences: only write access makes an agent, because everyone can read a public repository, and a request can never be made public. |
| Internal notes ([discussions](https://docs.gitlab.com/user/discussions/), [notes API](https://docs.gitlab.com/api/notes/)) | `internal` is optional and defaults to `false`; an internal note cannot become a public comment, and carries a badge and a different background. | Confirms R24. |
| External participants ([external participants](https://docs.gitlab.com/user/project/service_desk/external_participants/)) | Added from `Cc` or by an agent, with a limit per ticket. | Same idea, with the rules of R18. |

Nothing found changes a decision above.

### Library reviewed for R19

`github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3 is accepted, for T043. MIT licence; released this year; about 7,000 lines without network, process or `unsafe` use outside its command line tool; its only new runtime dependency is the author's `dom` helper. Escaping, nested lists, links and tables came out right in `modules/htmltomarkdown/htmltomarkdown_test.go`. Tables used only for layout, which emails are full of, are unwrapped by the wrapper before conversion.

## Points for reviewers

These were decided without anyone to ask.

1. **Release number**: the PRD targets 1.27, but the checkout is past it; the newest migrations are in `modelmigration/v29`. The plan follows the checkout.
2. **Team grants are organization-wide** (R8), so desk admins cannot always complete FR-003's team choice without an owner.
3. **Issue number gaps** remain visible (R3).
4. **New dependency** for HTML conversion (R19).
5. **API comments are public by default** (R24).
6. **Rate limit values** (R33) and the limit of 100 participants per request (R18).

No clarifications remain open.
