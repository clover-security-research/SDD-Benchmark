# Contract: Inbound email routes

All return `200 {"ok":true}` after durable enqueue, `401` on failed auth, `400` on unparseable payload, `404` when the feature is off for the instance. No body content is logged.

| Route | Auth | Payload |
|---|---|---|
| `POST /api/inbound-email/postmark` | HTTP Basic, constant-time compare to `BOOKING_REPLIES_POSTMARK_USER/PASSWORD` | Postmark inbound JSON (`From`, `ToFull`, `Subject`, `TextBody`, `HtmlBody`, `Headers`, `Attachments`, `MessageID`) |
| `POST /api/inbound-email/mailgun` | HMAC-SHA256(`timestamp`+`token`, signing key) equals `signature`; timestamp within 5 min; token not seen before | multipart form (`sender`, `recipient`, `subject`, `body-plain`, `body-html`, `message-headers`, `attachment-count`) |
| `POST /api/inbound-email/sendgrid/[secret]` | URL secret, constant-time compare to `BOOKING_REPLIES_SENDGRID_SECRET` | multipart form (`from`, `to`, `subject`, `text`, `html`, `headers`, `dkim`, `SPF`, `attachments`) |
| `POST /api/inbound-email/raw` | none; trust only if source in `BOOKING_REPLIES_RAW_TRUSTED_IPS` | raw RFC 5322 message (`message/rfc822`) |

A secret that is unset rejects every request on that route.

## Normalised DTO (Zod, `packages/features/booking-replies/lib/inboundEmail.schema.ts`)
`{ provider, messageId, from: {address,name?}, recipients: string[], subject, text?, html?, headers: Record<string,string>, inReplyTo?, references?: string[], attachmentCount, auth: { spf, dkim, dmarc, fromDomainAuthenticated: boolean, trustedSource: boolean } }`
