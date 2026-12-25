# Contract: Email proof and pack lookup (public tRPC, rate limited)

## `packs.requestProof` (mutation)
Input: `{ email }`. Output: always `{ sent: true }`, same latency class whether or not the email has packs. A code is mailed only when an eligible purchase exists.
Limits: per IP and per email hash.

## `packs.verifyProof` (mutation)
Input: `{ email, code }`. Output: `{ token, expiresAt }` or a generic `InvalidCode`. Max 5 attempts per code, then it is invalidated.
Token: HMAC-signed `{ emailHash, exp }`, 30 days, kept on the device.

## `packs.lookup` (query)
Input: `{ email, eventTypeId, token? }`.
- Without a valid token, or for an email without packs: `{ packs: [], proofRequired: <same value for all emails> }`. The response shape and timing are identical in both cases (SC-005).
- With a valid token: for each eligible purchase, `{ purchaseUid, packTitle, hostName, sessionsTotal, sessionsUsed, expiresAt, coversEventType, upcoming: [{ start, eventTypeTitle, hostName, bookingUid }] }`. Covering packs first, soonest expiry first, no-expiry last.
- `proofRequired` is a constant `true` for emails with no valid token. The UI then offers "Check for a pack" with the code step. It is shown the same way for every email address.
Never returns the manage code.

Limits: rate limited per IP and per email hash.
