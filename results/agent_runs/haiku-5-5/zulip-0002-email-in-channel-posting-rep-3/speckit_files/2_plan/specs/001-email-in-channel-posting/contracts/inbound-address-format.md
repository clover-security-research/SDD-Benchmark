# Contract: Inbound Address Formats

Covers FR-001, FR-005, FR-017, FR-018, FR-036. Related: [data-model.md](../data-model.md).

## Channel address

```text
channel+<channel_id>+<token>@<gateway_host>
```

- `<channel_id>`: decimal channel ID, used for routing and readability. Not a secret.
- `<token>`: random, unguessable, unique per channel. Replaced on rotation (FR-005).
- `<gateway_host>`: the server's configured email gateway domain (`EMAIL_GATEWAY_PATTERN`).

Routing rules:

1. Parse the local part. Extract `channel_id` and `token`.
2. Resolve `token` to a `ChannelEmailAddress` row. Verify the row's `channel_id` matches the parsed ID. A mismatch is treated as an unknown address.
3. If the row is missing, the token has been rotated, or email-in is disabled for the channel, the outcome is a bounce with the matching reason in bounce-reasons.md.

## Reply address

```text
reply+<reply_token>@<gateway_host>
```

- `<reply_token>`: random per notification, resolved only through the server-side `MissedMessageEmailAddress` row (FR-018).
- The address must not contain the user, message, topic, or channel.

## Catch-all

Any address on `<gateway_host>` that matches neither pattern goes to the catch-all channel when `EMAIL_IN_CATCH_ALL_CHANNEL` is configured (FR-036). Otherwise it is bounced as unknown (FR-037).

## Multiple recipients

If the envelope or headers address more than one channel or reply address, nothing is posted. The sender receives a bounce asking for one channel per email (FR-015).

## Compatibility

The existing `EMAIL_GATEWAY_PATTERN` and `encode_email_address` format is used by today's mirror. Changing the channel form to `channel+<channel_id>+<token>@` is a visible change for channels that already share an address. Migration: existing addresses keep working until the admin rotates them; the change is announced in the changelog and the help center. This is a decision the WG must confirm (see research.md).
