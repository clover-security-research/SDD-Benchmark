# Phase 0 Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available to answer questions. Every item below was decided from the
specification and from reading the code at `b69b9c02e63`. Items marked
**Needs confirmation** are decisions a stakeholder should review; none of them
blocks planning.

Format per item: Decision / Rationale / Alternatives considered.

---

## What exists today (facts the design is built on)

- Statements of reasons are `DsaStatementOfRecord` rows created inside the
  `Reviewable#perform` transaction (`app/models/reviewable.rb:478-499`). The row
  holds only `reviewable_id`, a JSON `payload`, a status and the classifier. It
  does not hold who took the decision, the member or post concerned, the action
  taken, or the content.
- Decision messages are sent from nine call sites that call
  `Dsa::AppealInstructions.message_options` with no arguments
  (`lib/dsa/appeal_instructions.rb`). Some are sent synchronously inside the
  perform transaction (silence system message, account-deleted email); others
  are sent from jobs after commit (post hidden, post removed, suspension email).
- Notices (`Dsa::Notice`) become a group personal message. There is no way to
  close a notice, no outcome email, and no link from a notice to a reviewable or
  a statement, although the receipt promises "the reviewing team will email you
  the outcome".
- Email verification for the notice form is `Dsa::NoticeVerification` (Redis,
  30 minutes, 6 digits, 5 attempts) with `Dsa::NoticeRateLimiter`.
- Suspension is enforced per request, not at sign-in: the current-user provider
  discards a suspended user (`lib/auth/default_current_user_provider.rb:260-262`)
  and then deletes the session cookie. Several sign-in paths (password reset,
  account activation, invite redemption) do not check suspension at all and rely
  on that safeguard. Suspending does not delete session tokens or API keys.
- On a site without secure uploads, an upload is public to anyone who has its
  address, the address is derived from the file's content hash, identical files
  share one record, and the web server serves images without going through the
  application. Uploading requires a signed-in user.
- Category group moderators see the flagger, scores, notes and history of
  reviewables in their categories, can hide and delete posts there and recover
  deleted posts, and cannot suspend, silence, unsilence or delete members.
- `users` has one current suspension state and one current silence state. The
  only link to the action that caused it is the newest `UserHistory` row, which
  carries `reviewable_id`.
- The repository has no PDF generator. Reports are concerns under
  `app/models/concerns/reports/`. Synchronous admin CSV downloads exist
  (`Admin::WatchedWordsController#download`).
- The JSON:API Kit has one core consumer (`Api::GroupsController`), no
  anonymous or non-admin consumer, and no support for file downloads or
  action-style endpoints. Nothing requires new endpoints to use it.
- `.specify/memory/constitution.md` is the unfilled template.

---

## R1. Where a decision lives

**Decision**: Add a `dsa_decisions` table (`Dsa::Decision`). One row per
statement of reasons (unique `statement_of_record_id`) or per "no action"
notice closure (`notice_id`, no statement). It carries the case reference, the
appeal deadline, the decision kind, who decided (internal), the member and
content concerned, the content snapshot, and the facts needed later to apply an
outcome safely. A row is created whenever a statement is recorded, whether or
not appeals are enabled.

**Rationale**: `DsaStatementOfRecord.reviewable_id` is `NOT NULL` and the
payload is shaped for external reporting. FR-003 says "no action" records must
not be treated as statements of reasons, so they cannot be rows in that table.
Recording decisions while appeals are off means that turning appeals on later
needs no further backfill (User Story 10, scenario 5).

**Alternatives considered**: (a) Add columns to `dsa_statement_of_records` and
make `reviewable_id` nullable for "no action": every existing reader of that
table (classification, pending-statement queries, any export) would have to
filter "no action" out, and one miss breaks FR-003. (b) Store the reference in
the JSON payload: not indexable or unique, and the payload is sent to an
external reporting schema.

## R2. Case reference numbering

**Decision**: `DSA-<year>-<number padded to 6>`, year in UTC. Numbers come from
a `dsa_decision_sequences` row per year, incremented with a single
`INSERT … ON CONFLICT … DO UPDATE … RETURNING` inside the transaction that
creates the decision. `dsa_decisions.reference` is unique. Padding widens
naturally above 999,999.

**Rationale**: Gives ordered numbers that restart each year and are never
reused. A rolled-back or discarded decision leaves a gap, which the spec
allows. A database sequence would not restart per year.

**Alternatives considered**: `MAX(number)+1` (races); one PostgreSQL sequence
per year (DDL at runtime); deriving from the row id (does not restart).

## R3. Recording a decision around `Reviewable#perform`

**Decision**: Two steps inside the existing perform transaction.

1. **Prepare**, before the `perform_*` method runs, only when DSA reporting is
   on and the reviewable class says the action produces a decision of a known
   kind (new `Reviewable#dsa_decision_kind(action_id)`, implemented next to each
   `dsa_statement_attributes`). Prepare allocates the reference, creates the
   decision row, captures the content snapshot and whether an anonymous visitor
   could view the content **before** the action changes it, snapshots the
   excluded people (R12), and creates the affected-member party.
2. **Finalize**, after the statement is recorded: link the statement, and store
   the effect markers (R14) read back from the post or member. If no statement
   resulted, the prepared row is deleted (a gap in numbering).

While the `perform_*` method runs, the prepared decision is exposed through
`Dsa::Decision::Current` (an `ActiveSupport::CurrentAttributes`), which
`Dsa::AppealInstructions.message_options` reads.

**Rationale**: Decision messages are built during `perform_*`, some of them
synchronously, so the reference has to exist before the action runs. The
"viewable by an anonymous visitor when the decision was taken" fact (FR-021)
can only be measured before the post is hidden or deleted. The nine message
call sites already call `message_options` with no arguments, so a scoped
current value reaches all of them without threading a parameter through
`Post#hide!`, `PostDestroyer`, `UserSilencer`, `UserSuspender`,
`User::Silence`, `User::Suspend` and `ReviewableActionBuilder`.

**Alternatives considered**: Resolving the decision lazily when the message is
rendered (fails for the messages sent synchronously inside the transaction);
passing the decision explicitly through every layer (seven classes and two
services change signature for one value); allocating a reference for every
perform (most actions produce no decision, so most numbers would be gaps).

## R4. Which decisions can be appealed in the product in this release

**Decision**: Every decision gets a reference and a deadline. Six kinds can be
appealed in the product and get the new message text:

| Kind | Source |
|---|---|
| `post_hidden` | visibility "content disabled" on a `Post` target |
| `post_removed` | visibility "content removed" on a `Post` target |
| `silenced` | provision "partial suspension", any reviewable type |
| `suspended` | account "suspended", any reviewable type |
| `account_deleted` | account "terminated" |
| `no_action` | notice closed with No action |

Everything else is kind `other` and is not appealable in the product: content
edited, queued post rejected, avatar removed, profile content removed, the
automated tool actions on topics, and content decisions about chat messages or
post-voting comments. Their messages keep today's behaviour (appeal-email line
when configured).

**Rationale**: The spec's outcome table (User Story 7) defines an effect for
exactly these six kinds, and FR-004 lists exactly their messages. Chat is
excluded by the spec. For the other kinds there is no specified, safely
reversible effect, and SC-005 requires every overturn to apply itself.

**Needs confirmation**: SC-001 says 100% of decisions recorded while appeals
are enabled can be appealed. With this decision that holds for the six kinds
and for chat by exclusion, but not for the remaining `other` kinds, which stay
on the email route. Extending coverage means defining an Overturn effect for
each (for example "approve the rejected queued post", "restore the avatar").

## R5. Notices: closing, outcome email, and reporters as parties

**Decision**: Add closing to notices. A member of the notice-handling group
(or an admin) closes a notice from its message with one of:

- **No action**: records a `no_action` decision (FR-003), with the reported
  link, the post it resolves to (if any) and its snapshot.
- **Action taken**: links the notice to one or more existing decisions about
  the post the notice resolves to (`dsa_decision_notices`).

Either way the reporter gets the outcome email with the case reference, the
deadline, the link and their representative code (FR-004), and a
notice-submitter party is created for that decision.

**Rationale**: FR-003 and User Story 4 require "No action". FR-008 and the
"several notices, one decision" edge case require reporters to be parties to
decisions their notice led to, and today nothing records that relationship, so
the only reliable source is the person closing the notice. It also delivers
the outcome email the receipt already promises.

**Alternatives considered**: Inferring the link by matching the notice URL to
later decisions on the same post (would attach reporters to decisions taken
for unrelated reasons); shipping only "No action" (leaves FR-008 unmet for
action decisions).

## R6. The case conversation is not topics and posts

**Decision**: Dedicated tables: `dsa_appeal_cases`, `dsa_appeal_parties`,
`dsa_appeal_submissions`, `dsa_appeal_evidence_items`, `dsa_appeal_events`,
`dsa_appeal_accesses`, `dsa_appeal_drafts`. Submission text is cooked with
`PrettyText.cook` using a reduced rule set, oneboxes and inline oneboxes off,
and mentions and hashtags not rendered. Submissions cannot be edited.

**Rationale**: FR-036 and FR-037 list more than a dozen places a case must not
appear or have an effect (search, lists, streams, profiles, feeds, direct
addresses, link previews, quotes, backlinks, exports, integrations,
notifications, mentions, statistics, trust level, badges). Every one of those
is driven by `Topic`/`Post` and their callbacks. Content that is never a post
is absent from all of them by construction, including ones added later by
plugins. Sides also need per-row visibility that a topic cannot express. No
editing means there is no edit history to leak (FR-024).

**Alternatives considered**: A personal message per case (cannot hide one
side from another, exposes reviewer usernames, requires the suspended member
to use the whole posting stack, and needs every listed surface to be patched
individually); whispers or a hidden category (same problems).

## R7. Sides and what each party receives

**Decision**: A side is a principal party (the affected member, or one notice
submitter) plus that principal's representatives. Each submission has an
author side; team replies are addressed either to chosen sides or to all
sides. Two separate serializer families exist: party serializers built from an
explicit allow-list with no staff attribute at all, and reviewer serializers.
They are never the same class with conditions. Identifiers that parties
receive for submissions, evidence and events are random UUIDs, and party-facing
events are stored per side.

**Rationale**: FR-018 forbids disclosing even the fact of another side's
participation. Sequential ids would show gaps where the other side posted.
FR-024 says hiding staff identity in the display is not enough, so the
identity must be absent from the payload; a separate allow-list serializer
makes "absent" the default for any attribute added later.

**Alternatives considered**: One serializer with `include_*?` conditions (one
forgotten condition leaks an identity); filtering in the interface (explicitly
ruled out by FR-024).

## R8. One access decision for every way of reaching a case

**Decision**: `Dsa::Appeals::CaseAccess.resolve(reference:, actor:)` is the
only way any endpoint obtains a case. It returns a viewer (party with side, or
reviewer) or raises `Discourse::NotFound`. Pages, JSON, the case file,
evidence files, drafts, notification links and email links all go through it.
Unknown reference, malformed reference, existing-but-inaccessible reference,
removed representative and expired access all produce the same response body
and status. The page shell for `/appeals/<reference>` is identical whether or
not the reference exists.

**Rationale**: FR-015 and FR-017. References are sequential and published in
the register, so the reference alone must carry no information.

## R9. Accountless access

**Decision**:

- **Request**: reference, email, optional representative code and display
  name. The request path does the same work for every input: rate limits,
  store a verification token, enqueue a job, return `202` with the token and a
  neutral message. The **job** decides entitlement (FR-011) and sends the
  6-digit code only to an entitled address; otherwise it sends nothing and the
  token can never verify.
- **Verify**: token and code, 5 attempts, 30 minutes: the existing mechanism,
  generalised from `Dsa::NoticeVerification` so the notice form and appeals
  share it (FR-010).
- **Grant**: a `dsa_appeal_accesses` row tied to one party; the browser holds a
  random token in an encrypted, `HttpOnly`, `SameSite=Lax`, `Secure` (when the
  site forces HTTPS) cookie scoped to `/appeals`; only its SHA-256 digest is
  stored. 30 days, revocable, re-checked on every request together with the
  party not having been removed. State-changing requests need the standard
  CSRF token, which anonymous browsers already obtain from `/session/csrf`.
- **Rate limits**: per email digest, per reference and per network origin, on
  request, verify and lookup.

**Rationale**: Deciding entitlement in the job keeps request timing and
response identical for entitled and non-entitled addresses (FR-015) and means
no mail can be sent to an arbitrary address (FR-016). Storing a digest means a
database read does not yield usable access.

**Alternatives considered**: Returning different responses for unknown
references (enumeration); putting the grant in the Rails session (one-hour
server session, not revocable per case); a signed cookie without a server row
(cannot be revoked when a representative is removed, FR-013).

**Trade-off recorded**: The per-reference limit has to be generous enough that
someone reading references from the public register cannot lock a real party
out by exhausting it. The representative code has about 100 bits, so the limit
is there to bound mail volume and load, not to stop guessing.

## R10. Representative codes

**Decision**: The code is derived, not stored:
`HMAC-SHA256(key derived from the site secret, "<party id>:<code version>")`,
encoded to 20 base-32 characters. `dsa_appeal_parties.representative_code_version`
is the only stored value; reset increments it. Checking is a constant-time
comparison. The code is valid only while the decision can be appealed or its
case is open.

**Rationale**: FR-012. The code has to be printed in decision messages (some
rendered later in jobs) and shown to the party on their case page, so it must
be recoverable, but a stored secret would sit in the database, in backups and
in job arguments. Deriving it avoids storing it anywhere. Messages carry only
the decision id; the code is computed when the message is rendered.

**Alternatives considered**: Random code stored in plain text (readable from
any backup); stored as a digest (cannot be shown again or put in later
messages).

## R11. Appeal mode for suspended members

**Decision**: A suspended member never becomes `current_user`. The
current-user provider keeps discarding suspended users exactly as today. When
the discarded user arrived by browser session cookie (not an API key, user API
key, shared session header or impersonation) and has appeal access, the
provider records them separately as the request's **appeal member** and keeps
the session cookie alive under the normal session lifetime. Only the appeals
controllers read the appeal member.

On top of that, an `ApplicationController` filter refuses every request that
has an appeal member unless the controller action is explicitly marked
`allow_in_appeal_mode` (the appeals endpoints, sign-out, the CSRF token
endpoint, and the asset endpoints the page needs). Page navigations are
redirected to My appeals; everything else gets `403`. The message bus refuses
connections that carry an appeal member.

Sign-in: the suspension check in `SessionController#login_error_check`, in the
external-login callback and in `Auth::Result` is relaxed only when the member
has appeal access. All other checks run unchanged and in the same order
(credentials, second factor, activation, approval, blocked addresses, rate
limits).

Appeal access (FR-038) is computed on each request from current data: the
member has a decision about them inside its window, or an undecided case. When
appeals are off, only an undecided case counts (FR-073).

**Rationale**: The spec's highest-risk requirement is FR-040/041: the site
itself must refuse everything else, for every client and credential. Making
the suspended member a normal `current_user` and then subtracting permissions
would require finding every controller, engine, plugin, middleware and
guardian path, now and in future; Guardian has no suspension concept at all,
and existing sign-in paths rely on the provider safeguard. Keeping
`current_user` empty inverts that: anything that has not been written for
appeal mode sees an anonymous request or is refused, including plugin
controllers, mounted apps, route constraints, API keys and the MCP endpoints,
which each keep their own suspended checks. The explicit allow-list filter
then removes even what an anonymous visitor could do (FR-041: no reading other
content), and is pinned by a spec that enumerates every controller, following
`spec/lib/read_only_mixin_spec.rb`.

Because the state is derived per request, the transitions in FR-044 need no
extra code: when the suspension ends the same cookie yields a normal
`current_user`; when appeal access ends the provider deletes the cookie as it
does today.

**Alternatives considered**: (a) Normal session plus a route guard in the
interface (the PRD's wording; leaves the whole API open, rejected in the
spec). (b) Normal `current_user` plus a server-side allow-list filter only:
misses everything outside `ApplicationController` (message bus, uploads served
by the web server, mounted apps) and anything that skips the filter. (c) A
separate credential and cookie for appeal mode: FR-039 requires the member's
usual sign-in methods, and it would duplicate token rotation and expiry.

**Residual exposure, accepted**: static assets and non-secure upload files are
served to an appeal-mode browser as they are to any anonymous visitor, because
the web server serves them without the application.

**Side effects to cover in tests**: sign-in paths that never checked
suspension (password reset, activation, invite) now yield an appeal-mode
session when the member has appeal access, which is consistent with FR-039;
they yield nothing more.

## R12. Routing, eligibility and exclusions

**Decision**:

- **Routing** (FR-046): content kinds (`post_hidden`, `post_removed`,
  `no_action`) go to the category's moderation groups when category routing is
  on, category group moderation is enabled, the decision recorded a category,
  and that category still has moderation groups. Everything else, and every
  account kind, goes to the appeals group. The category used is the one
  recorded at decision time. The routed team is stored on the case and
  re-evaluated at filing, on reassignment and by a scheduled job, which also
  performs the fallbacks in FR-049 (appeals group, then admins, then
  "unassignable" with an admin alert).
- **Eligibility** is always evaluated at the moment of the action from live
  data (FR-047): not excluded, **and** admin or current member of the routed
  team, **and** personally permitted for that kind:

  | Kind | Reviewer must be able to |
  |---|---|
  | `post_hidden` | review the post: staff, or group moderator of the post's category, and able to see it |
  | `post_removed` | delete and recover that post (`can_recover_post?` / `can_moderate_topic?`) |
  | `no_action` | see the review queue and, when the notice resolves to a post, review that post |
  | `silenced` | `can_silence_user?` and `can_unsilence_user?` for that member |
  | `suspended` | `can_suspend?` and `can_unsuspend?` for that member |
  | `account_deleted` | be staff (admin if the deleted account was staff) |

- **Excluded**, whatever their role (FR-048): the decision-maker, the
  statement's classifier, everyone who flagged or reported the content, and
  every party. Flaggers and the decision-maker are copied onto the decision
  when it is recorded, because the reviewable and its scores can be deleted
  later; parties and the classifier are checked live. A staff account whose
  email equals an accountless party's email is treated as that party.
- The Appeals tab lists only eligible cases, and every reviewer endpoint
  re-checks eligibility. An ineligible person gets "not found".

**Rationale**: Outcomes are applied on the reviewer's authority, so the
reviewer must hold the permission themselves; otherwise the feature becomes a
way around the permission model (User Story 3, User Story 7 scenario 7).
Category moderators cannot touch account measures today, so account kinds
never go to category teams.

**Consequence recorded**: The admin may choose any group as the appeals group.
Members who are not staff can then see cases routed to it only where they
personally hold the permission, which for account kinds means never. The
setting description says so.

## R13. Reviewer timeline

**Decision**: The timeline merges the decision, case events, and the review
history (scores and flaggers, actions, notes, claims). The review-history part
is included only when `Reviewable.viewable_by(reviewer)` contains that
reviewable; otherwise the timeline shows the decision and case events only.
Links to the member's other cases and admin page appear only where the
reviewer is independently eligible and is staff (FR-052).

**Rationale**: FR-027: a reviewer must not learn through an appeal what the
review queue would not show them.

## R14. Applying outcomes

**Decision**: Deciding and applying are separate.

- `Dsa::Appeals::Decide` (one transaction, row lock on the case): re-checks
  eligibility, that the case is undecided, the reason, that Modify is offered
  for the kind and that a new end date is earlier than the one in force;
  records the outcome, the event and the staff log entry; enqueues the apply
  job.
- `Dsa::Appeals::ApplyOutcome` (job, idempotent): compares the current state
  with the **effect markers** stored when the decision was recorded, acts only
  if they still match, and records what was and was not changed.

  | Kind | Marker stored at decision time | Still "this decision" when |
  |---|---|---|
  | `post_hidden` | `posts.hidden_at` | post is hidden, not deleted, `hidden_at` equals the marker |
  | `post_removed` | `posts.deleted_at`, `deleted_by_id` (and the topic's, for a first post) | post is deleted with the same marker, not deleted by its author, topic not separately deleted |
  | `suspended` | `suspended_at`, `suspended_till`, the suspension's `UserHistory` id | both columns equal the markers and no later suspension entry exists |
  | `silenced` | `silenced_till`, the silence's `UserHistory` id | column equals the marker, no later silence or unsilence entry exists |
  | `account_deleted` | none | never changes state |
  | `no_action` | resolved post id | post still exists and has no pending review item |

- Effects use the same code staff actions use, performed as the deciding
  reviewer: `Post#unhide!`, `PostDestroyer#recover` (then `Post#hide!` for
  Modify), `UserSilencer.unsilence`, `UserSuspender.unsuspend`. Modify on an
  account measure sets the earlier end date, reschedules the expiry job and
  logs it. `no_action` creates a review item for the post with the appeal
  reference attached; the person who took the "no action" decision is refused
  when they try to act on that item (FR-060). If the notice link does not
  resolve to a post, the notice is reopened for the notice-handling group
  instead and the case records that.
- Retry for 24 hours (1, 5 and 30 minutes, then hourly). The case shows
  "Outcome applied" only after success. After 24 hours it shows "Outcome not
  applied" and alerts the assigned and deciding reviewers and admins.
- A member-level record of the outcome is written to the staff action log
  against the member, and an overturned account decision no longer counts
  toward the member's penalty totals.

**Rationale**: FR-054 to FR-058. The marker comparison is what stops an
overturn of an expired or superseded measure from lifting a later, unrelated
one. Using the existing action code satisfies FR-055 and keeps logs truthful.

**Alternatives considered**: Calling "unsuspend"/"unsilence" unconditionally
(the PRD wording; lifts unrelated measures); applying as the system user
(hides who is responsible, and bypasses the permission check built into the
underlying actions).

## R15. Evidence files

**Decision**: Evidence is uploaded through an appeals endpoint, not the general
upload endpoint. Files are stored with the existing upload machinery and a new
`UploadCreator` option that forces a random storage key and disables
content-hash de-duplication. The storage address is never sent to any client.
Files are served only by an appeals endpoint that runs the case access
decision and streams the bytes with attachment disposition, `nosniff`, a
sandboxing content security policy and no shared caching. Raster images may be
shown inline through the same endpoint; SVG never is. No thumbnails are
generated. Files are attached to the evidence item with `UploadReference` so
orphan clean-up leaves them alone.

Type and size limits are the site's member limits, checked by the appeals
endpoint before the upload is created, because accountless uploads are stored
under the system user and the upload validator would otherwise apply the staff
extension list. Uploads are rate limited per party, more tightly for
accountless parties.

**Rationale**: FR-034 and FR-013 (access ends at once when a representative is
removed). With ordinary uploads on the default store, anyone who ever saw the
address keeps access, the address is derivable from the file, and the general
upload endpoint is closed to accountless and appeal-mode users anyway.

**Alternatives considered**: Requiring secure uploads (needs object storage;
most sites would have no confidential evidence); a new private storage backend
for local and object stores (large, and duplicates the store abstraction).

**Residual exposure, accepted**: on the local store the bytes sit under the
public uploads directory at a 160-bit random path that is never disclosed.

## R16. Evidence cards and links

**Decision**: A link is a forum link when it points at this site and resolves
to a post through the router. At submission the submitter's permission to view
the post is evaluated: a member's own guardian; for an accountless party an
anonymous guardian **and** the site not requiring login. If permitted, the
card captures author, date, category, topic title and text. If not, only the
link and the resolved post id are stored, and the party is shown "forum link
attached" (the same result for a post that does not exist). Every later view
re-checks the viewer's own current permission; parties additionally need the
submitter to have been permitted. Reviewers who may see the post see the
captured version even after edits or deletion.

External links are stored as links; their preview is produced by the existing
onebox engine in a job, which applies the existing outbound-request
protections. Links inside submission text are plain links.

**Rationale**: FR-030 to FR-035. `can_see_post?` does not consider
login-required sites, so the anonymous case needs the extra condition.

## R17. Notifications, drafts and email

**Decision**:

- Members get a new notification type for case activity addressed to their
  side. Its data holds the case reference and an event key only. It is
  excluded from the notification web hook. In appeal mode the appeals endpoint
  lists only this type (FR-043).
- Drafts are a party-scoped appeals table, not `Draft`, so they do not appear
  in the member's drafts list or count, and accountless parties get them too.
- New mail templates, registered for admin customisation: access code, new
  reply (no content, at most one an hour per party and case, with a
  stop-emails link), representative joined, outcome, and notice outcome.
  Outcome mail goes to accountless parties and to members who are suspended.
  Mail to accountless parties is sent in the language recorded when they
  joined. The "stop emails" link is a derived token per party; it stops reply
  notices, not the outcome.
- All of it is signed with the team label stored on the submission or outcome
  (FR-025): the category team name only when that team has at least three
  eligible members.

**Rationale**: FR-059, FR-061, FR-062. `Jobs::UserEmail` skips suspended
users, so outcome mail uses its own mailer.

## R18. Case file

**Decision**: A self-contained HTML document generated on request for the
requesting viewer from the same serializer output as their case page, with a
download disposition. Attached files are listed by name, not embedded.

**Rationale**: FR-063/064 require the file to contain exactly what that person
may see; rendering from the same data makes that true by construction. The
repository has no PDF generator and adding one is a new dependency for a P3
story; HTML can be stored and printed to PDF by the recipient.

**Alternatives considered**: Adding a PDF library; generating in the browser
(the content would then be assembled client-side from data that must already
be filtered, with no benefit).

## R19. Register, export and dashboard

**Decision**: One query object feeds the public register (page and JSON,
available signed out, including on login-required sites, when the register
setting is on) and the admin CSV (synchronous download, admin only, available
when the register is off). Columns are exactly those in FR-065. CSV cells are
neutralised against spreadsheet formula injection. The dashboard is a report
concern (appeals filed, share overturned, median days to decision, by kind).

**Rationale**: SC-012 requires the register and the export to match exactly.

## R20. Settings and rollout

**Decision**: New settings beside the existing DSA ones: `dsa_appeals_enabled`
(default off, validator requires `dsa_reporting_enabled`; reporting cannot be
turned off while appeals are on), `dsa_appeals_group` (default moderators),
`dsa_appeals_category_routing` (default on), `dsa_appeal_window_days` (default
180, minimum 180), `dsa_appeals_public_register` (default on),
`dsa_appeals_dispute_settlement_info` (default empty). A problem check tells
admins to switch when an appeal email is configured and appeals are off.

Backfill (FR-007): a pre-deploy migration gives every existing statement a
decision row with a reference numbered in decision order and a deadline, using
SQL only. A job fills in content snapshots and members for those rows and
catches statements recorded by old code during a deploy. Backfilled rows
record that their snapshot was taken at backfill time, not at decision time,
and are treated as not anonymously viewable.

**Rationale**: FR-072 to FR-074, the migration rules in
`.skills/discourse-migration`, and FR-002: the deadline is stored per decision
so a later change to the window never shortens it.

## R21. Interface and API style

**Decision**: Classic controllers calling `Service::Base` services, JSON
rendered with ActiveModel serializers, under `/appeals`, `/review/appeals` and
`/admin`. Ember routes with `.gjs` templates, components built from ui-kit
primitives and FormKit, `ajax` for data, plain JavaScript for business logic.
No JSON:API Kit endpoints and no change to the Kit. No WarpDrive models.

**Rationale**: The feature needs anonymous access, action-style endpoints,
identical "not found" responses and file downloads, none of which the Kit
offers today, and the project rule is that the Kit is not changed without its
owner's request. Nothing requires new endpoints to use it. The existing DSA
screens use this same style.

## R22. Other identities that could cross the boundary

**Decision**: Party endpoints accept a browser session only: API keys, user
API keys and impersonated sessions are refused. The three new staff-log
actions are visible to admins only.

**Rationale**: An admin impersonating the affected member would otherwise read
a case they are excluded from reviewing. A moderator who is the appellant
could otherwise read in the staff log who decided their own appeal (FR-024).

**Residual exposure, accepted**: an admin who is a party can still see admin-
only logs, and a staff appellant can still see the original review item in the
review queue as today.
