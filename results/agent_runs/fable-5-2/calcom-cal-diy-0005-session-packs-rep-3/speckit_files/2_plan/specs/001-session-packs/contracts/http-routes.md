# Contract: pages and HTTP routes

## Pages (`apps/web/app/`)

Permission and feature-switch checks are made in each `page.tsx`, never in a layout. With the switch off every page below returns the standard 404.

| Route | Access | Purpose |
|---|---|---|
| `/packs` | signed in | List of the user's packs; create. Empty state explains what is missing when the user has no pack-capable payment app |
| `/packs/[id]` | pack owner | Edit, duplicate, archive, **Valid for** picker with approval states |
| `/packs/[id]/holders` | pack owner | Holders, sessions, add manually, close, adjust, replace link |
| `/packs/requests` | signed in | Requests to include the user's event types; approve / decline / withdraw |
| `/[user]/packs/[slug]` | public | Sales page; name + email form; starts checkout |
| `/[user]?tab=packs` | public | "Packs" tab on the existing profile page, shown only when the user has a sellable pack |
| `/pack-checkout/[paymentUid]` | public (unguessable uid) | Provider checkout, then "confirming your payment…" polling `checkoutStatus` |
| `/pack/[token]` | manage token | Manage pack. `noindex, nofollow`, `Referrer-Policy: no-referrer`, not cached |

Navigation: a **Packs** item in `apps/web/modules/shell/navigation/Navigation.tsx`, shown when the switch is on and the user has a connected payment app.

All strings go through `t()` with keys added to `packages/i18n/locales/en/common.json`.

## Route handlers

### `POST /api/session-packs/email-proof`

Confirms a one-time code and remembers the email on this browser.

- Body: `{ challengeId: string, code: string }`
- `200 { ok: true, proofToken }` and `Set-Cookie: cal_pack_proof=<token>; HttpOnly; Secure; SameSite=None; Partitioned; Path=/; Max-Age=7776000`. An existing cookie token is re-used so one browser accumulates emails (max 10).
- `400 { ok: false, message: "invalid_code" }` for wrong, expired, consumed or over-attempted challenges — one message for all.
- `proofToken` in the body exists only for embedded browsers that drop the cookie; the Booker holds it in memory and sends it as `x-cal-pack-proof`. It is never written to `localStorage`.
- CSRF: JSON content type required; the action only ever *adds* a proof to the caller's own browser for an email whose code they hold.

### `POST /api/session-packs/manage/[token]/book`

"Book with this pack".

- Body (form): `eventTypeId`
- Validates the token and that the event type is covered; grants this browser a proof for the **buyer** email (`source = MANAGE_LINK`); `303` to the event type's booking page with `?pack=<purchaseUid>`.
- Unknown token ⇒ 404.

### `DELETE /api/session-packs/email-proof`

"Forget me on this browser": deletes the proofs for the cookie token and clears the cookie.

### `GET /api/cron/session-packs`

Cron, authorised with `CRON_API_KEY` like `api/cron/bookingReminder`. Every 5 minutes: settle redemptions, release stale holds, mark lapsed purchases, send **Pack expiring** emails, purge expired challenges and proofs. Idempotent; safe to run concurrently. Runs with the feature switch off too (returns must still be processed, FR-049).

### Provider webhooks (existing URLs, extended)

`/api/integrations/{paypal|hitpay|alby|btcpayserver}/webhook` keep their URLs and their behaviour for booking payments. After signature verification, an external id that matches no `Payment` is looked up in `PackPayment` and handed to `PackPurchaseService.activateFromProvider`. Details in [payment-provider.md](./payment-provider.md).

## Rate limits

| Action | Key | Type |
|---|---|---|
| `startCheckout` | IP | `core` |
| `requestEmailProof` | IP, and hashed email | `core` |
| `POST email-proof` | IP (plus the 5-attempt counter in the database) | `core` |
| `manage.*`, `/pack/[token]` | IP | `core` |
| `resendManageLink` | IP, and hashed email | `core` |
| `searchEventTypes` | user id | `common` |

`checkRateLimitAndThrowError` is a no-op when `UNKEY_ROOT_KEY` is unset. The controls that SC-004 depends on (challenge attempts, token entropy) therefore do not rely on it; the rest are flood control and need Unkey configured on any instance that turns the feature on.
