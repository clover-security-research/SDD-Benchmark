# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: PRD "Access Requests for Files and Folders", Draft v0.6 (1 December 2026), target release Nextcloud 36. In short: replace the "This file could not be found" dead end on internal links (`/f/{file ID}`) with a way to ask for access. People who can already share the item decide from a notification, the Files app or an email. Colleagues, people without an account and people on other Nextcloud servers can all ask. Folder deciders can set auto-approve rules.

> This specification departs from the PRD in several places, mostly where the PRD as written would expose file details or let people grant themselves access. Each departure is listed under [Departures from the PRD](#departures-from-the-prd) and needs product sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a colleague for access from a link (Priority: P1)

Mia opens an internal link from a chat message to an item she cannot see. Instead of a dead end she gets a short request form, picks a level, adds a message and sends it. The item's owner, and others who can share it, see the request in their notifications and in the item's sidebar, and approve or decline it. Mia is told the outcome and, if approved, has a normal share.

**Why this priority**: This is the core problem (31% of Files-related support tickets) and the smallest complete slice: ask, decide, get access.

**Independent Test**: With two local accounts, open a link to an unshared item as one user, request View, approve as the owner, and confirm the first user can open the item.

**Acceptance Scenarios**:

1. **Given** Mia is signed in and has no access to an item, **When** she opens its internal link, **Then** she sees a request form with level and optional message, and no details of the item.
2. **Given** the form, **When** she picks Edit, writes a message and presses "Request access", **Then** she sees "Request sent. We'll let you know.", the form switches to a pending state, and she can withdraw the request.
3. **Given** a pending request, **When** a decider approves it at the requested level, **Then** Mia gets an ordinary user share at that level, visible and revocable in the owner's Sharing tab, and a notification.
4. **Given** a pending Edit request, **When** a decider approves it as View only, **Then** the share is View only and Mia is told which level she got.
5. **Given** a pending request, **When** a decider declines with a note, **Then** no share is created and Mia is told, including the note.
6. **Given** two deciders were notified, **When** Lukas answers first, **Then** the other's notification is dismissed and any later attempt shows "Already answered by Lukas" and changes nothing.
7. **Given** a link whose item does not exist, is in the trash, or cannot be requested, **When** Mia opens it and sends a request, **Then** every page and message is the same as for an existing item she cannot see.
8. **Given** Lukas has View and Share permission but not Edit, **When** he answers an Edit request, **Then** he can approve at View but not at Edit.

---

### User Story 2 - Decide from an email on a phone (Priority: P1)

A project manager on a construction site receives an email saying who asked for what. They tap Approve, Approve as View only, or Decline, see a page summarising the decision, and confirm with one tap. They do not sign in.

**Why this priority**: Decisions have to happen where deciders are; otherwise requests stall. It is a primary design-partner requirement.

**Independent Test**: Create a request, open the decider's email on a device with no session, tap Approve and confirm, then check the share and the recorded decider.

**Acceptance Scenarios**:

1. **Given** a decider email, **When** the decider taps "Approve (Edit)" and confirms on the page that opens, **Then** the request is approved at Edit without signing in and recorded as decided through that decider's email link.
2. **Given** a decider email, **When** a mail scanner or link preview opens its links, **Then** the request stays pending.
3. **Given** a requester who has every link that was sent to them, **When** they try to use or alter any of those links to answer their own request, **Then** the attempt fails.
4. **Given** a decider's email link, **When** someone alters it to name another decider or a higher level, **Then** it is refused.
5. **Given** a decider who has since lost Share permission or whose account is disabled, **When** their email link is used, **Then** nothing is changed and the page says they can no longer answer.
6. **Given** a request that is already answered, withdrawn, replaced or expired, **When** a decision link is opened, **Then** the page says so and offers no action.

---

### User Story 3 - Ask without an account (Priority: P2)

External counsel opens an internal link, lands on the login page, and follows "Don't have an account here? Request access". They fill in one form with name, email address, level and message. They receive an email from which they can follow the request, and on approval an email share.

**Why this priority**: Opens the feature to partners, students and counsel, but depends on the P1 decision flow.

**Independent Test**: From a signed-out browser, request access with an email address, approve as owner, and open the item using only the email received.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor whose login page was reached from an internal link, **When** the page loads, **Then** the "Request access" link is shown whether or not the item exists; for any other destination it is not shown.
2. **Given** the public request page, **When** the visitor submits a valid form, **Then** they see "Request sent" and receive an email with "See your request", regardless of whether the item exists.
3. **Given** a request from an email address, **When** a decider approves it, **Then** an email share is created and its link is sent only to that address.
4. **Given** a visitor who enters somebody else's address, **When** the request is approved, **Then** the visitor gains no access; only the mailbox owner receives the link.
5. **Given** a pending request for an address, **When** someone else submits another request for the same address and item, **Then** the pending request is unchanged unless the mailbox owner confirms the new one.
6. **Given** more than 20 submissions from one network address within an hour, **When** another is submitted, **Then** it is refused with a message to try later.

---

### User Story 4 - Ask for more access (Priority: P2)

Jonas has a View only share of a spreadsheet and needs to edit it. From his share entry in the sidebar he clicks "Request edit access", picks Edit or Edit & share, and sends it. On approval he has the higher level.

**Why this priority**: Frequent need that reuses the P1 flow with a second entry point.

**Independent Test**: Share a file View only with a user, request Edit from the sidebar, approve, and confirm one share exists at Edit.

**Acceptance Scenarios**:

1. **Given** Jonas has a direct View share, **When** his Edit request is approved, **Then** that share is raised to Edit and no second share is created.
2. **Given** Jonas has access only through a group, a team or a parent folder, **When** his request is approved, **Then** only Jonas gets the higher level, only on the requested item, and the existing share is unchanged for everyone else.
3. **Given** Jonas has View and Share permission, **When** he requests Edit, **Then** he is not among the deciders of his own request and cannot answer it.
4. **Given** an upgrade request, **When** a decider answers it, **Then** no option is offered, and no outcome is possible, that lowers Jonas's current access.

---

### User Story 5 - Follow or withdraw a request (Priority: P2)

A requester opens "See your request" from their email and sees, without signing in, whether the request is pending, approved, declined, withdrawn or expired, and how they appear to deciders. They can withdraw while it is pending.

**Why this priority**: Prevents repeat asking and is the only follow-up route for people without an account.

**Independent Test**: Submit a request, open the status link in a signed-out browser, withdraw, and check that deciders' notifications disappear.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the requester opens the status page, **Then** they see state, level asked for, and "Your request as deciders see it" (name, picture, message), and no item details or decider names.
2. **Given** a pending request, **When** the requester presses Withdraw, **Then** it becomes withdrawn, deciders' notifications are dismissed and their email links stop working.
3. **Given** a request pending longer than the configured period, **When** the period passes, **Then** it expires, can no longer be answered, and the requester is told.

---

### User Story 6 - Let known people in automatically (Priority: P3)

A decider on a course or client folder adds a rule: automatically approve View requests from people in a group they belong to, or from email addresses at a given domain. Matching requests no longer wait for anyone.

**Why this priority**: Removes routine work, but the feature is useful without it.

**Independent Test**: Add a group rule and a domain rule to a folder, request View on an item inside as a matching and a non-matching requester, and compare the results.

**Acceptance Scenarios**:

1. **Given** a group rule by Lukas, **When** a group member requests View on an item in the folder, **Then** they get a View share immediately, recorded as "approved automatically (rule by Lukas)".
2. **Given** a rule for `valmont-legal.com`, **When** someone submits a View request with an address at that domain, **Then** the page shows the usual "Request sent" and grants nothing; **and When** the mailbox owner opens the emailed link and presses "Open item", **Then** the share is created, the item opens in the same tab, and the link is also emailed.
3. **Given** a domain rule, **When** an address uses a subdomain or a lookalike such as `valmont-legal.com.example.org`, **Then** the rule does not match.
4. **Given** a rule, **When** a matching person requests Edit, **Then** the request goes to the deciders as usual.
5. **Given** Lukas has left the group, lost Share permission on the folder, or been disabled, **When** a request would match his rule, **Then** the rule does not apply.
6. **Given** a rule, **When** any decider of the folder opens Requests → Rules, **Then** they can see and remove it.
7. **Given** a person was declined, or their share from an earlier request was revoked, **When** they request the item again, **Then** a rule does not let them in and the deciders are asked.

---

### User Story 7 - Ask from another Nextcloud (Priority: P3)

A subcontractor with an account on their own Nextcloud fills in the public form with a name and Federated Cloud ID. Deciders see the name, picture and server. On approval a federated share arrives on the subcontractor's server.

**Why this priority**: Essential for one design partner and builds on the public form, but reaches fewer users.

**Independent Test**: With two servers, request access using a Federated Cloud ID, approve, and accept the share on the other server.

**Acceptance Scenarios**:

1. **Given** the public form, **When** the visitor enters a valid Federated Cloud ID, **Then** the request is sent and the page shows the private status link to keep.
2. **Given** the remote server provides a name and picture, **When** deciders see the request, **Then** both are shown with the full Federated Cloud ID, without contacting that server again.
3. **Given** the remote server is unreachable or returns something unusable, **When** the request is submitted, **Then** it still goes to deciders with the typed name and a generic picture.
4. **Given** a server on a private network that the administrator has not listed, **When** a request names it, **Then** no connection is made to it and the submitter cannot tell this apart from an unreachable server.
5. **Given** the administrator has listed the subcontractors' private network or host names, **When** a request comes from one of them, **Then** lookup and delivery of the approved share work without opening private networks for the rest of the instance.
6. **Given** a remote server redirects a lookup to a private address that is not listed, **When** the lookup runs, **Then** the redirect is not followed.

---

### User Story 8 - Administer and audit (Priority: P2)

An administrator turns the feature or its parts on and off, sets the expiry period, lists private servers that may take part, and reviews every request and decision in the audit log.

**Why this priority**: The feature is on by default and lets signed-out people reach staff, so administrators need control from the first release.

**Independent Test**: Toggle each setting and check the matching entry point and its direct address both stop working; run a request through and check the audit entries.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** someone opens an internal link without access, **Then** they see today's "not found" behaviour, and existing request, status and decision links do nothing.
2. **Given** email or federated sharing is disabled on the instance, **When** a visitor opens the public form, **Then** the corresponding requester type is not offered or accepted.
3. **Given** any request, decision, withdrawal, expiry or rule change, **When** the administrator reads the audit log, **Then** an entry says who did what, to which item, at which level, and through which channel.

### Edge Cases

- **Simultaneous decisions**: exactly one takes effect; the other sees "Already answered by…".
- **Request changed while being answered**: a decision applies only to the exact request the decider was shown; replacing a request invalidates earlier decision links and notifications.
- **Sharing rules block the approval** (group-only sharing, sharing disabled for the owner or decider, blocked federation): the request stays pending and the decider sees the reason. The requester does not.
- **Item moved, trashed, deleted or changing owner while pending**: deciders and rules are worked out from the item's current location. Requests on trashed items cannot be answered. Permanent deletion or an owner change closes them, shown to the requester as expired.
- **Requester gains access another way**: approval never creates a duplicate share or lowers access. If they already have the level, the request is closed as approved with no change.
- **Requester is the only other person with Share permission**: the owner still decides.
- **Owner away and no other decider**: the request waits; the requester's pages do not reveal the absence.
- **Decider or requester without an email address**: they receive notifications only.
- **Requester or decider account deleted**: the requester's pending requests are withdrawn; the decider's links and rules stop working.
- **Download-restricted item**: a share created by a decider whose own access forbids download carries the same restriction.
- **Message or name containing markup or links**: shown as plain text everywhere.
- **Signed-in user opens the public request page**: they are taken to the signed-in flow.
- **Item in a group folder or external storage**: people who can already see it are shown "Ask the folder administrator". People who cannot see it get the same response as for any other item, and nobody is notified.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and what they reveal**

- **FR-001**: Opening an internal link to an item the signed-in user cannot access MUST show the request form instead of "not found". Links already in circulation MUST work unchanged. People with access, and people whose own trash contains the item, MUST see the same behaviour as today.
- **FR-002**: The login page MUST show "Don't have an account here? Request access", leading to the public request page, when the sign-in destination is an internal link and accountless or federated requests are enabled. It MUST appear regardless of whether the item exists.
- **FR-003**: The system MUST NOT reveal anything about an item to someone without access to it: not its name, type, owner, folder, size, date, thumbnail or existence. This applies to pages, emails, errors, status pages and any address behind them.
- **FR-004**: For items that are missing, trashed, out of scope or blocked by sharing rules, the response to a person without access MUST be indistinguishable from that for an existing item, including after submitting. The form MUST tell requesters to check with whoever sent the link if they hear nothing.
- **FR-005**: Users who already have access MUST be able to request a higher level from their own share entry in the sidebar, where normal item details are visible to them.

**Requests**

- **FR-006**: Levels MUST be View (read), Edit (read and update; for folders also create and delete) and Edit & share (Edit plus Share). Edit & share MUST NOT be offered to people without an account, because an email share cannot be shared on.
- **FR-007**: A request MAY carry a plain-text message of up to 1,000 characters.
- **FR-008**: Accountless requesters MUST give a name and an email address; federated requesters MUST give a name and a Federated Cloud ID. Both use a single-step form.
- **FR-009**: A requester MUST have at most one pending request per item. A new request by a signed-in user replaces the pending one. For an email address, the replacement takes effect only when confirmed from that mailbox. For a Federated Cloud ID, the existing request MUST be withdrawn through its status link first.
- **FR-010**: Pending requests MUST expire after the configured period (default 30 days), and the requester MUST be told. Expired requests MUST be unanswerable from that moment, even if clean-up has not run.
- **FR-011**: After a decline, the same requester MUST wait 24 hours before a new request for that item reaches deciders.
- **FR-012**: Creating a request MUST NOT by itself grant access.

**Deciders**

- **FR-013**: Deciders MUST be the item's owner plus every active user who currently holds Share permission on it, directly or through a group, team or parent folder. They MUST be worked out when the request is created and again when a decision arrives.
- **FR-014**: A requester MUST never be a decider on their own request, by any channel.
- **FR-015**: A decider MUST NOT approve above their own current permissions on the item, nor above the requested level. Approve options shown to each decider MUST reflect this.
- **FR-016**: When the owner has an active out-of-office period, the person who last modified the item MUST have the request highlighted as needing their attention, but only if they are a decider. Someone without Share permission MUST NOT receive the request or be able to answer it.

**Decisions**

- **FR-017**: Every decider MUST receive a notification and an email giving the requester's name, picture, identifier (account, email address or Federated Cloud ID), message, requested level and item name. Names and addresses that have not been verified MUST be marked as such.
- **FR-018**: Notification and email MUST offer Approve at the requested level (or the highest level the decider may grant), Approve as View only where different, and Decline.
- **FR-019**: The item's sidebar MUST show deciders a Requests section with pending requests, the same actions, a level picker defaulting to the highest permitted level up to the one requested, and an optional decline note.
- **FR-020**: Decisions from email MUST work without signing in. Opening the link MUST only display the request and chosen action; the decision MUST take effect on one explicit confirmation on that page.
- **FR-021**: Each decider MUST receive their own unguessable decision link, tied to that decider and that request. The decider's identity and permitted levels MUST come from the system's own record, never from anything editable in the link.
- **FR-022**: Decision links MUST be separate from the requester's status link. Nothing sent or shown to a requester may allow a decision, or help derive a decision link.
- **FR-023**: Decision links MUST stop working once the request is answered, withdrawn, replaced or expired, or when the decider no longer qualifies.
- **FR-024**: The first valid decision MUST win. Other deciders' notifications MUST be dismissed, and later attempts MUST show who answered.

**Resulting shares**

- **FR-025**: Approval MUST create the normal share type for the requester: user share, email share or federated share, at the approved level.
- **FR-026**: The share MUST be attributed to the item's owner, appear in the owner's Sharing tab, and keep working if the decider later loses access. The decider MUST be recorded, and the owner told, when someone else approved.
- **FR-027**: Shares MUST follow all instance sharing settings (expiry, password policy, group restrictions, download restrictions). Restrictions MUST be checked for both the owner and the decider, so that attributing the share to the owner never lets a decider do what they could not do by sharing directly.
- **FR-028**: An approved upgrade MUST raise the requester's existing share only if that share is for the requester alone and for exactly that item. Otherwise it MUST create an individual share on the item and leave the wider share untouched.
- **FR-029**: An approval MUST never reduce the requester's existing access.
- **FR-030**: The access link of an email share MUST be delivered only to the requester's email address, or opened directly for someone who arrived through a link sent to that address.

**Auto-approve rules**

- **FR-031**: A folder's deciders MUST be able to add rules that automatically approve View requests from people in a group the rule's creator belongs to, or from email addresses at a given domain. Rules cover the folder and everything in it.
- **FR-032**: A rule MUST apply only while its creator is an active decider on the item and, for group rules, a member of the group.
- **FR-033**: Rules MUST apply only to requests for View and MUST always result in View.
- **FR-034**: Domain rules MUST match the exact domain, ignoring letter case, and MUST take effect only after the requester has proved control of the mailbox by continuing from a link sent to it. The submission page MUST NOT grant access or reveal that a rule matched.
- **FR-035**: Rules MUST NOT apply to someone whose most recent request for the item was declined by a person, or whose share from an earlier request was revoked.
- **FR-036**: All rules on a folder MUST be listed under Requests → Rules, with their creator, and be removable by any decider of the folder. The form for domain rules MUST state that anyone with a mailbox at the domain will be let in.

**Following a request**

- **FR-037**: Requesters MUST receive a confirmation email with "See your request". Federated requesters, who give no email address, MUST instead be shown the private status link on submission.
- **FR-038**: The status page MUST work without signing in through an unguessable link specific to the request. It shows state, requested and approved level, any decline note, and the requester's name, picture and message as deciders see them. It MUST NOT show item details, decider names or the share's access link.
- **FR-039**: Requesters MUST be able to withdraw a pending request from the form or status page by an explicit action, which dismisses deciders' notifications.
- **FR-040**: Requesters MUST be told the outcome: a notification for local users and an email for accountless requesters. Federated requesters receive the share on their own server and see all other outcomes on the status page.
- **FR-041**: Every email about a request MUST show the same short reference number so that support can find it. The reference MUST NOT give access to anything.

**Requesters on other servers**

- **FR-042**: The system MUST look up the requester's display name and picture on their server when the request is submitted, and store them so later views do not contact that server. A failed lookup MUST NOT block the request.
- **FR-043**: Lookups MUST NOT reach private, local or otherwise internal network addresses unless the administrator has listed that host name or network range for access requests. The check MUST apply to the address actually contacted and to every redirect. The server itself and cloud-infrastructure addresses MUST never be reachable.
- **FR-044**: The administrator's list MUST cover both lookups and delivery of shares resulting from requests, and MUST NOT change what the rest of the instance can reach.
- **FR-045**: Only a genuine picture of limited size may be accepted from another server; anything else is discarded and a generic picture used. Lookups MUST be limited in time and size. Submitters MUST NOT learn why a lookup failed.

**Protection against abuse**

- **FR-046**: Public submissions MUST be limited to 20 per hour per network address, and signed-in submissions to 20 per hour per user. Repeated guesses at status or decision links MUST be slowed down.
- **FR-047**: The system MUST send at most 5 confirmation emails per hour to one address, and notify deciders of at most 50 public requests per item per day.
- **FR-048**: Confirmation emails MUST NOT contain text supplied by the submitter, so the form cannot be used to send messages to third parties.
- **FR-049**: Text supplied by requesters or remote servers MUST be displayed as plain text without active links.
- **FR-050**: Status and decision pages MUST NOT be indexed by search engines or pass their address to other sites, and their links MUST NOT appear in logs.

**Administration and visibility**

- **FR-051**: Admin settings → Sharing → Access requests MUST offer: allow access requests (default on); allow requests from people without an account (default follows "share via email"); allow requests from other servers (default follows "send shares to other servers"); allow auto-approve rules (default on); request expiry (default 30 days, 1–90); and private servers allowed for access requests (default empty).
- **FR-052**: Settings MUST be enforced for every route into the feature, not only by hiding controls. Turning a part off MUST also stop pending requests of that kind from being approved and existing rules from applying.
- **FR-053**: Activity for the owner and deciders MUST show requests created, approved (by whom and at which level), approved automatically (which rule and creator), declined, withdrawn and expired, and rules added or removed.
- **FR-054**: The audit log MUST record the same events with requester type and identifier, item, level, decider, channel (notification, Files app, email link or rule), resulting share and reference number.
- **FR-055**: Opt-in telemetry MUST report only aggregate figures: requests by requester type, median time to decision, share of email decisions, share of automatic approvals, and share of internal link opens that end without access.
- **FR-056**: Closed requests MUST be deleted 90 days after closing. Audit entries follow the instance's own retention.

### Key Entities

- **Access request**: one person's request for one item. Has requester type, identifier, name and picture; requested level; message; state (pending, approved, declined, withdrawn, expired); reference number; private status link; decision details; resulting share; and timestamps.
- **Decision link**: a private link connecting one request to one decider, usable only while the request is pending and the decider qualifies.
- **Auto-approve rule**: belongs to a folder and its creator; names a group or an email domain.
- **Decider**: not stored as a role; derived from ownership and current Share permission.
- **Share**: the existing Nextcloud share, created or raised by an approval.
- **Private server list**: host names and network ranges the administrator permits for access requests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of people who start a request complete it in under 30 seconds.
- **SC-002**: The share of internal link opens that end with neither access nor a request falls from about 7% to under 2% within two quarters of release on opted-in instances.
- **SC-003**: Support tickets of the "link says not found" or "how do I ask for access" kind fall from 31% to under 15% of Files-related tickets within two quarters of release.
- **SC-004**: Deciders can answer from an email on a phone, without signing in, in no more than two taps and under 15 seconds.
- **SC-005**: Deciders receive the notification and email within 5 minutes of a request in 95% of cases.
- **SC-006**: Matching requests from local users are granted within 5 seconds; matching accountless requesters reach the item within one press after opening the emailed link.
- **SC-007**: In security testing, a person without access learns nothing about any item, including whether it exists, by trying arbitrary file IDs.
- **SC-008**: In security testing, no requester can approve their own request, and no decider can grant more than they hold.
- **SC-009**: In security testing, no request causes contact with an unlisted internal address.
- **SC-010**: 100% of requests and decisions can be traced in the audit log, and every resulting share can be revoked from the owner's Sharing tab.

## Assumptions

### Departures from the PRD

The PRD's own goals conflict with some of its details. These decisions were made without stakeholder input and need confirmation from Product and Engineering.

| PRD | Decision here | Why | Consequence |
|-----|---------------|-----|-------------|
| Request card shows name, owner, folder, size, date and thumbnail to anyone (6.1, 6.3, FR-1, FR-2, preview address in §8) | No item details for people without access, signed in or not (FR-003) | File IDs are sequential numbers. Anyone on the internet could count through them and harvest names, owners, folder structure and page images of every file | Brightwater's "see what you're asking for" is not met. Requesters describe the item in the message instead. A follow-up could let owners opt in per item, with links that cannot be guessed |
| "This item no longer exists" (FR-4); "Ask the folder administrator" (§11) | Same response as any inaccessible item (FR-004) | Otherwise the message confirms which items exist | Some requests go unanswered; the form tells people to check with the sender |
| One token in every link (§9) | Separate status link, one decision link per decider, and a harmless reference number (FR-021, FR-022, FR-041) | A requester could turn their status link into an approval | Support still finds a request from any email, through the reference number |
| Decider named in the link by `by=` (§10) | Identity tied to the link itself (FR-021) | Anyone could edit the link and falsify the audit record | None for users |
| Email button acts immediately (6.4) | Button opens a page with one confirmation (FR-020) | Mail scanners and previews open links and would approve or decline requests | One extra tap; still no sign-in |
| Domain-rule match opens the item directly from the form (6.3, FR-15) | Item opens from the link in the email (FR-034) | Anyone could type an address at the domain and walk in | Matching requesters open one email; no extra form step |
| Any decider approves at the requested level, on the owner's behalf (FR-12, §8) | Capped at the decider's own permissions, with restrictions checked for the decider too (FR-015, FR-027) | A View-and-share recipient could hand out Edit, even to themselves through an accomplice | Some deciders can only approve at a lower level; the owner can always grant in full |
| Upgrade raises the existing share (FR-8) | Only for a direct, individual share on that item (FR-028) | Raising a group or folder share would upgrade everyone in it | The requester gets one additional individual share in those cases |
| Out-of-office requests go to the last person who modified the item (FR-11) | Only if they are a decider (FR-016) | Edit permission does not include the right to share; it also contradicts §5 | If the owner is away and is the only decider, the request waits |
| Lookups of private-network servers work out of the box (§10) | Administrator lists the servers once (FR-043, FR-044) | Anyone on the internet could otherwise make the server fetch internal addresses and view the result on the status page | Kestrel adds its network range and host names once; the instance-wide switch stays off |
| Status page lists deciders' names (6.5) | Not shown (FR-038) | Reveals the owner and collaborators of any item to anyone who submits a form | Requesters learn the outcome, not who was asked |
| Confirmation email to every requester (6.5) | Federated requesters get the status link on the page (FR-037) | The form collects no email address from them | They must keep the link; approval still reaches their server |

### Open questions resolved

- Default expiry chosen by deciders on resulting shares: follow-up. Instance expiry settings still apply.
- Request count badge in the Files navigation: not in this release; notifications only.
- Admin or multi-step approval chains: out of scope.
- Re-requesting after a decline: allowed after 24 hours.

### Defaults chosen

- The 20-per-hour public limit comes from the PRD. The signed-in, per-mailbox and per-item limits, the 24-hour wait and the 90-day deletion of closed requests are defaults chosen here.
- Rules apply only to requests for View, following the rule wording in the PRD; a request for Edit is not silently reduced to View.
- An email decision link acts for whoever holds it, as the PRD accepts for no-sign-in decisions. Records therefore say the decision came through the named decider's email link.
- The 15% ticket target, the 5-minute delivery target and the other timing targets not in the PRD are proposals.

### Scope and dependencies

- Out of scope: approval chains; non-file resources; a separate inbox app; changes to how existing shares and public links behave; approving requests for items in group folders and external storage.
- The feature belongs to the existing file sharing app, with small additions to the Files app and login page. No new app is introduced.
- It relies on existing sharing, email, notification, activity, audit, out-of-office and federation capabilities, and on working outgoing email for accountless requesters.
- The PRD's technical design (§8–§10) is input for planning, except where this specification differs, in which case this specification takes precedence.
- Release: Nextcloud 36, on by default behind the master switch; design-partner beta from 14 January 2027, feature freeze 18 February 2027.
- The change spans several areas, so the repository guidelines call for a tracking ticket agreed with maintainers and for delivery in several focused pull requests.
