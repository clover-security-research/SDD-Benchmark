# Contract: Pages, HTTP Endpoints, Webhooks and Emails

## Pages

| Route | Audience | Notes |
|---|---|---|
| `/<username>/packs/<slug>` | Public | Sales page. 404 when switched off, archived or without approved event types. Without a usable payment app it shows the pack but no purchase form. |
| `/<username>` | Public | Packs tab when there is a pack to show |
| `/session-packs` and `/new`, `/<uid>`, `/<uid>/holders`, `/approvals` | Signed in | Host pages |
| `/session-packs/checkout/<returnToken>` | Buyer | Alby invoice, and the status screen after any payment |
| `/session-packs/manage/<purchaseUid>` | Proven buyer or member | `noindex`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` |

`returnToken` is signed, identifies one purchase and shows only its status and the address used. "Book with this pack" links to `/<username>/<event-slug>?packPurchase=<purchaseUid>`.

## Opening a personal link

`GET /session-packs/open/<token>`

- Valid: set the browser cookie, record the proof with this link as its source, `303` to `/session-packs/manage/<purchaseUid>`.
- Invalid, revoked or switched off: the same "link no longer works" page with status 404.
- The token is redacted from request logs and error reports.

## Booking endpoints

`POST /api/book/event` and `POST /api/book/recurring-event` accept an optional `packPurchaseUid`; for a series it must be identical in every item. The endpoint combines it with the cookie and session into `bookingMeta.packSelection` and removes it from the booking data.

Success adds `pack: { title, sessionsLeft }`. Refusal: `400 pack_cannot_be_used`. API v2 ignores the field.

## Payment confirmation

Existing provider URLs under `/api/integrations/<app>/` are reused (see research R5). Adapter contract:

```ts
interface IPackCheckoutService {
  createCheckout(input: {
    purchaseUid: string; title: string; amount: number; currency: string;
    buyerName: string; buyerEmail: string; returnUrl: string; cancelUrl: string;
  }): Promise<{ externalId: string; accountId: string; redirectUrl: string | null; data: Prisma.InputJsonValue }>;
}

type PackPaymentConfirmation = {
  appSlug: string; externalId: string; amount: number; currency: string; accountId: string;
};
```

A handler builds a confirmation only after verifying the provider's signature with the purchase's own credential, or from its own authenticated API call.

| Outcome of `confirmPayment` | Response | Effect |
|---|---|---|
| Matches a pending purchase | 200 | Activated, "Pack purchased" sent |
| Already active or closed | 200 | None |
| Amount, currency or account differs | 200 | `PAYMENT_MISMATCH` recorded, owner sees it |
| Unknown external id | As the app responds today | None |
| Invalid signature | 4xx | None |
| Internal failure | 5xx, so that the provider retries | None |

PayPal's client return is `GET /api/integrations/paypal/pack-capture`; it captures on the server and then redirects to the status screen. Capture is safe to repeat.

## Scheduled job

`GET /api/cron/session-packs`, every 5 minutes, authenticated like other cron routes. Registered in `apps/web/vercel.json` and a GitHub workflow. It releases expired holds, reconciles sessions, sends "Pack expiring" and deletes expired codes, proofs and rate-limit rows. Each step runs even if another fails.

## Outgoing booking webhooks

`BOOKING_CREATED` gains optional `packPurchaseUid`. Links, balances and holder emails are never added.

## Emails

| Email | To | When |
|---|---|---|
| Pack purchased | Buyer | Activation, once |
| Pack running low | Buyer | A use leaves exactly 1; evaluated once per series |
| Pack expiring | Buyer | 7 days before expiry, sessions left, active; once |
| Pack link | Buyer | Owner resends or replaces it |
| Approval request | Event type owner | Pack saved; one email per pack and owner |
| Confirmation code | Requested address | Existing code email |

Booking emails show "Paid with pack" and the title to everyone. Only the copy to the person who booked also has sessions left and their own link. Seated bookings show it only on the pack user's own copy, plus the host's.
