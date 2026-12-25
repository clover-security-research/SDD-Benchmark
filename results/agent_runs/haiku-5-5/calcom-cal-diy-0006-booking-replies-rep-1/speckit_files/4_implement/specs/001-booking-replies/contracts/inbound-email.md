# Contract: Inbound Email Channels

**Feature**: 001-booking-replies | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Four HTTP endpoints accept inbound email. All are `POST` route handlers under `apps/web/app/api/booking-replies/inbound/`. Each follows the same contract: verify, normalise, persist a record, enqueue, acknowledge.

## Common behaviour

| Step | Rule |
|---|---|
| 1. Feature gate | If the `booking-replies` flag is off or `BOOKING_REPLIES_INBOUND_DOMAIN` is unset, return `404` and do nothing. Operators without an inbound domain keep today's behaviour (FR-032). |
| 2. Verify | Reject with `401` when provider authentication fails. Nothing is persisted and nothing is processed (FR-035). Compare secrets in constant time. |
| 3. Normalise | Adapter produces an `InboundEmailDto` (research.md §9). Body is plain text. |
| 4. Persist | Insert `InboundEmailRecord` with status `RECEIVED`. A unique-key conflict on `(provider, providerMessageId)` means a duplicate: return `200` and stop (FR-029). |
| 5. Enqueue | Enqueue Tasker task `bookingReplyInbound` with the record id. Do not process inline (FR-037). |
| 6. Acknowledge | Return `200` with an empty body once enqueued. Provider retries are not triggered by a `200`. |
| Logging | Log provider, record id, status and reason. Never log bodies, subjects with personal data, or headers beyond the rule keys (FR-041). |

Response codes:

| Code | Meaning |
|---|---|
| `200` | Accepted or duplicate. |
| `400` | Malformed request (unparseable form, missing required field, empty raw body). Stored as nothing. |
| `401` | Authentication failed. |
| `404` | Feature not active on this instance. |
| `413` | Body larger than the configured limit (raw MIME limit set in slice 5). |
| `500` | Persistence or enqueue failed. The provider retries, and the unique key makes the retry safe. |

## 1. Postmark

- **Path**: `POST /api/booking-replies/inbound/postmark`
- **Auth**: HTTP Basic. `Authorization: Basic base64(user:password)`. Credentials from `BOOKING_REPLIES_POSTMARK_USER` and `BOOKING_REPLIES_POSTMARK_PASSWORD`.
- **Content-Type**: `application/json`
- **Fields read**: `MessageID`, `From` or `FromFull.Email`, `ToFull[].Email` (recipients), `OriginalRecipient`, `Subject`, `TextBody`, `HtmlBody`, `Headers[]`, `Attachments[]` (count only).
- **Provider id**: `MessageID`.
- **Notes**: Postmark sends `TextBody` already split from the reply; quoted history is still stripped by our rules.

## 2. Mailgun

- **Path**: `POST /api/booking-replies/inbound/mailgun`
- **Auth**: Signature. Verify `signature` = HMAC-SHA256(`timestamp + token`) with `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`. Reject if `timestamp` is older than 15 minutes. Reject a repeated `token` within that window.
- **Content-Type**: `multipart/form-data` (form fields; attachments ignored).
- **Fields read**: `timestamp`, `token`, `signature`, `Message-Id`, `sender`, `from`, `recipient`, `subject`, `body-plain`, `stripped-text`, `body-html`, `message-headers`, `attachment-count`.
- **Provider id**: `Message-Id`.
- **Notes**: Prefer `stripped-text` when present; it is the provider's quote-stripped body and is still run through our rules.

## 3. SendGrid (Inbound Parse)

- **Path**: `POST /api/booking-replies/inbound/sendgrid/{secretPath}`
- **Auth**: Two checks, both required. (a) HTTP Basic credentials set on the Inbound Parse URL, from `BOOKING_REPLIES_SENDGRID_USER` / `_PASSWORD`. (b) `{secretPath}` equals `BOOKING_REPLIES_SENDGRID_PATH_SECRET` (high-entropy). SendGrid has no request signature, so both checks stand in for it.
- **Content-Type**: `multipart/form-data`.
- **Fields read**: `from`, `to`, `envelope` (JSON: `to`, `from`), `subject`, `text`, `html`, `headers`, `SPF`, `dkim`, `attachments`.
- **Provider id**: `Message-ID` from `headers`, falling back to SHA-256 of `headers + subject + from + to`.
- **Notes**: `envelope.to` supplies recipients when `to` is ambiguous.

## 4. Raw MIME (operator's own mail server)

- **Path**: `POST /api/booking-replies/inbound/raw`
- **Auth**: `Authorization: Bearer <BOOKING_REPLIES_RAW_INBOUND_KEY>`, constant-time compare.
- **Content-Type**: `message/rfc822` (body is the full raw message).
- **Body limit**: Reject above the limit set in slice 5 (`413`). Message bodies are never stored, but the parser must not buffer unbounded input.
- **Parsing**: `rawMime.ts`. Requires the `postal-mime` dependency, pending approval (research.md §8). If not approved, this route is not built and returns `404`.
- **Provider id**: `Message-ID` header, or SHA-256 of the raw body.
- **Auth results**: SPF/DKIM/DMARC from `Authentication-Results` header are read for the log only (FR-040).

## Migration overlap (FR-036)

All four routes accept mail whichever provider is labelled as configured. The configured provider (`BOOKING_REPLIES_PROVIDER`) controls only what the admin page shows, and the setup instructions. It does not block the other routes. This lets operators migrate without losing replies in flight.

## Admin visibility

The admin page reads the last 50 `InboundEmailRecord` rows (`select`: `id`, `provider`, `fromAddress`, `toAddresses`, `subject`, `status`, `reason`, `bookingId`, `createdAt`). It never selects bodies, because none are stored.

## Versioning

New endpoints only. No existing route changes. Changes to the normalised DTO are internal to the features slice.
