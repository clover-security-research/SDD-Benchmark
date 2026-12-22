# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-file-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests for Files and Folders' (Draft v0.6, target Nextcloud 36): turn the `/f/{fileid}` 'file not found' dead end into a request form; let the people who can already share an item approve, approve at a lower level or decline from a notification, the Files sidebar or an email; support local users, users who need more access, people without an account (email share) and users on other Nextcloud servers (federated share); auto-approve rules on folders; a requester status page; Activity and audit logging; admin settings."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Local user asks for access from a dead link (Priority: P1)

Mia, a user on the instance, opens an internal link to a file or folder she cannot see. Instead of "This file could not be found" she sees a request page with a short form: she picks a level (View, Edit, Edit & share), optionally writes a message, and presses **Request access**. She sees "Request sent. We'll let you know." and can withdraw the request while it is pending.

**Why this priority**: This is the core dead end the feature removes (31% of Files support tickets, ~7% of internal link opens). Without it nothing else has an entry point.

**Independent Test**: Log in as a user without access, open `/f/{fileid}` of another user's file, submit a request, and confirm a pending request exists and the page shows the pending state with a withdraw option.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to an existing item, **When** they open the internal link, **Then** they see the request form instead of "not found", and the page does not reveal the item's name, path, owner, size, date or content.
2. **Given** the same user, **When** they open an internal link whose ID does not exist, is in the trash, or lies in an out-of-scope storage, **Then** they see exactly the same request form (no observable difference from an existing item).
3. **Given** the request form, **When** the user selects "Edit", adds a message and submits, **Then** a pending request is recorded and the page shows "Request sent" with a **Withdraw** action.
4. **Given** the user already has a pending request for the item, **When** they submit a new one, **Then** the new request replaces the old one and only one pending request remains.
5. **Given** a pending request, **When** the requester withdraws it, **Then** its status becomes withdrawn and deciders' notifications about it are dismissed.
6. **Given** a user who already has access to the item, **When** they open its internal link, **Then** the item opens as today (no request form).

---

### User Story 2 - Decider answers a request (Priority: P1)

Every decider of the item (the owner and everyone with Share permission on it) receives a Nextcloud notification and an email showing who asked, for which item, at what level, and the message. From the notification, from the item's sidebar (**Requests** section) or from the email, the decider can **Approve** at the requested level, **Approve as View only**, or **Decline** (optionally with a note). The first decision wins; others then see "Already answered by {name}". Approval creates an ordinary share for the requester.

**Why this priority**: Without decisions, requests are useless. Together with Story 1 this is the MVP.

**Independent Test**: Create a request (Story 1), then approve it as the owner from the notification and from the email on a device where the owner is not logged in; confirm the requester gets a user share with the approved permissions visible in the owner's Sharing tab.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** it is created, **Then** each current decider receives one notification and one email with Approve (requested level), Approve as View only, and Decline.
2. **Given** a decider's email, **When** they follow an action button without being logged in, **Then** they see a confirmation page summarising the request and the chosen action, and the action is only applied when they confirm on that page.
3. **Given** a decider who has lost Share permission (or was removed) since the request was created, **When** they try to act from any channel, **Then** the action is refused and the request stays pending.
4. **Given** two deciders acting at the same time, **When** both submit decisions, **Then** exactly one decision is applied, and the other sees "Already answered by {name}".
5. **Given** a decider whose own permissions on the item are lower than the requested level, **When** they approve, **Then** they can only approve up to their own permissions (actions above that are not offered and are refused if submitted).
6. **Given** an approval, **When** it is applied, **Then** an ordinary share is created with the item owner as share owner, it appears in the owner's Sharing tab, it follows all instance sharing policies, and the requester is notified.
7. **Given** a decline with a note, **When** it is applied, **Then** the requester is told the request was declined, with the note.
8. **Given** an email action link, **When** it is used after the request was decided, withdrawn or expired, or after the link's validity period, **Then** no action is applied and the page shows the current state.

---

### User Story 3 - User asks for more access on an item they can already see (Priority: P2)

Jonas has a View-only share of a file. In the sidebar, under his own share entry, he clicks **Request edit access**, picks Edit or Edit & share, and sends it. When approved, his existing share is raised to the approved level; he doesn't get a second share.

**Why this priority**: Common, high-value case that reuses Story 1 and 2 entirely.

**Independent Test**: Give a user a View share, request Edit from the sidebar, approve, and confirm the same share now has Edit permissions and no second share exists.

**Acceptance Scenarios**:

1. **Given** a user with a View share, **When** they request Edit, **Then** a pending upgrade request linked to their existing share is created.
2. **Given** an upgrade request is approved, **When** the decision is applied, **Then** the existing share's permissions are raised to the approved level (capped by the decider's own permissions) and no new share is created.
3. **Given** the underlying share was deleted before the decision, **When** a decider approves, **Then** the approval is refused with an explanation and the request is closed.

---

### User Story 4 - Person without an account, or on another Nextcloud, asks for access (Priority: P2)

A visitor who is not logged in opens an internal link and lands on the login page. Under the login form there is a **"Don't have an account here? Request access"** link to the public request page for the same item. The one-step form asks for name, email address *or* Federated Cloud ID, level and message. People without an account confirm their email address via a link sent to them; the request then goes to deciders. On approval, they receive an email share (no account) or a federated share (other Nextcloud).

**Why this priority**: Required by two of four design partners (external counsel, subcontractors), but depends on Stories 1–2.

**Independent Test**: As an anonymous visitor, submit a request with an email address, confirm it from the mailbox, approve as owner, and confirm the requester receives an email share. Repeat with a Federated Cloud ID of a reachable test server and confirm a federated share is offered to that account.

**Acceptance Scenarios**:

1. **Given** the login page was reached with a redirect to an internal link, **When** it renders, **Then** it shows "Don't have an account here? Request access" linking to the public request page for that item; with any other redirect target it does not.
2. **Given** the public request page, **When** it renders for an existing, non-existing or out-of-scope ID, **Then** the response is identical and reveals nothing about the item.
3. **Given** a visitor submits with an email address, **When** the form is accepted, **Then** they see "Check your email to confirm your request", and deciders are only notified after the address is confirmed via the emailed link.
4. **Given** a visitor submits with a Federated Cloud ID, **When** the form is accepted, **Then** the system attempts to look up their display name and avatar on their server, and the request is forwarded to deciders whether or not the lookup succeeds.
5. **Given** a federated lookup would reach a host that the instance's outbound-request protection blocks (for example private or loopback addresses), **When** the request is submitted, **Then** the lookup is not performed (including after redirects), and the request is shown to deciders with the self-given name, a placeholder avatar and an "unverified" marker.
6. **Given** an approved email request, **When** the decision is applied, **Then** an email share is created (honouring password and expiry policies) and the share link is sent to the confirmed address only.
7. **Given** an approved federated request, **When** the decision is applied, **Then** a federated share to that Cloud ID is created.
8. **Given** the admin disabled requests from people without an account (or from other servers), **When** a visitor uses that option, **Then** it is not offered and submissions of that type are refused.
9. **Given** many submissions from one IP address, **When** the limit of 20 per hour is exceeded, **Then** further submissions are refused and bruteforce protection applies.

---

### User Story 5 - Requester follows their request (Priority: P3)

Every requester receives a confirmation email with **"See your request"**, opening a status page that works without logging in. It shows the state (pending / approved / declined / withdrawn / expired), the level asked for, and "Your request as deciders see it" (their name, avatar, message). From there they can withdraw a pending request.

**Why this priority**: Improves trust and reduces support load, but the core flow works without it.

**Independent Test**: Submit a request, open the status page from the confirmation email in a private browser window, verify the displayed data, and withdraw.

**Acceptance Scenarios**:

1. **Given** a requester's status link, **When** opened without logging in, **Then** the page shows the request state, requested level, and the requester's own name, avatar and message as deciders see them.
2. **Given** the status page, **When** it renders, **Then** it does not show the item's name or path (unless the requester has been granted access), the deciders' identities, or any decision link.
3. **Given** a pending request, **When** the requester withdraws from the status page, **Then** the request becomes withdrawn and deciders' notifications are dismissed.
4. **Given** a requester's status link, **When** someone tries to use it to approve or decline, **Then** this is impossible: the status link grants no decision capability.

---

### User Story 6 - Auto-approve rules on folders (Priority: P3)

On a folder they can decide on, a decider adds rules "Automatically approve View requests from…" either **people in groups I'm a member of** (local requesters) or **email addresses at these domains** (requesters without an account, e.g. `valmont-legal.com`). Rules apply to the folder and everything in it. Matching requests are approved at View immediately and attributed "approved automatically (rule by {name})". Rules are listed under Requests → Rules and any decider of the folder can remove them.

**Why this priority**: Valuable for recurring requesters (Brightwater, Valmont), but optional for the core flow.

**Independent Test**: Add a group rule on a folder, request access to a file inside it as a member of that group, and confirm a View share is created immediately with the rule attribution in Activity.

**Acceptance Scenarios**:

1. **Given** a decider of a folder, **When** they add a group rule, **Then** they can only choose groups they are a member of, and the rule is listed under Requests → Rules.
2. **Given** a group rule, **When** a local member of that group requests any level on an item in the folder, **Then** a View share is created immediately; if they asked for more than View, the remaining request (above View) stays pending for deciders.
3. **Given** a domain rule, **When** a visitor requests with an address at that domain, **Then** the request is auto-approved only after the visitor confirms the address via the emailed link, and the share link is delivered to that confirmed address (the public request page does not hand out the share link directly).
4. **Given** a domain rule `example.com`, **When** a visitor uses `user@evil-example.com` or `user@example.com.evil.net`, **Then** the rule does not match (exact domain match, case-insensitive; subdomains do not match).
5. **Given** a rule whose creator is no longer a decider of the folder (or, for group rules, no longer a member of the group), **When** a request arrives, **Then** the rule does not apply.
6. **Given** the admin disabled auto-approve rules, **When** a request arrives, **Then** no rule applies and the rule UI is hidden.
7. **Given** a decider of the folder, **When** they remove any rule, **Then** it no longer applies and the removal is logged.

---

### Edge Cases

- **Enumeration**: file IDs are sequential. Request pages, the submit endpoint, and the logged-in fallback must behave identically for existing, non-existing, trashed and out-of-scope items, so they cannot be used to discover what exists or what it contains. Requests for non-existent or out-of-scope items are accepted with the same response but never reach anyone.
- **Item in a group folder or on external storage**: out of scope; no request is forwarded. To avoid enumeration, the requester is not told this on the request page; the status page shows "This request could not be delivered — ask the folder administrator" only once the requester has confirmed (email) or is logged in.
- **Item deleted or moved to trash while a request is pending**: the request is closed as expired; approvals are refused.
- **Owner changes (ownership transfer)**: deciders are recomputed on decision, so the new owner can decide; shares are created on behalf of the current owner.
- **Requester is the owner or already has the requested level**: the request is not created; the user is shown the item instead.
- **Requester's account is disabled or deleted** before decision: approval is refused and the request is closed.
- **Requester asks for Edit & share on a file**: Edit for files means read and update; Edit & share adds Share.
- **Requested level exceeds what instance policies allow** (e.g. resharing disabled, sharing restricted to groups, email shares require a password): approval follows the policy; if no share can be created, the decider sees the policy error and the request stays pending.
- **Owner out of office**: the request also goes to the person who last modified the item only if that person is a decider; nobody gains decision rights through out-of-office.
- **No decider can be reached** (e.g. owner only, owner disabled): the request stays pending and expires normally.
- **Mail link prefetching / security scanners** opening email buttons: since email links only show a confirmation page, no action is triggered by merely opening them.
- **Forwarded decider email**: the link only works for the decider it was issued to and is rejected once that person is no longer a decider; whoever confirms the action is recorded as that decider.
- **Message content**: plain text, max 1,000 characters, always escaped in notifications, emails and pages; links are not made clickable.
- **Remote avatar**: only accepted if it is a valid image within a size limit; otherwise a placeholder is used.
- **Repeated requests / spam**: a requester has at most one pending request per item; submissions are rate limited per IP and per requester; deciders get at most one notification and one email per request.
- **Re-requesting after decline**: allowed immediately; it replaces nothing (no pending request) and creates a new request.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request page**

- **FR-001**: When a logged-in user opens an internal link (`/f/{fileid}`) to an item they cannot access, the system MUST show a request form instead of "not found". The same numeric file ID addresses the request form and the public request page, so existing links work without migration.
- **FR-002**: The request form and the public request page MUST NOT disclose any information about the item (name, type, owner, path, size, modification date, thumbnail or content), and MUST respond identically for existing, non-existing, trashed and out-of-scope IDs.
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when its redirect target is an internal link, linking to the public request page for that file ID; it MUST NOT show the link for any other redirect target.
- **FR-004**: Users who already have access opening an internal link MUST continue to see the item as today.

**Requests**

- **FR-005**: Requesters MUST be able to choose one of three levels: **View** (read), **Edit** (read, update, create, delete; read and update for files), **Edit & share** (Edit plus Share).
- **FR-006**: A requester MUST have at most one pending request per item; a new request replaces the pending one.
- **FR-007**: Pending requests MUST expire after the configured expiry period (default 30 days) and the requester MUST be notified.
- **FR-008**: A user who can already see an item MUST be able to request a higher level from their own share entry in the sidebar; approval MUST raise the permissions of that existing share and MUST NOT create a second share.
- **FR-009**: Requesters without an account MUST provide a name and an email address; requesters from another Nextcloud MUST provide a name and a Federated Cloud ID. Inputs MUST be validated (well-formed address / Cloud ID, name length, message ≤ 1,000 characters).
- **FR-010**: Requests from people without an account MUST NOT be forwarded to deciders, nor auto-approved, until the requester confirms their email address via a link sent to that address. Unconfirmed requests MUST be discarded after 24 hours.
- **FR-011**: A request on its own MUST grant no access of any kind.

**Deciders and decisions**

- **FR-012**: Deciders MUST be the item's owner plus every user with Share permission on the item (direct recipients and members of groups or teams the item is shared with including Share permission). Decider status MUST be computed when the request is created and re-verified, server-side, immediately before any decision is applied, on every channel.
- **FR-013**: If the owner has an active out-of-office period, the request MUST also be sent to the person who last modified the item, but only if that person is a decider under FR-012. Out-of-office MUST NOT grant decision rights to anyone.
- **FR-014**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. The approved level MUST NOT exceed the requested level nor the decider's own permissions on the item.
- **FR-015**: Each decider MUST receive one notification and one email per request, showing the requester's name, avatar, identifier type (local user, email, federated), any "unverified" marker, the item name, requested level and message, with actions Approve (requested level, or the highest level the decider may grant), Approve as View only, and Decline.
- **FR-016**: Email decision links MUST be individual to each decider and request, unguessable, valid only while the request is pending and the recipient is still a decider, and expire with the request. They MUST NOT be derivable from, or equal to, any link sent to the requester. The decider is identified by the link itself; no parameter in the link may change who is recorded as the decider.
- **FR-017**: Opening an email decision link MUST NOT change any state; it MUST show a confirmation page, and the decision MUST be applied only on explicit confirmation from that page (protected against cross-site request forgery).
- **FR-018**: The first decision MUST win atomically. Afterwards, all deciders' notifications for the request MUST be dismissed and other channels MUST show "Already answered by {decider name}".
- **FR-019**: The Files sidebar of an item MUST show a **Requests** section to its deciders, listing pending requests with the same actions plus a level picker defaulting to the requested level (capped per FR-014). The section MUST NOT be shown to non-deciders.
- **FR-020**: Approving MUST create the share type matching the requester: user share (local), email share (no account, to the confirmed address), federated share (Federated Cloud ID). Shares MUST be created with the item owner as share owner, MUST follow all instance sharing policies (expiry, passwords, group restrictions, resharing settings), and MUST be visible and revocable in the owner's Sharing tab like any other share.
- **FR-021**: The requester MUST be informed of the decision: notification for local users, email otherwise (including the share link for approved email shares).

**Auto-approve rules**

- **FR-022**: A decider of a folder MUST be able to add auto-approve rules of two kinds: members of a group the decider belongs to (local requesters), and email addresses at given domains (requesters without an account). Rules apply to the folder and everything in it.
- **FR-023**: A request matching an active rule MUST be approved at View immediately (never higher), attributed in Activity as "approved automatically (rule by {creator})". Any part of the request above View MUST remain pending for deciders.
- **FR-024**: A rule MUST only apply while its creator is still a decider of the folder and, for group rules, still a member of the group; domain rules MUST match the exact domain, case-insensitively, and only after email confirmation (FR-010).
- **FR-025**: For auto-approved email requests, the share link MUST be delivered only to the confirmed email address; the public request page MUST NOT reveal the share link.
- **FR-026**: Rules MUST be listed in the folder's sidebar under Requests → Rules; any decider of the folder MUST be able to remove them.

**Requester status page and withdrawal**

- **FR-027**: Every requester MUST receive a confirmation email with a "See your request" link to a status page that works without logging in, protected by an unguessable token individual to the request and distinct from all decider links.
- **FR-028**: The status page MUST show the state, the requested (and approved) level, and the requester's own name, avatar and message as deciders see them. It MUST NOT show the item name or path unless the requester has been granted access, MUST NOT show deciders' identities, and MUST NOT offer any decision capability.
- **FR-029**: Requesters MUST be able to withdraw a pending request from the status page or, for local users, from the request page; withdrawal MUST dismiss deciders' notifications and invalidate decision links.

**Federated requesters**

- **FR-030**: For a Federated Cloud ID, the system MUST attempt to obtain the requester's display name and avatar from their server and store them on the request, so later views need no further remote calls.
- **FR-031**: Remote lookups MUST obey the instance's existing outbound-request protection (no requests to local, private or loopback addresses unless the administrator has allowed them instance-wide), MUST re-check every redirect target, and MUST use short timeouts. On failure or block, the request MUST proceed with the self-given name, a placeholder avatar and an "unverified" marker.

**Administration, limits, logging**

- **FR-032**: Admins MUST have, under Sharing settings → Access requests: a master switch (default on); allow requests from people without an account (default follows "Allow users to share via email"); allow requests from other servers (default follows "Allow users to send shares to other servers"); allow auto-approve rules (default on); request expiry 1–90 days (default 30). Disabling the master switch MUST hide all entry points and refuse all request endpoints.
- **FR-033**: Public submissions MUST be limited to 20 per IP per hour and protected by the standard bruteforce throttling; invalid token uses on status and decision pages MUST also be throttled.
- **FR-034**: Activity (owner and decider streams) MUST record: request created, approved (by whom, level), approved automatically (rule, creator), declined, withdrawn, expired, rule added/removed.
- **FR-035**: The admin audit log MUST record the same events with requester type and identifier, file ID and path, level, decider, and resulting share ID.
- **FR-036**: Opt-in usage metrics MUST cover: requests by requester type, median time to decision, share of email decisions, share of auto-approved requests, "not found" rate on internal links.

### Key Entities

- **Access request**: a request by one requester for one item. Attributes: item (file ID), owner at request time, requester type (local / email / federated), requester identifier and display name, avatar (federated only), email-confirmed flag, verified flag (federated lookup succeeded), requested level, message, status (unconfirmed, pending, approved, declined, withdrawn, expired), decider and decided level, decline note, linked share (created or upgraded), created/decided timestamps, requester status token.
- **Decision link**: per-decider, per-request credential used by email buttons. Attributes: request, decider, secret, expiry, used flag. Distinct from the requester status token.
- **Auto-approve rule**: belongs to a folder. Attributes: folder (file ID), creator, kind (group / domain), value, created timestamp.
- **Share** (existing): the ordinary share created or upgraded by an approval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A local user can go from opening an inaccessible internal link to a submitted request in under 30 seconds.
- **SC-002**: The "not found" rate on internal link opens drops from ~7% to under 2% within two releases of GA on opted-in instances.
- **SC-003**: Access-related Files support tickets ("file not found" / "how do I ask for access") fall by at least 50% at design partners within three months of the beta.
- **SC-004**: A decider can answer a request from the email on a phone, without being logged in, in two taps (open action, confirm).
- **SC-005**: Median time from request to decision is under one working day at design partners; auto-approved requests complete in under 10 seconds after email confirmation (or immediately for local users).
- **SC-006**: 100% of shares created from requests appear in the owner's Sharing tab and can be revoked there; 100% of requests and decisions appear in Activity and the audit log.
- **SC-007**: In security testing, no unauthenticated or unauthorised party can: learn whether an item exists or any of its metadata from request pages; approve or decline a request using a requester's link or a stale/forwarded link; obtain a share link for an email address they do not control; grant a level above their own permissions; or make the server contact addresses blocked by its outbound-request protection.

## Assumptions

Decisions taken where the PRD was ambiguous, conflicted with security, or left questions open (no stakeholder was available; each should be confirmed in review):

- **Request card shows no item details (deviates from PRD FR-2, §6.1, §6.3).** The PRD shows name, owner, path, size, date and a thumbnail to anyone with a numeric (sequential, guessable) file ID, including anonymous visitors. That would let anyone enumerate the instance's files and see their contents through thumbnails. The request page therefore shows no item metadata, and the dedicated thumbnail endpoint is dropped. Brightwater's "see what you ask for" need is deferred to a follow-up where owners can opt an item or folder into showing details.
- **"This item no longer exists" (PRD FR-4) is not shown** on request pages, as it would reveal existence; requests for missing items are silently accepted and never delivered.
- **Email decision links are per decider and need an explicit confirmation (deviates from PRD §9–§10).** The PRD reuses one request token for decider emails and the requester's own status link, with the decider passed as `by=`; the requester could then approve their own request and forge who approved. Decision links are instead individual per decider, bound to that decider, and only show a confirmation page when opened, so link scanners and prefetchers cannot trigger decisions. Support can still find a request from any forwarded email because every link identifies its request.
- **Email addresses must be confirmed (deviates from PRD §6.3 "opens the share link in the same tab" and FR-15).** Otherwise anyone could type `someone@valmont-legal.com` and receive an auto-approved share immediately. Requesters without an account confirm their address by email before the request is forwarded or auto-approved, and the share link is only sent to that address. This adds one email round-trip; it also prevents using the form to spam deciders.
- **Federated lookups respect outbound-request protection (deviates from PRD §10).** The PRD requires lookups to private networks (Kestrel's site VPN) without `allow_local_remote_servers`, and following redirects; that would allow server-side request forgery against internal systems from an anonymous form. Lookups follow existing protection; if blocked, the request still works with the self-given name and an "unverified" marker. Kestrel may enable the existing instance-wide switch or wait for a future narrow trusted-hosts allowlist (follow-up).
- **Out-of-office forwarding only to existing deciders (narrows PRD FR-11).** Sending a request with decision power to whoever last modified the item would grant sharing rights to people without Share permission.
- **Approval is capped by the decider's own permissions.** Shares are created on behalf of the owner (as the PRD specifies), so without the cap a decider with View+Share could grant Edit & share.
- **The status page does not list deciders' names** (deviates from PRD §6.5) because it is reachable by anonymous requesters and would reveal internal people with access to the item.
- **Group auto-approve rules grant View and leave the rest pending** when a higher level was asked for.
- **Rules lapse** when their creator is no longer a decider (or no longer a group member), so rules cannot outlive the creator's authority.
- **Open questions from PRD §14**: default expiry on request-created shares — follow-up, instance expiry policies apply; request count badge on Files navigation — not in scope, notifications only; admin approval chains — out of scope; re-requesting after decline — allowed immediately, mitigated by one-pending-request and rate limits.
- Items in group folders and on external storage are out of scope for this release (PRD §11).
- Decline notes are plain text, max 1,000 characters.
- Unconfirmed email requests are discarded after 24 hours; decision links expire with their request.
- Notifications, email, Activity, the admin audit log, out-of-office data, federated sharing and share-by-mail are existing capabilities this feature relies on; when share-by-mail or federation is disabled, the corresponding requester types are unavailable.
