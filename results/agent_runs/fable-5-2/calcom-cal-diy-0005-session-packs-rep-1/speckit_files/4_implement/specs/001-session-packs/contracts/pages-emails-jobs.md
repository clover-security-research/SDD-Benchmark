# Contract: pages, Booker UI, emails and jobs

## Pages (apps/web, App Router)

All return 404 while the `session-packs` flag is off. All visible strings are keys in `packages/i18n/locales/en/common.json`.

| Address | Audience | Shows | Access rule |
|---------|----------|-------|-------------|
| `/packs` | signed-in host | own packs; tab "Covering my event types" | session; nav item shown only with the flag on and ≥ 1 installed payment app |
| `/packs/new`, `/packs/[id]` | pack owner | pack form (Setup), Holders tab | owner only, else not found; permission check in `page.tsx` |
| `/{user}?tab=packs` | public | purchasable packs of that user | hidden when the user has none |
| `/{user}/packs` | public | the user's event type with slug `packs` if it exists, otherwise redirect to `?tab=packs` | — |
| `/{user}/packs/{slug}` | public | sales page: pack details, approved event types grouped by host, name + email form | not found if archived / not purchasable; "payment unavailable" if the owner removed the payment app |
| `/{user}/packs/{slug}/purchased?ref={purchaseUid}` | public | "checking payment" → "Pack purchased, check your email" or "not paid yet" | shows status only; never pack contents or links (FR-014) |
| `/packs/manage/{token}` | holder | FR-044: balance, expiry, members (add/remove), all sessions, "Book with this pack", "Get a new link" | token; uniform not-found; `noindex`, `Referrer-Policy: no-referrer` |
| `/packs/member/{token}` | member | title, balance, expiry, own sessions, "Book with this pack" | token; same protections |

Existing pages changed: public profile (tabs; skip single-event redirect when packs exist), booking success page (pack line), bookings list and details (badge), delete-account dialog (warning with count), admin flags (new flag appears automatically).

## Booker (shared component; data injected as props)

`Booker` receives an optional `sessionPacks` prop built by `BookerWebWrapper` from `apps/web/modules/session-packs/hooks/`. The Platform wrapper passes nothing, so atoms render no pack UI and import no tRPC.

```ts
sessionPacks?: {
  offered: boolean;                                   // event.hasSessionPacks
  items: SessionPackBookerPanelItemDto[];             // from bookerPanel (no email sent)
  requestCode(email: string): Promise<void>;
  verifyCode(email: string, code: string): Promise<boolean>;
}
```

Behaviour:

| State | UI |
|-------|----|
| `offered` and no item matches the typed email | generic link "Have a pack? Confirm your email" → code dialog. Identical for every email (FR-022) |
| an item's `provenEmail` equals the typed email | **Your sessions** panel: covering purchases first, earliest expiry first, no-expiry last; non-covering listed as "not valid for this event", disabled (FR-024, FR-025) |
| a covering purchase with a session left exists | pre-selected, "Use a session from this pack" ticked; can untick or choose another |
| pack selected | price badge and payment step hidden, button "Book with pack", `sessionPack.purchaseUid` added to the request (FR-026) |
| recurring event with pack selected | occurrence input capped at sessions left (FR-033) |
| `?sessionPack=` in the URL | pre-selects that purchase if it is in `items` |

Store additions (`packages/features/bookings/Booker/store.ts`): `selectedSessionPackPurchaseUid`, `sessionPackProofToken` (memory only).

## Emails (`packages/emails`)

| Email | To | When | Contains | Must not contain |
|-------|----|------|----------|------------------|
| Pack purchased | buyer | activation or manual add; link replacement uses the same template with a "new link" note | pack, sessions, expiry, Manage link | — |
| Pack running low | buyer | a booking leaves exactly 1 session | pack, 1 left, expiry, Manage link | — |
| Pack expiring | buyer | once, 7 days before expiry, if active and sessions left | pack, sessions left, expiry date, Manage link | — |
| Booking emails — booker's copy, booker is the buyer | buyer | as today | "Paid with pack" block: title, sessions left, Manage link | payment block |
| Booking emails — booker's copy, booker is a member | member | as today | title, sessions left, member link | Manage link |
| Booking emails — host, team members, guests, other attendees | them | as today | "Paid with {title}" only | balance, any pack link (FR-048, FR-054) |

Calendar entries and webhook payloads never include a pack link. User-entered text is rendered as text (FR-056).

## Jobs

| Job | Mechanism | Does | Idempotency |
|-----|-----------|------|-------------|
| Re-check checkout | tasker task `sessionPackReconcileCheckout`, scheduled at checkout start (+2 min, +10 min, +1 h, +6 h, +23 h 55 min) | asks the provider; activates if confirmed | conditional activation update |
| Send purchased / running-low email | tasker tasks | sends one email | `referenceUid` = purchase or usage id |
| Hourly maintenance | `GET /api/cron/sessionPacks` (`CRON_API_KEY`), in `vercel.json` and `cron-sessionPacks.yml` | lapse unpaid purchases after 24 h and cancel their checkouts; claim and send "Pack expiring"; sweep missed session returns; delete expired code challenges | conditional updates; claim-then-send |
