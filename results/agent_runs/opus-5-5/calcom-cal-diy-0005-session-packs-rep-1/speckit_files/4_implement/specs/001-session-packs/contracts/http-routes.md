# Contract: Pages and HTTP routes

## Pages (Next.js App Router)

| URL | File | Access | Purpose |
|-----|------|--------|---------|
| `/packs` | `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` → `apps/web/modules/session-packs/views/packs-listing-view.tsx` | Signed in. `page.tsx` checks the session, flag and payment app; without a payment app it shows an empty state pointing to `/apps/categories/payment` (US1-2, A-17). | **Packs** area with tabs **Packs**, **Holders** and **Requests** (Requests is always shown to event type owners with pending coverage). Has a "New pack" button. |
| `/packs/new`, `/packs/[uid]` | `apps/web/app/(use-page-wrapper)/packs/[uid]/page.tsx` → `modules/session-packs/views/pack-editor-view.tsx` | Owner. Permission check is in `page.tsx`. | Create or edit form with fields per FR-002, the **Valid for** picker (search, coverage status chips) and actions: Duplicate, Archive, Delete (only shown when there are no purchases). |
| `/packs/holders/[purchaseUid]` | `apps/web/app/(use-page-wrapper)/packs/holders/[purchaseUid]/page.tsx` → `modules/session-packs/views/holder-detail-view.tsx` | Pack owner only (FR-033). | Holder detail: members, redemptions, audit, **Adjust sessions** dialog (note required), **Close purchase**. |
| `/{username}?tab=packs` | Existing `apps/web/app/(booking-page-wrapper)/[user]/page.tsx` plus `users-public-view.tsx` | Public | Adds an **Event types / Packs** tab (`HorizontalTabs`) when the flag is on and published packs exist. |
| `/{username}/packs/{slug}` | `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` → `modules/session-packs/views/pack-sales-view.tsx` | Public | Sales page: title, description, sessions, price, validity, covered event types grouped by host (FR-009), name and email form, then `startCheckout` and a redirect to the provider. Archived packs, or a flag that is off, give a 404. A pack without a payment app shows "unavailable". `slug === "embed"` forwards to the existing event-type embed (research R-10). |
| `/{username}/packs/{slug}/embed` | `.../[user]/packs/[slug]/embed/page.tsx` | Public | Embeddable sales page, following the existing embed wrappers. |
| `/packs/checkout/[purchaseUid]` | `apps/web/app/(booking-page-wrapper)/packs/checkout/[purchaseUid]/page.tsx` | Public | Result page that polls `checkoutStatus`. It shows "Payment received — check your email" when `ACTIVE`, or retry or contact guidance otherwise. It shows no buyer data. |
| `/manage-pack/{token}` | `apps/web/app/(booking-page-wrapper)/manage-pack/[token]/page.tsx` → `modules/session-packs/views/manage-pack-view.tsx` | Bearer link (FR-014) | Manage pack (FR-015–FR-018). Response headers: `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. Metadata `robots: noindex`. **Book with this pack** opens `/{owner}/{eventSlug}?packPurchase={uid}` and stores the minted `packAccessToken` in `sessionStorage` first, so the Booker pre-selects the pack without a code (US5-6). |
| `/{user}/{type}` (Booker, including embeds) | Existing | Public | Booker changes are listed below. |

### Booker UI changes (`apps/web/modules/bookings/components/BookEventForm/*`, `packages/features/bookings/Booker/*` store)

- **Generic prompt.** When `eventTypeHasPacks` is true and there is no token, show the line "Have a session pack? Verify your email to use it" with a **Verify** action. It reuses the existing `useVerifyEmail` and `VerifyCodeDialog` flow, then calls `sessionPacks.verifyEmail` and stores the token in `sessionStorage["cal.sessionPacks.token"]` (FR-020).
- **Your sessions panel.** Shown when a token exists for the email currently entered in the form. It lists purchases from `lookup`. The purchase that expires first and covers the event type is pre-selected, with **Use a session from this pack** ticked (FR-019, FR-021). Each item shows title, host, "{left} of {total} left", "valid until {date}", and upcoming sessions with links.
- **While a pack is selected.**
  - The price is hidden: `event-meta/Details.tsx` hides `Price` via a store flag.
  - The payment step is skipped.
  - The submit label becomes `book_with_pack` (FR-022).
  - The recurring occurrence input's max becomes `sessionsLeft` (FR-030).
- **Unticked.** If the box is unticked, nothing changes from today's flow (US2-3).
- **No token or other email.** If there is no token, or the email differs from the token's `sub`, the Booker behaves exactly as today (US2-8).

## API route handlers

| Method / URL | File | Auth | Behaviour |
|--------------|------|------|-----------|
| `GET /api/session-packs/checkout/return?purchase={uid}` | `apps/web/app/api/session-packs/checkout/return/route.ts` | Public, rate limited per IP | Calls `confirmPayment(uid)` (idempotent, pulls from the provider), then `302` to `/packs/checkout/{uid}`. Never trusts query parameters for amounts. |
| `GET\|POST /api/cron/session-packs-reconcile` | `apps/web/app/api/cron/session-packs-reconcile/route.ts` | `CRON_API_KEY` (header `authorization` or `?apiKey`) or `Bearer CRON_SECRET` | Runs every 10 min and does three things, in batches of 100: (a) `confirmPayment` for `AWAITING_PAYMENT` purchases less than 24 h old; (b) releases `RESERVED` redemptions with `reservedUntil < now`; (c) returns orphaned `USED` redemptions (booking cancelled or rejected and not superseded by a reschedule, or booking deleted). Returns `{ confirmed, released, returned }`. |
| `GET\|POST /api/cron/session-packs-daily` | `apps/web/app/api/cron/session-packs-daily/route.ts` | Same | Runs daily: (a) sends "Pack expiring" for `ACTIVE` purchases with `expiresAt` in (now+6d, now+7d], sessions left, and `expiryNotifiedAt IS NULL`; (b) sets `DISCARDED` on `AWAITING_PAYMENT` purchases older than 24 h. Returns counts. |
| Existing app webhooks (`paypal`, `hitpay`) | `packages/app-store/<app>/api/webhook.ts` | Existing signature checks | **Additive branch only.** If the provider reference starts with `calpack_`, call the injected `onPackPaymentEvent(purchaseUid)` hook and return 200. The existing booking path is not touched otherwise. Wiring lives in `apps/web/app/api/...` so app-store doesn't import features (architecture rule). |

### Scheduler registration

- `apps/web/vercel.json` `crons`: `{ "path": "/api/cron/session-packs-reconcile", "schedule": "*/10 * * * *" }` and `{ "path": "/api/cron/session-packs-daily", "schedule": "15 3 * * *" }`.
- `.github/workflows/cron-session-packs-reconcile.yml` and `cron-session-packs-daily.yml`, modelled on `cron-bookingReminder.yml`.

## Navigation

`apps/web/modules/shell/navigation/Navigation.tsx`: add a `packs` item (icon `package`, href `/packs`) after **Availability**. It is shown when the `session-packs` flag is on and the user has an installed payment app or pending coverage requests. The KBar entry goes in `apps/web/modules/shell/Kbar.tsx`.
