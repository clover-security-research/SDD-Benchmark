# Email delivery contract

## Trusted ingress

On a configured organization gateway host, accept a submission through the existing inbound service. The receiving service supplies original envelope recipients, envelope sender, receipt time, a stable transport delivery ID and an independently established verdict for the exact author mailbox. Preserve the whole recipient list before the current SMTP handler fans out deliveries. A mailbox provider or trusted relay must establish control of that specific address, for example by authenticating the sender and enforcing ownership of its permitted From aliases. Carry its verdict as protected transport metadata over an authenticated gateway boundary available only to the configured relay. Public SMTP, IMAP and pipe producers lacking that evidence cannot assert a verified author. Neither TLS from an arbitrary peer, a matching domain, a forwarder address, nor any field in the submitted MIME can make that assertion.

Parse exactly one author from exactly one From field and match it to the attested mailbox under Zulip account lookup semantics. Match a single active account by delivery email in the organization derived from gateway configuration. A valid attestation can authorize failure feedback even when there is no active account. Multiple or absent authors, unverifiable authors and mismatched evidence suppress emailed feedback. Unrelated To, Cc, Delivered-To and Reply-To fields do not supply routing or identity.

Persist receipt and queue a versioned reference on the existing `email_mirror` queue, e.g. `{"version":2,"submission_id":123}`. Return transport success only once the submission can be durably processed or recovered. Multiple distinct envelope destinations yield one failure and zero posts. Keep legacy queue events on their established processing path. Reject attempts to use the new address families through legacy producers without evidence. Operators must be able to distinguish an upstream transport refusal (before acceptance) from an accepted submission that failed processing.

## Routing at posting time

| Envelope local part on an identified host | Resolution |
| --- | --- |
| `channel+<channel_id>+<token>` | Match a positive channel ID and opaque token for that channel and realm. Use the subject as the requested topic and apply ordinary topic normalization and empty-topic rules. |
| `reply+<reply_token>` | Resolve the notification's intended account, realm and original message. Require the same verified sender and check the live message's channel and topic. Ignore the subject. |
| Recognized legacy or reserved mailbox | Dispatch only to its designated handler. Preserve postmaster and the direct-message reply path. |
| Other, unrecognized mailbox | Select the realm's configured catch-all. Process the subject and sender through the same channel and topic authorization as a direct post. Notify the sender of successful redirection. |

Reserve channel and reply prefixes before token validation. An invalid, disabled, stale or malformed recognized route never reaches the catch-all. An ambiguous host or recipient fails. Require global and realm activation, current target channel enablement, active channel and account, and the normal channel send, topic initiation/reply and message access checks. A failed check creates zero posts. Count submissions against a configured sender address limit and count each logical delivery once across retries.

## Notification and feedback mail

For channel notifications in the new mode issue a fresh opaque Reply-To at the recipient realm's host, bound to the notification recipient and referenced message. For grouped missed messages, bind the message the existing composer uses as reply context (`missed_messages[0]["message"]` in `zerver/lib/email_notifications.py`). Preserve scheduled eligibility, batching and DM reply behavior. Header generation cannot grant posting access. A later topic rename follows the message, and deletion, loss of access or channel disablement yields a failure even for a saved token. Age alone never invalidates a new channel reply address.

For each terminal failure or successful catch-all route, queue at most one feedback notice addressed to the verified author, using the established outbound mail service. Provide the outcome, and include at most 200 characters of sender-authored text after removal of history, attachments and routing tokens. If extraction is unsafe, omit the excerpt. Include the destination only when independently visible to this account at disclosure time. Use generic wording for undisclosable targets. Suppress responses to null return paths, delivery status reports, automated bounces and automatic responses. Record suppression, send or retry disposition for authorized troubleshooting. Limit any raw-mail troubleshooting copy to seven days by default.
