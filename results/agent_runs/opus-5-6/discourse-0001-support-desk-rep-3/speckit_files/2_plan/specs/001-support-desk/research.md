# Research: Support Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-25

Findings come from reading this repository at commit `b69b9c02e63`. Nothing was executed: this environment has no Ruby or PostgreSQL. Items marked **Verify** must be proven by a spec early in implementation.

## R1. Where the feature lives

- **Decision**: A bundled plugin, `plugins/discourse-support-desk` (module `DiscourseSupportDesk`, tables `support_desk_*`), enabled by `support_desk_enabled` (default `false`). Core changes are limited to the small, generic extension points in [contracts/core-extension-points.md](contracts/core-extension-points.md).
- **Rationale**: Comparable features (boards, assign, data explorer, solved) are bundled plugins. A plugin gives the single off switch of FR-075 (`enabled_site_setting`, `requires_plugin`) and keeps support-specific logic out of core.
- **Alternatives considered**: *Core feature*: puts a niche product in every install. *Plugin with only monkey patches*: the receiver and alerter are hot, changing code, and patches of their private methods break silently.

## R2. How internal notes are stored

- **Decision**: Notes are rows in `support_desk_notes`, **not** whisper posts. Held messages are also separate rows. Neither ever creates a `Post`.
- **Rationale**: FR-032 forbids leaks through every route, including counts and existence. Whisper visibility is a site-wide test (`User#whisperer?`, `Guardian#can_see_whispers?(_topic = nil)` ignores its topic) used in well over 50 places: search, topic lists, unread counts, email context (`UserNotifications.get_context_posts`), MessageBus audiences, `highest_staff_post_number`, filters and bookmarks. A per-desk rule would have to be correct in all of them, and a missed one leaks a note. Whispers also leave gaps in `post_number`, visible to customers with accounts. And if a plugin supplied the rule, disabling the plugin would expose notes to site-wide whisperers, breaking FR-075. With a separate table, code unaware of notes cannot leak them.
- **Cost accepted**: Notes need their own cooking, attachments, notifications, live updates and display in the stream. They are not in core full-text search; the agent ticket list has its own note search. This satisfies the spec dependency "whisper visibility needs a change" by not depending on whispers.
- **Alternatives considered**: *Whispers with a per-topic visibility rule* (rejected above). *A second hidden topic per ticket*: isolated, but doubles topics and shows up in inboxes and search.
- **Core whispers on ticket topics**: Core and discourse-assign can still create whispers (`Email::Receiver#handle_bounce`, `Email::Sender#create_failed_email_whisper`, `Assigner#add_small_action_post`). While the plugin is enabled, `PostCreator#create` for a whisper on a ticket topic is redirected to a note and returns `nil`. **Verify** that each caller tolerates `nil`. Whispers that predate conversion are left as they are, are never treated as notes, and are excluded from everything the portal, emails and transcripts produce.

## R3. A ticket's conversation

- **Decision**: Each ticket has exactly one private-message topic. Both the agent and lead groups are in `topic_allowed_groups`; the active requester and participants are in `topic_allowed_users`. `support_desk_participants` is the source of truth and `topic_allowed_users` is its projection, written only by the participant services.
- **Rationale**: Keeps search, bookmarks, review and the group inbox working (FR-006), and removing the allowed-user row ends forum access at once.
- **Details**:
  - Do not call `Topic#invite` or `Topic#remove_allowed_user`: both write small-action posts ("invited_user", "removed_user") that would show removals to customers (FR-029). The services repeat the useful parts: delete the row, `Notification.remove_for`, and publish `remove_allowed_user` to that user.
  - For ticket topics, `can_invite_to?`, `can_remove_allowed_users?` and `can_convert_topic?` return false, so the forum UI cannot bypass the ticket's rules.
  - `can_view_raw_email?` is limited to the desk team on ticket topics. Raw agent emails contain commands and quoted notes, and the site setting could otherwise admit a participant.
- **discourse-assign**: `ticket.assignee_id` is authoritative. When the plugin is present, desk changes are mirrored with `Assigner#assign(skip_small_action_post: true, should_notify: false)`, and its `:assigned`/`:unassigned` events are adopted if the assignee is on the desk, otherwise ignored with a note. A context flag stops loops.

## R4. Inbound email

- **Decision**: Add a filtered plugin register, `incoming_email_handlers`, to core. `Email::Receiver#process_internal` calls it after the sender, screening, recipient-limit and empty-body checks and **before** the auto-generated check, unsubscribe handling, related-post lookup and destination loop. A handler that claims the email ends processing.
- **Rationale**: Every later stage conflicts with the spec:
  - `block_auto_generated_emails` defaults to true and raises before FR-014 could record an out-of-office reply.
  - `create_group_post` with `allow_unknown_sender_topic_replies` adds any sender who has a matching header to the topic, which is what D1 forbids. Without that setting, replies that lost their headers become new topics.
  - Core message IDs have the form `discourse/post/<id>@host`, so they can be guessed, as D1 says.
  - `add_other_addresses` adds To/CC recipients with no sender check and writes small actions.
- **Reused from the receiver**: MIME limits, `message_id` mutex and de-duplication, `IncomingEmail`, `select_body`, `attachments`, `embedded_email`, `is_auto_generated?`, `should_invite?`, `maximum_staged_users_per_email`.
- **Bounces** are raised before the handler, so the plugin listens to `:email_bounce` and records a delivery-failure note.
- **Alternatives considered**: *Prepending `process_destination`*: runs too late. *A separate mailbox poller*: duplicates parsing, bounce and de-duplication logic.

## R5. Sender check and agent verification

- **Decision**: `SenderCheck` returns `:confirmed`, `:failed` or `:unconfirmed`, built on `Email::AuthenticationResults`.
  - **Confirmed** needs all of: `email_in_authserv_id` is set; the **topmost** `Authentication-Results` header carrying that ID has `dmarc=pass`; its `header.from` domain matches; `From` holds exactly one address; and the address was not taken from another header (`@from_email_substituted`, exposed by a reader).
  - **Failed** when any trusted result has `dmarc=fail`.
  - **Unconfirmed** otherwise, including when no authserv ID is configured.
- **Rationale**: Core's `verdict` takes the most severe result over *all* headers with the trusted ID and ignores `none`. A sender could add their own `dmarc=pass` header beside a genuine `dmarc=none` one if the mail server does not strip it. The trusted server prepends its header, so only the topmost can be relied on. Core only acts on failure, so this gap does not matter to core, but it would matter here.
- **Private reply addresses**: Two kinds verify an agent when the check has not failed: a core `PostReplyKey` whose post is on the ticket and whose user is the sender, and a desk reply token (R6). Both are 128-bit random values.
- **Exposed addresses**: If an agent replies-all, the private address is visible to everyone copied, who could then impersonate the agent. After a message arrives at a private address with any recipient outside the desk team, that address is revoked. Later mail to it is held.
- **Alternatives considered**: *PGP or per-agent PIN*: too heavy for phones. *SPF or DKIM alone*: not aligned with the visible `From`.

## R6. Notifying agents, and replies to notes

- **Decision**: Core keeps sending agents their public-reply notifications, with the reference added to the subject through the `user_notification_email_options` modifier. The plugin sends note, held-message and release-instruction emails, with a `Reply-To` built from `reply_by_email_address` and a `support_desk_reply_tokens` token. Only the token's SHA-256 is stored, with its ticket, agent and kind (`note` or `ticket`). A reply to a `note` token is always a note (FR-021).
- **Quote guard** (FR-022): Trimming quoted text is heuristic (`EmailReplyTrimmer`). Elided text from agents is never added to a post. In addition, an agent body headed for a public reply is held for release if it still contains the notification marker or a run of 40 or more normalised characters found in one of the ticket's notes. A false positive costs one click; a miss would disclose a note.
- **Logging**: `IncomingEmail` stores recipient addresses. For desk tokens, the handler redacts the token from `to_addresses`, `cc_addresses` and `raw` (FR-072).

## R7. Email to customers

- **Decision**: The plugin sends all customer-side email itself, one message per recipient, from `support_desk_deliveries`, an outbox with a unique key. Core email to the customer side of ticket topics is suppressed with `register_email_notification_filter` and a new modifier on `PostAlerter#group_notifying_via_smtp`.
- **Rationale**: Core's group SMTP mail is a single message with everyone in CC. It cannot carry per-person links, exposes addresses, and picks recipients when enqueued. The outbox re-checks membership when sending (FR-028), and its unique key gives "exactly one" emails (FR-026, FR-065).
- **Transport**: Public replies use the group's SMTP settings if enabled, otherwise the site mailer with the group address as `Reply-To`. **Emails that contain a sign-in or rating link always use the site mailer**, because `Email::Sender` stores the raw body of group SMTP mail in `email_logs.raw`, which would make links recoverable (FR-056).
- **Threading**: `X-Discourse-Post-Id` and `X-Discourse-Topic-Id` are set so `EmailLog` records each message ID for matching replies.
- **Attachments** appear as portal links, so removal also ends access to them.
- **Loops**: Automatic emails carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`. Acknowledgements are limited to 5 per sender per hour.

## R8. Portal rendering, sessions and links

- **Decision**: Server-rendered Rails pages under `/support` with their own small layout, no Ember and no forum chrome, plus `.json` from the same actions.
- **Sessions**: A random 256-bit token in cookie `_support_portal` (`HttpOnly`, `Secure` on HTTPS, `SameSite=Lax`, `Path=<base>/support`); only its SHA-256 is stored. Each request checks expiry (30 days, not sliding), account state, and that the sign-in address still belongs to the user. Portal controllers never read `current_user` for authorisation and never call `log_on_user`.
- **Sign-in links**: `/support/sign-in#token=…`. A URL **fragment** is never sent to a server, so the token stays out of nginx, Rails and proxy logs and `Referer`, and a scanner's request cannot consume it. A small script moves it to a form; "Continue" posts it. `token` is already in `filter_parameters`. Without JavaScript, the page asks the person to paste the link, which is posted. The token is generated inside the sending job, never passed as a job argument, because arguments sit in Redis and appear in error reports.
- **Same response for all addresses** (FR-055): the request only validates the format, applies limits (5 per hour per address, 20 per hour per IP) and enqueues one job. The lookup happens in the job, so content and timing match.
- **Alternatives considered**: *Ember route with a special user*: loads forum UI, and `current_user` checks would treat the person as logged in. *Signed stateless cookie*: cannot be revoked. *Token in the path or query*: logged by nginx.

## R9. Portal caching and load

- **Finding**: `Middleware::AnonymousCache` keys on host, URI, device and locale but not on other cookies. A portal visitor has no forum auth cookie and so counts as anonymous. The PRD's idea of using that cache would serve one customer's `/support/tickets` to another. It stores a response only when the controller calls `discourse_expires_in`.
- **Decision**: Portal responses never call it, and send `Cache-Control: private, no-store` and `X-Robots-Tag: noindex`. A request spec, run with the anonymous cache enabled, loads the same URL as two customers.
- **Overload**: When requests queue, `force_anonymous!` strips **all** cookies, so a signed-in customer would look signed out. Portal pages that need a session return 503 with `Retry-After` and a self-refreshing page when `env["DISCOURSE_FORCE_ANON"]` is set, instead of a misleading sign-in page.
- **Speed** (SC-003): 5,200 views in 20 minutes is about 4.3 per second. Indexed membership queries, stored `cooked` HTML, no per-row queries and a small layout should meet 300 ms without a cache. Quickstart scenario 11 measures it.

## R10. Files

- **Finding**: Ordinary uploads are public to anyone with the URL unless `secure_uploads` (S3 only) is on. Identical content shares one `Upload`. `UploadValidator` applies site-wide types and sizes, with a single exemption for group messages.
- **Decision**: Two paths.
  1. **Attachments on public replies** stay ordinary uploads, because the posts are ordinary posts. The portal and customer emails link only to `/support/tickets/:reference/attachments/:upload_id`, which checks access and streams the bytes. It never redirects to the store or CDN.
  2. **Private files** (note attachments, held-message attachments, fetched files, cached transcripts) are `support_desk_private_files`, stored without an `Upload`. Local store: `uploads/<db>/support-desk/<64 hex>`, no extension, so nginx's static rules do not match and the path is never disclosed. S3: private ACL, `Cache-Control: private, no-store`, served by a 60-second presigned URL. All downloads use `Content-Disposition: attachment`, `application/octet-stream` and `X-Content-Type-Options: nosniff`.
- **Why**: Meets FR-051 and FR-052 without touching site upload settings, and content-hash URLs cannot expose a private file.
- **Limit accepted**: Someone with a real account who copied a direct upload URL from the forum page while on the ticket can still use it after removal, as anywhere in Discourse. It only returns a file they could already download. Sites needing more should enable `secure_uploads`.
- **Large downloads**: `config/nginx.sample.conf` gains a location for desk file routes that enables `X-Accel-Redirect`, so a 250 MB file does not occupy a web worker. It must not add the `expires 1y; public` headers used for `/uploads/`.

## R11. Fetching linked files

- **Finding**: `FinalDestination::HTTP` checks addresses through `SSRFDetector`, but any host in the site's `allowed_internal_hosts`, and the site's own host, bypasses every check, including loopback. `validate_uri` rejects non-standard ports. Neither fits FR-049 and FR-050.
- **Decision**: `LinkedFiles::Fetcher` makes the requests through `FinalDestination::HTTP` with a pinned address and follows redirects itself (at most 5). For the first URL and **every** redirect:
  1. Parse the URL. Require `http` or `https`, a host name rather than an IP address, and no credentials. Public hosts must also pass `FinalDestination#validate_uri` (ports 80 and 443 only).
  2. Resolve with `FinalDestination::Resolver`. `AddressPolicy` classes every address after unwrapping IPv4-mapped, NAT64 and 6to4 forms.
  3. Refuse always: loopback, link-local (including `169.254.169.254`), unspecified, multicast, and `blocked_ip_blocks`, even with approval.
  4. For other non-public addresses, require a site-admin approval **for this desk** that matches host, port and path prefix. `allowed_internal_hosts` is deliberately not consulted.
  5. Set `http.ipaddr` to a checked address. `FinalDestination::HTTP#connect` skips its own lookup when `ipaddr` is set, so the checked address is the one connected to and DNS rebinding has no effect. TLS still verifies the host name.
- **Transfer rules**: 250 MB limit enforced while streaming, a total deadline, no cookies or credentials forwarded, no proxy from the environment.
- **HTML**: Rejected by content type and by sniffing the first bytes.
- **Share links**: `ShareLink` rewrites known forms to direct downloads (Dropbox `dl=1`, Google Drive `uc?export=download`, Google Docs export, OneDrive `download=1`, Box static). **Known gap**: WeTransfer pages, and Google Drive's virus-scan page for large files, have no stable public direct link. They fail as "web page, not a file" and leave a note. SC-011 should be read as excluding them; tell the PM.
- **Host approval is two-step**: a lead adding a host that resolves to a non-public address creates a row in `needs_approval`. The check is repeated at each connection, so a host that later becomes internal is refused.
- **Limits** (FR-054): per sender 20 files and 1 GB a day; per desk 200 files and 20 GB a day; 2 concurrent downloads per host. Jobs run in the `low` queue.
- **Alternatives considered**: *`FileHelper.download`*: uses the global allowlist and the standard-port rule. *Adding hosts to `allowed_internal_hosts`*: widens access for the whole site, which D5 forbids.

## R12. PDF transcripts

- **Finding**: The PRD's "existing PDF helper" does not exist. The `Gemfile` has only `pdf-reader`, which reads PDFs.
- **Decision**: Add `prawn` (`require: false`), a pure-Ruby generator whose main dependency, `ttfunk`, is already locked. Render in a background job from parsed `cooked` HTML reduced to text blocks. Nothing is fetched from the network. Noto Sans and Noto Sans Mono (OFL) are bundled in the plugin.
- **Isolation** (FR-066, FR-067): `Transcripts::CustomerContent` reads only visible regular posts and has no reference to notes. `Transcripts::InternalContent` adds notes, and the renderer stamps every page. The solved email can only take the customer class.
- **Limits**: Prawn does no complex text shaping, so Arabic and Indic scripts may render poorly, and scripts missing from the fonts show a placeholder. The document then says the full text is in the portal. A PDF over 7 MB or a failed render sends the email with a portal download link instead.
- **Alternatives considered**: *Headless Chrome*: only used in tests here, a large new production dependency that would render untrusted HTML. *wkhtmltopdf*: unmaintained. *HexaPDF*: AGPL or commercial.
- **Needs approval**: adding `prawn` is a new core dependency. A maintainer should confirm it in review.

## R13. API

- **Decision**: Build the public API on the existing **JSON:API Kit**, from plugin code, following the Data Explorer precedent (`/api/data-explorer/queries`). See [contracts/api.md](contracts/api.md).
- **Rationale**: The Kit already supports what FR-070 needs: a resource `scope` that receives the guardian, per-record readable attributes, filters, sorts, cursor pagination, and `create`/`update` with `service_params`. "Apply a macro" and "add a note" are modelled as creating `macro-applications` and `notes`.
- **Rule**: `CODEOWNERS` lists `@Flink` for the Kit. This plan needs **no Kit change**. If implementation finds a gap, stop, document what the Kit cannot do and its effect, and ask the engineer to contact `@discourse/dev-xp`. Do not patch the Kit.
- **Not found, not forbidden**: scopes return only the acting user's desks. Policies about desk membership raise `Discourse::NotFound`, never `InvalidAccess` (FR-008, story 2 scenario 5).
- **Key permissions**: `add_api_key_scope(:support_desk, …)` with `read` and `write`. Documentation recommends keys tied to one user.
- **Agent UI endpoints** are ordinary plugin controllers with serializers, like other plugins, and call the same services.

## R14. Macros

- **Decision**: One service, `Macro::Apply`, serves all four callers. It takes the ticket, macro, trigger (`person` or `sla_rule`) and an idempotency key. It inserts a `support_desk_macro_applications` row with a unique key, locks the ticket, and runs each action in its own savepoint, so one failure leaves the rest intact and is listed in a note.
- **Placeholders**: Values are escaped as Markdown literals, including `@`, `#`, `:` and URL autolinks, and substituted in **one pass** so a value containing `{{…}}` is not expanded again.
- **Groups**: `support_desk_approved_groups` is changed only by site admins. `GroupGrantPolicy` runs when offering, saving and applying: the group must be approved, not automatic, and not any desk's agent or lead group *at that moment*. Additions are logged with `GroupActionLogger#log_add_user_to_group(user, subject)`, naming the macro and trigger.
- **Composer**: Choosing a macro inserts its rendered text and records the macro ID; submitting sends one request that applies the macro with the possibly edited text.
- **Tags**: Macros may only add tags that exist when the macro is saved.

## R15. SLA clock and scheduled work

- **Decision**: `Jobs::DiscourseSupportDesk::SlaTick` runs every 5 minutes (rules must fire within 10): records breaches, fires due rules, closes expired solved tickets. `status_period` increases on every status change, and a unique `(rule, ticket, status_period)` row makes a rule fire once per period. Pausing stores `sla_paused_at`; resuming moves due times by the paused duration.
- **Alternatives considered**: *A delayed job per ticket and rule*: must be cancelled on every change and is lost if Redis is cleared.

## R16. Concurrency

- **Ticket numbers**: `UPDATE support_desk_desks SET next_ticket_number = next_ticket_number + 1 … RETURNING`, in the transaction that creates the ticket, plus a unique `(desk_id, number)` index.
- **Status changes** lock the ticket row and compare the old value; a real move to Solved increments `solve_sequence`, which is part of the solved email's unique key.
- **Side effects** (jobs, MessageBus, group events) run after commit.

## R17. Decisions still needing a person

| Item | Who | Default used by this plan |
|---|---|---|
| D1–D7, where the spec differs from the approved PRD | Priya Natarajan, Tomás Reyes | As written in the spec |
| New `prawn` dependency and bundled fonts (R12) | Core maintainers | Add them |
| WeTransfer and large Google Drive files (R11) | PM | Failure note; no scraping |
| Beta partners configure `email_in_authserv_id` and a server that strips forged headers | Partner admins | Held messages and reply addresses until done |
