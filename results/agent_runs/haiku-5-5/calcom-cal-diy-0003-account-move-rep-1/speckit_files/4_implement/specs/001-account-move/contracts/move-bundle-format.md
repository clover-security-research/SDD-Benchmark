# Contract: Move Bundle Format (version 1)

**Scope**: The file that one instance writes and another reads. This is an external interface between instances, so changes need a new format version. Schemas are Zod, in `packages/features/account-move/bundle/schemas/`.

## Container

- A zip archive (`fflate` reader/writer, research §1).
- Maximum size 200 MB by default, set by `ACCOUNT_MOVE_MAX_BUNDLE_BYTES`.
- Entries allowed: the seven JSON files below, plus `images/<sha256>.<ext>` for embedded images, but only when the image was included. No other paths.
- Path traversal (`..`, absolute paths, symlinks) is rejected before extraction.
- Every JSON file must be valid UTF-8 JSON and must match its schema. Unknown top-level keys are rejected, so a bundle cannot smuggle fields.

## Files

| File | Required | Contents |
|------|----------|----------|
| `manifest.json` | yes | `formatVersion: 1`, `sourceInstance` (host), `exportedAt` (ISO 8601), `exportedByUserId`, `itemCounts` per file, `contentSha256` per file |
| `profile.json` | yes | Profile fields without secrets. Image fields hold the source URL (`avatarUrl`, `bannerUrl`) |
| `schedules.json` | yes | `schedules[]`, each with `availability[]`, `dateOverrides[]`, `travelSchedules[]`, `outOfOffice[]` |
| `event-types.json` | yes | `eventTypes[]` with locations, booking fields, limits, metadata (including per-app settings), `images[]`, `translations[]` |
| `apps.json` | yes | `apps[]` with `type`, `appId`, `wrappedKey` (encrypted with the bundle key, research §3), `selectedCalendars[]`, `destinationCalendar` |
| `bookings.json` | yes | `bookings[]` from the last 24 months and all upcoming, including unconfirmed, recurring and cancelled, with `attendees[]`, `responses` (booking field answers), `references[]` (external calendar references), `uid`, `eventTypeSourceId` |
| `webhooks.json` | yes | `webhooks[]` with `subscriberUrl`, `triggers[]`, `payloadTemplate`. No delivery history |

An empty array is valid. A missing file is not.

## Manifest

```json
{
  "formatVersion": 1,
  "sourceInstance": "old.example.com",
  "exportedAt": "2027-03-01T10:00:00Z",
  "exportedByUserId": 42,
  "itemCounts": { "profile": 1, "schedules": 2, "eventTypes": 5, "apps": 3, "bookings": 120, "webhooks": 1 },
  "contentSha256": { "profile.json": "…", "bookings.json": "…" }
}
```

- `contentSha256` lets a re-run detect an unchanged file, which allows skipping a completed step (data-model, AccountImportAttempt).
- The manifest must not contain a token, a password hash, a bundle key or a link.

## Forbidden content (FR-002, FR-008, FR-043)

A bundle must never contain: password or password hash, two-factor secret, backup codes, API keys, OAuth clients or their secrets, webhook delivery history, another user's bookings, event types or booking answers, or any unencrypted `Credential.key` value.

Export tests assert each of these (SC-005).

## Validation behaviour

- Any failure stops the import at the preview stage. Nothing is written (FR-010).
- The error returned names the file and the rule: `{ code: "BUNDLE_INVALID", file, reason }`.
- A bundle with `formatVersion` other than `1` returns `{ code: "BUNDLE_VERSION_UNSUPPORTED", found }`.

## Compatibility

- Adding an optional field to a file is allowed within version 1 only if older importers can ignore it. Their Zod schemas are strict, so an added field is a new version.
- The Cal.com importer (US5) produces the same version-1 structure. Fields Cal.com does not expose are left out, not guessed.
