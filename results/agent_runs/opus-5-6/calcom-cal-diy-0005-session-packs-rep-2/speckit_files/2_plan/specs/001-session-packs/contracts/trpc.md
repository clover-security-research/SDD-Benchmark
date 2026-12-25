# Contract: tRPC procedures

Schemas use Zod. Responses are explicit DTOs from `packages/lib/dto/`; Prisma types are not returned. When the flag is off, every procedure returns `NOT_FOUND`, except three that ordinary pages call: `isEventTypeCovered` returns `false`, `navigation` returns "hidden", and `bookingLabel` keeps working because existing pack bookings stay valid. A resource the caller may not see also returns `NOT_FOUND`.

## Host: `viewer.sessionPacks.*` (signed in)

| Procedure | Type | Who | Notes |
|---|---|---|---|
| `list`, `get` | query | Pack owner | |
| `create`, `update` | mutation | Pack owner | Validates [SessionPack rules](../data-model.md#sessionpack) and event type visibility |
| `duplicate` | mutation | Pack owner | Other people's event types become pending |
| `archive`, `delete` | mutation | Pack owner | `delete` refuses if purchases exist |
| `paymentApps` | query | Self | Installed apps that support packs; never `credential.key` |
| `searchEventTypes` | query | Signed in | At least 2 characters, at most 20 results. Returns only id, title, duration, and host name, username and avatar |
| `listPurchases`, `getPurchase` | query | Pack owner | Paginated. Other practitioners' bookings contain only the FR-040 fields |
| `addHolder` | mutation | Pack owner | Purchase is active at once |
| `adjustSessions` | mutation | Pack owner | `delta` and a required `note` |
| `closePurchase` | mutation | Pack owner | |
| `listRequests` | query | Practitioner | Does not require a payment app |
| `decideRequest` | mutation | Practitioner | `approve`, `decline` or `withdraw` |
| `navigation` | query | Self | Whether to show "Packs": a payment app is installed, or there are requests |

## Public: `viewer.public.sessionPacks.*`

Procedures that take an email, code or link are mutations, so these values never appear in URLs.

| Procedure | Type | Proof | Notes |
|---|---|---|---|
| `isEventTypeCovered` | query | No | `{ covered }`; depends only on the event type |
| `requestEmailCode` | mutation | No | Always `{ challengeId }`, even if the email is blocked. Sends no pack information |
| `confirmEmailCode` | mutation | Code | Sets the cookie. With `embed: true`, returns the browser token instead |
| `forgetBrowser` | mutation | – | Deletes this browser's proofs |
| `forBooker` | mutation | Yes | Usable packs, first to expire first. Without proof: always `{ confirmed: false }` |
| `openLink` | mutation | Link | Creates link proof |
| `getManaged` | mutation | Link | Data for the Manage pack page |
| `addMember`, `removeMember` | mutation | Code or account, for the buyer's email | A link is not enough |
| `startCheckout` | mutation | Only if the pack has a limit | Input: pack, name, email. Amount and currency are never input |
| `checkoutStatus` | mutation | Checkout token | `pending`, `complete` or `failed`, plus the pack title; triggers settlement |
| `bookingLabel` | mutation | Yes, for title and balance | Without proof: only "Paid with pack". Includes the notice that an expired or closed pack cannot use a returned session |

### Input for `forBooker`

`{ eventTypeId, email?, purchaseUid? }`. `purchaseUid` comes from the `pack` query parameter. When the browser holds a link proof for that purchase, the response includes the person's own email so the form can be filled in without putting it in the URL.

### Limits

All public procedures use `checkRateLimitAndThrowError` per requester. Code requests and attempts also use the database limits in [research R4](../research.md#r4-proving-control-of-an-email), which apply even without Unkey. Going over a limit gives the same error for every email.
