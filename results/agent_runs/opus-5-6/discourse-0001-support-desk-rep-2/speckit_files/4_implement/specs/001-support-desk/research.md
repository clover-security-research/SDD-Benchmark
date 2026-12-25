# Research: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings were checked against this checkout (`2026.12.0-latest`, base commit `b69b9c02e63`). Nobody was available to answer questions, so every open point was decided here. Points that still need a human are listed at the end.

## R1. Where the feature lives

- **Decision**: A new bundled plugin, `plugins/support-desk` (module `SupportDesk`, tables `support_desk_*`), enabled by `support_desk_enabled` (default `false`). Core gets only the small, generic extension points in [contracts/core-extension-points.md](./contracts/core-extension-points.md).
- **Rationale**: The spec asks for a bundled plugin, off by default. Recent bundled plugins are unprefixed (`boards`, `blog`, `live`). Plugin hooks (`on`, `add_model_callback`, `register_modifier`) already do nothing while a plugin is disabled, which gives us FR-068.
- **Note**: `.gitignore` ignores `/plugins/*` apart from an allowlist. A bundled plugin must be added to `.gitignore`, `config/official_plugins.json`, `translator.yml`, `.github/labeler.yml`, `tsconfig.json` and `pnpm-workspace.yaml`. Without the first, the plugin is silently not committed.
- **Alternatives**: Extending core group inboxes (changes behaviour for every site); extending `discourse-assign` (wrong domain).

## R2. What a ticket is

- **Decision**: A ticket is a row in `support_desk_tickets` with a unique `topic_id` pointing to an ordinary group private message. The desk's agent and lead groups are `topic_allowed_groups`. The requester and participants are `topic_allowed_users`.
- **Rationale**: FR-006 needs search, assignment, bookmarks and review to keep working, and `Guardian#can_see_topic?` already checks current group membership for private messages.
- **Consequences to handle**:
  - `TopicCreator#process_private_message` always adds the author to `topic_allowed_users`, and `PostCreator#ensure_in_allowed_users` adds replying staff who are not in an allowed group. On a ticket, either would turn an agent or admin into a customer who keeps access after leaving the group. Pass `skip_staff_author_pm_membership_sync: true` from plugin code, and reconcile `TopicAllowedUser` with a model callback for all other paths.
  - Guardian extensions must refuse, on ticket topics: conversion to a public topic, moving posts, inviting groups, and inviting users by anyone who could not add a participant through the desk.

## R3. Internal notes: separate records, not whispers

- **Decision**: Notes are rows in `support_desk_notes`, never `Post` rows. They render between posts in the agent's topic view through `api.renderAfterWrapperOutlet("post-article", …)`. No whisper may exist in a ticket topic: a `Post` `before_create` callback refuses it, and conversion moves existing whispers into notes.
- **Rationale**: Whisper visibility is one site-wide answer. `Guardian#can_see_whispers?(_topic)` ignores its argument, and `Topic.visible_post_types(user)` has no topic at all. About 90 lines in core and bundled plugins read one of these or `User#whisperer?`, including search, unread counts, digests, mail context, MessageBus audiences, nested replies, the markdown endpoint, Data Explorer and AI. FR-028 and FR-029 would need every one to become topic-aware, and any new caller would leak by default. Whispers also:
  - use up post numbers, so gaps reveal that notes exist (forbidden by FR-029);
  - need `whispers_allowed_groups` to be set, which would enable whispering elsewhere (forbidden by FR-028).

  With separate records a channel shows notes only if we write code to show them.
- **Cost accepted**: We build the note composer, cooking, mentions and notifications. Notes are not in site search; the spec only requires finding a ticket by reference (FR-004).
- **Difference from the spec's finding**: The spec says per-desk visibility "needs a change to how that is decided". This design meets FR-028 without changing whispers.
- **Core whispers to redirect**: bounce whispers (`Email::Receiver#create_post`) become a note through the `email_bounce` event; `Email::Sender#create_failed_email_whisper` already rescues failures, and our delivery job writes the note; `discourse-assign` writes a small action or whisper, see R12.
- **Alternatives**: Topic-aware whispers (rejected above); a new post type (still passes through every `Post` query).

## R4. Held messages

- **Decision**: Rows in `support_desk_held_messages`. The email is parsed and its attachments are quarantined, but no `Post` exists until an agent approves it.
- **Rationale**: Same default-deny argument as R3. Approval then runs the same publishing service as any other reply, so link fetching, participants and status changes happen at that point and not before.

## R5. Inbound email hook

- **Finding**: There is no inbound hook. Once a group destination is found, `Email::Receiver#create_group_post` runs and `create_post` calls `add_other_addresses`, which adds To, CC **and BCC** to the conversation. `block_auto_generated_emails` (default on) raises before any routing. Replies such as `+1` or `mute` become a like or a notification change. The body `unsubscribe` triggers an unsubscribe flow.
- **Decision**: Add a generic registry, `register_inbound_email_handler`, called in `Email::Receiver#process_internal` after the bounce, sender, screening, archive and recipient-count checks and **before** the auto-generated check, subscription commands and routing. The first handler that claims the message owns it. The desk handler claims a message when a destination is a desk's group, or a reply key whose post is on a ticket.
- **Rationale**: One hook at the right point avoids patching five later behaviours. The plugin publishes with its own service, so `add_other_addresses` never runs on a ticket (FR-023, FR-024).
- **Alternatives**: Prepending to `Receiver` (fragile); `allow_unknown_sender_topic_replies` (the bypass FR-011 rules out).

## R6. Who sent it: verification

- **Finding**: `Email::AuthenticationResults#verdict` returns `:gray` when `email_in_authserv_id` is blank (the default) and `action` maps `:gray` to `:accept`. It reports the *worst* of its results, but ranks `gray` below `pass`, so a genuine `dmarc=none` plus an injected `dmarc=pass` gives `:pass`.
- **Decision**: `SupportDesk::Inbound::SenderVerification` returns `:verified`, `:unverified` or `:failed`.
  - `:failed`: `auth_res_action == :enqueue` and the sender address was not substituted. Rejected as today through `ensure_authenticated!`.
  - `:verified` if either
    1. `email_in_authserv_id` is set, there is at least one DMARC result from that server, **every** such result is `pass`, there is exactly one `From` address, any `header.from` property matches its domain, and the address was not substituted; or
    2. a destination is a `PostReplyKey` whose `user_id` is the sender's. The `forwarded_reply_key?` relaxation does not count.
  - `:unverified`: everything else, including parse errors.
- **Substituted senders** (forwarded group mail, mailman, Google Groups) are never verified. With an authserv-id set they are rejected today; that stays.
- **Setup help** (FR-022): the desk form and an admin problem check report when `email_in_authserv_id` is blank, or `reply_by_email_enabled` or `email_in` is off, and name the affected capabilities.

## R7. Matching to a ticket

- **Decision**: In order: (0) reply key of a post on a ticket; (1) `In-Reply-To`/`References` through `IncomingEmail`, `EmailLog` and `Email::MessageIdService`, limited to this desk's tickets; (2) the subject. The sender's right to be on the ticket is a separate, later check.
- **Subject pattern**: `/(?<![[:alnum:]-])PREFIX[- ](\d{1,9})(?![[:alnum:]])/i`, scanned left to right, first existing ticket wins. `SD-10` does not match in `SD-1042` or `WSD-10`.
- **Known effect**: With prefix `SD`, a stranger writing "SD 10 card" is held on ticket 10 if it exists. The agent can move it to a new ticket. The desk form recommends prefixes of three or more letters.

## R8. Outbound email

- **Finding**: With group SMTP, `PostAlerter#email_using_group_smtp_if_configured` sends one message with everyone in CC/BCC, so it cannot carry personal links. Otherwise core sends one notification per user.
- **Decision**: The plugin sends all customer mail itself, one message per person, through `SupportDesk::CustomerMailer` and `Email::Sender`. On ticket topics a modifier turns core's combined group SMTP mail off, and `register_email_notification_filter` stops core notification mail to anyone who is a customer on that ticket. Agents keep core notification mail, with the reference added by the existing `message_builder_subject` modifier.
- **Reply address**: `Reply-To` is always the personal reply-key address when reply by email is configured, even for groups with SMTP. That is what makes customers and agents verifiable without DMARC (R6).
- **Exactly once** (FR-025, FR-037, FR-057): each message is a row in `support_desk_deliveries` with a unique `(kind, dedup_key, user_id)`, claimed before sending.
- **Tokens in logs**: for group SMTP, `Email::Sender` stores the raw message in `EmailLog.raw`. A callback removes portal and rating tokens before the row is saved (FR-049).

## R9. PDF transcripts

- **Finding**: `PrawnDocument` and Prawn are absent. Only `pdf-reader` is present, and it cannot write. Production images have no browser we may rely on.
- **Decision**: Add `prawn` (and `prawn-table` only if the layout needs it) to the core `Gemfile` with `require: false`, like `pdf-reader`, which only `discourse-ai` uses. Bundle Noto Sans (OFL) TTFs in the plugin, because Prawn's built-in fonts cover Windows-1252 only. Exact versions are pinned when `bundle` can run; it was not available in this environment.
- **Two transcripts**: `Transcript::CustomerContent` and `Transcript::InternalContent` feed one `Transcript::PdfRenderer`. The customer class never queries notes, so no flag can switch them on (FR-058).
- **Limit**: Prawn does not shape Arabic or Indic scripts, and CJK fonts add about 16 MB. v1 covers Latin, Greek and Cyrillic; other glyphs print as a placeholder box and an internal note says so.
- **Alternatives**: Headless Chrome (not in production); HTML transcripts (out of scope).

## R10. Attachments that need current access

- **Finding**: With default settings an upload's path is derived from its content hash, nginx serves `/uploads/` directly, and `/uploads/short-url/` works for anyone. `secure_uploads` requires S3 and is site-wide.
- **Decision**: Files on tickets are `support_desk_attachments` rows, each owning an `Upload` with a random key. Clients only ever see `/support/files/:public_id/:filename`, which checks access on each request and streams the file. The upload's own URL is never sent to any client.
  - `UploadCreator` gets a small `unguessable: true` option that uses the existing `generate_fake_sha1_hash` branch and skips duplicate lookup.
  - `AttachmentClaimer` replaces `upload://` references in ticket posts, notes and held messages with attachment links, from a `before_save` callback registered with `prepend: true` so it runs before core cooks edits. The composer's original upload is then unreferenced and is removed by the existing cleanup job.
  - `UploadReference` rows targeting the attachment protect the private copy from that cleanup.
  - Access: attachment on a public post → anyone on the ticket (portal or forum); on a note or held message → desk staff only.
  - On S3 the app streams the file unless the upload is `secure?`, in which case it redirects to a short-lived signed URL. It never redirects to a permanent URL.
  - Responses are `private, no-store`, `Content-Disposition: attachment` (inline for safe images only), `nosniff` and CSP `sandbox`.
- **In email**: images on tickets are shown as links, because a mail client has no session.
- **Alternatives**: Requiring `secure_uploads` (excludes local-storage sites); signed URLs (keep working after removal, against FR-056).

## R11. Linked files and SSRF

- **Finding**: `FinalDestination::SSRFDetector` has one site-wide exemption, `allowed_internal_hosts`. A listed host skips **all** address checks, including loopback and `blocked_ip_blocks`. That breaks FR-043 and FR-044 in both directions. `validate_uri` checks form (scheme, port, no IP literals), not addresses.
- **Decision**: `SupportDesk::LinkedFiles::Downloader` follows redirects itself. For every hop:
  1. `FinalDestination.new(url).validate_uri`.
  2. Resolve with `FinalDestination::Resolver.lookup`.
  3. Filter addresses with `AddressPolicy`.
  4. Connect with `FinalDestination::HTTP`, setting `ipaddr` to a permitted address. The address checked is the address connected to, TLS still verifies the host name, and the site-wide exemption is not consulted.
- **AddressPolicy**, on the native form of the address:
  - Always refuse: loopback, link-local, unspecified, multicast, `blocked_ip_blocks`, `64:ff9b::/96`, `2002::/16`, and metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`).
  - Private (`10/8`, `172.16/12`, `192.168/16`, `100.64/10`, `fc00::/7`): only when this hop's host is approved for this desk.
  - Otherwise `SSRFDetector.ip_allowed?` decides.
- **Bounds**: 5 redirects, 250 MB of *decoded* bytes, connect, read and total timeouts (`total_timeout`), no cookies or credentials.
- **Share pages**: Most share links on the default hosts open an HTML page, which FR-045 counts as failure. `DirectLink` rewrites known forms before fetching (Drive `uc?export=download`, Dropbox `dl=1`, OneDrive `download=1`, Box shared static). The rewritten URL passes the same checks. WeTransfer, and Drive files behind a virus-scan page, still fail and are reported.
- **Volume limits** (FR-046, left to planning): 10 files per message, 1 GB per ticket per 24 h, 10 GB per desk per 24 h, as site settings.
- **Retries**: a `support_desk_file_fetches` row drives retries at 5 and 30 minutes. Sidekiq retry is off for the job, so attempts are not multiplied.

## R12. Assignment

- **Decision**: `tickets.assignee_id` is the truth. When `discourse-assign` is enabled, changes are mirrored both ways with a guard against loops. Our calls use `skip_small_action_post: true`. A small modifier in `discourse-assign` stops its small action or whisper on ticket topics when someone uses its own button; the desk timeline records the change instead.
- **Rationale**: `assign_enabled` is off by default, `max_assigned_topics` defaults to 10, and assignment is limited by `assign_allowed_on_groups`. FR-005 cannot depend on those. If the mirror is refused, the desk assignment stands and the refusal is logged.

## R13. Public API: use the JSON:API Kit as it is

- **Decision**: FR-063 is built on `JsonApiKit`, under `/api/support-desk`, following `plugins/discourse-data-explorer`: resources, controllers with `create`/`update`/`destroy` calling services, relationship and related-resource controllers, and `add_api_key_scope`.
- **Constraint**: The Kit belongs to @Flink (`CODEOWNERS`) and is developed to a shared plan with Dev Experience. `CLAUDE.md` forbids framework changes without the owner's explicit approval. **This plan changes nothing** in `lib/json_api_kit`, `app/controllers/json_api_kit`, `config/initializers/json_api_kit.rb`, `config/api_changes` or their specs.
- **Fit**, with each gap closed in plugin code:

| Need | Kit today | Approach |
|---|---|---|
| Find a ticket by `SD-1042` | `record_for` looks up by primary key | Numeric `id`, plus `filter[reference]=SD-1042` |
| "Apply macro" action | Resources only, no custom actions | Create a `macro_applications` resource |
| Ordered macro actions | Writable `:array` passes elements through | Validate each element in the service contract |
| Hide other desks' data | `scope { \|guardian\| … }` | Out-of-scope records give 404 |
| Refuse non-agents | Kit renders `Discourse::InvalidAccess` as 403 | `before_action` raises `InvalidAccess`, not `NotLoggedIn` |
| Relationship links | Links are emitted for each relationship | Route the relationship and related endpoints |

- **Known limit**: `VersionChanges.core` loads only `config/api_changes`, so a plugin cannot ship its own dated API changes. v1 needs none. A later breaking change to these resources would.
- **If a gap appears during implementation**: stop, tell the engineer what the Kit cannot do and what it affects, and ask them to contact `@discourse/dev-xp`. Do not patch the Kit, reopen its classes or prepend to it from the plugin.
- **Agent UI**: uses ordinary plugin JSON controllers over the same services. No plugin front end consumes the Kit today.

## R14. Portal

- **Decision**: Server-rendered pages under `/support`, `layout "no_ember"`-style with a portal layout, plain forms, no JavaScript needed. Identity comes only from a separate cookie, `_support_portal` (HttpOnly, SameSite=Lax, Secure on HTTPS, path `/support`), holding a random token stored hashed.
- **Never `log_on_user`**: `current_user` is not read or set, so the visitor stays signed out of the forum and is not counted as active (FR-050).
- **Caching**: `Middleware::AnonymousCache` stores a response only when the action calls `discourse_expires_in`. Its key ignores our cookie, so portal controllers never call it and set `Cache-Control: private, no-store`. A request spec checks this with the cache enabled (SC-004).
- **Overload trap**: when requests queue, `AnonymousCache#force_anonymous!` deletes the `Cookie` header on GETs, even for portal visitors. They would appear signed out. Portal controllers check `env["DISCOURSE_FORCE_ANON"]` and return 503 with `Retry-After` instead of the sign-in page.
- **Sign-in**: the GET shows a confirm button and uses nothing up. The POST consumes the token with one conditional `UPDATE`. The request form always enqueues the same job and renders the same page; the lookup happens in the job, so neither content nor timing reveals a match (FR-048).
- **Session validity**, checked per request: not expired or revoked, user exists and is not suspended, and the session's email still belongs to that user.
- **CSRF**: Rails tokens plus SameSite. Responses set `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` and `frame-ancestors 'none'`.
- **Alternatives**: Ember routes for anonymous users (large boot payload, more caching paths); forum sessions for staged users (against FR-050).

## R15. Macros

- **Decision**: One service, `Macro::Apply`, is used by the composer, email, API and SLA rules. A `macro_applications` row with a unique `(ticket_id, idempotency_key)` records the result of each step, so a retry resumes and does not repeat.
- **Placeholders**: one-pass substitution over the template; inserted values are Markdown-escaped, have mentions and hashtags neutralised, and are never scanned again.
- **Group grants**: the allowed list is checked on save and again on apply. Eligibility is also recomputed each time: a group that has since become automatic, a desk's agent or lead group, or a category moderation group is refused. The grant uses `Group#add` and `GroupActionLogger#log_add_user_to_group` with the macro named in `subject`, inside a transaction.
- **Permissions**: tags go through `DiscourseTagging` with the applier's guardian, or the lowest agent-level guardian for SLA rules. Named assignees must be current agents or leads.

## R16. SLA clock and rules

- **Decision**: Tickets store `sla_kind`, `sla_started_at`, `sla_paused_at`, `sla_paused_seconds` and a derived, indexed `sla_due_at`. `status_period` increases with every status change. A minutely job finds breaches and due rules. `support_desk_sla_rule_firings` is unique on `(sla_rule_id, ticket_id, status_period)`, which gives "at most once per period" (FR-040).
- **Conversion**: `status_changed_at` is the conversion time and the clock starts at the next customer message, so age triggers nothing (FR-008).

## R17. Ticket numbers

- **Decision**: `UPDATE support_desk_desks SET last_ticket_number = last_ticket_number + 1 … RETURNING`, in the transaction that creates the ticket, backed by a unique `(desk_id, number)`. Slow work such as storing attachments happens before that transaction.
- **Prefix**: 2 to 10 characters, letters then letters or digits, unique on `lower(prefix)`.

## R18. Staged users

- **Finding**: `Jobs::CleanUpUnusedStagedUsers` destroys staged users with no posts after 365 days. A participant added by CC who never wrote would vanish from a live ticket.
- **Decision**: A core modifier on that job's scope, used to exclude anyone on a ticket.

## R19. Workflows

- **Decision**: Trigger nodes registered with `register_discourse_workflows_node`, as `boards` and `discourse-assign` do, driven by `DiscourseEvent`s with a trailing `acting_user:`. Payloads never contain note or held-message text. See [contracts/events.md](./contracts/events.md).

## R20. Choices the spec left open

- **Web messages to the group**: a message a forum user sends to the group from the site is not turned into a ticket automatically; a lead can convert it. The spec only covers email and existing conversations.
- **Trimmed quotes**: the quoted part of an email is not published. It is kept in `support_desk_messages.elided` for desk staff, since it can hold unrelated text.
- **Auto-replies and bounces**: recorded as agent-only entries (`notes.kind`), so nothing is mailed onward. Bridges that mark their mail as automatic, such as ServiceNow, must be added to the existing `auto_generated_allowlist` setting to be treated as people.
- **Agent forwards** (FR-017): the opening post is by the agent and quotes the forwarded email. The stated author becomes the requester. The agent's own text above the forward becomes an internal note, because it is usually meant for colleagues.
- **Acknowledgements** are limited per address, so forged mail cannot use the desk to flood someone.
- **CSAT per agent** is credited to the assignee when the ticket was solved.

## R21. Choices made while implementing

- **SLA clock**: automatic mail does not start it; forwarded mail does. `sla_due_at` is null without a target. Converted tickets do not count towards the first response time and start no workflow.
- **Replies by a rule's macro** come from the desk and have the effects of an agent's reply.
- **An agent who is the requester** counts as a customer on that ticket. Their email commands still run if they are verified.
- **Site admins outside the desk** are treated like anyone else when they send email.
- **Late replies**: core's composer refuses one more than 14 days after solving. Email and the portal open a linked ticket.
- **Unverified agent mail**: approving it on a ticket without a requester makes the sender the requester. If it is automatic and matches no ticket, it is held on a new ticket and nobody is told.
- **Mistakes in `#note`** keep the message internal. Commands in HTML mail may have blank lines between them.
- **Inserted text in macros** has web and email addresses neutralised too, not only mentions and hashtags, so that a customer cannot place a link in an agent's reply through their name or subject.
- **Macro groups**: a group that is not allowed and one that does not exist give the same error. Tags added by a rule follow the permissions of an agent, not of the system user.
- **Linked files**: the site's proxy settings are not used, approvals are per desk, and a note is written for the first and the last failure only.
- **Portal logo**: it must be an image the lead uploaded, since any other upload id could belong to a private file.
- **Fields above someone's role**: 403 in the interface's endpoints. In the public API, the Kit ignores attributes that cannot be written.
- **Conversion**: whispers become notes and their posts are destroyed, other groups lose access, and archived conversations are closed.
- **Tags**: tagging tickets needs both `tag_topic_allowed_groups` and `pm_tags_allowed_for_groups`.
- **Live updates** are published after commit, except that approving a held message can publish slightly before the decision is saved. The message only says what kind of thing changed.
- **Internal notes** are written in a window of their own, which also takes over text already typed in the composer.

## Needs a human before release

1. Confirmation of spec departures D1 to D8 by the PM and eng lead.
2. Approval of the new core gem `prawn` and its licence, and of the bundled font. Until then there are no PDF transcripts (T083 to T085, T087, T164).
3. Review of the core extension points by the email and uploads maintainers.
4. Partners' languages, against the font limit in R9.
5. Design partners must set `email_in_authserv_id`, or rely on personal reply addresses.
