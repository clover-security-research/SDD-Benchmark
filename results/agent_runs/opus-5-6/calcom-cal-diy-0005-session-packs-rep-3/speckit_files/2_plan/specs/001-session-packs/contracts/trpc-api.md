# Contract: tRPC API

Handlers validate with Zod, call a service from its DI container and return DTOs from `packages/lib/dto/`. They contain no Prisma queries. Services throw `ErrorWithCode`.

Every procedure is refused with `NOT_FOUND` while the `session-packs` feature is off.

## `viewer.packs` — signed-in users

New files: `packages/trpc/server/routers/viewer/packs/`, `apps/web/pages/api/trpc/packs/[trpc].ts`. Add `"packs"` to `ENDPOINTS`.

| Procedure | Type | Input | Returns | Who |
|---|---|---|---|---|
| `access` | query | – | `{ showPacks, pendingApprovals }` | any user |
| `list` | query | – | packs with status and purchase counts | own packs |
| `get` | query | `packId` | pack with coverage states | owner |
| `create`, `update` | mutation | pack fields, `eventTypeIds[]` | pack | owner |
| `duplicate` | mutation | `packId` | new pack; colleagues' coverage starts as waiting | owner |
| `archive`, `unarchive` | mutation | `packId` | – | owner |
| `delete` | mutation | `packId` | `CONFLICT` if there are purchases | owner |
| `paymentApps` | query | – | the user's installed apps that support packs, with currencies | any user |
| `searchEventTypes` | query | `query` (2–100 characters) | up to 20 `{ id, title, slug, length, host: { name, username, avatarUrl } }` | any user |
| `requestApproval` | mutation | `packId`, `eventTypeId` | – | owner |
| `coverageRequests` | query | – | every pack covering the user's event types: pack owner, sessions, price, validity, state | event type owner |
| `decideCoverage` | mutation | `coverageId`, `APPROVE` \| `DECLINE` \| `WITHDRAW` | new state | **current** event type owner |
| `purchases` | query | `packId`, `cursor?` | holder, balance, expiry, status, members, payment problem | owner |
| `purchase` | query | `purchaseUid` | the above plus redemptions, adjustments and history | owner |
| `addHolder` | mutation | `packId`, `name`, `email` | purchase | owner |
| `adjustSessions` | mutation | `purchaseUid`, `delta`, `note` | new balance | owner |
| `closePurchase` | mutation | `purchaseUid` | – | owner |
| `replaceHolderLink` | mutation | `purchaseUid` | `{ sent: true }`, never the link | owner |
| `metrics` | query | `from`, `to` | FR-052 figures | instance admin |

Rules:

- Ownership is part of the database query (`WHERE ownerId = ctx.user.id`), not a later comparison. Another user's pack and a missing pack both return `NOT_FOUND`.
- `create` and `update` check every limit in the [data model](../data-model.md) again on the server. Adding a hidden or team event type is refused.
- Changing price, currency, sessions or validity notifies the owners of approved event types.
- For bookings hosted by someone else, a redemption contains only date, event type, host, client name and status. It has no booking uid, link or answers.

## `viewer.public.packs` — no account needed

New files: `packages/trpc/server/routers/publicViewer/packs/`. The existing `public` endpoint serves them.

Every call with an email address or token is a **mutation**, so that the value is not in a URL. Mutations require `Origin` to equal the web app's origin.

| Procedure | Type | Input | Returns |
|---|---|---|---|
| `isCovered` | query | `eventTypeId` | `{ covered }`; does not depend on any email |
| `startCheckout` | mutation | `username`, `slug`, `name`, `email` | `{ redirectUrl }` or `{ checkoutToken }`. No price, currency or session count is accepted |
| `checkoutStatus` | mutation | `checkoutToken` | `{ state: "PENDING" \| "DONE" \| "PROBLEM", packTitle }`; also triggers settlement |
| `requestCode` | mutation | `email`, `language` | `{ challengeId }`, the same for every address |
| `confirmCode` | mutation | `challengeId`, `code` | `{ confirmed: true }` and sets the device cookie |
| `forgetEmail` | mutation | `email` | removes this device's proofs for that address |
| `openLink` | mutation | `token` | `{ purchaseUid }` and sets the device cookie |
| `forBooking` | mutation | `eventTypeId`, `email` | `{ state: "UNCONFIRMED" }` or `{ state: "CONFIRMED", packs: [...] }` |
| `manage` | query | `purchaseUid` | the Manage pack view for this person |
| `addMember`, `removeMember` | mutation | `purchaseUid`, `name` and `email`, or `memberId` | members; holder only |
| `replaceMyLink` | mutation | `purchaseUid` | `{ sent: true }`; holder only |

Rules:

- `forBooking` returns `UNCONFIRMED` **before** any pack lookup if the device has no proof for that address. The response is the same whether or not a pack exists.
- `forBooking` lists only usable packs that cover the event type, sorted by expiry with no-expiry last. Each has title, pack owner, holder name (for a member), sessions left and total, expiry, and upcoming sessions.
- `manage` and the holder actions require proof **and** current holder or member status. A failure is always `NOT_FOUND`.
- A session's `bookingUrl` is present only when it was booked with the viewer's own email.
- For a pack with a per-email limit, `startCheckout` returns `EMAIL_CONFIRMATION_REQUIRED` until the address is confirmed on this device ([research R11](../research.md#r11-purchase-limits-must-not-reveal-who-bought-a-pack)).

### Rate limits

| Action | By requester (hashed IP) | By email or other key |
|---|---|---|
| `requestCode` | 20 per hour | 5 per hour |
| `confirmCode` | 30 per hour | 5 attempts per code, 25 per hour |
| `openLink` | 30 per hour | – |
| `forBooking`, `manage` | 120 per hour | 60 per hour |
| `startCheckout` | 20 per hour | 10 per hour |
| `checkoutStatus` | 600 per hour | 1 provider call per 3 seconds per purchase |
| `addHolder`, `requestApproval` | 50 per day per user | 5 per day per recipient |

Exceeding a limit returns `TOO_MANY_REQUESTS`.
