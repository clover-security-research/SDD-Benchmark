# Research: Email-In Channel Posting

Phase 0 output for [plan.md](plan.md). Statements marked *checked* were confirmed in this repository, in the source of the named package, or by running it. Nothing in this feature has been implemented yet.

## What exists today

- `zerver/lib/email_mirror_server.py` runs an `aiosmtpd` server. It checks each recipient at `RCPT`, then queues base64 mail to the `email_mirror` queue. `zerver/management/commands/email_mirror.py` is the IMAP polling alternative. Both end in `process_message` in `zerver/lib/email_mirror.py`.
- A generated address (`ChannelEmailAddress`) is a credential: whoever holds it posts as its configured sender. `From` is never verified. A reply address (`MissedMessageEmailAddress`, `mm` + 32 hex) likewise posts as its user, with no expiry and no sender check.
- No SPF, DKIM, or DMARC library is installed. `dnspython` is a direct dependency.

Code findings that shaped the design (*checked*):

| Finding | Consequence |
| ------- | ----------- |
| `aiosmtpd`'s `prepare_message` appends `X-RcptTo` to the parsed message, and `handle_message` reads `message["X-RcptTo"]`, which returns the **first** such header. A sender can supply their own and replace the recipients validated at `RCPT`. | Recipients must come from `envelope.rcpt_tos`. Fix this first, as an independently mergeable PR (R13). |
| `handle_message` re-serializes the parsed message, which is not guaranteed to be byte-identical. | DKIM must be checked on `envelope.original_content`. |
| `QueueProcessingWorker._handle_consume_exception` writes the whole event to `QUEUE_ERROR_DIR`, and Sentry breadcrumbs include events. | Queue events must not carry mail or tokens (R6). |
| `MirrorWorker.MAX_CONSUME_SECONDS` is 5. | Fetching up to 20 images needs another queue (R6). |
| `extract_and_upload_attachments` checks neither upload size nor quota; those checks are in `zerver/views/upload.py` and `zerver/views/tusd.py`. | The new path needs a shared limit check (R8). |
| `internal_send_stream_message` logs and swallows `JsonableError`. | The new path calls `check_message` and `do_send_messages` directly, so that refusals are visible. |
| `no_previews=True` disables previews of uploaded images as well as external ones. | Gateway posts need a narrower rendering option (R10). |
| `build_email` sets `X-Auto-Response-Suppress` but not `Auto-Submitted`. | Error emails need the latter added (R11). |
| A legacy generated address may take the form `<channel-name>+<32 hex>@`, so a channel named "reply" has legacy addresses matching `reply+<32 hex>@`. | New reply tokens must be distinguishable from legacy tokens (R3). |

## R1. Proving who sent the email

**Decision**: a sender is *verified* only when there is exactly one `From` header containing exactly one address, and at least one of these holds:

1. **Aligned SPF**: SPF is `pass` for a non-empty `MAIL FROM` whose domain aligns with the `From` domain.
2. **Aligned DKIM, addressed to us**: a valid DKIM signature whose `d=` aligns with the `From` domain, that meets the conditions in R2.

Alignment follows DMARC: relaxed (same organizational domain) unless the domain's DMARC record sets `aspf=s` or `adkim=s`. A DMARC record is not required, and its `p=` policy is not consulted: we require proof whatever the policy says. The result is one of `verified`, `unverified`, or `temperror`. SPF `softfail`, `neutral`, and `none` are not proof. If one mechanism proves the sender, a temporary failure of the other is irrelevant; otherwise a temporary failure gives `temperror`.

**Libraries**: `dkimpy` 1.1.8 (DKIM), `pyspf` 2.0.14 (SPF), `authres` 1.2.0 (parsing `Authentication-Results`), and `tldextract` (organizational domain; already in `uv.lock` transitively).

- `pyspf` and `dkimpy` use `dnspython` when present, so no second DNS library is added. `pyspf` was run on Python 3.12: a genuine Gmail address gave `pass` and an unrelated one `softfail`. `authres` parsed a Gmail-style header correctly.
- `pyspf` was last released in 2020 and calls the deprecated `dns.resolver.query`. We replace its lookup function with our own `dns.resolver.resolve` wrapper.
- `dkimpy`'s default lookup returns "no key" on SERVFAIL (`NoNameservers`), turning a temporary failure into a permanent one. We pass our own `dnsfunc`, which raises instead.
- `tldextract` downloads the public suffix list by default. It must be constructed with `suffix_list_urls=()`, `cache_dir=None`, and `include_psl_private_domains=True`, so that it works offline and treats `a.github.io` and `b.github.io` as unrelated (*checked*).

All library use sits behind one module, `zerver/lib/email_authentication.py`, so a library can be replaced.

**Alternatives considered**:

- *Requiring a published DMARC record*: would exclude members of domains with working SPF or DKIM, for no gain in proof.
- *`authheaders`, `checkdmarc`*: extra dependencies, and neither supports the R2 conditions.
- *An external milter such as OpenDMARC*: another service to configure on every self-hosted server, against Zulip's single-package install.
- *ARC*: needs a list of trusted forwarders. Out of scope; forwarded mail that breaks DKIM is unverified, as the spec says.

## R2. Replayed DKIM signatures

A DKIM signature stays valid when someone re-sends the message. Anyone who has received an ordinary signed email from Priya could therefore relay it, unchanged, to a channel address and have it posted as Priya.

**Decision**: a signature counts only if:

- the destination address appears in `To` or `Cc`, that header occurs exactly once, and it is covered by the signature;
- `From` and `Subject` are signed and occur exactly once;
- it has no `l=` tag, which would let a third party append body text;
- it has not expired (`x=`), and its RSA key is at least 1024 bits.

Aligned SPF does not need these conditions, because it proves that the sending server was itself authorized for this delivery.

**Consequences**: a member who puts the channel in `Bcc`, or whose provider does not sign `To`, depends on SPF. This works for direct delivery, but not after forwarding. The staged rollout should measure how often genuine mail fails here (SC-002).

**Alternatives considered**: *plain DMARC semantics* allow the replay. *Deduplicating on `Message-ID`* does not help, since the message being replayed was never sent to Zulip.

## R3. Address formats and tokens

**Decision**:

- Channel: `channel+<channel_id>+<32 lowercase hex>`, from `secrets.token_hex(16)` (128 bits).
- Reply: `reply+rt<32 lowercase hex>`. The `rt` prefix cannot start a legacy token, because `r` and `t` are not hex digits, and the result fits the existing 34-character column.
- New addresses are matched case-insensitively and in full. Parsing is a separate step before legacy parsing, and is the only step that recognizes them.
- `+` is the only separator, as FR-001 requires. The existing code notes that Google Groups drops `+`; mailing lists should keep using generated addresses, as the spec says.

With polling, `EMAIL_GATEWAY_PATTERN = "username+%s@example.com"` gives `username+channel+12+...@example.com`, which works unchanged.

Tokens are stored in plain text, like existing ones, because settings must display the address repeatedly.

## R4. Reply addresses

**Decision**: reuse `MissedMessageEmailAddress`, with no schema change. When the feature is on and the message is in a channel, `create_missed_message_address` issues an `rt` token; otherwise it issues an `mm` token as today. The prefix selects the rules at processing time, so addresses issued earlier and direct message replies are unaffected. Expiry is `timestamp` plus `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS`, so an operator's change also applies to addresses already issued.

The message's current channel and topic are read at processing time, after `access_message` confirms the user can still see it.

Deleting the message cascades to its reply address, so that reply gets the general reason rather than a specific one.

**Alternative considered**: *a new table* would duplicate the same four columns.

## R5. Where decisions are made

**Decision**: one function, `evaluate_delivery`, makes the identity and permission decision. It runs twice:

1. **During SMTP `DATA`**, so that refused mail gets an SMTP error and no bounce has to be sent. Verification happens here because only this process knows the peer's IP address.
2. **In the worker**, immediately before posting. This is authoritative: permissions, tokens, and settings may have changed in between.

`RCPT` accepts every syntactically valid new-format address, valid or not, because a refusal there would reveal which exist. At `DATA`, every refusal uses the same reply. A verified sender whose mail is refused gets `250` and an error email instead, again whether or not the address exists.

Mail to legacy and new addresses in one SMTP transaction would share one `DATA` reply, so a retry could post twice to the legacy address. The server answers `452 4.5.3` to a recipient of the other kind; standard mail servers then resend for it separately.

DNS checks run outside the event loop, with a 10-second overall limit and a cap on concurrency.

## R6. Queue, storage, and retention

**Decision**: a new `email_in` queue whose events contain only `{"activity_id": <int>}`. Raw mail goes in an `InboundEmail` row, and each destination gets an `EmailInActivity` row created before queueing.

- Mail and tokens stay out of RabbitMQ, `QUEUE_ERROR_DIR`, and Sentry.
- A lost event leaves a visible `pending` row, so every email has a recorded outcome (SC-010).
- Slow image fetches cannot delay legacy mail.
- `MAX_CONSUME_SECONDS` is 120. The worker catches its own timeouts and errors, and records them.

Raw mail is stored only when a delivery is queued, so refused mail cannot fill the database. An hourly `clean_up_email_in` command deletes raw mail after `EMAIL_IN_RAW_RETENTION_DAYS` (default 7; `0` deletes it as soon as processing ends), deletes activity after `EMAIL_IN_ACTIVITY_RETENTION_DAYS` (default 90), and marks rows pending for over an hour as failed. Both tables are excluded from organization exports. Database backups have their own retention, which the documentation must say.

The spec sets no retention period for activity records. 90 days is our choice, matching the reply address lifetime.

**Alternatives considered**: *raw mail in the event* leaks as described above. *Files on local disk* fail when SMTP and workers run on different hosts.

## R7. Fetching remote images safely

**Decision**: a new `zerver/lib/email_in_images.py` fetches through an `OutgoingSession` subclass:

1. Allow only `http` and `https`, on ports 80 and 443, with no user information in the URL.
2. Resolve the host ourselves. If **any** address is not public, refuse.
3. Connect to that checked IP address, sending the original host name for `Host`, SNI, and certificate checks. Through the proxy, the `CONNECT` or request target is the IP address.
4. Follow at most 5 redirects by hand, repeating every step for each.
5. Send no cookies, credentials, or `Referer`, and only a generic `User-Agent`. Ignore `netrc`.
6. Stream with a byte limit and a 10-second deadline covering the whole chain.
7. Accept only if the bytes decode with `libvips_check_image` and the detected type is in `THUMBNAIL_ACCEPT_IMAGE_TYPES`. The stored type is the detected one. SVG is not accepted.

At most 20 images per email are fetched, 5 at a time, so the worst case is about 40 seconds.

"Public" needs more than `ipaddress.is_global`: that is true for `64:ff9b::a00:1` (NAT64 for 10.0.0.1) and for multicast (*checked*). Embedded IPv4 addresses are unwrapped and tested, and multicast is refused.

**Why not rely on Smokescreen alone**: operators can configure another proxy or none, and `http_proxy.allow_ranges` may already admit internal hosts for other integrations, which would silently make them reachable from email. Smokescreen remains as a second layer.

**Approved internal hosts**: `EMAIL_IN_APPROVED_INTERNAL_IMAGE_HOSTS`, exact host names, empty by default, ignored when `CORPORATE_ENABLED`. Loopback and link-local addresses stay blocked even for these. An operator using Smokescreen must also allow the address there.

If Zulip can reach DNS only through its proxy, resolution fails and images become links. This is the safe outcome, and will be documented.

`<img>` elements declared as 1 pixel or smaller are dropped without a request, since they are tracking pixels.

## R8. Content and attachments

**Decision**: reuse `extract_body`, `filter_footer`, `convert_html_to_markdown`, and `truncate_content`.

- Plain text is preferred, as today, unless the HTML part (after removing quotes) contains usable images. Then HTML is used, because plain text loses their position.
- A `ZulipMarkdownConverter` subclass maps each image to its uploaded file, or to a link if it could not be stored.
- Embedded (`cid:`) images appear once, where referenced. Unreferenced ones are added at the end with other attachments. Images without a file name get a generated one.
- The size check in `upload_file_backend` moves to a helper in `zerver/lib/upload`, which the new path calls together with `check_upload_within_quota`. Omitted files are named in a note.
- Mail with more than 200 MIME parts or 20 levels of nesting is refused.

**Order** (FR-014): convert the text with plain links, run `check_message` as a dry run, then fetch and upload, then build the final text and send. `check_message` covers posting permission, topic rules, and mention restrictions, since it is what the API uses. Files uploaded before a late refusal are unclaimed attachments, removed by the existing cleanup job.

## R9. Duplicates

**Decision**: a unique key on posted activity: a SHA-256 of the destination, `From` address, verification result, `Message-ID`, and a digest of the subject and body. The key is claimed in the same transaction as `do_send_messages`, so concurrent deliveries cannot both post, and a failed post leaves the key free.

Including the verification result and body stops an attacker from sending a forged email with a guessed `Message-ID` to block a genuine one.

## R10. Gateway posts

**Decision**: gateway posts are sent by the Email Gateway bot.

- The first line is always written by Zulip: the bare address, in inline code, and whether it is verified. The display name is not shown, since senders choose it.
- `silence_mentions` in `zerver/lib/mention.py` rewrites user, group, and wildcard mentions to their silent forms. Rewriting the text, rather than changing how it renders, means later re-rendering cannot re-enable them.
- A new `external_previews=False` rendering option leaves uploaded images working but stops previews of external images, videos, and links.

The option is also used for attributed posts in which any remote image was refused, so that the replacement link is not itself turned into an image request.

## R11. Error emails

**Decision**: a normal Zulip email template, sent through the `email_senders` queue only to verified, non-automated senders, at most 5 per address per hour. `send_email` gains an option that adds `Auto-Submitted: auto-replied`. The `From` and envelope addresses are the no-reply address.

The channel's name and a specific reason appear only if the sender's account passes `access_stream_by_id` with `require_content_access=False`. Everyone else gets one fixed general text.

**Automated mail**, by destination:

| Mail | Channel address | Reply address | Catch-all |
| ---- | --------------- | ------------- | --------- |
| `Auto-Submitted: auto-generated` | Processed, since ticketing systems send this | Dropped, as today | Dropped |
| `Auto-Submitted: auto-replied` | Dropped | Dropped | Dropped |
| Empty `MAIL FROM` | Dropped | Dropped | Dropped |

Dropped mail gets `250`, since an error could itself cause a bounce. None of these ever cause an error email.

## R12. Catch-all

**Decision**:

- *Host identifies one organization* means that the server has exactly one organization, not counting the internal system-bot one or placeholders left by a changed subdomain (`deactivated_redirect` set). Deactivated organizations do count, since their mail must not reach another one. `EMAIL_GATEWAY_PATTERN` is a single server-wide value, so Zulip has no per-organization gateway host today. Adding a second organization stops catch-all routing. It is therefore unavailable on Zulip Cloud.
- Anything shaped like a valid channel address (numeric ID and 32 hex digits) or a reply address (`mm` or `reply+`) is never routed, **even if unknown**. Otherwise, routing would reveal which channel IDs exist, and mail to a replaced address would reappear there. A misspelling that keeps this shape is therefore refused; other misspellings are caught.
- Known legacy addresses are never routed. Token-like parts of the intended address are redacted when shown.
- The setting is `Realm.email_catch_all_channel`, following `moderation_request_channel`. Unlike that setting, it does not prevent the channel being made public: routing just stops, as FR-042 describes.
- Mail that claims a member's address without verification is refused here too.

## R13. Fixing `X-RcptTo` separately

**Decision**: a first, separate PR makes `ZulipMessageHandler` take recipients from the envelope. It is a bug in today's gateway and worth fixing even if this feature is never merged. Its effect on legacy mail is limited, since the worker still requires a valid token, but it would let mail skip the new checks. Following the project's security policy, maintainers should decide whether to handle it privately; see `SECURITY.md`.

## R14. Rate limits

**Decision**: `RateLimitedObject` subclasses, checked in this order:

1. **Per connecting IP**, before verification: 120 per minute. Skipped for trusted relays.
2. **Per verified sender and organization**: 10 per minute, 100 per hour. Only verified mail consumes this.
3. **Per channel**, with separate allowances for verified mail (30 per minute, 300 per hour) and unverified mail (10 per minute, 60 per hour).
4. **Existing per-organization limit**, plus a cap of 200 per hour on unverified mail within it.

Steps 3 and 4 run only after the mail is otherwise acceptable, so forged or unauthorized mail cannot use up a channel's allowance. Mail over the limit gets `451` when nothing in the transaction was accepted, so that the sender's server retries. These numbers are initial values.

## R15. Mail that arrives through another server

**Decision**: two operator settings, both empty by default.

- `EMAIL_IN_TRUSTED_AUTHSERV_ID`: the name that the trusted mail system writes in `Authentication-Results`.
- `EMAIL_IN_TRUSTED_RELAYS`: IP networks from which SMTP mail with that header is believed.

Only the **topmost** `Authentication-Results` header is read, and only if its name matches. For SMTP, the peer must also be a trusted relay, since otherwise anyone could connect directly and supply the header. It is used only for its **SPF** result. DKIM is always checked by Zulip on the raw message, because a reported `dkim=pass` or `dmarc=pass` does not say whether the R2 conditions hold.

If the peer address is private and not a trusted relay, as behind some Docker or proxy setups, SPF is skipped, since its answer would be meaningless.

With polling, a `temperror` leaves the message in the mailbox for the next run, for up to 24 hours. Polling currently handles one recipient per email; with the feature on, every matching new-format address in the chosen header is evaluated.

## R16. Settings storage and API

**Decision**: a one-to-one `ChannelEmailInSettings` model, not fields on `Stream`. `Stream` rows are cached and sent to every client that can see the channel, and these must not contain the token. Rows are created when first needed; a missing row means "off", and no backfill is needed.

The web app reads and changes this state through [three endpoints](contracts/rest-api.md) when the channel settings panel opens. No event carries it. Two administrators with the panel open at once may see stale state until they reopen it; the existing generated address button behaves the same way.

**Alternative considered**: *reusing `ChannelEmailAddress`*: its rows mean "holder may post as sender", and mixing in rows that grant nothing invites mistakes.

## Decisions for maintainers to confirm

None of these blocks task generation.

1. DKIM alone counts only when the channel is in a signed `To` or `Cc` (R2). This is stricter than the spec's wording.
2. On a channel that accepts outside mail, unverified mail using a member's address is refused while other unverified mail is accepted. Someone who knows such a channel's address can therefore test whether an email address belongs to a member. FR-010 and FR-034 together require this. Rate limits slow it but do not remove it; accepting and silently dropping would, but would hide the failure from genuine senders.
3. Catch-all works only on single-organization servers, and misspelled tokens of the right length are refused (R12).
4. Activity records are kept for 90 days (R6).
5. Automatic replies and mail with an empty return path are never posted to channels (R11).
