# Session Packs Interface Contracts

Names below describe proposed Next.js and tRPC interfaces. Use Zod inputs, the existing tRPC transport and standard application error codes.

## Public sales and checkout

| Interface | Input and access | Result |
| --- | --- | --- |
| Profile Packs tab and `/<username>/packs/<pack-slug>` | Public, feature enabled, definition currently saleable | Public title, description, allocation, price, validity and current event types grouped by host name and avatar. Unavailable pack URL returns 404. Omit tab when no pack is saleable. |
| `sessionPacks.startCheckout` | Public, username/slug, buyer name, normalized email, stable attempt key | Checkout redirect or pending state. Validate definition, owner app, quota and immutable terms before the provider call. Reject sold-out requests without creating a provider checkout. |
| Checkout return/status | Browser-bound opaque attempt token | Pending, completed or failed display. Successful settlement queues one purchase confirmation. Status response contains no management link or holder data without verified identity. |
| Provider callback | Signed provider payload with purchase reference | Verify merchant/account, provider resource, amount, currency and terminal status against persisted checkout. Replays return success after a matching transition. Ambiguous provider status leaves the attempt pending. |

## Verification, management and Booker

- `sessionPacks.beginEmailProof({ email, flow, nonce })` returns uniform acknowledgement. A top-level email link opens a deliberate confirmation screen. The initiating flow exchanges its bound nonce for short-lived proof scoped to the verified normalized email and feature. Allow only approved return routes or server-stored flow identifiers. Existing matching verified sessions skip the challenge.
- `/packs/m/<code>` prompts for proof. `sessionPacks.getPurchase({ code })` returns pack details, shared balance, expiry, eligible events, named members and past/upcoming sessions once buyer or current membership is established. Filter booking links through existing organizer/attendee authorization. Unknown codes and unauthorized access produce equivalent failure responses.
- `sessionPacks.lookup({ eventTypeId, email })` begins when the address is valid. It requires matching proof for private results and is rate-limited. Return active, unexpired purchases across the instance with coverage, current usability, title, owner, total and used units, available units, expiry, and upcoming times, event titles, hosts and authorized links. Management links may be returned to entitled principals only.
- `sessionPacks.addMember({ code, name, email })` and `removeMember({ code, memberId })` require verified buyer identity. Apply normalized-email uniqueness and the five-member cap in the write transaction. No invitation is sent. Members may view and spend. Booking guests receive no entitlement from attendance.
- Offer covered eligible purchases and normal checkout in **Your sessions**. Default by expiry, no expiry last, then oldest purchase. Management booking links preselect an eligible purchase using an opaque reference that is validated again on arrival. When selected, show **Book with pack**, suppress ordinary price/payment and cap recurrence to `floor(available / seatsPerOccurrence)`.
- Existing `/api/book/event` and `/api/book/recurring-event` accept optional pack selection and stable request identity. Use existing web session proof or scoped guest proof. If the selection becomes invalid, show “This pack can't be used for this booking.” Return no charge or pack-funded booking on that rejection. Successful pack responses retain the normal confirmation state and expose the accepted pack label and remaining balance to the verified client. Treat a retry as the original attempt only when identity and booking parameters match.

## Owner and host

- Owner-only definition procedures list, save, duplicate, archive and delete. Search returns public event titles and public host details by title, host name or username, including across unrelated instructors. Permission to administer a definition follows its owner ID.
- Owner-only holder procedures list purchases and read holder detail, manually issue by name/email, adjust allocation with a required note and close a purchase. Holder detail includes status, expiry, members, usage and redemption history with booking references. Use existing access checks for navigable booking links.
- Instructors see pack payment labels on their bookings and keep standard confirmation, reschedule and cancellation controls. Seat-funded records identify relevant attendees. Holders and shared balances are available through the owner or verified purchase interfaces only.

## Notifications and integrations

- Purchase confirmation is sent to the buyer with details, sessions, expiry and the management link. Booking emails substitute the **Paid with pack** block with title and remaining balance for the funded booking or seat. The attendee receives the management link. The organizer receives it only when independently entitled. Calendar descriptions omit pack details.
- Send **Pack running low** once when the available balance drops from above one to one after a committed redemption or adjustment. Send **Pack expiring** once at seven days before expiry when active and with sessions available. Skip closed and expired purchases at send time.
- Existing booking-created integration payloads add optional `sessionPackPurchaseId` for pack-funded bookings, scoped to the funded seat for seat-level notifications. Never include management codes, proof tokens, credentials, members or balances.
