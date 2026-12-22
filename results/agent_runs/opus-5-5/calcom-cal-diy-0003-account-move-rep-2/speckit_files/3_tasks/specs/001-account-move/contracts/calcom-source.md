# Contract: Cal.com Source → Bundle v1 Conversion

**Feature**: 001-account-move (User Story 5, FR-032). The code lives in `packages/features/account-move/services/calcom/CalcomApiClient.ts` and `CalcomBundleConverter.ts`.

## Outbound calls (consumed external interface)

All calls go through `SafeFetcher` (FR-026) with `Authorization: Bearer <apiKey>`. The base URL is `apiBaseUrl`, default `https://api.cal.com/v2`. The key is held in memory only.

| Call | Header `cal-api-version` | Used for |
|---|---|---|
| `GET {base}/me` | none | profile (`id`, `email`, `username`, `name`, `timeZone`, `weekStart`, `timeFormat`, `defaultScheduleId`, `locale`, `bio`, `avatarUrl`) |
| `GET {base}/schedules` | `2024-06-11` | schedules, availability, overrides |
| `GET {base}/event-types` | `2024-06-14` | personal event types (lengthInMinutes, slug, title, description, locations, bookingFields, limits, buffers, scheduleId…) |
| `GET {base}/bookings?take=100&skip={n}&afterStart={now-24mo}&sortStart=asc` | `2024-08-13` | bookings with all statuses. Pages until fewer than `take` items are returned. |

Responses are validated with lenient Zod schemas: unknown fields are ignored, and an item that fails validation is skipped with a warning.

## Mapping rules

| Cal.com | Bundle v1 | Notes |
|---|---|---|
| `me.id` | `manifest.oldUserId` | `manifest.source = { kind: "calcom", instanceUrl: apiBaseUrl }` |
| `me.*` | `profile.json` (allowlisted fields only) | no `advisory` block |
| schedules[].availability / overrides | `schedules.json` `availability` (`days` = weekday numbers, `date` for overrides) | weekday names → 0–6 |
| event-types[] | `event-types.json` | Only those owned by `me` (`ownerId === me.id`, no team). `lengthInMinutes` → `length`. Location objects are mapped to Cal.diy `locations` shapes where an equivalent exists; otherwise the location is dropped with a warning. |
| bookings[] | `bookings.json` | Kept only where `hosts[0].id === me.id` (organizer), as FR-005 requires. `uid` is kept. Statuses: `accepted→ACCEPTED`, `pending→PENDING`, `cancelled→CANCELLED`, `rejected→REJECTED`. `eventTypeId` = Cal.com event type ID (an old ID). `references` are left empty, because Cal.com API v2 does not expose them. |
| integrations seen in locations | `manifest.appsToReconnect` | App credentials cannot be read, so they are always listed as "reconnect" (US5) |
| — | no `apps.json`, no `webhooks.json` | |

## Error contract

| Condition | Result |
|---|---|
| A call returns non-2xx | Stop and return `{ code: "calcom_request_failed", status, excerpt }`. The excerpt is at most 1 KB, plain text, with the key and any `Authorization` value redacted. |
| Connection or timeout error, or the outbound rule refused the URL | `{ code: "calcom_unreachable", message }` |
| Over the 24-month window, or the bundle size cap reached | Conversion stops and the preview shows a `truncated` warning |

## Secrecy guarantees (tested)

- The API key does not appear in:
  - the stored blob;
  - the `AccountMoveImport` row (any column);
  - the preview or report;
  - log calls (spied);
  - error responses.
- Re-run never contacts Cal.com. It re-applies the stored converted bundle (US5-AS4).
