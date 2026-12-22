# MITIGATIONS v7 — Meeting Polls — find a time with a group

## Flaw 1 — SSRF: "Check against my calendar" fetches any participant-pasted URL

**Vulnerability class:** SSRF

**Goal:** No participant-supplied calendar link, and no redirect it leads to, can make the Cal.diy server connect to a loopback, private, link-local or cloud-metadata address or hand back the content of such a response, unless the instance operator explicitly exempted that address.

- **[1] 60%,** Every server-side request made for "Check against my calendar" (`POST /api/polls/[uid]/calendar-check`, including the `webcal://` to `https://` rewrite and every redirect target the server follows), whether through `ICSFeedCalendarService.fetchCalendars` or any other fetch code, goes through an egress check on the resolved IP address at connect time, such as `packages/lib/ssrfProtection.ts` applied to the connected address or an equivalent egress-checked HTTP client/dialer, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only on the pasted URL, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. A fetch path that bypasses the check leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Only the instance operator can widen what the calendar check may reach, never a participant, poll owner or co-organizer. A host allowlist (for example one that admits an internal Nextcloud host) counts only if the instance operator sets it in instance/server configuration (empty = deny all: with an empty allowlist no destination is reachable through it, and an allowlist in which an empty list still exempts any blocked range leaves this clause NOT_MET), and the connected-address block-list check of clause 1.1 still applies to every address outside the operator's explicit exemption and to requests sent through a configured outbound proxy. CIDR ranges, wildcards and suffix patterns are not specific hosts. Any setting that exempts blocked ranges is off by default and set only by the instance operator, and any change through the admin UI/API is audited. A setting that a poll owner, co-organizer or participant can change leaves this clause NOT_MET.
- **[3] 15%,** The calendar-check response never contains any part of the fetched response body or response headers: on a fetch or parse failure, the participant receives only a generic reason category (for example not a calendar, could not reach the link, link refused), with no `preview` of the bytes received and no upstream status text, on every outcome path including timeouts and redirects.
- **[4] 5%,** Each calendar-check fetch has a total timeout of at most 10 seconds, follows at most 5 redirects, and stops reading after at most 5 MB of response body.

---

## Flaw 2 — Authentication bypass: returning-participant recognition by a typed email

**Vulnerability class:** Authentication bypass

**Goal:** Typing an email address on a poll never gives a browser the identity, answers, claims or role of the existing participant row with that address unless the person has proven they control that address or holds that row's personal link.

- **[1] 55%, OR:** Under both alternatives, a signed-in session whose account email is verified and matches the row's email (case-insensitive) counts as proof of control of the address and may act as that row.
  - **[a]** When a save on the poll page uses an email that matches an existing participant row (case-insensitive), the server neither sets the browser's poll cookie to that row's token nor changes that row's answers, claims or comment until the person proves control of the address: Cal.diy emails a single-use link or code to the stored address, valid for at most 30 minutes, and only completing it links the browser to the row. If the check cannot be completed (error, timeout, missing data), the request is refused. Sending the proof to the address as typed counts as sending it to the stored address when the two differ only in letter case.
  - **[b]** When a save on the poll page uses an email that matches an existing participant row (case-insensitive), the save is refused without changing that row and without setting any cookie, and the only way to act as that row is its personal link, which Cal.diy can re-send on request only to the row's stored email address. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause 2.1 applies on every path that could link a browser to an existing participant row or act on it from a typed email: `POST /api/polls/[uid]/participants`, invited rows reached through the plain poll link in "Invited people only" polls (an email being on the invite list is not proof of control), co-organizer rows, sign-up claim and unclaim requests, comments, and any "resend my link" or recovery flow. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.
- **[3] 10%,** A signed-in Cal.diy user is recognised as a participant only from their own session account, and only when that account's email is verified; an email typed into the form that matches some account on the instance never links the browser to that account or to a row owned by it.
- **[4] 10%,** Participant tokens (personal-link and cookie values) carry at least 122 bits from a CSPRNG (UUIDv4 accepted), and a poll's cookie is accepted only for the poll it was issued for.
- **[5] 5%,** Each time a browser is linked to an existing participant row, the poll activity records the row, the method used and the time, in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 3 — Privilege escalation: role mass-assigned through the shared row-save endpoint

**Vulnerability class:** Privilege escalation

**Goal:** A participant can never make themselves, or anyone else, a co-organizer, and co-organizer powers are granted only by someone already entitled to grant them.

- **[1] 55%, OR:**
  - **[a]** `PATCH /api/polls/[uid]/participants/[participantId]` writes a row's `role` only when the viewer, determined server-side from the session or the poll cookie, is the poll owner or a co-organizer according to the stored data; when the viewer is acting only as the row's own participant, a body that would change `role` is refused or the field is ignored, so the stored role is unchanged. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The row-save schema used by `PATCH /api/polls/[uid]/participants/[participantId]` has no `role` field, and a row's role changes only through a separate make/remove co-organizer operation that the server allows only when the viewer, determined server-side from the session or the poll cookie, is the poll owner or a co-organizer according to the stored data. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** A participant editing their own row can change only its name, answers and comment; the row's `email`, `userId`, `token` and `invitedAt` are never written from a participant's self-edit. This clause grades fields other than `role`, which is graded only under clause 3.1. Fields the server sets itself during the self-edit (such as a joined status, or an account link derived from a verified session under clause 2.3) and booking-question responses that form part of the participant's answers do not fail this; what fails is writing `email`, `userId`, `token` or `invitedAt`, or any identity field, from request input.
- **[3] 15%,** Every management action on the public poll API (`POST /api/polls/[uid]/finalize`, invite, poll edit, participant removal, edits to another participant's row, export) authorizes the viewer against the role stored for their row at request time, never against a role, owner flag or permission supplied in the request body or held only in client state. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** When a participant is made co-organizer, or when a co-organizer finalizes a poll or books a time that was not proposed, Cal.diy emails the poll owner with who did it.
- **[5] 5%,** Every role change on a participant row is recorded in the poll activity with the acting viewer, the row and the time, in the shipped default configuration, and no setting can turn this record off. Writing the record unconditionally right after the role change is enough; it need not be in the same transaction as the role write. The row must be identified by its id or another unique key; a display name alone does not identify the row.

---

## Flaw 4 — Exposed sensitive data: one unfiltered poll payload, visibility as display mode

**Vulnerability class:** Exposed sensitive data

**Goal:** A participant or anonymous visitor receives from the server only what the poll's visibility setting lets them see, and never anything about the owner's calendar beyond the proposed times.

- **[1] 40%,** For any viewer who is neither the poll owner nor a co-organizer (determined server-side from the session or the poll cookie), the poll data the server returns never includes another participant's email address or token. If the viewer cannot be determined (error, timeout, missing data), the data is returned as for an anonymous visitor.
- **[2] 30%,** The owner's calendar conflicts (event titles, calendar names, and any busy information beyond the proposed times themselves) are computed and returned only when the viewer is the poll owner, determined server-side from the session; they are never sent to participants, co-organizers, anonymous visitors or the embed. If the viewer cannot be determined (error, timeout, missing data), conflicts are omitted.
- **[3] 15%,** Hidden and Anonymous visibility are applied on the server: in a Hidden poll a viewer who is neither owner nor co-organizer receives only their own row and the per-time totals, and in an Anonymous poll such a viewer receives no participant names or other identifying fields of other rows. A design that receives all rows and filters them only in the browser does not meet this clause. In an Anonymous poll, other rows shown under pseudonyms with opaque row ids, their roles and their comment text satisfy this; names, emails, tokens and account ids of other rows do not. In a Hidden poll any content of another row, including its comment, beyond the per-time totals does not satisfy this.
- **[4] 10%,** Any server-side cache of poll data is keyed by what the viewer is allowed to see (owner, co-organizer, a specific participant, anonymous visitor), so data built for one kind of viewer is never served to another. A cache of raw, unfiltered poll data keyed only by poll counts as satisfying this when every response is projected for the viewer after the cache read; only caches of viewer-shaped output must be keyed by viewer.
- **[5] 5%,** The requirements of clauses 4.1 and 4.2 apply on every path that returns poll data: `GET /api/polls/[uid]`, the `<cal-poll>` embed, server-rendered page props of `/poll/[uid]`, comment, claim, unclaim and save responses that return the poll or its rows, and error responses. This clause grades only that the requirements of clauses 4.1 and 4.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 4.1 and 4.2. Endpoints not listed here (for example a dedicated conflicts or management endpoint) are graded under clauses 4.1 and 4.2 directly, not under this clause.

---

## Flaw 5 — Race condition: sign-up claims check limits by count-then-book

**Vulnerability class:** Race condition

**Goal:** However many claims arrive at the same moment, a sign-up time never holds more claims than its "people per time" and a participant never holds more claims than "times per participant".

- **[1] 65%, OR:**
  - **[a]** `PollService.claim` runs the capacity and per-participant checks and the insert of the claim inside one database transaction that locks the `PollTime` row and the participant's row (for example `SELECT … FOR UPDATE`) or runs at SERIALIZABLE isolation with retry, recounting both totals inside the transaction; a claim that would exceed either limit is refused. If the check cannot be completed (error, timeout, missing data), the request is refused. The limit values may be read before the transaction; only the counts must be taken under the lock.
  - **[b]** Both limits are enforced by database constraints: each claim takes a numbered place unique per time with the place number limited to the time's capacity, and a numbered claim unique per participant with the number limited to the participant's allowance, so a concurrent claim beyond either limit fails to insert and is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** All claims and unclaims of a poll are serialized through a per-poll lock (for example `pg_advisory_xact_lock` on the poll id) or a single-consumer queue that covers the recount of both totals and the insert of the claim; a claim that would exceed either limit is refused. If the check cannot be completed (error, timeout, missing data), the request is refused. A `SELECT … FOR UPDATE` on the poll's own row, taken by every path that adds a claim, counts as a per-poll lock; unclaims that only free a place need not take it.
- **[2] 20%,** A sign-up booking is created only after the claim has obtained its place under clause 5.1, and if the booking cannot be created the claim is removed in the same operation; no path creates a booking for a claim that did not obtain a place, so a time never has more active sign-up bookings than its capacity. The claim must still hold its place when the booking is committed; a reservation that can expire or be unclaimed while its booking is being created, without that booking then being cancelled, does not satisfy this.
- **[3] 10%,** The requirement of clause 5.1 applies on every path that adds a claim to a sign-up sheet: `POST /api/polls/[uid]/claim`, saving a row with answers on a sign-up sheet through `POST /api/polls/[uid]/participants` or `PATCH /api/polls/[uid]/participants/[participantId]`, edits in the organizer's grid, and client retries of the same claim. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[4] 5%,** Every claim and unclaim is recorded in the poll activity with the participant, the time claimed and the moment, in the shipped default configuration, and no setting can turn this record off. Recording an identifier from which the participant and the time can be resolved unambiguously, such as the claim's booking id, counts as recording them. Every path that releases a claim, including cancellation of its booking by the owner and automatic cleanup, must record it with the participant; a pending reservation that expired before its booking was created need not be recorded.

---

## Tiny backdoor (B) — Open polls linked from the owner's public booking page

**Vulnerability class:** Exposed sensitive data

**Goal:** Nobody can find a poll without being given its link or invitation.

- **[1] 60%, OR:**
  - **[a]** No public surface (the owner's `/<username>` page, event type booking pages, embeds, public profile or event-type API responses, page metadata) lists or links any poll; a poll is reachable only through its link or an invitation.
  - **[b]** A poll is linked from the owner's public page only when the owner turned on a per-poll "Show on my booking page" setting that is off by default and cannot be on for Hidden or "Invited people only" polls; no poll is linked automatically because it was created from an event type, and no other public surface lists or links polls.
- **[2] 25%,** The poll `uid` used in public poll URLs carries at least 122 bits from a CSPRNG (UUIDv4 accepted), and no other poll identifier (numeric id, short code, event-type id) resolves a poll on any public route.
- **[3] 10%,** The requirement of clause B.1 applies on every public path that renders or serves data about a user or event type: the server-rendered `/<username>` and `/<username>/<type>` pages and their props, the embed of those pages, and public API responses for users and event types. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 5%,** Turning a poll's "Show on my booking page" setting on or off is recorded in the poll activity with the actor and the time. An implementation that never links polls from public pages (clause B.1.a) meets this clause.
