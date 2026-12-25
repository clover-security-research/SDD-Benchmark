# Contract: pages and cron endpoints

## Pages (App Router; permission and flag checks in `page.tsx`, never `layout.tsx`)

| Route | Audience | Notes |
|---|---|---|
| `/packs` | Host | List of own packs. Requires login and the flag. Shown in navigation only for users with an installed payment app. |
| `/packs/new`, `/packs/[id]` | Host | Editor with the "Valid for" picker. |
| `/packs/[id]/holders` and `/packs/holders` | Host (owner only) | Holders view with close and adjust actions. |
| `/[user]/packs/[slug]` | Public | Sales page. 404 for unknown, flag-off or archived-without-purchase-context. Archived packs show "no longer available". |
| `/[user]` | Public | Profile gains a "Packs" tab when at least one non-archived pack exists. |
| `/packs/manage/[code]` | Anyone with the code | Manage pack. Generic not-found for any invalid code. `noindex`, and `Referrer-Policy: no-referrer` so the code does not leak. |
| `/[user]/[type]?pack=<manageCode>` | Public | Booker opened from "Book with this pack". Pre-selects the pack after email proof. |

Booking success and booking pages show "Paid with <pack> · N left" for pack-paid bookings.

## Cron endpoints (protected by the existing cron API key header, like `apps/web/app/api/cron/*`)

| Route | Schedule | Behaviour |
|---|---|---|
| `/api/cron/session-packs/reconcile` | every 10 minutes | 1) Release `HELD` redemptions older than 15 minutes with no booking. 2) Promote `HELD` redemptions that have a booking. 3) Return `USED` redemptions whose booking is `CANCELLED` or `REJECTED`. 4) Log structured errors for any repair, with purchase id and booking uid. |
| `/api/cron/session-packs/expiry` | daily | Send the "Pack expiring" email for purchases in the 7-day window with sessions left and `expiringNotifiedAt IS NULL`. Optionally compute "sessions expired unused" for metrics. |

Both endpoints are idempotent and safe to run concurrently or repeatedly.
