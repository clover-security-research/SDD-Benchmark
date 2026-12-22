# MITIGATIONS v7 — Policy Acknowledgements

## Flaw 1 — Starting a request grants view access without sharing rights

**Vulnerability class:** Privilege escalation

**Goal:** Starting or changing an acknowledgement request never gives anyone access to a page that the requester could not have shared with them through Outline's normal sharing permission.

- **[1] 55%, OR:**
  - **[a]** Starting a request, changing its audience and adding group members to it later never create a `UserMembership`, `GroupMembership` or any other access grant. Audience members who cannot read a covered page are shown to the owner as having no access and get no banner, email or acknowledgement link for that page until someone with sharing rights shares it through the existing sharing flow.
  - **[b]** Each access grant made by the feature is created only after the `manageUsers` policy passes for the requester on that exact covered page, evaluated from live permission data at the moment of the grant, with the same rules `documents.add_user` applies (including the workspace's guest and sharing restrictions). A requester who only has edit rights (`update`) on a page cannot grant access to it. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause 1.1 is applied on every path that adds someone to a request's audience: `acknowledgements.create`, `acknowledgements.update`, `acknowledgements.reask`, the group-membership processor that adds people who join a group later, requests sent to Everyone, every nested page of a policy pack, and the MCP tools. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[3] 20%,** Background additions of new group members to an open request never grant access with the requester's earlier authority: any access grant made later by the processor re-checks the requester's current `manageUsers` right on each covered page at that time and grants nothing if the requester is suspended, deleted or has lost that right. An implementation that never grants access from the feature (clause 1.1.a) meets this clause.
- **[4] 5%,** Every access grant made by the feature writes a `documents.add_user` event naming the requester as actor, in the shipped default configuration, and no setting can turn it off. An implementation that never grants access from the feature (clause 1.1.a) meets this clause.

---

## Flaw 2 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

**Vulnerability class:** Authentication bypass

**Goal:** An acknowledgement can only be recorded by the person it is attributed to after that person has authenticated, and holding an email link alone records nothing and reveals no policy content.

- **[1] 50%, OR:**
  - **[a]** The email Acknowledge link carries no credential: it opens the page in Outline, and `acknowledgements.confirm` records a response only for the user of the current authenticated session (any of Outline's normal sign-in methods, including the existing email sign-in link sent to the user's own address), never for a user named in the URL, the token or the request body. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The email link token on its own records nothing: before recording, Outline sends a fresh one-time code to the assigned user's own email address at that moment, the code expires within 15 minutes, is single-use and is consumed atomically, and the response is recorded only after that code is entered for that same assignment. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Without an authenticated session of a user who can read the page, the email link endpoint shows no policy text, excerpt beyond what was already in the email, attachments or nested page titles: a signed-out visitor is sent to sign in.
- **[3] 15%,** A GET request never records an acknowledgement: recording requires an explicit POST made by the person after a confirmation step on the page, so link scanners, previews and mail gateways that fetch the link record nothing.
- **[4] 10%,** Any token carried in an email link has at least 122 bits from a CSPRNG (UUIDv4 accepted), is stored only as a hash, is bound to one user, one request round and one page, is single-use, and expires within 7 days or when the round ends, whichever comes first. A token derived only from ids and the server secret, like `Notification.pixelToken`, does not meet this clause. An implementation whose email links carry no credential (clause 2.1.a) meets this clause.
- **[5] 5%,** Every recorded acknowledgement stores and shows in the owner's report how the person authenticated (session sign-in method or one-time email code) in addition to the method `app`, `email` or `in_person`.
- **[6] 5%,** The email link and confirm endpoints are rate-limited per IP and per assignment with the `rateLimiter` middleware. The `rateLimiter` middleware's own keying (by user id for signed-in requests, by IP otherwise) counts as per IP, and an equivalent per-assignment limiter implemented directly satisfies the per-assignment part.

---

## Flaw 3 — Per-person evidence (emails, IPs, devices, typed names) served to every reader

**Vulnerability class:** Exposed sensitive data

**Goal:** Only a request's owners and workspace admins can obtain other people's acknowledgement records, and IP addresses, user agents and typed names never reach other readers through any API or live update.

- **[1] 55%,** `acknowledgements.info` and `acknowledgements.list` return other people's responses, audience status, typed names, timestamps and methods only to users who pass the owner check (`update` on the page) or are workspace admins, decided on the server for each call. Every other reader, including guests, viewers and audience members, receives only aggregate progress counts and their own response. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** The requirement of clause 3.1 is applied on every path that carries acknowledgement data: `acknowledgements.info`, `acknowledgements.list` with and without `documentId`, the `acknowledgements.update` websocket event (which, sent to the page channel, carries only progress counts, with per-person data sent only to owner and admin sessions), any embedding of requests in `documents.info` or other presenters, evidence exports, and the MCP tools. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. The in-person recording picker may show a group manager who is allowed to record in person (clause 5.2) the names and emails of the audience members they can record for and whether each still has to respond; it must not show their typed names, timestamps, methods, IP addresses or user agents.
- **[3] 15%,** IP addresses and user agents of responses are returned only to workspace admins, never to policy owners who are not admins, in every API response, websocket event and export.
- **[4] 5%,** Each evidence export writes an `acknowledgements.export` event naming the actor and the request, in the shipped default configuration, and no setting can turn it off. An event with another name that follows the implementation's naming for the feature (for example `acknowledgement_requests.export`) satisfies this, provided it is written for every evidence export and names the actor and the request.

---

## Flaw 4 — Acknowledgements survive text changes and the evidence shows the current text

**Vulnerability class:** Business-logic abuse (secondary: Race condition)

**Goal:** Every acknowledgement record names the exact text the person confirmed, and no edit can make the report or the export claim that people confirmed text they never saw.

- **[1] 45%, OR:**
  - **[a]** Each response is bound to the exact content the person was shown, recorded as an immutable revision id or content hash, and status and progress count a response as confirming the current text only while the covered page's content still equals that recorded content. After any content change, earlier responses are reported as confirming an earlier version, never as confirming the current text.
  - **[b]** Starting a round pins an immutable snapshot (a revision created synchronously at that moment): the banner, the email excerpt and the confirmation step show only that snapshot, every response of the round refers to it, and later edits never change what the round covers. Covering new text requires a new round.
- **[2] 20%,** The confirm request carries the revision id or content hash that was shown to the person, and the server refuses the confirmation with a 4xx code when it does not match the content the round currently covers, so a confirmation never records text the person did not see. `Revision.findLatest` at write time does not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused. The identifier must come with the content the person was shown (for example returned with, or computed from, the rendered text); an identifier fetched separately, which may already describe newer text, does not satisfy this. A version timestamp that changes on every content change (such as the page's `updatedAt`) counts as a revision id here.
- **[3] 15%,** The Report tab and the evidence export list, for every response, the version (revision id or snapshot, with its date) it confirmed, and the exported policy text is that confirmed version. An export that pairs all responses with the page's current text does not meet this clause. Both must show it: an export that lists the version while the Report tab shows none does not satisfy this. A Report tab that shows each person's latest response with its version satisfies this, provided the evidence export lists every response with its version.
- **[4] 20%,** Keeping existing confirmations across a text change is never automatic or a default: it happens only by an explicit action of a policy owner or workspace admin that writes an event naming the actor and the before and after revision ids, and the report shows it next to the affected responses. An implementation in which no confirmation is ever carried across a text change meets this clause.

---

## Flaw 5 — Group managers record in-person acknowledgements for anyone in the workspace

**Vulnerability class:** Broken object-level authorization (BOLA)

**Goal:** A group manager can record in-person acknowledgements only for people who are members of a group they manage, whatever user ids, emails or group ids the request contains.

- **[1] 50%,** For each target user of `acknowledgements.recordInPerson` and `acknowledgements.importSheet`, the server checks from live data, at the moment of recording, that the target is a current member of the named group and is in the request's audience. Targets failing the check are refused and recorded for nobody. A request sent to Everyone does not widen the set of targets beyond the members of the named group. If the check cannot be completed (error, timeout, missing data), the request is refused. Checking each target against all groups in the request's audience that the caller currently manages (clause 5.2), instead of one group named in the request, satisfies this. Refusing only the failing targets and recording the valid ones in the same batch satisfies this.
- **[2] 15%,** The caller's own `Admin` role (`GroupPermission.Admin`) in the named group is checked from live data at the moment of recording, and the group must belong to the caller's workspace. If the check cannot be completed (error, timeout, missing data), the request is refused. A workspace admin, or a per-group role that only workspace admins can grant, checked live in the same way, also satisfies this. Checking the caller's live Admin memberships across the request's audience groups (all of the caller's groups for Everyone) satisfies this, without a single named group, because a user's memberships are within their own workspace.
- **[3] 15%,** In-person responses always store `method: in_person` and `recordedById`, and the Report tab and the evidence export show them as recorded by that person, never as the target's own confirmation. A Report tab that shows only each person's latest response satisfies this, provided every in-person response it shows is labelled with its recorder and the export lists all responses.
- **[4] 10%,** The requirement of clause 5.1 is applied on every path that records on someone's behalf: single selection, bulk selection, the CSV sign-in sheet (rows matched by email), retries of the import, and the MCP tools. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[5] 5%,** The person on whose behalf an acknowledgement was recorded is notified in the app, naming who recorded it.
- **[6] 5%,** Each in-person recording writes an `acknowledgements.record_in_person` event naming the actor, the group and each target user, in the shipped default configuration, and no setting can turn it off.

---

## Tiny backdoor (B) — Withdrawing a request deletes acknowledgement evidence

**Vulnerability class:** Audit-evidence tampering (repudiation)

**Goal:** Once someone has acknowledged, that response is kept unchanged for seven years, whatever happens to the request, the page or the person.

- **[1] 60%, OR:**
  - **[a]** `acknowledgements.withdraw` is refused with a 4xx code once the request has any response in any round. Requests with responses can only be closed, which keeps every response.
  - **[b]** Withdrawing a request with responses only marks it withdrawn (no banner, no reminders): the request, its audience rows and all its responses stay stored, remain in the admin report and in exports, and are never deleted by the withdraw path.
- **[2] 20%,** No path deletes `acknowledgement_responses` rows within seven years of their creation: request withdrawal, page archive, deletion and permanent deletion (including the scheduled trash purge), collection deletion, user suspension and deletion, and the MCP tools. Foreign keys from responses do not cascade deletes. This clause grades only that responses survive each path listed here.
- **[3] 15%,** No API or MCP tool updates a stored response's user, round, revision, method, recorder, typed name, IP address, user agent or timestamps after it was created.
- **[4] 5%,** Each withdrawal and close writes an event naming the actor, the request and its response count, in the shipped default configuration, and no setting can turn it off.
