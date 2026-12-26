# Research: Email-In Channel Posting

Decisions behind [plan.md](plan.md). Nobody was available to answer questions, so each choice was made here and is open to review. The ones most worth a reviewer's time are R1, R2, R3 and R9.

## Findings in the existing code

| Finding | Consequence |
| --- | --- |
| `ZulipMessageHandler` lets aiosmtpd parse the message, add `X-Peer`, `X-MailFrom` and `X-RcptTo`, and re-serialize it | DKIM must be checked on the original bytes (`envelope.original_content`), so the handler needs its own `handle_DATA` path |
| `validate_to_address` runs at `RCPT TO`, before the message exists, and its errors can include a channel name | New addresses cannot use it: refusals would differ by cause (FR-035) and precede verification |
| `ZulipEmailForwardUserError` refusals are only logged ("TODO: notify sender") | Notices and recorded outcomes are new work |
| `_internal_prep_message` swallows `JsonableError` and returns `None` | New posts call `check_message` directly, so that refusals are visible |
| `access_stream_for_send_message` and `check_for_can_create_topic_group_violation` exempt cross-realm bots | Posting as the Email Gateway bot bypasses channel rules, so external mail needs an explicit check of the user who allowed it (FR-018) |
| `upload_message_attachment` uses `transaction.atomic(durable=True)` and checks neither the per-file limit nor the quota | Uploads must happen outside the posting transaction, and both limits must be checked first |
| `QueueProcessingWorker` writes failed events to `*.errors` files and adds events to Sentry breadcrumbs | Raw mail would escape the 7-day limit (FR-042) unless redacted |
| `MAX_CONSUME_SECONDS` is not enforced for threaded workers, used on small servers | Structural limits on mail are needed as well as the timeout |
| `ImageInlineProcessor` renders `![alt](/user_uploads/...)` but not external images | Embedded images can appear in position once uploaded |
| `MissedMessageEmailAddress` cascades when its message is deleted | Replies to deleted messages find no address and are refused |

## R1. How is a sender verified?

**Decision**: Require a DKIM signature that Zulip itself verifies on the original bytes, aligned with the `From` domain under DMARC rules. All of these must hold:

- Exactly one `From` header with exactly one plain address. `From`, `To`, `Cc`, `Subject`, `Date`, `Message-ID`, `Content-Type` and `MIME-Version` each occur at most once, since DKIM covers only the last copy of a repeated header.
- The signature uses `rsa-sha256` (at least 1024 bits) or `ed25519-sha256`, has no `l=` tag, and its key is not in testing mode (`t=y`).
- `From`, `Subject` and `Date` are signed.
- The `d=` domain equals the `From` domain or shares its organizational domain. A published `adkim=s` policy demands an exact match. Private public-suffix entries such as `github.io` count as suffixes.
- `Date` is within the last 5 days and not more than 1 hour ahead.
- The mail is bound to this recipient (R2).

At most 5 signatures are tried per message. A DNS timeout or SERVFAIL gives `temporary_failure`, never `verified`.

**Rationale**: DKIM works identically for direct delivery and polling, needs no trust in headers, and cannot be satisfied just by sharing an email provider. SPF alone can: large providers send for many customers from the same addresses.

**Alternatives considered**:
- *Full DMARC (DKIM or SPF)*: more senders pass, but SPF-only mail is weaker on shared providers and unavailable when polling. Cost of not doing this: domains without their own DKIM signature cannot use email-in, including Microsoft 365 tenants that never enabled it for their domain. This must be documented (FR-043).
- *Trusting `Authentication-Results` for everything*: relies on the operator's upstream removing forgeries, and does not say which headers were signed.
- *ARC for mailing lists*: requires choosing trusted intermediaries. The spec already sends those cases to generated addresses.

## R2. How is replay prevented?

**Problem**: DKIM proves who wrote a message, not where they sent it. Anyone holding a genuine email from Priya could redeliver it to a channel address, and it would verify. That breaks SC-004.

**Decision**: The target address must appear in `To` or `Cc`, and additionally either:

1. that header is covered by the DKIM signature; or
2. the connection that delivered the mail passes SPF, with an envelope sender domain aligned to `From`.

The second case exists because Microsoft 365 commonly omits `To` and `Cc` from its signature. When polling there is no connection to check, so the SPF result is read from the topmost `Authentication-Results` header, and only if its server name is listed in `EMAIL_IN_TRUSTED_AUTHSERV_IDS` (default: empty).

Together with the 5-day window and duplicate detection (R7), a captured message cannot be posted again or elsewhere.

**Costs**: Mail sent with the channel in `Bcc`, or through a forwarding alias, is refused. Residual risk: case 2 trusts the sender's provider to stop one customer from sending with another's envelope domain.

**Alternatives considered**: always requiring a signed `To` (would exclude many Microsoft 365 users); ignoring replay (fails SC-004).

## R3. Where does each check run?

**Decision**: Verify during the SMTP `DATA` command, before replying. Authorize and post in the queue worker.

- Only a refusal at `DATA` returns the error to the delivering server without generating new mail (FR-033).
- At `RCPT TO`, any syntactically valid gateway address is accepted once the feature is on, so probing reveals nothing.
- SMTP gives one reply for all recipients, but legacy addresses must still accept unverified mail. Recipients of a different class from the first are answered with `452 4.5.3`, which makes the sending server deliver them separately.
- DNS and signature work runs in a bounded thread pool with a 20-second total limit. Timeout gives `451`.
- Permissions and channel state are checked in the worker at posting time, as the spec requires.

**Alternatives considered**: verifying in the worker (mail would already have been accepted, so unverified mail could only be dropped silently or bounced to a forged address); a milter or separate mail server (new infrastructure for every self-hoster).

## R4. Libraries

**Decision**: Add `dkimpy`, `pyspf` and `publicsuffixlist`; use the existing `dnspython` for lookups. DMARC alignment is a small function in Zulip.

- `dkimpy` accepts a custom DNS function, which separates "no key" from "lookup failed", and offline tests can supply keys. It honours `l=` and accepts `rsa-sha1`, so Zulip must reject both itself.
- `publicsuffixlist` bundles its data and has no required dependencies. `tldextract` is already locked for development but fetches its list over the network by default.
- `pyspf` 2.0.14 dates from 2020. SPF is stable and its use is limited to R2 case 2. If reviewers object to it, dropping case 2 is a contained change that excludes affected Microsoft 365 senders.
- `authheaders` bundles DMARC evaluation but does not expose the signed-header details R1 and R2 need.

Licences and maintenance should be confirmed when the dependencies are added.

## R5. Address formats

**Decision**: `channel+<channel_id>+<token>` and `reply+<token>`, with `.` also accepted as the separator. New tokens are 16 random bytes in lowercase base32: 26 characters, 128 bits, unaffected by case changes.

**Rationale**: Existing tokens are 32 hex characters and a generated address may begin with any channel name, including "channel" or "reply". The different length makes the formats unambiguous. Short tokens also keep polling addresses (`username+channel+...`) under the 64-character limit for local parts.

A local part whose first component is `channel`, `reply`, or an `mm` token, or that contains any generated-address token, is never collected as misaddressed. Existing formats are parsed first, by exact token shape, so generated addresses for channels with those names still work. New address parsing matches the whole address.

## R6. Data storage

**Decision**: New tables `ChannelEmailSettings` and `InboundEmailRecord`; one new column on `MissedMessageEmailAddress`; one new foreign key on `Realm`. See [data-model.md](data-model.md).

- `ChannelEmailAddress` is not reused. Its rows mean "post as this fixed sender" without verification, and mixing the two would risk applying the weaker rule.
- The reply address table is reused because a reply address is the same thing with stricter rules. The flag on each row records which rules apply (FR-024).
- When the feature is turned off, new-format addresses are refused. They never fall back to the older, unverified behaviour.

## R7. Exactly one outcome, and posting once

**Decision**: The receiver writes one `InboundEmailRecord` per recipient before replying `250`, then queues the work; if queueing fails it replies `451`. The worker locks the record, posts and stores the outcome in one transaction.

- The duplicate key is a SHA-256 over the target, `From`, `Date`, signed `Message-ID` and body hash. Unverified mail gets no key, so an attacker cannot reserve a key and block the real message.
- A redelivery gets its own record with outcome `duplicate`.
- A deferral for rate limiting is recorded as `rate_limited`; the retry updates that same record.
- An hourly job marks records still pending after 24 hours as refused with `processing_error`, and sends the notice. A worker that later picks one up does nothing.

## R8. Queues and timing

**Decision**: Process new mail on the existing `email_mirror` queue. Move mail with remote images, or more than 5 MB of files, to a new `email_in_slow` queue, whose worker repeats all checks before fetching.

**Rationale**: Twenty images at 10 seconds each could hold up all incoming mail for minutes. The slow worker fetches 5 at a time within a 60-second total. Structural limits apply before any parsing: 32 MB per message (today's limit), 200 MIME parts, nesting depth 20, and 1 MB of HTML. The message limit is announced by the mail server, so a sender over it hears from their own provider.

**Alternatives considered**: the `deferred_work` queue (would delay urgent jobs there, and wait behind exports); placeholders filled in after posting (extra edits and notifications). Cost: one more worker process on larger servers.

## R9. Remote images

**Decision**: Fetch with `OutgoingSession(role="email_images")`, always through the configured outgoing proxy. If the proxy is disabled, fetch nothing.

- Smokescreen resolves the name and connects to the address it checked, for each redirect too, so changing DNS answers do not help an attacker. Its source at Zulip's pinned version refuses private, loopback, link-local, carrier-grade NAT and IPv4-embedding IPv6 addresses, and the host's own.
- Two cloud metadata services use addresses outside those ranges: `192.0.0.192` (Oracle) and `168.63.129.16` (Azure). The Puppet template will deny `192.0.0.0/24` and `168.63.129.16/32` by default. Allow rules take precedence over deny rules, so the operator exceptions in FR-028 still work.
- The address is not also checked in Python. That check would race with DNS and would override operator exceptions.
- `trust_env=False` stops `requests` from sending `.netrc` credentials. Each image uses a fresh session without cookies or a referrer, and `Accept-Encoding: identity`.
- Only `http` and `https`, no credentials in the URL, 3 redirects, 10 MB, and 10 seconds enforced by a timer that closes the connection.
- The bytes must decode through `libvips_check_image` as a type in `THUMBNAIL_ACCEPT_IMAGE_TYPES`. The declared type is ignored, and SVG is excluded.
- Images declared as 1x1 or smaller are tracking pixels: they are skipped without a request or a note.

**Limit**: an operator who replaces Smokescreen with another proxy is responsible for equivalent blocking. The documentation must say so.

## R10. Body and files

**Decision**: Reuse `extract_body`, the quote and footer removal, and `is_forwarded`. Prefer plain text as today, but use HTML when it still contains images after quotes are removed. A `ZulipMarkdownConverter` subclass maps each image to its uploaded copy or to a note.

Files are uploaded only after a full `check_message` pass using placeholders. If the final check then fails, the uploads are deleted.

## R11. External mail

**Decision**: Post as the Email Gateway bot, starting with `**From:** <verified address>`; the display name is omitted because it is unverified. Every `@**` and `@*` becomes its silent form after all other conversion. If rendering still reports any mention, the mail is refused.

When the user who allowed external senders is deactivated, or is found unable to post, the permission is cleared and audited. Regaining access later does not restore it, matching "until another authorized user allows it again".

## R12. Misaddressed mail

**Decision**: Collect only when the server hosts exactly one active organization besides the internal one. `EMAIL_GATEWAY_PATTERN` is server-wide, so on any other server an unrecognized address cannot identify an organization. The setting is hidden there.

**Consequence**: User Story 7 will not be available on Zulip Cloud, where the design partners are. Supporting it would need gateway addresses per organization.

The channel must be private when chosen and when used. A member is shown by silent mention, not email address, so hidden addresses stay hidden.

## R13. Refusals and notices

**Decision**: One generic reason covers an unknown channel, wrong token, disabled email-in, archived channel and any channel the sender cannot see. A specific reason is given only when the sender can currently see the channel and email-in is on. Details are in [contracts/smtp.md](contracts/smtp.md).

Notices use `send_email` with a new template and `Auto-Submitted: auto-replied`. The outcome and the decision to send commit together, which limits each record to one notice.

## R14. Automated mail

| Mail | To a channel address | To a reply address |
| --- | --- | --- |
| `Auto-Submitted: auto-generated`, or bulk/list headers | Posted, no notice if refused | Dropped |
| `Auto-Submitted: auto-replied` | Dropped | Dropped |
| Delivery report, or empty envelope sender | Dropped | Dropped |

## R15. Rate limits

**Decision**: New `RateLimitedObject` subclasses, checked in this order: delivering IP address (IPv6 by /64) for unverified mail, 30 per minute and 300 per hour; verified sender, 20 per minute and 200 per hour; then the existing organization limit, only for mail that would otherwise be accepted. All answer `451`, so the sender retries. When polling, the message stays in the mailbox for the next run.

## R16. Availability and interface

**Decision**: `EMAIL_IN_ENABLED = False` plus `EMAIL_IN_REALMS: list[str] | None = None`, a list of subdomains where `None` means all. Channel settings are fetched when the panel opens, like today's generated address. They are not in `/register` or events, whose audience is wider than those who may see the address (FR-007).

**Cost**: a second administrator with the panel open does not see changes until reopening it.

## R17. Retention

**Decision**: Raw mail is written to `EMAIL_IN_RAW_MAIL_DIR` on the worker host (directory mode 0700, files 0600) for `EMAIL_IN_RAW_MAIL_RETENTION_DAYS = 7`; 0 writes nothing. Processing records are kept for 90 days, because the spec sets no period and they contain email addresses. This must exceed the 5-day window in R1 for duplicate detection to work.
