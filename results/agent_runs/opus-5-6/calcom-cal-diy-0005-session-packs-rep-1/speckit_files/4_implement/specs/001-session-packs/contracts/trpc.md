# Contract: tRPC Procedures

Two routers. Each needs an entry in `ENDPOINTS` (`packages/trpc/react/shared.ts`), a page under `apps/web/pages/api/trpc/`, and registration in `viewer/_router.tsx`.

Every procedure returns `NOT_FOUND` when the switch is off. Inputs use Zod; outputs are explicit DTOs in `packages/lib/dto/`. Prices are in the smallest currency unit.

## `viewer.sessionPacks` (signed in)

| Procedure | Input | Output | Access |
|---|---|---|---|
| `navigation` | – | `{ showPacks, pendingApprovals }` | Self |
| `list` | – | Packs with sales URL, status, purchase count | Own |
| `get` | `packUid` | Pack with coverage | Own |
| `paymentApps` | – | Installed apps able to confirm payment, with currencies | Self |
| `searchEventTypes` | `query` (2+ characters), `cursor` | `{ eventTypeId, title, length, host: { name, username, avatarUrl } }[]`, 20 per page | Visible event types only |
| `create`, `update` | Pack fields, `eventTypeIds` | Pack | Own |
| `duplicate`, `archive`, `unarchive`, `delete` | `packUid` | – | Own; `delete` returns `CONFLICT` with purchases |
| `holders` | `packUid?`, `cursor` | Purchases with buyer, members, balance, expiry, status, flags | Own |
| `purchase` | `purchaseUid` | Sessions and history | Own |
| `addHolder` | `packUid`, `name`, `email` | Purchase | Own |
| `adjust` | `purchaseUid`, `change`, `note` | Balance | Own |
| `returnSession` | `purchaseUid`, `redemptionId`, `note` | Balance | Own |
| `close` | `purchaseUid` | – | Own |
| `resendLink`, `replaceLink` | `purchaseUid` | – (never the link) | Own; emails the buyer |
| `approvals.list` | – | Requests and approvals: pack title, owner, sessions, price, status | Own event types |
| `approvals.decide` | `coverageIds[]`, `decision` | – | Own event types |
| `metrics` | `from`, `to` | FR-047 figures | Instance admin |

- "Own" is part of the database query (`ownerId = user.id`), so another host gets `NOT_FOUND`.
- `eventTypeIds` not already covered are checked for visibility again on save. Already covered ones may be hidden.
- `update` that removes an event type while active purchases exist needs `confirmRemoval: true`; otherwise it returns `PRECONDITION_FAILED` with the count.
- `purchase` includes a booking uid only if `BookingAccessService` grants the owner access. It never includes answers or notes.
- `approvals.decide` is all or nothing.

## `viewer.sessionPacksPublic` (no account needed)

| Procedure | Input | Output |
|---|---|---|
| `startCheckout` | `packUid`, `name`, `email` | `{ redirectUrl }`, or `{ emailConfirmationRequired: true }` when a purchase limit applies and the email is unproven |
| `purchaseStatus` | `returnToken` | `{ status, email }` – no link, no purchase uid |
| `requestCode` | `email` | `{ sent: true }`, always |
| `verifyCode` | `email`, `code` | `{ confirmed, isBrowserUnknown }`; the second is true when the browser did not keep the cookie set by `requestCode` |
| `lookup` (mutation) | `eventTypeId`, `email` | `{ confirmed: false }`, or `{ confirmed: true, packs }` |
| `preselect` | `eventTypeId`, `purchaseUid` | `{ name, email }` of the proven holder, or null |
| `manage` | `purchaseUid` | Pack, balance, members, sessions, covered event types, `role` |
| `addMember`, `removeMember` | `purchaseUid`, … | Members – buyer only |

- `lookup` answers `{ confirmed: false }` for any unproven email without querying purchases, so neither content nor timing reveals a pack.
- `lookup.packs[]`: `purchaseUid`, `title`, `ownerName`, `sessionsTotal`, `sessionsLeft`, `expiresAt`, `upcoming[]`; sorted by expiry, no expiry last.
- `upcoming[]` and `manage.sessions[]`: `startTime`, `eventTypeTitle`, `hostName`, `bookerName`, plus `bookingUid` **only** when the viewer booked it.
- `manage` needs a proven email that is the buyer or a current member; otherwise `NOT_FOUND`.
- `addMember` errors: limit reached, already added, is the buyer.
- Mutations reject requests whose `Origin` is not the web app's.

## Rate limits

| Action | Per requester | Per email |
|---|---|---|
| `requestCode` | 10 per hour | 10 per hour |
| `verifyCode` | 30 per hour | 30 per hour, plus 5 per code |
| `lookup`, `preselect`, `manage` | 60 per minute | 60 per minute where given |
| Opening a link | 30 per minute | – |
| `startCheckout` | 10 per hour | 10 per hour |

Exceeding a limit returns `TOO_MANY_REQUESTS`, the same for every email. In the Booker this affects only the pack panel; booking normally still works.

## Public event data

The Booker's event query gains `hasPackCoverage: boolean`: switch on and at least one approved coverage. It is the same for every visitor and decides whether "Have a pack? Confirm your email" is shown.
