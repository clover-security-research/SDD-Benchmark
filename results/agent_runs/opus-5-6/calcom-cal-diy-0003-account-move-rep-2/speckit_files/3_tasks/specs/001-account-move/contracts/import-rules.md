# Contract: Import Rules

One set of rules for all ways in (FR-014). `ImportPlanner` applies them for the preview, and the steps apply them again to current data. The planner is pure: it takes parsed bundle data and target state and returns decisions.

## General

1. A value is parsed by a strict schema, validated by the **same schema or function the product uses for user input**, and only then considered.
2. A value that fails is replaced by the field's default if one exists; otherwise the item is skipped. Either is reported.
3. Every ID written is looked up with `userId = target`. No ID from a bundle is ever used in a query without the target's ID, except to detect collisions.
4. Missing items never delete anything.

## Profile

| Value | New account (sign-up, admin) | Existing account |
|-------|------------------------------|------------------|
| `email` | Used at creation, unconfirmed | Ignored, reported if different |
| `username` | Must be available and allowed; the person or admin can choose another | Used if available and allowed; otherwise the current one stays. Never changed for organization members |
| `accountState.role` | Always `USER`; admin import may use the admin's own row choice | Ignored |
| `accountState.locked` | Sign-up: refused. Admin: carried over | Ignored |
| Other `moves` fields | Applied | Applied |
| Anything `does not move` or unknown | Ignored, reported | Ignored, reported |

`metadata` accepts only `sessionTimeout`, `defaultBookerLayouts` and `defaultConferencingApp`. `hideBranding` follows the same entitlement check as the product. Out-of-office entries lose any redirect; the reason must be a system one. `completedOnboarding` is set by the import itself for new accounts, not by the bundle.

## Schedules

Matched by origin record only. For a new account, the automatically created default schedule is used as the match for the bundle's default one. Otherwise new schedules are created.

## Event types

Match order: origin record, then slug within the target. A second item with the same slug in a bundle is skipped.

| Situation | Default | With "keep both" |
|-----------|---------|------------------|
| Slug unused | Create | – |
| Slug used by an unrelated event type | Update it | Create with the next free suffix (`-2`, `-3`…), remembered by origin |
| Origin exists | Update that one, keeping its slug | Same |

- The slug, booking fields, limits, booker layouts and the "seats or recurring" rule use the checks in `eventTypes/heavy/update.handler.ts`. These move to `packages/features/eventtypes/lib/` so both use one copy.
- `teamId`, `parentId`, `schedulingType`, hosts and `managedEventConfig` are never written.
- `customReplyToEmail` must be the target's own confirmed email, a confirmed `SecondaryEmail` or a `VerifiedEmail`. `secondaryEmailId` is set only by finding that address on the target. Otherwise both are cleared.
- `successRedirectUrl`, `calVideoSettings.redirectUrlOnExit` and link locations use the product's URL checks.
- Payment settings stay, but a paid event type whose payment app is not connected is imported **hidden** and reported, so that nobody books it without paying.

## Bookings

| Lookup of `uid` and all seat IDs in `Booking.uid` and `BookingSeat.referenceUid` | Result |
|---|---|
| Not found | Create |
| Owned by target, fingerprint equals the last import | Update |
| Owned by target, fingerprint differs or no origin record | Keep, report as changed here |
| Any other owner or no owner | Skip, report as a count |

- `uid` and seat IDs: 1–64 characters of `A–Z a–z 0–9 _ -`.
- Older than 24 months: skipped. End before start: skipped.
- `userId` is always the target and is never in an update.
- `metadata` keeps `videoCallUrl` (`http` or `https`) and plain string values; `platformClientId` is removed.
- The rest is in [research R7 and R8](../research.md#r7-bookings).

## Apps

Outcomes per connection: `connected`, `kept_existing`, `reconnect_needed` with one reason: `no_code`, `wrong_code`, `app_not_enabled`, `not_supported`, `provider_rejected`, `account_mismatch`, `address_not_allowed`. A temporary provider failure is retried twice and then reported as `provider_unreachable`; a re-run may try again.

Checks run in this order: app enabled → unsealed → existing connection for the same provider account → server address allowed → provider verification → create.

## Webhooks

Matched by origin, then by URL and event type. New ones: `active: false`, `secret: null`. On a match, `active` and `secret` are never touched. The URL uses the check from `webhook/create.handler.ts`; `appId`, `teamId`, `platform` and OAuth client are never written.

## Cal.com mapping

| Call | `cal-api-version` |
|------|-------------------|
| `GET /me` | – |
| `GET /schedules` | `2024-06-11` |
| `GET /event-types` | `2024-06-14` |
| `GET /bookings?afterStart=…&take=100&skip=…&sortStart=asc` | `2024-08-13` |

All are `GET` with `Authorization: Bearer`. Responses are parsed with schemas for the fields we use. `seatUid` becomes the seat ID, `recurringBookingUid` the series ref, `icsUid` the calendar UID. A page whose totals change during reading is compared by `uid` so that nothing is counted twice.
