# Contract: Internal Queue Events

These are internal contracts between processes. They must stay
backward-compatible during a rolling deploy, because events queued by the old
code may be processed by the new code.

## `email_mirror` queue (producer: `email_server` / IMAP `email_mirror` command; consumer: `MirrorWorker`)

```json
{
  "rcpt_to": "channel+42+0123…@zulip.example.com",
  "msg_base64": "<base64 RFC 5322 message>",
  "mail_from": "bounce@acme.example",          // NEW, optional; "" for null return path; absent = unknown
  "sender_authentication": {                   // NEW, optional; absent or null = not checked by email_server
    "dmarc": "pass",                           // pass | fail | none | temperror | permerror
    "header_from": "acme.example"
  }
}
```

Rules:
- `sender_authentication` is written **only** by `email_server` after its own DKIM/SPF/DMARC check. The worker never derives it from message headers. Header-based results come only from `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` (see [inbound-email-addresses.md](./inbound-email-addresses.md)).
- Events without the new keys (queued before the upgrade) are processed as unauthenticated. Error replies are suppressed when `mail_from` is unknown.

## `deferred_work` queue — new event type

```json
{
  "type": "email_mirror_fetch_remote_images",
  "message_id": 12345,
  "realm_id": 2,
  "urls": ["https://cdn.public.example/logo.png"],      // ≤ EMAIL_IN_MAX_REMOTE_IMAGES (10), http/https only
  "expected_content_sha256": "<hex digest of Message.content as posted>"
}
```

Handler rules:
- Return without doing anything if the message no longer exists, the realm's `email_in_remote_images_enabled` is off, no outbound proxy is configured, or `sha256(message.content)` differs from `expected_content_sha256` (the message was edited).
- Fetch each URL with `OutgoingSession(role="email_mirror_remote_image", timeout=10)`, `allow_redirects=False`, streaming with a cap equal to the realm's upload size limit, `Content-Type: image/*` only, 10 s total budget for the whole event. Refuse IP-literal hosts in non-global ranges and single-label hosts before sending anything.
- Upload fetched images with `upload_message_attachment` as the message's sender. Replace the matching `[alt](url)` links and apply the change with `do_update_message` (acting user = message sender), so attachment claiming and events work as for any edit.
- Failures leave the link in place and are logged at `info`. No retries.
