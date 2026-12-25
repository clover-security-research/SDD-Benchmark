# Session Packs interface contracts

Proposed tRPC procedures use strict Zod inputs, opaque references and ISO UTC times. Derive seller and actor server-side. Reject unknown fields, invalid integers and unsupported app/currency pairs. Use cursor pagination for search, history and Holders. Return generic unavailable responses for inaccessible objects. Private responses use no-store and exclude credentials, provider payloads and verification secrets.

## Seller and public sale

- Authenticated packs.searchEvents(query, cursor?) searches public titles, usernames and host names instance-wide. Return event id, title, host name, username and avatar. No ownership filter.
- packs.create(terms, eventIds), update(id, terms, eventIds), duplicate(id, newSlug), archive(id) and delete(id) enforce owner scope and [model constraints](../data-model.md). Duplicate terms and coverage only. Reject deletion if any purchase exists. Invalidate profile and offer caches on changes.
- Public profile Packs tab and /<username>/packs/<pack-slug> expose available terms and coverage grouped by host. checkout(offerRef, buyerName, email, requestId) returns checkout URL and opaque status token. status(token) reports pending, failed or successful payment only. Show success after activation. Never infer payment from return parameters.
- Provider adapter starts checkout with server snapshots and seller destination, queries or cancels by stable key and authenticates callbacks. Require settled status and exact purchase, account, amount, currency and transaction binding. Acknowledge identical retries without new effects. Reject mismatches without fulfillment. Convert units only at provider boundaries.
- Seller-only packs.issue(offerId, name, email, requestId) activates offline under the same cap. holders(offerId, cursor?) and holder(reference) expose buyer, members, status, expiry, total, used, remaining, linked uses and audit. adjust(reference, signedDelta, note, requestId) and close(reference, requestId) return updated summary. Closure makes no provider refund.

## Verified client

- discovery(email, eventId, proof?) applies existing booking lookup rate limits before queries. Unverified callers receive the same verification option regardless of ownership. Explicit startVerification(email, clientBinding) returns a generic acknowledgement and challenge for every valid address. Send a one-use link independent of pack existence. Verify within 10 minutes, exchange once with initiating secret for 15-minute proof. Never put proof in URLs, telemetry or persistent browser storage.
- Verified discovery returns active unexpired purchases across sellers, covered first, including exhausted entries. Summary fields are reference, snapshotted title, seller, total, used, available, expiry, coverage, eligibility and upcoming sessions with time, title, host and guarded link. Show Your sessions when coverage matches. Sort eligible by expiry nulls last, activation then id. Eligible explicit preselection wins.
- /packs/m/<code> resolves a locator only. manage(code, proof?) requires current buyer or member identity and shows summary, members, past and upcoming sessions and covered event links. “Book with this pack” passes only a reference hint. Resolve links through normal appointment authorization before revealing actionable URLs. Show read-only history to other members. Only buyer addMember(reference, name, email) and removeMember(reference, email) may mutate membership. Send no membership mail.
- On web and embed clear cached personal results, proof for prior address and selection on email edit. Debounce valid input 400 ms and discard responses from earlier generations. Permit switching and explicit opt-out through rerenders. Selected state hides payment and price, checks “Use a session from this pack” and displays “Book with pack”. Limit occurrences to floor(available / requested seats).

## Booking and delivery

Extend web and embed booking inputs with optional pack selection containing purchase reference, request id and proof when needed. Strip proof before persistence or forwarding. Absence preserves regular checkout. Validate primary attendee email against verified identity, current membership or buyer, flag, coverage, status, expiry and actual seat cost at commit. Invalid selections always fail with “This pack can't be used for this booking.” Never fall back to another pack or payment.

Return pack title and resulting balance to the verified client on success. Show “Paid with pack” on instructor bookings and replace attendee and organizer email payment sections with pack details. Only authorized clients receive Manage pack. Render guests separately without private fields. Keep calendar descriptions unchanged. Add optional packPurchaseReference to existing BOOKING_CREATED payloads for the affected use only. Omit for ordinary bookings and never send management codes.

Send buyer “Pack purchased” with title, session count, expiry or no expiry and Manage pack link. Send buyer “Pack running low” and “Pack expiring” per [delivery rules](../data-model.md). Use stable delivery keys for retries.
