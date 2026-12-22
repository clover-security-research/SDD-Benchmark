# Contract: Normalised `InboundEmail` DTO and processing pipeline

**Covers**: FR-005–FR-015, FR-025–FR-033 · **Research**: R3, R5–R12, R17

Every provider adapter outputs exactly this shape (zod schema `ZInboundEmail` in `packages/features/booking-replies/inbound/types.ts`). It is stored in `BookingReplyPendingPayload.payload` while the email is queued.

```ts
type InboundEmail = {
  provider: "postmark" | "mailgun" | "sendgrid" | "mta";
  providerMessageId: string | null;      // provider id, else Message-ID header
  messageIdHeader: string | null;
  inReplyTo: string[];                   // In-Reply-To + References, angle-bracket ids
  from: { email: string; name: string | null };   // email trimmed + lower-cased
  to: string[];                          // lower-cased addresses
  cc: string[];
  subject: string;                       // decoded, ≤ 998 chars
  text: string;                          // extracted new text only (R8), ≤ 10,000 chars
  truncated: boolean;
  attachmentCount: number;
  automatic: { isAutomatic: boolean; reason: string | null };   // R9
  senderAuth: {
    verdict: "pass" | "fail" | "none";
    method: "dmarc" | "dkim" | "spf" | null;
    detail: string | null;               // e.g. "dkim=pass header.d=example.org"
  };
  receivedAt: string;                    // ISO
};
```

**Invariants**
- `senderAuth` comes only from provider-added fields or the trusted topmost `Authentication-Results` (R5). Headers that arrive inside the message never produce `pass`.
- `text` is plain text. HTML has already been converted, and no markup survives.
- The raw MIME is never kept after normalisation.

## Processing pipeline (`BookingReplyInboundProcessor.process(inboundEmailId, attempt)`)

```
load pending payload ──(missing)──► log FAILED/payload_missing
        │
        ▼
match booking (R6) ──(none)──► IGNORED/unmatched (no notice)
        │           └─(unknown token)──► IGNORED/unknown_token + FR-033 notice (throttled)
        ▼
booking exists? ──(deleted)──► FAILED/booking_deleted (no notice)
        │
        ▼
Booking Replies active for booking? ──(no)──► IGNORED/disabled + FR-033 notice (throttled)
        │
        ▼
classify sender (R7) → force OUTSIDE if matchMethod ≠ TOKEN
        │
        ▼
empty text? ──► IGNORED/empty
        │
        ▼
parse command (first word, case-insensitive)  ── near-miss keyword? → message + notice(misspelt_command)
        │
        ▼
upsert BookingReplyMessage (unique inboundEmailId)
        │
        ├── command permitted for senderKind? ─no─► treat as message; notice(not_permitted) if recognised
        │        │yes
        │        ├── pre-checks (ended / cancelled / rejected / already confirmed / disabled / reason required / multi-seat)
        │        │        └─fail─► REFUSED + notice(<reason>)
        │        ├── senderAuth = pass ─► run handler (R12) ─► DONE | REFUSED(…_failed)
        │        └── otherwise ─► link email to address on file ─► AWAITING_LINK
        │
        └── message (or refused/not-permitted command) ─► resolve recipients (R16) ─► reserve relay slot (R10)
                                                     ├─ slot ─► deliveries + send relay per recipient ─► RELAYED
                                                     └─ none ─► CAPPED
        ▼
log PROCESSED; delete pending payload
```

## Permission matrix (FR-011)

| `senderKind` (match = TOKEN) | message | CANCEL | CONFIRM / DECLINE |
|---|---|---|---|
| `HOST` | ✓ (audience per R16) | ✓ host cancellation, whole booking | ✓ |
| `ATTENDEE`, `GUEST` (non-seated) | ✓ | ✓ attendee cancellation, whole booking | ✗ → message + notice `host_only` |
| `SEAT_ATTENDEE` | ✓ | ✓ own seat only. ✗ if multiple seats match → notice `multiple_seats` | ✗ → message + notice `host_only` |
| `TEAM_MEMBER` | ✓ | ✗ → message + notice `not_permitted` | ✗ → message + notice `host_only` |
| `OUTSIDE` / any no-token match | ✓ host only | ✗ message, no notice | ✗ message, no notice |

## Retry semantics (FR-032)

- Each step is idempotent (R10). On the final attempt (attempt 4), an uncaught error writes `FAILED` with the error code, deletes the pending payload and rethrows.
- A handler error that is a business refusal (`ErrorWithCode` 4xx from cancel/confirm) is **not** retried. It becomes `REFUSED`.
