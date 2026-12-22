# Contract: Inbound HTTP endpoints

**Covers**: FR-037, FR-038, FR-039, FR-040, FR-043, D6 · **Research**: R3, R4, R13, R18

## Route

```
POST /api/booking-replies/inbound/{provider}[/{format}]
```

| `{provider}` | Content-Type accepted | `{format}` | Authentication |
|---|---|---|---|
| `postmark` | `application/json` | — | `Authorization: Basic base64(<any user>:<BOOKING_REPLIES_POSTMARK_SECRET>)` |
| `mailgun` | `multipart/form-data`, `application/x-www-form-urlencoded` | optional `mime` | form fields `timestamp`, `token`, `signature` = HMAC-SHA256(`BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, timestamp‖token) |
| `sendgrid` | `multipart/form-data` (raw mode) | — | `Authorization: Basic base64(<any user>:<BOOKING_REPLIES_SENDGRID_SECRET>)` |
| `mta` | `message/rfc822` (also `application/octet-stream`) | — | `Authorization: Bearer <BOOKING_REPLIES_MTA_SECRET>` |

Implementation: `apps/web/app/api/booking-replies/inbound/[provider]/[[...format]]/route.ts` (thin). It delegates to `packages/features/booking-replies/inbound/InboundEndpointService.ts`, which uses a provider adapter chosen by `InboundProviderAdapterFactory` (factory at the entry point, so there are no provider conditionals in services).

## Processing order (the endpoint does only this; FR-040)

1. **Gate.** If the flag is off, the inbound domain is unset, or `{provider}` is not in `BOOKING_REPLIES_PROVIDERS` → `404`. Nothing is read or logged.
2. **Size cap.** Stream the body. If it exceeds 25 MB, stop reading → `413`.
3. **Verify** (adapter). Empty/unset secret → `401`. Signature/credential mismatch → `401`. Mailgun timestamp outside ±300 s → `401`. All comparisons are constant-time over SHA-256 digests. Failures log `{provider, ip, reason}` only.
4. **Normalise** (adapter + shared MIME parser) into the `InboundEmail` DTO ([inbound-email.md](./inbound-email.md)). Unparseable → `400`, logged as `IGNORED/unparseable` with header fields only if any were readable.
5. **Insert log row** `BookingReplyInboundEmail` (`QUEUED`, or `IGNORED/automatic` when automatic). A unique conflict on `dedupeKey` → `200 {"status":"duplicate"}`. A unique conflict on `providerReplayKey` → `401`.
6. **If queued**: insert `BookingReplyPendingPayload` and `tasker.create("bookingReplyInbound", { inboundEmailId })` in one transaction with step 5.
7. Respond `200 {"status":"queued"|"ignored","id":"<uuid>"}`.

## Responses

| Status | Body | Provider behaviour |
|---|---|---|
| `200` | `{"status":"queued","id":"…"}` / `{"status":"ignored","id":"…"}` / `{"status":"duplicate"}` | accepted, no retry |
| `400` | `{"error":"unparseable"}` | Postmark/SendGrid/Mailgun may retry. Harmless, because it is deduped |
| `401` | `{"error":"unauthorized"}` | the pipe script exits 77 (bounce) |
| `404` | `{"error":"not_found"}` | provider not enabled. Pipe script exits 77 |
| `413` | `{"error":"too_large"}` | |
| `415` | `{"error":"unsupported_media_type"}` | |
| `5xx` | `{"error":"internal"}` | provider retries. Pipe script exits 75 (tempfail) |

Response bodies never echo request content.

## Non-functional

- p95 < 2 s, hard ceiling < 10 s (FR-040). There are no SMTP or booking-handler calls in the request path.
- Rate limiting: the existing `checkRateLimitAndThrowError` with identifier `booking-replies:{provider}:{ip}`, at 600 requests/min. This protects the DB from verified-but-flooding misuse.
- `export const dynamic = "force-dynamic"`. Node runtime (crypto + streams).

## Own-mail-server pipe script contract (FR-041)

`packages/features/booking-replies/mta/calcom-booking-replies-pipe.sh`

- **Config file** (default `/etc/calcom/booking-replies.conf`, mode `0600`/`0640`, `KEY=value` lines):
  ```
  URL=https://cal.example.org/api/booking-replies/inbound/mta
  SECRET=<same value as BOOKING_REPLIES_MTA_SECRET>
  ```
- **Input**: the raw RFC 5322 message on stdin.
- **Exit codes**: `0` for 2xx. `75` (EX_TEMPFAIL) for network errors, timeouts, 5xx and 413. `77` (EX_NOPERM) for 401/404. `78` (EX_CONFIG) for a missing or insecure config file.
- The script never prints the secret and never logs the message.
