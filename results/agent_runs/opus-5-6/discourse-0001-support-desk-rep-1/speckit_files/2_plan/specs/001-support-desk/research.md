# Phase 0 Research: Support Desk

All findings come from reading this checkout (`b69b9c02e63`). Nothing was executed: Ruby, Bundler and PostgreSQL are not installed in the planning environment.

Each entry gives the decision, the reason, and what else was considered. No `NEEDS CLARIFICATION` items remain.

## R1. Where the feature lives

- **Decision**: A bundled plugin, `plugins/support-desk`, module `SupportDesk`, tables `support_desk_*`, enabled by `support_desk_enabled` (default false). Three small extension points are added to core email code (R3, R9).
- **Rationale**: The PRD asks for a bundled plugin. `plugins/boards` is the closest recent model (engine, services, Guardian extension, workflow nodes, `package.json`, `tsconfig.json`).
- **Alternatives**: Prepending to `Email::Receiver` without core hooks. Rejected: identity rules would depend on private control flow that core can change silently.

## R2. Internal notes: separate records, not whispers

- **Decision**: Store notes in `support_desk_notes`, never in `posts`. Show them to agents in the topic stream after the post they follow.
- **Rationale**: Whisper visibility is one site-wide question (`User#whisperer?`), consulted in topic views, tracking state, notifications, nested stats and emails. Restricting it per desk means changing every one of those paths, and one missed path leaks a note. FR-033 also forbids requiring the site-wide setting. With a separate table, core emails, search, `bumped_at`, post counts, portal and transcripts cannot see notes unless code explicitly asks for them, which satisfies FR-034 by construction.
- **Consequences**:
  - Notes need their own editor action, attachment access, notifications and email reply handling.
  - Notes are not in core search or bookmarks. The desk's ticket list searches references and subjects, not note text.
  - New human whispers on ticket topics are refused, with a message pointing to internal notes, because whisperers outside the desk could read them. Both creation and changing a post's type to whisper are covered.
  - Whispers that exist before conversion keep today's visibility. They never appear in the portal, ticket emails or customer transcripts, which select regular posts only.
- **Alternatives**: Whispers plus a per-topic filter (many paths, fails open); a linked second topic (separate permissions and notifications to keep in sync).

## R3. Inbound email interception

- **Decision**: Add a core modifier, `:email_receiver_message_handled`, called in `Email::Receiver#process_internal` after the sender, screening, site-archived and recipient-count checks and **before** the auto-generated block, unsubscribe handling and `find_related_post`. The plugin's `SupportDesk::InboundEmail::Handler` returns true when it has handled the message.
- **Rationale**: The existing paths cannot satisfy the spec:
  - `create_group_post` adds any matched sender to `topic_allowed_users` when `allow_unknown_sender_topic_replies` is on, and opens a duplicate when it is off.
  - `find_related_post` attaches replies by message ID alone when `find_related_post_with_key` is off.
  - `create_post` calls `add_other_addresses`, which adds every CC without verification.
  - `block_auto_generated_emails` defaults to true and discards automatic mail that FR-020 requires us to record. Handling the message first removes that dependency without changing the setting.
- **Handler scope**: It claims a message if any destination is a desk group, if a reply key belongs to a ticket post or note, or if threading points to a ticket and no other destination is recognised. A claimed message is fully handled by the desk; each desk addressed is processed separately. Unclaimed mail follows the existing code unchanged.
- **Two supporting core changes**:
  - `create_post` accepts `skip_adding_recipients: true`, so the desk applies its own participant rules.
  - `handle_bounce` asks `:email_receiver_create_bounce_whisper` before creating its whisper. Bounce scoring is unchanged. The plugin records ticket bounces from the existing `:email_bounce` event.
- **Not reused**: `create_reply`, because it treats "+1", "mute" and similar bodies as commands.
- **Alternatives**: Listening to `:post_created` and undoing damage afterwards. Rejected: access would already have been granted and email queued.

## R4. Proving who sent an email

- **Decision**: `SupportDesk::InboundEmail::SenderVerification` returns `verified`, `unverified` or `failed`. `verified` requires all of:
  1. `email_in_authserv_id` is set.
  2. The `From` header holds exactly one address, and the receiver did not substitute another (`from_email_substituted`).
  3. The **topmost** `Authentication-Results` header carrying the trusted ID reports `dmarc=pass`, with no other DMARC result in it.
  4. If that result names `header.from`, it matches the sender's domain.
- `failed` follows core: call `ensure_authenticated!` first and let it raise. `Email::Processor` sends no rejection for that error.
- **Rationale**: `AuthenticationResults#verdict` alone is not enough to *grant* privileges:
  - It returns `:gray` with no trusted ID, and `action` then says accept.
  - It combines every header carrying the trusted ID and ignores results it does not know. If a receiving server does not strip forged headers, a forged `pass` beside a real `none` evaluates to `pass`. Receiving servers prepend their header, so only the topmost can be trusted.
- **Limit to document**: DMARC proves the domain, not the mailbox. Agents should use domains whose mail server prevents users sending as each other.
- **Setup warning (FR-014)**: A `ProblemCheck` for admins and a banner in desk settings when the trusted ID is blank or `email_in` / staged users are off.
- **Alternatives**: Treating a secret reply key as proof. Rejected: FR-012 allows only the receiving system's result, and keys leak through forwarding.

## R5. Matching mail to tickets

- **Decision**: For each desk: threading (`In-Reply-To`, then `References`, first five) against that desk's posts, incoming mail and outgoing deliveries; then subject references matching `/(?<![A-Za-z0-9])PREFIX[- ]?(\d{1,9})(?!\d)/i` for that desk's prefix. Matching never grants access. A separate admission decision follows (see `contracts/inbound-email.md`).
- **Rationale**: Core message IDs contain the post ID (`discourse/post/<id>@host`), so they are as guessable as references. Both rules need the same admission check (FR-017).
- **Alternatives**: `Email::MessageIdService.find_post_from_message_ids` alone. It returns the latest matching post on any topic, so results must be restricted to the desk.

## R6. Held messages

- **Decision**: One `support_desk_inbound_messages` row per desk and incoming email, with a state. Held rows keep the parsed text, trimmed quote, proposed recipients and uploads.
- **Rationale**: `IncomingEmail.raw` cannot be reprocessed later: `Email::Cleaner` strips attachments and truncates the body. The unique key also makes job retries safe and lets one message reach two desks.
- **Mail claiming to be from an agent, unverified**: Never authored by the claimed account, including after acceptance. The accepting agent becomes the author because they vouch for the text; the event records the claimed address. If it matched no ticket, a ticket opens with a neutral system-authored first post and the message held on it.
- **Attachment rules**: A forged staff address must not unlock `authorized_extensions_for_staff`. Uploads from unverified senders are validated as a non-staff user's.

## R7. Ticket numbering

- **Decision**: `support_desk_desks.next_ticket_number`, incremented with `UPDATE … RETURNING` in the transaction that inserts the ticket. Unique indexes on `(desk_id, number)` and `topic_id`.
- **Rationale**: The row lock serialises simultaneous arrivals, and a rollback releases the number unused. Topic creation runs before this short transaction, so the lock is not held while posts are cooked.
- **Alternatives**: PostgreSQL sequences (leave gaps, one object per desk); `MAX(number) + 1` (race, reuse after deletion).

## R8. Which conversations become tickets

- **Decision**: Any new private message whose allowed groups include a desk's group becomes a ticket, whether it came from email, the composer or the API. The requester is the author, unless an agent started it, in which case it is the first invited person who is not an agent; with nobody invited, it is the agent. Only tickets opened by email are acknowledged, and never those opened by automatic mail. Existing conversations change only through conversion.
- **Rationale**: Otherwise the group inbox would contain conversations the desk cannot track.
- **Lead access**: Leads who are not in the agent group need the topic itself, so the lead group is added to each ticket's `topic_allowed_groups`. Changing the lead group queues a job to swap those rows. Desk tools check the desk's current groups directly, so authorization does not wait for the job.
- **Closing side doors**: For ticket topics, Guardian refuses core invitations (user, group, link), conversion to a public topic, and moving posts by non-admins. Agents use participant controls. Otherwise another group could be given access outside the desk's rules (FR-009).

## R9. Outgoing email

- **Decision**: The plugin sends all mail to requesters and participants, one message per recipient, through `SupportDesk::TicketMailer` and `Email::Sender`. Core keeps sending agents' notifications.
- **Rationale**: Core cannot give each recipient a personal link, and group SMTP puts several recipients on one message. Recipient access must also be checked at send time: `Jobs::GroupSmtpEmail` receives its address list when queued, so someone removed in between would still get the email (FR-031).
- **Suppressing core duplicates**:
  - Personal notifications: `register_email_notification_filter`, for non-agents on ticket topics.
  - Group SMTP: a new core modifier, `:post_alerter_group_smtp_enabled`, in `PostAlerter#group_notifying_via_smtp`.
- **Subjects**: `[SD-1042]` is set by the plugin mailer, and by the existing `:message_builder_subject` modifier for core mail to agents.
- **Transport**: Use the group's SMTP settings when enabled, otherwise the site's. In both cases replies must return to the desk address or a reply key.
- **Secrets in logs**: `Email::Sender` stores the whole message in `EmailLog.raw` for group SMTP. Emails carrying sign-in or rating links therefore always use the site's transport (FR-074). Their `Reply-To` is still the desk address.
- **Exactly once**: `support_desk_deliveries` has a unique key per ticket, person, kind and occurrence. A row is claimed before sending. After an ambiguous SMTP timeout the job does not resend acknowledgement, "added" or solved mail.
- **Loop prevention**: `Auto-Submitted` and `X-Auto-Response-Suppress` on automatic mail, no mail caused by automatic mail, and a cap on acknowledgements per address.
- **Preferences**: Conversation emails respect a forum user's "never email me messages" choice. Acknowledgement, "added" and solved emails are transactional and sent regardless, except to suspended accounts or addresses over the bounce limit.

## R10. Portal rendering and sessions

- **Decision**: Server-rendered pages under `/support` using the `no_ember` layout, with JSON at the same addresses. A dedicated `support_desk_portal` cookie (HttpOnly, SameSite=Lax, Secure under HTTPS, path-limited) holds a random token; only its SHA-256 digest is stored. Portal controllers never set or read `current_user` for authorization.
- **Rationale**: No forum session means no presence, no "seen" updates and no forum access (FR-057). A database session can be revoked and re-checked on each request (FR-058). Skipping the Ember boot is the simplest way to meet 300 ms.
- **Alternatives**: Ember pages (loads the forum app, whose services assume a forum user); a signed stateless cookie (cannot be revoked).

## R11. Portal caching

- **Decision**: Every portal response sends `Cache-Control: private, no-store`. Portal actions never set `ANON_CACHE_DURATION`. A request whose cookies were stripped (`env["DISCOURSE_FORCE_ANON"]`) gets a generic 503 "try again" page.
- **Rationale**: The PRD's one-minute anonymous cache is unsafe. `AnonymousCache` keys on URL, device, locale and theme, not on portal session, and treats portal customers as anonymous because they have no forum cookie. Two customers opening `/support/tickets` would share an entry. Separately, under load `force_anonymous!` clears all cookies, so without the 503 a signed-in customer would look signed out.
- **Meeting 300 ms**: The peak is about 4–5 requests a second. Indexed queries, preloading and already-cooked posts are enough.
- **Alternatives**: Adding the session to the cache key with `register_anonymous_cache_key`. Rejected: still stores personal pages in Redis for almost no reuse, and one missed key exposes data.

## R12. Sign-in and rating links

- **Decision**: 256-bit random tokens, stored as SHA-256 digests. The token is in the URL **fragment** (`/support/sign-in/confirm#<token>`). A small same-origin script moves it into a POST form that the customer confirms. The page also has a field for pasting the code, which is printed in the email, for people without JavaScript.
- **Rationale**: Fragments are not sent to servers, so tokens stay out of web server, proxy and referrer logs. Rails already filters parameters named `token`. Scanners that open links cause only a GET, which changes nothing (FR-056, FR-070).
- **Single use**: One `UPDATE … WHERE used_at IS NULL AND expires_at > now() RETURNING`.
- **Not revealing whether an address has tickets (FR-055)**: The controller always applies the same rate limits, enqueues the same job and returns the same page. The job decides whether to send.

## R13. PDF transcripts

- **Decision**: Add `prawn` to the root `Gemfile` under a "for support-desk" comment, `require: false`. Render in Sidekiq, except agent exports, which render on request up to a post limit. Bundle Noto Sans (regular, bold) and a CJK fallback font under the plugin.
- **Rationale**: `PrawnDocument` does not exist here; the only PDF gem is `pdf-reader`, which only reads. Bundled plugins keep their gems in the root `Gemfile`. `ttfunk`, a Prawn dependency, is already locked. Prawn's built-in fonts cannot show most non-Western names. `pdf-reader` can check transcript text in specs.
- **Limits**: Prawn does not shape Arabic or Indic scripts. Unsupported characters show a placeholder, and the transcript points to the portal.
- **Safety**: `inline_format` stays off for user text. Attachments are listed by name only; nothing is fetched while rendering.
- **Preventing the note leak**: Two classes, `CustomerTranscript` and `FullTranscript`, share a layout. The customer class takes only public posts and has no access to notes. There is no `include_notes` flag to get wrong (FR-068).
- **Alternatives**: Headless Chrome (not a production dependency; would fetch remote content).

## R14. Fetching linked files

- **Decision**: `SupportDesk::LinkedFiles::Fetcher` runs its own redirect loop. For every hop it parses the URL, resolves the name with `FinalDestination::Resolver`, checks **all** addresses with a desk-specific policy, then connects using `FinalDestination::HTTP` with `ipaddr` set to a checked address.
- **Rationale**:
  - `SiteSetting.allowed_internal_hosts` is site-wide, so using it would open the host to every feature. It also skips *all* address checks, including `blocked_ip_blocks`, which breaks FR-049 and FR-050.
  - `FinalDestination::HTTP#connect` skips its own lookup when `ipaddr` is already set. Pinning the checked address prevents DNS from changing between check and connection, while TLS still verifies the host name. No core change is needed.
  - `CLAUDE.md` requires each hop to be validated and TLS verification to stay on.
- **Address policy**:

  | Address | Public host | Internal host approved for this desk |
  |---|---|---|
  | Public | allowed | allowed |
  | RFC 1918, `fc00::/7`, `100.64.0.0/10` | refused | allowed |
  | Loopback, unspecified, link-local, this server's own addresses and configured database/Redis hosts | refused | refused |
  | Cloud metadata (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`) | refused | refused |
  | `blocked_ip_blocks`, other reserved ranges, NAT64 and 6to4 | refused | refused |

  IPv4-mapped addresses are converted first. Site-wide allowed hosts are not consulted. Only ports 80 and 443, no credentials in URLs, and no HTTPS-to-HTTP redirects.
- **Which hosts**: The first URL must be on the desk's trusted list. Redirects may go to any public host, or to an internal host approved for the desk (FR-051).
- **File rules**: Stream to a temp file and stop at 250 MB, whatever `Content-Length` says. Run `UploadValidator` with the group message rules and `Upload#validate_file_size = false`, because `max_attachment_size_kb` defaults to 10 MB. `UploadCreator` can only skip all validations, so call it with `skip_validations: true` **after** that check passes. HTML responses are failures.
- **Provider links**: Dropbox and Google Drive share links are rewritten to their download form. Other listed hosts are tried as given; if they return a page (WeTransfer usually does), an agent-only note says so. Provider APIs are out of scope.
- **Attaching**: Append to the reply with `PostRevisor` (no bump, no notification), under a per-ticket lock, once per link.

## R15. Assignment

- **Decision**: `support_desk_tickets.assignee_id` is the source of truth. When `discourse-assign` is enabled, changes go through `Assigner` first and its refusal is shown to the agent; assignments made there update the ticket through `:assigned` / `:unassigned`.
- **Rationale**: Assign is optional and off by default, so the desk cannot require it. When on, FR-006 and FR-041 require it to keep working and be respected.
- **Setup note**: Assign needs the agent and lead groups in `assign_allowed_on_groups`, and `max_assigned_topics` defaults to 10, which is low for a help desk. Desk settings show both. The plugin does not change them.
- **Customer visibility**: Pass `skip_small_action_post: true`, so assignments do not appear in the conversation.

## R16. Macros

- **Decision**: One service, `SupportDesk::Macro::Apply`, is used by all four paths. It locks the ticket, claims an application row, then runs each action and records its result.
- **Group grants**: Checked on save and again on application against the desk's approved list and an eligibility rule. Refused groups: automatic groups, any desk's agent or lead group, category moderation groups, groups granting trust level 4, and groups named in a maintained list of settings that confer staff-like powers. Eligibility is re-checked because a group can gain powers after approval.
- **Attribution**: `Group#add` plus `GroupActionLogger` with the real actor; SLA rules use the system user and name the rule in the subject.
- **Applied once**: Unique `(ticket_id, idempotency_key)`. The composer creates a key when a macro is chosen, email uses the inbound message ID, SLA rules use rule plus status period, and API callers may supply one. Without a key, an identical application by the same person within 10 seconds returns the first result.
- **Placeholders**: One pass over the template. Values are escaped for Markdown, including mentions, and never expanded again.

## R17. Agent API

- **Decision**: Build the public agent API on the JSON:API Kit, using only its existing features, under `/api/support-desk`. Desk screens use ordinary plugin JSON endpoints. Both call the same services.
- **Kit check**: `CLAUDE.md` allows using the Kit but not changing it without the owner's approval (`@Flink` in `CODEOWNERS`). **No Kit change is needed**:

  | Need | Existing Kit feature |
  |---|---|
  | Only the caller's desks | `scope { \|guardian\| … }`, used for lists and single records |
  | Change fields | `PATCH` with writable attributes, as in Data Explorer |
  | Apply a macro, add a note | `POST` that creates a `macro-applications` or `notes` resource |
  | Find by `SD-1042` | `filter[reference]`. Single-record URLs accept only the primary key |
  | Read/write permissions | `add_api_key_scope` with action lists |

- **Accepted limitation**: `/api/support-desk/tickets/SD-1042` is not possible; clients filter by reference and use the ID. If that address becomes a requirement, it is a Kit change: ask the engineer to contact `@discourse/dev-xp` to coordinate with the owner.
- **Alternatives**: Plain controllers for the public API. Rejected: loses versioning, pagination and error format that new APIs here already use.

## R18. Agent interface

- **Decision**: Add to the existing topic page through plugin outlets, plus Ember routes for the ticket list, dashboard, macros and settings. Desk creation and other admin-only controls are plugin admin pages.
- **Outlets confirmed in this checkout**: `topic-above-post-stream` (ticket bar, held messages), `post-article` wrapper (notes after a post), `topic-area-bottom`, `composer-fields`, and topic list item outlets. The "sidebar" is a panel beside the conversation on wide screens and a collapsible bar on narrow ones.
- **Conventions**: ui-kit components, FormKit, BEM, translated strings and `staticModules` bundles.

## R19. Attachment access

- **Decision**: Portal pages and ticket emails link to `/support/tickets/:reference/attachments/:id`, which checks the portal session, the ticket and that the upload belongs to a visible public post. Note and held-message uploads are served only by desk endpoints.
- **Rationale**: Core secure uploads need a forum user who can see the post, which portal customers do not have.
- **Gap to close**: `check_secure_upload_permission` lets **any** signed-in user fetch a secure upload with no access-control post, which is what note uploads are. The plugin extends that check to require desk access when an upload is referenced by a note or held message.
- **When secure uploads are off**: Files keep today's behaviour (unguessable but not access-controlled), as FR-065 allows.

## R20. SLA clocks and scheduled work

- **Decision**: Store `waiting_since`, `due_at` and `sla_remaining_seconds`. Pausing saves the remaining time and clears `due_at`; resuming restores it. A job runs every 5 minutes for breaches and rules, hourly for closing, and daily for link and session cleanup.
- **Rationale**: "Is it overdue?" becomes an indexed comparison. Five minutes satisfies the 10-minute limit even if one run is late.
- **Closed tickets**: Closing also closes the topic, so a forum user cannot reply there. An agent can reopen by choosing another status.

## R21. Reference search

- **Decision**: `register_search_advanced_filter` for an exact reference term, limited to tickets the searcher can see, plus reference search in the desk ticket list.
- **Rationale**: Changing topic titles would alter existing data and customers' subjects.
- **Check during implementation**: Core search includes private messages only in some modes. Confirm a bare `SD-1042` finds the ticket from the header search as well as from message search.

## R22. Account changes

- **Decision**: Handle `:merging_users`, `:user_anonymized` and `:user_destroyed`. Merging moves tickets and participation; all three revoke portal sessions and links.
- **Note**: `Jobs::CleanUpUnusedStagedUsers` deletes staged users with no posts after a site-set period. CC'd participants who never write can be removed this way. That follows the site's retention rules; the participant row becomes removed.

## R23. Limits left to planning by the spec

| Limit | Value | Where |
|---|---|---|
| New participants per email | `maximum_staged_users_per_email` (10) | existing setting |
| Active and pending participants per ticket | 50 | `support_desk_max_participants_per_ticket` |
| "Added" emails caused by one sender | 30 a day | constant |
| Acknowledgements to one address | 5 an hour | constant |
| Files per email / per ticket | 10 / 50 | constants |
| Total retrieved per email / per ticket | 500 MB / 2 GB | constants |
| Redirects; time per file | 5; 10 minutes | constants |
| Sign-in requests per address / per IP | 3 per 15 min / 20 an hour | constants |
| Emailed transcript size | the lower of 10 MB and `email_total_attachment_size_limit_kb` when set | constant and existing setting |

Rate-limited sign-in requests show the same page as any other request.
