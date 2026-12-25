# Research: Email-In Channel Posting

Findings come from reading this repository and the source of `dkimpy` 1.1.8, `pyspf` 2.0.14 and aiosmtpd 1.4.6. Each entry gives a decision, its rationale, and the alternatives considered.

## R1. Where verification happens

**Decision**: Verify in the SMTP server's `handle_DATA`, before replying. Run DNS and cryptography through `sync_to_async(..., thread_sensitive=False)` with bounded concurrency and a 20-second overall deadline. The worker trusts the stored result. For new-style recipients, verify `envelope.original_content`.

**Rationale**:
- FR-036 requires refusal within the mail exchange, and SPF needs the connecting IP address, which only the SMTP server has.
- The current handler builds an `email.message.Message`, appends `X-Peer`, `X-MailFrom` and `X-RcptTo`, and re-serializes it. That can invalidate a DKIM signature, so it cannot be used here.
- `sync_to_async` defaults to one shared thread. A slow DNS server chosen by an attacker would otherwise stall all mail, including legacy mail.

**Alternatives**: Verifying in the worker loses the peer address and forces bounces to unverified addresses. A separate milter does not exist in the recommended setup.

## R2. Verification libraries

**Decision**: Use `dkimpy` for DKIM, `pyspf` for SPF, `authres` to parse `Authentication-Results`, and `tldextract` for organizational domains. Wrap all four in `verification.py`. Add their untyped modules to the mypy overrides in `pyproject.toml`.

Library behavior the wrapper must handle:

| Behavior | Handling |
|---|---|
| `dkimpy` returns `False` on a DNS timeout, and its resolver treats server failure as "no record" | Supply our own `dnsfunc` that records temporary failures |
| `dkimpy` honors `l=`, which leaves appended text unsigned | Reject signatures with `l=` |
| `dkimpy` accepts `rsa-sha1` | Accept only `rsa-sha256`, plus `ed25519-sha256` if PyNaCl is present |
| `dkimpy` accepts header instances that were added but not signed (except `From`) | See R4 |
| Test-mode keys (`t=y`) | Do not count as a pass |
| `pyspf` picks a module-level DNS function | Pin it to dnspython; catch both of its error types |
| `tldextract` downloads the suffix list by default | Use the bundled snapshot, no cache directory, no network |

**Rationale**: Both main libraries use dnspython, which is already a runtime dependency. They are small and established. `tldextract` is already in `uv.lock` through a development dependency.

**Alternatives**: Exact domain matching avoids the suffix list but rejects the many senders that use subdomains for bounces. OpenDKIM or Rspamd would add a service to operate.

## R3. Recognizing and accepting addresses

**Decision**: Try address types in this order: `postmaster`, new-style (only with `EMAIL_IN_ENABLED`), legacy, catch-all candidate. New tokens are 26 lowercase base32 characters (130 bits, from `secrets`). Matching is anchored, ignores letter case, and accepts `+` or `.` as separators.

At RCPT, check only syntax. Take at most one new-style or catch-all recipient per SMTP transaction, and never mix one with legacy recipients. Defer the others with `452 4.5.3`.

**Rationale**:
- Legacy tokens are 32 hexadecimal characters, and a channel named "reply" has a legacy address `reply.<32 hex>`. A different length and alphabet makes the formats impossible to confuse.
- Checking whether a target exists at RCPT would answer an unverified sender's question, contrary to FR-007.
- SMTP gives one reply to DATA for all recipients. Mixed recipients could not be refused individually, which FR-036 needs. RFC 5321 tells senders to retry recipients deferred with `452`.
- With the feature off, `channel+5+<token>` reaches legacy parsing and is refused as an unknown token, as today.

**Alternatives**: Accepting all recipients and dropping failures silently would lose mail. Separate gateway hosts would require new DNS setup from every operator.

## R4. What counts as verified

**Decision**: The email must pass every check below. Failures get a generic `550 5.7.26`; temporary DNS failures get `451 4.4.3` unless another method passes.

1. **Author.** Exactly one `From` header, checked in the raw headers and by the parser, containing exactly one address with no parse defects. The address must pass Django's validator. Domains are converted to ASCII (IDNA) form. Display names are ignored.
2. **Domain authentication.** Either:
   - **SPF** passes for the `MAIL FROM` domain. HELO is not used, and SPF is not evaluated for non-public peers or trusted relays; or
   - **DKIM** passes under R2's rules, with a signature covering every present instance of `From`, `To`, `Cc`, `Date`, `Subject` and `Message-ID`, and the whole body. `From`, `Date`, `Message-ID` and a `To` or `Cc` must be present.
3. **Alignment.** The authenticated domain shares an organizational domain with `From`. Private suffixes such as `github.io` count as public suffixes. If the domain's DMARC record asks for strict alignment (`aspf=s`, `adkim=s`), require an exact match. No DMARC record is needed.
4. **Replay.** The target address is in `To` or `Cc`; `Date` is no more than 7 days old or 1 day in the future; and none of the headers in item 2 is repeated. R6 adds the duplicate guard.

Replay failures are treated as unverified. A genuinely signed email re-sent by a third party must not cause a notice to its author.

**Trusted systems (FR-011)**: `Authentication-Results` is read only for its SPF result, only from the topmost such header, and only if its server name is in `EMAIL_IN_TRUSTED_AUTHSERV_IDS`. Over SMTP, the peer must also be in `EMAIL_IN_TRUSTED_RELAYS`. DKIM is always verified locally, because the header does not say which fields a signature covered.

**Rationale**: SPF on a relay's own address is dangerous. If a company's relay is in its SPF record, every forged email the relay forwards would pass. DKIM signs header instances from the bottom up, so a header added at the top stays unsigned while many programs display it; rejecting repeats closes that gap. Requiring a signed `Content-Type` was considered, but large providers do not sign it.

**Alternatives**: Requiring DMARC excludes domains without a policy and still needs these replay checks. ARC needs a list of trusted forwarders, and the spec directs mailing lists to legacy addresses.

## R5. Matching the author to an account

**Decision**: Query with `get_user_by_delivery_email` within the target's organization, then require equality after converting only ASCII letters to lowercase and domains to IDNA ASCII. If the query matches but the comparison fails, refuse the mail; do not treat it as external. Then require `is_user_active`, and refuse bots, mirror dummies and imported stubs. Refuse addresses of cross-realm bots and of the server's own no-reply sender.

**Rationale**: `delivery_email__iexact` compares with PostgreSQL's `UPPER`, under which the dotless `ı` can match `i`. An attacker who owns the internationalized domain `gıthub.com` could pass SPF honestly and then match `priya@github.com`. The second comparison prevents this.

**Alternatives**: `UserProfile.email` may be a generated address, depending on visibility settings, so it is unsuitable.

## R6. One row per inbound email and target

**Decision**: `InboundEmail` holds the outcome, a unique duplicate key, and, only while needed, the raw content. The queue carries just its ID. The key is a SHA-256 over target, verified author and `Message-ID`. If SPF-verified mail has no `Message-ID`, use a digest of the raw email.

The worker locks the row, confirms it is still `received`, sends the message, marks the row `posted`, and clears the raw content in one transaction. Redelivery after a crash is therefore safe.

**Rationale**:
- Email and its queue event become durable together through `queue_event_on_commit`. Current queue payloads repeat the whole email in base64, and failed payloads are written to `.errors` files, contrary to FR-045.
- Including the author in the key stops one sender from blocking another by copying a `Message-ID`.
- An earlier refusal also blocks a repeat. A person who resends gets a new `Message-ID`.
- Rows must outlive the replay window, so log retention cannot be set below 9 days.

**Alternatives**: Redis can evict keys. Upload storage adds a second system to clean up. File spools fail when the SMTP server and workers run on different hosts.

## R7. Storing settings and tokens

**Decision**: Put `email_in_enabled` and `email_in_accept_external_senders` on `Stream`, and sent to clients like other channel settings. Keep the token and the authorizing user in `ChannelInboundAddress`, available only from a dedicated endpoint.

**Rationale**: Channel objects go to everyone who can see a channel's metadata, which is broader than those who may see its address (FR-005). Columns on `Stream` avoid a join on every page load.

**Alternatives**: `ChannelEmailAddress` is unique per channel, creator and sender, and legacy code posts for any token in it without verification. Reusing it would invite a serious mistake.

## R8. Posting with the app's rules

**Decision**: Call `check_message` and `do_send_messages`, with the `Internal` client and `email_gateway=True`, which today's mirror uses to turn off indented code blocks. Call `check_message` twice: as a dry run before uploads, then inside the final transaction. Mark member posts as read by their sender.

For external mail, the sender is the Email Gateway bot. System bots bypass most channel rules, so also check the authorizing user: active, `access_stream_for_send_message`, and `check_for_can_create_topic_group_violation`.

For external and catch-all mail, rewrite wildcard and group mentions to their silent form using `MENTIONS_RE` and `USER_GROUP_MENTIONS_RE`. Then confirm from the rendering result that none remain, and refuse the mail otherwise.

**Rationale**: `check_message` covers access, topic creation, topic policy and mention limits, and saves nothing, so it suits a dry run (FR-019). `internal_send_stream_message` logs and swallows errors, so the refusal reason would be lost. Mention limits exempt small channels, so they do not satisfy the external-mail rule on their own.

**Alternatives**: Calling the HTTP API internally adds authentication without extra safety.

## R9. Reply addresses

**Decision**: Add a `ChannelReplyAddress` model. `create_missed_message_address` issues one when the message is in a channel and all three switches are on; otherwise it does what it does today. Each record stores the recipient's email address at the time and an expiry date.

To post, require a verified author equal to both the stored address and the user's current address, an unexpired record, an active user, access to the message, email-in enabled on the message's current channel, and everything in R8. Read channel and topic from the message at posting time.

**Rationale**: Notification emails already refer to the first message in the batch; that is kept. Storing the address enforces FR-024 when a user changes theirs. A separate table means the legacy path, which does not check the sender, can never accept a new token.

**Alternatives**: Extending `MissedMessageEmailAddress` risks that confusion and alters a large table. Signed, stateless tokens cannot be revoked.

## R10. Remote images

**Decision**: Post the message with a text placeholder, `(image: description)`, for each remote image. After commit, queue one event on `embed_links`. The worker fetches up to 10 images in parallel, stores valid ones as uploads, and replaces the placeholders in one update.

- **Fetching**: Allow `http` and `https` on ports 80 and 443, without credentials in the URL. Resolve the host, require every address to be public, and connect to the checked address while keeping the original name for `Host` and TLS. Follow at most 5 redirects by hand, repeating every check. Decode IPv4-mapped IPv6 before checking; reject 6to4, Teredo and NAT64. Send no cookies or `Referer`, and a fixed user agent without the server's URL.
- **Limits**: 10 MB, counted while streaming, and 10 seconds in total per image. Request no compression.
- **Validation**: Detect the type from content, require `THUMBNAIL_ACCEPT_IMAGE_TYPES`, and run `libvips_check_image`. SVG is not accepted.
- **Proxy**: Still go through `OutgoingSession`, so Smokescreen applies too. Hosts in `EMAIL_IN_ALLOWED_INTERNAL_IMAGE_HOSTS` skip the public-address check but must also be allowed in Smokescreen.
- **Update**: As `embed_links` does, lock the message and stop if its content has changed, deleting the unused uploads. Save content and rendering, claim the attachments, and send a rendering-only event. The message is not marked as edited.

**Rationale**: Smokescreen alone cannot satisfy FR-030 and FR-031: operators may disable it, and an address allowed for webhooks would become reachable by email. Checking a name and then letting the HTTP client resolve it again allows the answer to change in between; pinning prevents that. Leaving remote URLs in the message would make Zulip's image previews load them repeatedly.

**Alternatives**: Fetching before posting delays the text. Updating only `rendered_content` is lost when the message is next rendered. The high-latency queue is optional and shares `deferred_work` by default.

## R11. Body, attachments and embedded images

**Decision**: Prefer plain text, as today, using the existing quote and footer removal. Take images from the HTML version after quote removal. If the HTML body is used, place images where they occurred; if plain text is used, append them. Images found only in quoted history are dropped. Skip remote images of 1×1 pixel or smaller.

Collect attachments by disposition, filename or `Content-ID`, since embedded images may have no filename. Render images with `![description](/user_uploads/…)`, which Zulip supports for uploaded files. Before storing anything, check each file against `MAX_FILE_UPLOAD_SIZE` and the total against the organization's quota, and refuse the whole email if either fails. If posting then fails, delete the files.

Uploads must run outside the final transaction, because `upload_message_attachment` opens a durable one. Members own their files; the Email Gateway bot owns files from external and catch-all mail.

**Alternatives**: Always using HTML changes how ordinary mail looks today for no stated benefit.

## R12. Delivery notices

**Decision**: Send through `send_email` with a new template, setting `Auto-Submitted: auto-replied` and `In-Reply-To`. Claim a unique per-email key first, so mail to several channels yields one notice. All reasons that would show whether a channel exists share one message (see [contracts/smtp.md](./contracts/smtp.md)). Remove gateway addresses from the quoted subject and excerpt. Without an account, omit the organization, which also avoids the `List-Id` header that `build_email` adds.

Verified mail that is refused is accepted with `250` and answered by a notice. It is never both rejected and answered.

Automatic mail is identified by `Auto-Submitted`, `Precedence`, `List-Id`, `X-Autoreply`, `X-Autorespond`, `multipart/report` and an empty `MAIL FROM`. All of these suppress notices. Only automatic replies and delivery reports are also refused; `auto-generated` mail is accepted at channel addresses.

**Alternatives**: Rejecting verified mail over SMTP gives poorly worded bounces and exposes more to intermediaries.

## R13. Catch-all

**Decision**: Add `Realm.email_in_catch_all_channel`, following `moderation_request_channel`, including being cleared on archiving. Re-check that the channel is private and active when posting. Skip URL and image previews with `no_previews=True`.

A gateway host belongs to an organization if it is listed in `EMAIL_IN_REALM_HOSTS`, or if it is the main gateway host and the server has exactly one active organization besides the system one. Addresses that start with a reserved word, or contain a segment that looks like a token, are never routed.

**Rationale**: `EMAIL_GATEWAY_PATTERN` is shared by all organizations, so matching it to an organization's web host would send other organizations' mail to the root one. If a second organization is created, the default stops matching, which is the safe outcome.

**Alternatives**: Finding the organization from the sender's account would reveal misaddressed mail to whichever organization happened to match.

## R14. Rate limits

**Decision**: Three `RateLimitedObject` subclasses, plus the existing organization limit:

| Limit | Key | When | Reply |
|---|---|---|---|
| Unverified source | Peer IP; `/64` for IPv6 | Counted on failure; checked before verification | `450` |
| Verified sender | Author address | After verification | `450` |
| Organization (existing rules) | Realm | After verification, if the target exists | `450` |
| Notices | Recipient | Before sending | Logged only |

Trusted relays carry everyone's mail, so their limit applies only to mail that has failed verification. A temporary `450` lets the sender's server retry. For polled mail, which cannot be deferred to a sender, the message stays in the mailbox for the next poll.

**Rationale**: Unverified mail never touches the claimed sender's or the organization's allowance, as FR-042 requires.

## R15. Retention and cleanup

**Decision**: Clear raw content on every outcome except `failed`. Failed mail keeps it for `EMAIL_IN_FAILED_RAW_RETENTION_DAYS` (default 7; 0 disables). An hourly `clean_up_inbound_email` command deletes expired content, log rows older than 90 days, and reply addresses 90 days past expiry. It also re-queues rows left in `received` for over 15 minutes. `retry_inbound_email` lets an operator reprocess failures.

Mail refused by the source limit is written to `email_mirror.log` but not the database, so a flood cannot fill the table.

**Rationale**: Hourly cleanup keeps deletion close to the promised time. Reply records outlive expiry so that the sender can be told the address expired. Database backups may briefly contain raw mail; the operator guide says so.

## R16. Polled mailboxes

**Decision**: The IMAP command passes raw bytes to the same `receive.py` code. Targets come from visible `To` and `Cc` addresses. DKIM is verified locally, and SPF comes only from a trusted `Authentication-Results` header. Unverified mail is dropped and logged. Mail is left in the mailbox after temporary failures and removed once it is too old to accept. Legacy recipients follow the existing path.

**Rationale**: The connecting server is unknown after collection, so SPF cannot be evaluated directly.
