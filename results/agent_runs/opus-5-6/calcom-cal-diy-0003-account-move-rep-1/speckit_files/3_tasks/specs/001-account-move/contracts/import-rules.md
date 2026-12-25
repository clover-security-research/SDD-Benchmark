# Contract: Import Rules

These rules apply to every way in and every run. The way in changes only what the "Differences" table lists. Each rule needs at least one test with an altered bundle (SC-006).

## Differences between ways in

| | My account | Sign up | Admin | Cal.com |
|---|---|---|---|---|
| Target account | Signed-in user | New account | New account per bundle | Signed-in user |
| Email | Kept | From the bundle, not editable | From the bundle, not editable | Kept |
| Existing email | n/a | Refused, ask to sign in | Skipped with a reason | n/a |
| Email confirmation | Kept | Trusted download, otherwise normal confirmation | Trusted download, otherwise the password email | Kept |
| Admin role | Ignored | Ignored | Only if approved for that person | Ignored |
| Locked | Ignored | Ignored | Applied when the account is created | Ignored |
| Username taken | Current one kept, warning | Must choose another | Suggestion, editable in the preview | Current one kept, warning |
| Outbound policy | `signed-in` | `visitor` | `signed-in` | `signed-in` |

## General

1. The target account comes from `AccountImport.targetUserId`, which only the server sets. No request or bundle field can influence it.
2. The whole bundle is validated before `AWAITING_CONFIRMATION`, and again from the stored copy at the start of each run. The SHA-256 must be the previewed one.
3. A failed document or item schema rejects the bundle. A valid item that breaks a rule of this instance is skipped or corrected, with a warning in the preview.
4. Values use the same Zod schemas and checks as the app's own forms. Where a check exists only inside a tRPC handler, move it to a shared function and call it from both.
5. Every read and write of a target item includes the target's `userId`.
6. Nothing is deleted because it is missing from the bundle.

## Profile

| Rule | Detail |
|---|---|
| P1 | Only `settings` fields classified as `movable` are read. Other keys are dropped by the schema |
| P2 | `claims` are read in one function, `resolveAccountClaims(import, claims)`. No other code uses them |
| P3 | Role `ADMIN` needs `wayIn = ADMIN`, the claim in the bundle, `roleApprovedById` for that import, and an approver who is still an instance admin when the account is created |
| P4 | Role, lock and confirmation are written only when the account is created. A re-run never writes them |
| P5 | Username: `slugify`, then the same availability, reserved and premium checks as sign-up |
| P6 | Secondary emails are not created. The report lists them so that the user can add and confirm them |
| P7 | The avatar is downloaded with the import's outbound policy, at most 5 MB and 24 megapixels, and re-encoded to PNG. SVG is refused. On failure the account keeps its current picture |

## Schedules

| Rule | Detail |
|---|---|
| S1 | Time zones must pass `timeZoneSchema`, and start must be before end |
| S2 | Out-of-office entries are created without `toUserId` |

## Apps

| Rule | Detail |
|---|---|
| A1 | The app must be enabled here, have a portability class, and its `type` must match this instance's metadata |
| A2 | `oauth` apps need an equal `registration` hash. Otherwise the connection is not stored and is marked "Needs reconnecting" |
| A3 | `instance-account` apps (Stripe) need proof with the bundle's own token (R10). Without it they are not stored |
| A4 | URLs in `key` must pass the outbound policy |
| A5 | An existing connection from the same origin is updated. Otherwise a new one is created and existing ones are untouched |
| A6 | Billing fields, channels and sync tokens in the bundle are ignored |
| A7 | A failed check sets `invalid: true`, which the app already shows as a reconnect notice |

## Event types

| Rule | Detail |
|---|---|
| E1 | Match by origin first, then by slug |
| E2 | A slug match without an origin is named in the preview. The default is to update it. "Keep both" takes the first free suffix from `-2`. The origin row remembers the choice |
| E3 | `teamId`, `parentId`, `profileId`, `hosts` and team settings are never set. Event types here that belong to a team or have a parent are not matched |
| E4 | `scheduleRef`, `credentialRef` and calendars resolve only within this import |
| E5 | `customReplyToEmail` is kept only if it is the target's confirmed primary or secondary email |
| E6 | `successRedirectUrl`, location links and other URLs pass the app's own link rules, which allow only `http` and `https` |
| E7 | Seats, recurrence, limits, booker layouts and booking fields must be consistent, as in `update.handler.ts` |
| E8 | A private link that already exists here for another event type is skipped with a neutral message |

## Bookings

| Rule | Detail |
|---|---|
| B1 | A uid that exists here with another `userId`, or that equals another account's seat uid, is skipped: "This booking could not be imported because its identifier is already in use." |
| B2 | A seat uid that equals another account's seat or booking uid: the whole booking is skipped with the same message |
| B3 | `recurringEventId` used by another account is replaced by one new value for the whole series |
| B4 | `fromReschedule` is kept only if that booking is in the bundle and belongs to the target after this import |
| B5 | A `daily_video` reference with a room used by another account's booking is dropped, together with its meeting URL |
| B6 | `credentialRef` resolves only within this import. Without a match the reference is kept without a connection, and the booking is listed as not linked to its calendar |
| B7 | A booking that changed here since the last import is kept and listed (R11) |
| B8 | `userId` is the target. `reassignById` is empty |
| B9 | No email, SMS, webhook, reminder, audit entry or calendar event results from the import (R15) |
| B10 | Two concurrent imports with the same uid: `skipDuplicates`, then read back the owner and apply B1 |

B1 to B5 are checked in one query per group of 100 bookings, not one per booking, and run inside the step's transaction.

## Webhooks

| Rule | Detail |
|---|---|
| W1 | `subscriberUrl` passes `validateUrlForSSRFSync`, as in `create.handler.ts` |
| W2 | Created with `active: false` and no secret |
| W3 | An update never changes `active` or `secret` |
| W4 | An existing webhook with the same address that did not come from an import is left as it is, and the item is skipped |

## Report messages

Reports contain codes and parameters, translated in the browser. Parameters are limited to names, slugs, dates and app names from the user's own bundle. A message about an identifier in use never says who uses it.
