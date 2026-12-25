# Contract: tRPC (`viewer.bookingReplies`)

Router: `packages/trpc/server/routers/viewer/bookingReplies/_router.tsx`. Errors thrown as `ErrorWithCode` in services (converted by middleware).

| Procedure | Auth | Input | Output |
|---|---|---|---|
| `listMessages` | public, access proven by `{ bookingUid, seatReferenceUid? }` or host session (same rule as the booking page) | `{ bookingUid, seatReferenceUid? }` | `{ messages: BookingMessageViewDto[], participantsLine: ParticipantsLineDto }` (names already redacted per R-11) |
| `postMessage` | host session only | `{ bookingUid, text (1..10000) }` | `{ message: BookingMessageViewDto }`; relays per FR-015 |
| `updateHostSetting` | authed | `{ enabled: boolean }` | `{ enabled }` (writes `User.metadata`) |
| `admin.getStatus` | instance admin | none | `{ provider, inboundDomain, enabled, instructions, endpoints }` |
| `admin.listInboundEmails` | instance admin | `{ limit ≤ 50 }` | `InboundEmailLogDto[]` (no bodies, no `rawPayload`) |

Event-type switch is saved via the existing event-type update mutation (`metadata.bookingReplies`).

`BookingMessageViewDto`: `{ id, createdAt, senderLabel, senderRole, body, truncated, droppedAttachments, commandOutcome?, fromOutside: boolean }`; `senderEmail` is included only for the host and only for outside addresses ("from sam@…") or when attendees are not hidden.
