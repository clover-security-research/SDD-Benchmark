# Contract: Move Bundle Format v1

**Feature**: `001-account-move` | **Decisions**: [../research.md](../research.md) (D1, D2, D7) | **Spec**: FR-010 to FR-013

## Container

- One file, `*.calmove`.
- gzip (`node:zlib`) over UTF-8 newline-delimited JSON (NDJSON).
- Line 1 is the manifest. Every later line is one record.
- Written and read as streams. The file is never held fully in memory.
- Maximum size: `ACCOUNT_MOVE_MAX_BYTES` (default 200 MB, FR-015). The reader counts bytes while streaming and aborts when the limit is passed.

## Line 1: manifest

```json
{
  "kind": "manifest",
  "formatVersion": 1,
  "sourceInstance": "cal.example.org",
  "exportedAt": "2026-12-24T10:00:00Z",
  "sourceUserId": 42,
  "sourceUserUuid": "0b6f0c0e-0000-4000-8000-000000000000",
  "counts": {
    "profile": 1,
    "schedule": 2,
    "eventType": 18,
    "app": 3,
    "booking": 240,
    "webhook": 1
  },
  "credentialScheme": "aes-256-gcm/hkdf-sha256/v1"
}
```

| Field | Rule |
|---|---|
| `formatVersion` | Integer. Only `1` is accepted in v1. Any other value is refused with a clear message (FR-013). |
| `sourceInstance` | Host of the source instance. Used in `sourceAccountKey` (D8). |
| `counts` | Per-kind counts, checked by the reader. A mismatch is a warning, not a refusal. |
| `credentialScheme` | Names the cipher used for `credential.payload` (D7). Unknown value means credentials are skipped with a warning. |

`sourceUserUuid` is informational only. It is not used for matching.

## Later lines: records

Each record has `kind` and `id` (the source ID, FR-011). The shape of each `kind`:

| `kind` | Required fields | Notes |
|---|---|---|
| `profile` | `id`, `email`, `username`, `name`, `timeZone`, `locale`, `settings`, `avatarUrl?` | `settings` is the stored profile settings object, copied as is (FR-004). `email` is used only on `SIGNUP` and `ADMIN`. `isAdmin` and `locked` appear only in a bundle from the source's admin export, and are used only on `ADMIN` (FR-029, FR-033, FR-037). No password, 2FA or backup-code fields (FR-003). |
| `schedule` | `id`, `name`, `timeZone`, `availability[]` (`days`, `startTime`, `endTime`, `date?`) | Carries `travelSchedules[]` and `outOfOffice[]` (FR-010) on the default schedule only, because both belong to the user. |
| `eventType` | `id`, `slug`, `title`, `length`, `locations[]`, `bookingFields[]`, `limits`, `appSettings`, `translations[]` (`field`, `sourceLocale`, `targetLocale`, `translatedText`), `scheduleId?`, `hostUserIds[]` | Matched by slug only inside the same source account (D8). |
| `app` | `slug`, `enabled`, `credential`, `selectedCalendars[]`, `destinationCalendar?` | `credential.payload` is the encrypted blob (see below). |
| `booking` | `uid`, `status`, `startTime`, `endTime`, `title`, `responses`, `eventTypeId?`, `attendees[]`, `references[]`, `recurringEventId?` | `uid` is kept (D9). Event-type link may be absent (spec edge case). |
| `destinationCalendar` | `integration`, `externalId` | Added in v1 as a new `kind` (allowed by the compatibility rules below). The user's default calendar for new bookings. `primaryEmail` is optional. |
| `webhook` | `id`, `subscriberUrl`, `triggers[]`, `active`, `eventTypeId?`, `payloadTemplate?` | Imported with `active: false` (FR-023). `secret` is included only in encrypted form. |

### Credential payload

`app.credential.payload` (when present):

```json
{
  "alg": "aes-256-gcm",
  "iv": "base64",
  "tag": "base64",
  "ciphertext": "base64"
}
```

- Key: `HKDF-SHA256(ikm = move code, salt = exportId, info = "account-move/credentials/v1", length = 32)` (D7).
- The move code is the export token (D3).
- The plaintext is the JSON `Credential.key` value.
- On import the target decrypts with the move code, then re-encrypts with its own `CALENDSO_ENCRYPTION_KEY` (FR-020).
- Without the move code the payload is left as is. The app is reported as needing reconnect.

## Compatibility rules

- A newer minor version may only add optional fields and new `kind` values. The v1 reader skips unknown `kind` values with a warning.
- A breaking change needs `formatVersion: 2`. The v1 reader keeps refusing it (FR-013).
- Changing a field name or meaning is a breaking change and is not allowed within `formatVersion: 1` (repo API rule `api-no-breaking-changes`).

## Things that must never appear in a bundle

- Account password hash, 2FA secret, backup codes (FR-003).
- Plaintext credential keys (FR-020).
- Cal.com API keys (FR-041).
- Other users' bookings, event types, answers or attendee data beyond what is attached to the exporter's own bookings (FR-002).
- Session tokens, API keys, OAuth client secrets.
