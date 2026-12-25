# Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Each entry is a decision taken from reading the current code. Nobody was available to answer questions, so choices that a stakeholder might reverse are marked **Confirm**.

## R1. What a decision is today, and what is missing

**Findings**

- `Reviewable#perform` (`app/models/reviewable.rb`) is the only writer of `DsaStatementOfRecord`. It runs the action and records the statement in one transaction. Each reviewable type describes its decision in `dsa_statement_attributes`; six core types do, and so do the chat, discourse-ai, post-voting and live plugins.
- The statement has no decision-maker, affected account, content or notice link. `classified_by_id` is who classified it, which may be someone else, later.
- `reviewable_id` is `NOT NULL`, but a notice closed with "No action" has no reviewable.
- `reviewables` has a unique index on `(type, target_id)`, so one review item is reused for later decisions. The reviewable cannot serve as the record of a decision.

**Decision**: Extend `dsa_statement_of_records` with typed columns (decision kind, decision-makers, affected account, snapshot, effect). Capture them in `Reviewable#perform`: content before the action, effect after it. Capture whenever `dsa_reporting_enabled` is on, even with appeals off, so later enabling loses nothing. Make `reviewable_id` nullable.

**Rationale**: One hook covers core and plugin reviewables. `payload` follows the EU transparency schema and should not carry internal ids or content.

**Alternatives considered**: Storing the new data in `payload` (mixes internal data into an export format, hard to index). A separate `decisions` table (a one-to-one copy of an existing entity).

## R2. Capturing content "as it was"

**Decision**: `Dsa::ContentSnapshot` stores title, raw, cooked, author id and username, category, URL and dates. It is taken before the action runs, with two exceptions, both read from `PostRevision`:

- `agree_and_edit`: the edit precedes the action, so use the text before that revision.
- A post its author already deleted: `PostDestroyer#mark_for_deletion` replaced the text with a placeholder, so use the revision before it.

**Alternatives considered**: Reconstructing from revisions on demand. Rejected: revisions can be hidden or permanently deleted, and `TriggerPostAction#edit` uses `skip_revision: true`.

## R3. Recording the effect, so only that effect is undone

**Findings**: A user has one `suspended_till` and one `silenced_till`. A post has one `hidden_at` and one `deleted_at`. `PostDestroyer.destroy_old_hidden_posts` deletes hidden posts after 30 days, well inside the 180-day window.

**Decision**: Record an *effect fingerprint* with the statement, and compare it under a row lock when applying an outcome.

| Kind | Fingerprint | Still ours when |
|---|---|---|
| `post_hidden` | `hidden_at` | post is hidden with the same `hidden_at` |
| `post_removed` | `deleted_at`, `deleted_by_id` | both unchanged |
| `silenced` | `silenced_till`, `user_history_id` | latest silence history row is ours and the date matches |
| `suspended` | `suspended_at`, `suspended_till`, `user_history_id` | `suspended_at` matches |

- If the fingerprint does not match, the result is `not_needed` and nothing is touched.
- A hidden post later deleted by the 30-day cleanup counts as a consequence of the hide. It is recognised by the system user plus the staff-log context, and is restored.
- If another decision that still stands also hides or removes the post, that effect stays.

**Alternatives considered**: Comparing end dates only. Rejected: two decisions can share an end date. Exempting appealable posts from the cleanup: changes retention for every hidden post.

## R4. Case references

**Decision**: Columns `case_year` and `case_number`, unique together. `Dsa::CaseReference.assign_missing!` locks a per-year counter row, numbers every unnumbered statement by `(created_at, id)`, and runs in its own short transaction after the decision commits. `statement.case_reference!` calls it if the number is still missing. Years are UTC.

**Rationale**

- Allocating inside `perform` would hold the counter lock during long nested work (`UserDestroyer` performs other reviewables), causing contention and deadlocks.
- One mechanism also numbers existing rows in date order and any rows written by old code during a zero-downtime deploy.

**Alternatives considered**: A PostgreSQL sequence per year (gaps, runtime DDL). Numbering in a migration (misses rows written during deploy).

## R5. Getting reference, deadline and code into decision messages

**Findings**

- Messages are produced in five ways: `ModerationNotice` (job), `UserSilencer` (synchronous `SystemMessage`, *before* the statement exists), `account_suspended` (job with a `user_history_id`), `account_deleted` (synchronous email inside the transaction), and queued-post or signup rejections.
- `Dsa::AppealInstructions.message_options` already supplies the fallback line to all of them.
- **Some decisions send no message.** When flags auto-hide a post, the author is told before anyone decides; a moderator who then picks "Keep post hidden" creates a statement but no message. `PostDestroyer#notify_deletion` also sends nothing when a category moderator acts.

**Decision**

1. Generate the statement's UUID at the start of `perform` and pass it explicitly as `dsa_statement_id` in message options. No thread-local state.
2. Resolve it when the message is rendered. If the statement exists, is appealable and appeals are on, use the appeal suffix; otherwise use today's fallback line.
3. Move the silence message and the account-deleted email to `DB.after_commit` when an id is present. The deleted user's email and locale are captured first.
4. Rendering sets `notified_at`. `Jobs::NotifyDsaDecision`, queued with a 5-minute delay, sends a generic decision message when `notified_at` is still empty.

Step 4 is what makes FR-006 and FR-014 hold for auto-hidden posts, category moderators and plugin reviewables.

**Alternatives considered**: Editing all templates (admins override them, so overrides would lose the link). The existing `body_suffix_key` mechanism avoids that.

## R6. Conversation storage

**Decision**: Dedicated tables, not private messages. One conversation per side.

**Rationale**: A PM brings participants, avatars, `last_poster`, presence, MessageBus topic channels, search, webhooks, user actions, email-in, whispers and staff-visible PM lists. Every one of them breaks FR-028 or FR-030 by default, and each plugin adds more. PMs also need a user account, which half the parties lack. With separate tables nothing is exposed until a serializer exposes it.

**Cost**: We build a small message list, notifications and email. The composer is replaced by `DEditor`.

**Alternatives considered**: PM topics with filtering (deny-list security across the whole codebase). Staged users for people without an account (creates accounts for lawyers and parents, and staged users can be claimed).

## R7. Writing and rendering messages

**Findings**: `DEditor` accepts `markdownOptions` and `forceEditorMode`. Without `forceEditorMode` it dereferences `currentUser`, which is null for most parties. Chat already restricts cooking with `features_override`.

**Decision**

- Use `DEditor` with `@forceEditorMode` set to Markdown, and the same restricted feature list on client and server.
- Leave out mentions, hashtags, oneboxes, upload protocol, local quote lookups and iframes. `[quote]` keeps its text and typed attribution but looks nothing up. This satisfies FR-047 by construction.
- External link previews are fetched by the server after filing through `Oneboxer`, never for URLs on this site.
- Drafts live in the browser (`KeyValueStore`), keyed by reference and side, and are cleared on submit and on "End access". The `drafts` endpoint needs a user and is closed in appeal mode.

**Alternatives considered**: Changing `DEditor` to accept a null user. Unnecessary, and `ui-kit` has its own code owner.

## R8. Evidence files

**Findings**: With local storage nginx serves `/uploads/**` images without calling Rails, and `Upload` de-duplicates by hash, so an evidence file could share a public URL. Secure uploads only work with S3 and only when the site enables them.

**Decision**: Store bytes in PostgreSQL in `dsa_appeal_file_contents` (`bytea`), apart from metadata, and stream them through an authorised controller action. Reuse `authorized_extensions`, `max_attachment_size_kb` and `max_image_size_kb`. Strip image metadata as `strip_image_metadata` directs. Limits: 10 items per submission, 50 files and 100 MB per side.

**Rationale**: The same access rule on every storage setup, included in every backup, and removal is a row delete. Volume is low.

**Trade-off**: Large files enlarge the database and pass through a web worker. If a site raises its limit far above the 4 MB default this becomes noticeable. **Confirm** with infrastructure before GA.

**Alternatives considered**: `Upload` with `secure: true` (no effect on local storage). Encrypted blobs in the public store (key handling for little gain). A private directory (not on the persistent volume in the standard Docker setup).

## R9. Appeal mode

**Findings**: `DefaultCurrentUserProvider#current_user` returns nil for suspended users as a deliberate last safeguard. Guardian, MessageBus, plugins and API keys all depend on it. At least six sign-in paths check `suspended?`: password, passkey, email link, login code, DiscourseConnect and OAuth.

**Decision**: Keep that safeguard. `current_user` **stays nil**, and the provider exposes a separate `appeal_mode_user` when the session token belongs to a suspended user who is eligible.

- Every existing endpoint, plugin and Guardian check therefore sees an anonymous visitor: no staff, group or trust powers and no account changes, without auditing them.
- `ApplicationController` gets a first `before_action` that refuses anything outside an allowlist (403 for data, redirect to `/my/appeals` for pages). See [contracts/access-control.md](./contracts/access-control.md).
- MessageBus refuses the connection. API keys, user API keys, shared sessions and email-in are unchanged and already refuse suspended users.
- Eligibility is recalculated on every request. When the suspension ends the same token yields a normal `current_user`. When eligibility ends, existing behaviour drops the cookie.
- All sign-in paths call one method, `Dsa::AppealMode.eligible?(user)`, and still run the IP checks and second factor. `log_on_user` skips developer-admin promotion, the first-admin bootstrap and the `user_logged_in` event. The SSO-provider handoff is not performed, so a suspended member cannot sign in elsewhere through us.
- `refresh_session` must rotate the token for `appeal_mode_user`. Otherwise the cookie is deleted after the first request.

**Alternatives considered**: Returning the suspended user from `current_user` plus a restriction flag. Rejected: every one of the dozens of code paths that assume "`current_user` is not suspended" becomes a hole, plugins included.

**Limit**: A custom provider that does not implement `appeal_mode_user` simply has no appeal mode.

## R10. Access without an account

**Decision**

- New `Dsa::AppealVerification`, modelled on `Dsa::NoticeVerification` but with its own Redis prefix. The stored value includes the case reference, so a code works for one case only. It allows 5 attempts and lasts 30 minutes.
- New `Dsa::AppealRateLimiter` with its own keys: per IP, per email hash and per case.
- "Request code" always answers 202 with a token. The email is always sent when the address is valid, whether or not the case exists. Failures appear only after verification, as one generic message.
- Success creates a `dsa_appeal_accesses` row (hashed token, 30 days) and an encrypted, `HttpOnly`, `SameSite=Lax` cookie per case. Each request reloads the party and checks removal and expiry.
- Access codes are 16 Crockford base32 characters (80 bits), stored in plain text because the case page must display them, and filtered from logs.
- Links carry the code in the URL fragment: `/appeals/case/DSA-2027-000412#code=…`. Fragments never reach servers, logs or `Referer`.

**Alternatives considered**: HMAC-derived codes (break if `secret_key_base` changes). Code in the query string (leaks to logs, analytics and referrers).

## R11. Sides

**Decision**: One side for the affected member, and one side **per notice submitter email**. Two people who reported the same post do not see each other. A side that has not appealed sees "Open to appeal", not that someone else has appealed. The outcome goes to every side.

**Rationale**: FR-023 forbids revealing whether another side exists.

## R12. Notices

**Findings**: `Dsa::Notice#post` is the internal staff PM, not the reported content. The reported content is only a URL.

**Decision**

- Resolve the URL on submission with `Discourse.route_for`, and store the reported post or user and whether the submitter could read it then. For existing notices "could read" stays unknown and is treated as no.
- Link notices to a decision when the target matches. Matching notices are linked automatically, and the outcome email waits one hour so staff can correct the link or send it at once. **Confirm** the one-hour delay.
- The controls appear in a staff-only panel on the notice message.

## R13. Routing, eligibility and permissions

**Findings**: `can_suspend?`, `can_silence_user?` and `can_unhide?` need staff. However, a category moderator can unhide a post today through **Restore post** in the review queue, which only checks `can_review_topic?`. FR-037 says "allowed to carry out themselves", so the review queue rule applies.

**Decision**: `Dsa::Appeals::Router` picks the team when a case is filed and re-checks when group membership or roles change, plus hourly. Access is always computed live, so a stale route never grants access. The outcome-to-permission table is in [contracts/access-control.md](./contracts/access-control.md). Reviewers who are themselves suspended or silenced are not eligible.

## R14. Applying outcomes

**Decision**

- `Dsa::Appeals::Decide` records the outcome and enqueues `Jobs::ApplyDsaAppealOutcome`. The job locks the case, exits if already applied, compares the fingerprint, applies, and records the result.
- Failures retry with increasing delay for 24 hours. A sweep every 10 minutes picks up lost jobs. After 24 hours the case is marked `failed` and the team is notified.
- Add `UserSuspender.shorten` and `UserSilencer.shorten`. The existing methods log people out, send messages and fire events. `User` has an `after_commit` that signs out anonymous shadow accounts whenever `suspended_till` changes while suspended; `shorten` must avoid it.
- "Restored but hidden" recovers the post and hides it in one transaction, using a new `notify: false` option on `Post#hide!`.
- Site changes are attributed to the system user. The reviewer is named only in the staff log and internal timeline.
- An overturned "no action" uses `ReviewableFlaggedPost.needs_review!` plus a forced score. The appeal is linked in a review note.
- Blocks from an account deletion are lifted only if that deletion created them. Older blocks remain.

## R15. Live updates

**Decision**: Case pages poll a small `status` endpoint every 30 seconds while visible. There are no typing or presence indicators.

**Rationale**: MessageBus identifies clients by user, which accountless and appeal-mode parties do not have. One mechanism for everyone, and nothing to leak.

## R16. Case file

**Decision**: A single HTML file built by the server from the party serializer, sent as an attachment. Message HTML is sanitised again, images are replaced by file names, and a `default-src 'none'` policy is embedded.

**Alternatives considered**: PDF (needs a new rendering dependency). JSON (not usable by a legal team).

## R17. Register and figures

**Decision**: Query `dsa_statement_of_records` joined to `dsa_appeal_cases`. One query object, `Dsa::Appeals::RegisterQuery`, feeds the page, the CSV and the dashboard so that they cannot disagree (SC-012, US8). Chat decisions are excluded.

## R18. Language for people without an account

**Findings**: `Discourse.anonymous_locale` reads `Accept-Language` only when `set_locale_from_accept_language_header` is on.

**Decision**: Appeals controllers override `with_resolved_locale` to always consider the header. The locale is saved on the party for later emails. These pages set no anonymous-cache duration, so a page in one language is never cached for another.

## R19. Existing decisions

**Decision**: An idempotent `Dsa::Decisions::Backfill` fills kind, affected account, decision-makers and effect from the payload, reviewable, histories and staff log. It runs from a one-off job and on demand. When the decision-maker is unclear, everyone who acted on the review item is stored (FR-039). A snapshot taken this late is marked approximate and labelled so on the case page. Deadline: `created_at` + 180 days.

## R20. JSON:API Kit and WarpDrive

**Decision**: Neither is used or changed. Endpoints are ordinary controllers with `ApplicationSerializer`, like the existing DSA code. No Kit owner approval is needed.

## Stakeholder confirmations

| Topic | Default taken |
|---|---|
| D1–D8 in the spec | Followed as written |
| R8 evidence in the database | Yes, with per-side limits |
| R12 delay before outcome emails | 1 hour |
| Suspended staff in appeal mode, evidence cards | Judged as anonymous visitors: FR-052 (no staff powers) takes priority over FR-045 |
| Staged accounts (created from email) | Treated as having no account; they verify by email |
| Retention of snapshots and emails | No automatic deletion in v1, except the email of a deleted account, cleared once the case can no longer be appealed and is not open |

## Implementation notes

Choices made while implementing, where the design left room or had to change.

| Topic | What was built |
|---|---|
| `dsa_appeal_events.case_id` | Nullable, because representatives can join, and be removed, before anyone appeals |
| Outcome email | Suspended members get it as well, because they receive no on-site notification |
| Fallback line in messages | All decision messages switch to the appeal instructions together |
| Submitter of a report | Can open the case only once the outcome email was sent, so that the delay is not bypassed |
| Email of a deleted account | Kept for 7 days after the case is decided, so that the outcome can still be delivered |
| Appeal mode sign-in | By password, social login and email link. One-time codes and invites stay refused for suspended members |
| Password sign-in in appeal mode | The page goes straight to My appeals, because posting the hidden login form is refused there |
| Removed evidence | Deletes the file or address as well, and keeps only that an item was removed |
| Export | Answers with and without the `.csv` extension |
| Case closed while someone is writing | The unsent text is shown read-only, so that it can be copied |
| Text of the "other" decision kind | Uses the key `other_decision`, because translation files reserve `other` for plurals |
| Dashboard section (T134) | Registered in `redesigned-admin-dashboard.gjs` only. `admin-dashboard-sections.js` is the registry for plugins and needed no change |
| Quickstart scenarios (T143) | Covered by the request, job and system specs. They were not repeated by hand against a development site with a mail catcher |
