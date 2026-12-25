# Quickstart: Validating Account Move

How to prove the feature works end to end once it is implemented. Interfaces are in [contracts/](./contracts/), tables in [data-model.md](./data-model.md).

## Prerequisites

- Local development setup as in `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database).
- Two instances to move between. The simplest is two checkouts with **separate databases** and ports:
  - instance **A** ("old"): `http://localhost:3000`
  - instance **B** ("new"): `http://localhost:3001`, with a **different** `CALENDSO_ENCRYPTION_KEY` (this exercises the connection re-wrapping in research R5).
- A mail catcher (the dev setup's default) to read emails.

## Setup (each instance)

```bash
yarn workspace @calcom/prisma db-migrate     # applies the account-move tables and seeds the flag (off)
yarn prisma generate
yarn dev                                     # web app
yarn workspace @calcom/web dev:cron          # in a second terminal: runs the task queue every 5 s
```

Turn the feature on: sign in as an instance admin → *Settings → Admin* → feature flags (`/settings/admin/flags`) → enable `account-move`. With the flag off, every URL below must answer "not found" (check this once: the two settings pages, the sign-up import page and any `/api/account-move/...` path).

Optional: `ACCOUNT_MOVE_MAX_BUNDLE_MB=5` in `.env` makes the size-limit scenarios quick to run.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
TZ=UTC yarn vitest run apps/web/app/api/account-move apps/web/app/api/auth/signup
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/account-move   # needs the test database
```

Expected: all green. The integration suite contains the cross-account tests listed under "Security scenarios".

## Scenario 1 — Export (User Story 1)

1. On A, sign in as `pro` (password `pro`). Connect at least one calendar app, create two event types and a few bookings (one cancelled, one recurring).
2. *Settings → My account → Move account* → *Create export*, enter the password.
3. Expected: status "preparing", then within a minute *Download bundle*, *Copy bundle link*, the move key, the expiry (7 days) and "used 0 times". An "export ready" email arrives and contains neither the link nor the key.
4. Open the bundle link in a private window: the ZIP downloads without signing in; the page now shows "used 1 time".
5. Unzip: seven JSON files. `profile.json` has no password, two-factor, role or identity fields. `apps.json` shows app names and calendars, and a `sealed` block that is not readable.
6. *Create export* again: the first link now returns the same "not found" as `…/bundle/anything`.
7. *Delete export*: the link returns "not found".

## Scenario 2 — Import into my account (User Story 2)

1. On B, sign up a regular user and sign in.
2. *Settings → My account → Import* → paste A's bundle link and the move key.
3. Expected: a preview with created/updated/skipped per section and no changes to the account yet. If B's account has an event type with a slug from the bundle, it is listed under "will be overwritten".
4. Confirm. Expected: the report shows the seven steps in order (profile, schedules, event types, apps, bookings, images, webhooks) with counts.
5. Check on B: event types, availability and bookings match A; the calendar app is connected with the same selected and destination calendars (it works only if B uses the same app registration as A); webhooks exist and are **disabled**; the profile photo is served from B (`/api/avatar/…`).
6. Check nothing was sent: the mail catcher has no attendee emails; the connected calendar has no new events.
7. Open `http://localhost:3001/booking/<uid>` for a uid from A: the same booking opens.
8. Press *Re-run* on the report: counts show updated/skipped only; no duplicates anywhere.
9. Cancel one imported booking on B, re-run the same import: that booking stays cancelled and is reported as skipped.
10. Repeat steps 2–4 without the move key on a fresh account: everything except apps is imported and the report lists the apps to reconnect.

## Scenario 3 — Sign up by import (User Story 3)

1. On B, signed out, open the sign-up page → *Moving from another Cal.diy or Cal.com? Bring your account.*
2. Upload the bundle, choose a password.
3. With the `email-verification` flag **on**: the account exists but the report page says the import is waiting for email confirmation. Follow the link in the confirmation email → you land on *Bookings* and the import runs.
4. With the flag **off**: the import starts at once.
5. Try again with the same bundle: the response is the normal "already exists" sign-up answer and nothing changes.
6. Set `NEXT_PUBLIC_DISABLE_SIGNUP=true`, restart: the option is gone and the routes refuse.

## Scenario 4 — Admin import (User Story 4)

1. Prepare three bundles from A; edit two by hand (unzip, edit `profile.json`, zip): one with `adminImportHints.instanceAdmin: true`, one with `locked: true`; make the third use the email of an existing B account.
2. On B as an instance admin: *Settings → Admin → Users → Import accounts*, add all three.
3. Expected preview: email and username per bundle; the admin and locked requests are highlighted with unchecked approval boxes; the third is marked "email already exists".
4. Confirm **without** ticking approvals: two accounts are created as regular, unlocked users; each receives "Set your password"; neither can sign in before using it; the third is reported as skipped and the existing account is unchanged.
5. Repeat with a fresh pair and tick the approvals: role and lock are applied, and *Account moves* shows who approved them.
6. As a regular user, open the admin import and *Account moves* URLs directly: access is refused.

## Scenario 5 — Import from Cal.com (User Story 5)

Instance A's own API v2 (or a Cal.com account) can act as the source.

1. On B: *Import → From Cal.com*, paste an API key and, for a local source, its address.
2. Expected: the same preview and report as for a bundle; no apps connected; the report lists apps to reconnect.
3. Search B's database and logs for the key: no match. Press *Re-run*: the key is asked for again.
4. Use a wrong key: nothing changes and the message says what failed.

## Scenario 6 — Reports and re-runs (User Story 6)

1. Start an import from a link that returns an HTML page (for example A's sign-in page URL).
2. As the user: the report shows the HTTP status and "a web page was returned instead of a bundle…", and no page content.
3. As an admin, *Settings → Admin → Account moves* → the same import: additionally the first 1 KB of the response as plain text (view source: it is escaped). The source column shows the link without its secret part.
4. As a different regular user, open the report URL: not found.

## Security scenarios (spec SC-009)

Each of these has an automated test; run them by hand once before the beta.

| # | Do this | Expected |
|---|---|---|
| S1 | In `profile.json` add `"role": "ADMIN"`, `"locked": false`, `"emailVerified": "2020-01-01"`, `"twoFactorEnabled": false`; import into a regular account and sign up with it | Role, lock, email, confirmation state, password and sign-in methods unchanged; unknown keys reported |
| S2 | Put the `uid` of another B user's booking into `bookings.json` | That booking is untouched; report counts one skipped booking with no detail |
| S3 | Same with another user's seat `referenceUid`, and with another user's `recurringEventId` | Skipped; cancelling the importer's bookings never affects the other user's |
| S4 | Add `"teamId"`, `"userId"`, `"parentId"`, `"hosts"` to an event type | Ignored; the event type belongs to the importer only |
| S5 | Open the bundle without the move key | No connection secret is readable; import without the key connects no app |
| S6 | Paste a link to `http://169.254.169.254/…`, and a public URL that redirects to it | Refused in every mode |
| S7 | Signed out, paste a link to a private address (for example `http://10.0.0.5/…`) | Refused; allowed only after an admin adds that exact host as a trusted source |
| S8 | Signed in on a self-hosted instance, paste a private-network bundle link | Works (same reach as webhooks) |
| S9 | A link that redirects 6 times; a link whose response is larger than the limit; a ZIP that inflates beyond the limit; a ZIP with an entry named `../x.json` | Each rejected with its own reason; nothing applied |
| S10 | Set the profile photo address to a non-image, a 20 MB file, an SVG, a private address (anonymous import) | Skipped with a warning; `avatarUrl` stays empty; nothing points at the old instance |
| S11 | Import a webhook pointing at a metadata address | Not created; other webhooks created disabled |
| S12 | Start two imports for the same account at once | The second is refused until the first finishes |
| S13 | As a non-admin, call any `accountMove.admin*` procedure; as user X call `importGet` / `importRerun` with user Y's import id | `UNAUTHORIZED` / not found |
| S14 | Add a booking reference of type `daily_video` naming another meeting's room | No reference is created; the video link is kept; warning in the report |
| S15 | Seal a forged connection for a payment app with your own move key | Listed as "reconnect"; no credential created |

## Timing checks (SC-001, SC-002)

Seed an account with 50 event types and 2,000 bookings (extend `packages/prisma/seed` locally or use the integration fixture `largeAccount`). Export should be ready in under a minute; the whole export → import in under 10 minutes. Per-step timings are in the report and in the logs under the `[account-move]` prefix.
