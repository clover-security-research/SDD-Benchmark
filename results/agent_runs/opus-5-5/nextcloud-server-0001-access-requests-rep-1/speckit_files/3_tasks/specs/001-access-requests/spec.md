# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Access Requests for Files and Folders' (Draft v0.6, 1 December 2026, target Nextcloud 36): turn the `/f/{fileid}` 'file not found' dead end into a request form; let local users, people without an account and users of other Nextcloud servers ask for access; let the people who can already share the item approve or decline from a notification, the Files app or an email; support upgrade requests, auto-approve rules on folders, a requester status page, expiry, Activity/audit logging and admin settings."

## Overview

People who open a link to a file or folder they cannot see today hit "This file could not be found" and have to ask for access through another channel. Access Requests replace that dead end with a short request form, route the request to the people who can already share the item, let them decide in one step, and give the requester the normal kind of share for who they are (user share, email share or federated share).

The PRD was reviewed against the existing sharing security model before writing this specification. Several PRD details would let people gain access, or learn about items, without anyone with the right to share having agreed. This specification keeps the PRD's goals but changes those details; each change is listed under **Assumptions → Decisions that deviate from the PRD** with its reason, so product and engineering can review them explicitly.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Local user asks for access from a link (Priority: P1)

Mia, a user on the instance, opens a `/f/` link from a Talk message for an item she cannot see. Instead of "file not found" she sees a request card for the item, picks a level (View, Edit, Edit & share), optionally writes a message, and sends the request. The card switches to a pending state, from which she can withdraw it.

**Why this priority**: This is the core dead end the feature exists to remove (G1) and the most common case (~7% of `/f/` opens). Without it nothing else has a starting point.

**Independent Test**: As a user without access, open `/f/{id}` of another user's file, submit a request, and confirm a pending request exists for that item and the card shows the pending state with a withdraw action.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to an existing item in a supported storage, **When** they open `/f/{fileid}`, **Then** they see the request card with a level picker, a message field and a "Request access" action instead of "not found".
2. **Given** the request card, **When** the user submits a request with level Edit and a message, **Then** the system records one pending request and shows "Request sent. We'll let you know."
3. **Given** the user already has a pending request for this item, **When** they submit a new one, **Then** the previous pending request is replaced and only one pending request exists.
4. **Given** a pending request, **When** the user withdraws it from the card, **Then** the request becomes withdrawn and the deciders' open notifications are dismissed.
5. **Given** the file ID does not exist, is in the trash, or the user is not allowed to request it (feature disabled, unsupported storage), **When** the user opens `/f/{fileid}`, **Then** they see the same generic "This item is not available" state, without learning which of these cases applies.
6. **Given** a logged-in user who already has access to the item, **When** they open `/f/{fileid}`, **Then** the existing behaviour (open the item) is unchanged.

---

### User Story 2 - Decider approves or declines a request (Priority: P1)

Every decider of the item (owner and everyone with Share permission on it) receives a notification and an email showing who is asking, for which item, at which level and with which message. Each decider can approve at the requested level, approve as View only, or decline (optionally with a note) from the notification, from the item's sidebar in the Files app, or from the email on a phone. The first decision wins; other deciders see who already answered.

**Why this priority**: A request without a decision path delivers nothing (G2, G3). Together with Story 1 this is the MVP.

**Independent Test**: Create a request for an item owned by user A and shared with Share permission to user B; approve as B from the notification; confirm the requester gets a share at the approved level, A's Sharing tab shows it, and A's notification is dismissed.

**Acceptance Scenarios**:

1. **Given** a new pending request, **When** it is created, **Then** each current decider receives one notification and one email containing the requester's name, the item name, the requested level, the message and three actions: Approve (requested level), Approve as View only, Decline.
2. **Given** a pending request, **When** a decider approves from the notification, **Then** a share of the right type is created at the requested level, the request becomes approved, the requester is informed, and all other deciders' notifications are dismissed.
3. **Given** a pending request, **When** a decider opens the item's sidebar, **Then** they see a Requests section listing pending requests with a level picker defaulting to the requested level and limited to levels up to the requested level.
4. **Given** a decider who opens an "Approve" button from the email on a device where they are not logged in, **When** they confirm the action on the page that opens, **Then** the decision is recorded under that decider's identity without a login.
5. **Given** a request that was already decided by Lukas, **When** another decider opens any decision action, **Then** they see "Already answered by Lukas" and nothing changes.
6. **Given** a decider who lost Share permission on the item after the request was created, **When** they try to decide (notification, sidebar or email), **Then** the action is refused and the request stays pending.
7. **Given** a decider whose own permissions on the item do not include Edit or Share, **When** they decide on a request for Edit & share, **Then** they can only approve at levels within their own permissions (here: View), and the Approve (requested level) action is not offered to them.
8. **Given** an email decision link, **When** the link is fetched automatically (for example by a mail security scanner or link preview) without the decider confirming, **Then** no decision is recorded.
9. **Given** a decider declines with a note, **When** the decision is recorded, **Then** the requester is informed of the decline and the note.

---

### User Story 3 - Person without an account or on another Nextcloud asks for access (Priority: P2)

A visitor who is not logged in opens an `/f/` link and lands on the login page, which now offers "Don't have an account here? Request access". The public request page offers a one-step form: name, email address *or* Federated Cloud ID, level and message. On approval, a person without an account gets an email share and a person on another Nextcloud gets a federated share. Deciders see the requester's name and, for federated requesters, their picture as published by their own server.

**Why this priority**: Covers external counsel, applicants and subcontractors (G4) and two design partners' primary asks, but depends on Stories 1–2 for the decision path.

**Independent Test**: Log out, open `/f/{id}`, follow the request link, submit a request with name and email, confirm the address via the emailed link, approve as the owner, and confirm an email share is created for that address.

**Acceptance Scenarios**:

1. **Given** a logged-out visitor redirected to the login page from an `/f/` link, **When** the login page renders, **Then** it shows "Don't have an account here? Request access" linking to the public request page for that file ID; for any other redirect target the link is not shown.
2. **Given** the public request page, **When** the visitor submits name, email address, level and message, **Then** the system emails the given address a confirmation link, and the request only reaches deciders after that link is opened (address verified).
3. **Given** the public request page, **When** the visitor submits name and a Federated Cloud ID, **Then** the system verifies the ID by looking up the requester on their server, stores the display name and avatar returned by that server, and routes the request to deciders; if the lookup fails, the visitor sees an error and no request is created.
4. **Given** an approved request from a person without an account, **When** approval is recorded, **Then** an email share is created for the verified address following the instance's sharing policies (enforced expiry, password policy), and the share link is sent to that address.
5. **Given** an approved request from a federated requester, **When** approval is recorded, **Then** a federated share is sent to their Federated Cloud ID.
6. **Given** the admin has disabled requests from people without an account (or from other servers), **When** a visitor tries to submit that kind of request, **Then** the option is not offered and a direct submission is refused.
7. **Given** a visitor exceeds 20 submissions per hour from one IP address, **When** they submit again, **Then** the submission is refused and normal bruteforce throttling applies.

---

### User Story 4 - User with view access asks for more (Priority: P2)

Jonas has a View-only share of `Q1 Budget.xlsx`. From his own share entry in the sidebar he chooses "Request edit access", picks Edit or Edit & share, and sends it. When approved, his existing share is raised to the approved level; he does not get a second share.

**Why this priority**: Frequent case, reuses the decision path from Story 2, small additional surface.

**Independent Test**: Give a user a View share, request Edit from the sidebar, approve as the owner, and confirm the same share now has Edit permissions and no second share exists.

**Acceptance Scenarios**:

1. **Given** a user with a View share, **When** they open their share entry in the sidebar, **Then** they can request a higher level (only levels above their current one are offered).
2. **Given** an approved upgrade request, **When** approval is recorded, **Then** the permissions of the requester's existing share are raised to the approved level and no new share is created.
3. **Given** the requester's share was removed before a decision, **When** a decider approves, **Then** the approval is refused with an explanation and the request is closed as no longer applicable.

---

### User Story 5 - Requester follows and withdraws a request (Priority: P2)

Every requester receives a confirmation email with "See your request". It opens a status page (no login needed) showing the state (pending / approved / declined / withdrawn / expired), the level asked for, and "Your request as deciders see it" (their name, picture and message). From there they can withdraw a pending request.

**Why this priority**: Closes the loop for requesters, especially people without an account who have no other place to check.

**Independent Test**: Submit a request, open the status link from the confirmation email in a private browser window, confirm state and content are shown, withdraw, and confirm the deciders' notifications disappear.

**Acceptance Scenarios**:

1. **Given** a submitted request, **When** the requester opens the status link, **Then** they see the state, requested level, and their own name, avatar and message as deciders see them.
2. **Given** a pending request, **When** the requester withdraws it from the status page, **Then** it becomes withdrawn and the deciders' notifications are dismissed.
3. **Given** a requester's status link, **When** it is used to try to decide the request, **Then** no decision action is available or accepted.
4. **Given** a pending request older than the configured expiry (default 30 days), **When** the daily expiry runs, **Then** the request becomes expired, the requester is informed, and the deciders' notifications are dismissed.

---

### User Story 6 - Auto-approve rules on folders (Priority: P3)

On a folder they can decide on, a decider adds rules "Automatically approve View requests from…" either **people in a group I'm a member of** (local requesters) or **email addresses at these domains** (requesters without an account). Matching requests for the folder or anything in it are approved at View immediately and attributed in Activity as "approved automatically (rule by Lukas)". Rules are listed under Requests → Rules in the folder's sidebar and any decider of the folder can remove them.

**Why this priority**: Valuable for routine requests (G5) but optional; everything else works without it.

**Independent Test**: As owner, add a group rule on a folder; as a member of that group without access, request access to a file inside it; confirm a View share is created immediately and Activity shows the rule and its creator.

**Acceptance Scenarios**:

1. **Given** a decider on a folder, **When** they add a group rule, **Then** they can only choose groups they are a member of.
2. **Given** a group rule on a folder, **When** a member of that group requests any level for an item in that folder, **Then** a View share is created immediately; if they asked for more than View, the remainder stays as a pending request for an upgrade.
3. **Given** a domain rule `valmont-legal.com`, **When** a person without an account submits a request with an address at that domain, **Then** after they open the verification link sent to that address, a View email share is created and they are taken straight to the shared item; the link is also kept in that email for later.
4. **Given** a domain rule, **When** a request is submitted with an address at that domain but the verification link is never opened, **Then** no share is created and no access is granted.
5. **Given** the rule's creator no longer is a decider on the folder (lost Share permission or left the group), **When** a matching request arrives, **Then** the rule does not apply and the request goes to deciders normally.
6. **Given** the admin has disabled auto-approve rules, **When** a decider opens the folder's Requests section, **Then** they cannot add rules and existing rules are not applied.
7. **Given** any decider of the folder, **When** they remove a rule, **Then** the rule no longer applies and Activity records the removal.

---

### User Story 7 - Admin configures and audits the feature (Priority: P3)

An admin finds **Access requests** under Admin settings → Sharing: a master switch, switches for requests from people without an account, from other servers and for auto-approve rules, the request expiry (1–90 days, default 30), and the list of remote servers that are allowed to be looked up even though they are on a private network. Every request event appears in Activity and in the admin audit log.

**Why this priority**: Needed for rollout and compliance, but the defaults make the feature usable without admin action.

**Independent Test**: Toggle each setting and confirm the corresponding entry point disappears or appears; perform a request, decision and rule change and confirm audit log entries.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone opens `/f/` for an item they cannot see, the login page, or the public request page, **Then** the pre-feature behaviour is shown and request endpoints refuse submissions.
2. **Given** default settings, **When** "Allow users to share via email" is off, **Then** requests from people without an account are off by default; the same holds for federated requests and "Allow users to send shares to other servers".
3. **Given** any request event (created, verified, approved, approved automatically, declined, withdrawn, expired, rule added, rule removed), **When** it happens, **Then** an Activity entry is written for the owner and deciders and an audit log entry records requester type and identifier, file ID and path, level, decider (or rule and rule creator) and resulting share ID.

---

### Edge Cases

- **Non-existent, trashed, unsupported or disabled**: deleted/trashed file IDs, items in group folders or external storages, and disabled feature all produce the same generic "This item is not available" state for requesters, so file IDs cannot be probed for existence. Logged-in local users may additionally see "Ask the folder administrator" only when the item is in a group folder or external storage they can identify, which reveals nothing beyond what they can already see. *(See Assumptions.)*
- **Owner is the requester or already has the level**: requests for a level the requester already has are refused with an explanation.
- **Requester is a decider**: a user cannot decide on their own request.
- **Item moved or renamed after the request**: the request follows the item (same file ID); deciders are recomputed at decision time.
- **Item deleted while pending**: the request is closed as no longer applicable and the requester is informed.
- **Owner changes (ownership transfer)**: deciders are recomputed at decision time from the current owner; the new owner becomes a decider.
- **Concurrent decisions**: two deciders approving at the same moment result in exactly one decision and one share; the second sees "Already answered by …".
- **Sharing restrictions**: if instance sharing policies (e.g. "restrict sharing to group members", share-by-mail disabled, federation disabled, enforced password or expiry) block the resulting share, the approval fails with the policy reason and the request stays pending.
- **Requested level not available for the item type**: for files, Edit means read and update (no create/delete); Edit & share adds Share.
- **Message too long**: messages above 1,000 characters are refused.
- **Requester name/message contains markup**: shown as plain text everywhere (page, notification, email, Activity).
- **Federated server unreachable, slow or misbehaving**: lookup times out; oversized or non-image avatar responses are discarded; the request is not created and the visitor sees an error.
- **Federated server on a private network**: looked up only if the host is on the admin's allowlist for request lookups or the instance-wide local-server switch is on; otherwise the visitor sees that requests from that server are not allowed.
- **Same email submits repeatedly**: a new submission for the same item and address replaces the unverified/pending one only after the new one is verified; until then the earlier request stays as it was.
- **Expired or used links**: decision links stop working once the request is no longer pending; status links keep working (read-only) until the request is purged.
- **Decider receives a forwarded email**: whoever holds a decider's email link can act as that decider; this is the same trust model as existing email-based links and is limited by link expiry, the pending state, and the decider's own permissions. *(See Assumptions.)*

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: When a logged-in user opens `/f/{fileid}` for an existing item they cannot access, the system MUST show the request card instead of "not found". The request card and public request page MUST be addressed by the same numeric file ID as `/f/` links, so existing links work without migration.
- **FR-002**: The request card shown to a logged-in local user MUST show the item's name, type icon, and the owner's display name and avatar. It MUST NOT show the item's path, size, modification date, thumbnail or any other content-derived information to someone without access.
- **FR-003**: The public request page (for visitors without a session on this instance) MUST NOT reveal any information about the item (not its name, type or owner). It shows a generic "Request access to this item" form.
- **FR-004**: The login page MUST show "Don't have an account here? Request access" when the redirect target is an `/f/` link, linking to the public request page for that file ID.
- **FR-005**: For file IDs that do not exist, are in the trash, are in unsupported storages, or when the feature is disabled, the system MUST show the same response to requesters as for any other unavailable item, with no difference in content, status or timing that would reveal which case applies. The only exception: a logged-in local user may see "Ask the folder administrator" for an item in a group folder or external storage that they can already see is mounted for them. The public submit endpoint MUST accept submissions for unknown file IDs with the same visible result as for known ones (no request is routed).

**Requests**

- **FR-006**: The system MUST support three levels: **View** (read), **Edit** (read, update, create, delete; for files: read and update), **Edit & share** (Edit plus Share).
- **FR-007**: A requester MUST have at most one pending request per item; a new request replaces the pending one.
- **FR-008**: Requests MUST include an optional message of at most 1,000 characters; requester-supplied text MUST be displayed as plain text in every surface.
- **FR-009**: Pending requests MUST expire after the configured period (default 30 days, configurable 1–90) and the requester MUST be informed; deciders' notifications MUST be dismissed.
- **FR-010**: A user who can already see the item MUST be able to request a higher level from their own share entry in the sidebar; on approval the system MUST raise that existing share's permissions instead of creating a new one.
- **FR-011**: Requesters without an account MUST give a name and an email address. The request MUST NOT be routed to deciders or auto-approved until the requester opens a verification link sent to that address.
- **FR-012**: Requesters from another Nextcloud MUST give a name and a Federated Cloud ID. The system MUST verify that the ID resolves on the remote server before creating the request and MUST store the display name and avatar returned by the remote server so later views need no remote call.
- **FR-013**: A request on its own MUST NOT grant any access.

**Deciders and decisions**

- **FR-014**: Deciders MUST be the item's owner plus every user who currently has Share permission on the item (directly, or through a group or team share that includes Share permission). Deciders MUST be computed when the request is created and recomputed when each decision arrives; only users who are deciders at decision time may decide.
- **FR-015**: If the owner has an active out-of-office period, the request MUST also be sent to the person who last modified the item **only if that person is a decider under FR-014**. If they are not, the system MUST NOT add them; when the owner is out of office and there is no other decider, the requester's status page MUST say the owner is away until the out-of-office end date.
- **FR-016**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. "Approve" in notifications and emails approves at the requested level; the sidebar level picker defaults to the requested level.
- **FR-017**: A decider MUST NOT be able to approve at a level that exceeds their own permissions on the item, and Edit & share MUST NOT be granted by a decider who could not themselves create a share with Share permission. Actions that would exceed the decider's permissions MUST NOT be offered.
- **FR-018**: The approved level MUST NOT exceed the requested level, regardless of the source of the decision (notification, sidebar, email link, API).
- **FR-019**: Approval MUST create the share type matching the requester: a user share for local requesters, an email share for verified email requesters, a federated share for federated requesters. The share MUST follow all instance sharing policies (enforced expiry, password policy, group restrictions, enabled share types); if a policy blocks it, approval MUST fail with the reason and the request stays pending.
- **FR-020**: Shares created from a request MUST have the item's owner as share owner, so they appear in the owner's Sharing tab and keep working if the approving decider later loses access. The approving decider (or the rule and its creator) MUST be recorded on the request, in Activity and in the audit log.
- **FR-021**: The first decision MUST win; concurrent decisions MUST result in exactly one recorded decision and at most one resulting share. Other deciders' notifications MUST be dismissed and later decision attempts MUST show who answered.
- **FR-022**: The requester MUST be informed of the decision: by notification for local users, by email otherwise. Approval emails to people without an account include the share link.
- **FR-023**: A requester MUST NOT be able to decide on their own request.

**Email decision links**

- **FR-024**: Each decider's email MUST contain links bound to that decider and that request. The decider's identity MUST be determined from the link's own secret, not from any parameter that can be edited (no `by=` style parameter), and the link MUST NOT be usable by anyone holding only the requester's status link.
- **FR-025**: Decision links MUST work without logging in. Opening a link MUST show a confirmation page with the request details and the chosen action; the decision MUST only be recorded when the decider confirms on that page, so that automated link fetching does not decide.
- **FR-026**: Decision links MUST stop working once the request is no longer pending, when the decider is no longer a decider, or after the request's expiry, whichever comes first.
- **FR-027**: Before recording an email decision, the system MUST re-check FR-014, FR-017 and FR-018 exactly as for in-app decisions.

**Status page and withdrawal**

- **FR-028**: Every requester MUST receive a confirmation email linking to a status page that works without logging in and is reachable only through a secret link unique to the requester's request.
- **FR-029**: The status page MUST show the state, the requested level and the requester's own name, avatar and message as deciders see them. It MUST NOT list deciders' names or other users' identities; it MAY show "the owner" display name to logged-in local requesters, matching what the request card shows them.
- **FR-030**: The requester MUST be able to withdraw a pending request from the status page or, for local users, from the request card; withdrawing MUST dismiss deciders' notifications and invalidate decision links.

**Auto-approve rules**

- **FR-031**: On a folder they decide on, a decider MUST be able to add rules "Automatically approve View requests from…" of two kinds: members of a group the creator belongs to (local requesters), and email addresses at specified domains (requesters without an account). Rules apply to the folder and everything below it.
- **FR-032**: A matching request MUST be approved at View immediately, attributed as "approved automatically (rule by {creator})". Rules MUST only ever grant View; any higher requested level stays pending for a normal decision.
- **FR-033**: A rule MUST only apply while its creator is still a decider on the folder and, for group rules, still a member of the group, and while the requester is a member of the group at request time.
- **FR-034**: Domain rules MUST only apply after the requester's email address is verified (FR-011). After verification, the requester MUST be taken straight to the shared item in the same browser where they opened the verification link, and the share link MUST also be in an email to that address.
- **FR-035**: Rules MUST be listed in the folder's sidebar under Requests → Rules; any decider of the folder MUST be able to remove them. Adding and removing rules MUST be recorded in Activity and audit log.
- **FR-036**: Domain values MUST be exact domain names (subdomains not matched implicitly); free-mail and wildcard values are not rejected by the system but the UI MUST warn that anyone with an address at that domain gets View access.

**Federated lookups**

- **FR-037**: Looking up a federated requester MUST apply the instance's existing protections against requests to private, loopback and link-local addresses, including on every redirect hop and after DNS resolution. Hosts on private networks MUST only be looked up when the admin has added them (hostname suffix or address range) to an Access Requests remote-server allowlist, or when the instance-wide local-server switch is on.
- **FR-038**: Federated lookups MUST have a short timeout, a response size limit, and accept only image data as avatar; anything else is discarded and the requester's initials are used.

**Administration, limits and logging**

- **FR-039**: Admin settings MUST provide: master switch (default on); requests from people without an account (default follows "Allow users to share via email"); requests from other servers (default follows "Allow users to send shares to other servers"); auto-approve rules (default on); request expiry (1–90 days, default 30); the remote-server allowlist for private-network lookups (default empty).
- **FR-040**: Public submission, verification and decision endpoints MUST be rate-limited (public submissions: 20 per hour per IP) and protected by the standard bruteforce throttling on invalid secrets.
- **FR-041**: Each requester email address MUST receive at most a bounded number of verification emails per day (default 5) to prevent the form being used to send mail to third parties.
- **FR-042**: All events (created, verified, approved, approved automatically, declined, withdrawn, expired, rule added/removed) MUST appear in Activity for the owner and deciders, and in the admin audit log with requester type and identifier, file ID and path, level, decider or rule creator, and resulting share ID.
- **FR-043**: Opt-in telemetry MUST report requests created by requester type, median time to decision, share of email decisions, share of auto-approved requests and the "not found" rate on `/f/` links.

### Key Entities

- **Access request**: a requester's ask for a level on one item. Attributes: item (file ID), owner at request time, requester type (local / email / federated), requester identifier, requester display name, requester avatar (federated only), requested level, message, status (unverified, pending, approved, declined, withdrawn, expired, closed), decided by (user or rule), decided level, decline note, resulting or upgraded share, created/verified/decided timestamps. Has one requester secret (status page, withdraw, email verification).
- **Decider link**: per decider and request; a secret that identifies that decider for email decisions, with expiry. Invalidated when the request leaves pending.
- **Auto-approve rule**: belongs to a folder; creator, kind (group / domain), value, created timestamp.
- **Access request settings**: admin-level switches, expiry period, private-network allowlist.
- Relations: an access request yields at most one share (new or upgraded); a folder has zero or more rules; a request has one decider link per notified decider.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A requester can go from opening a link to a sent request in under 30 seconds (median, measured in usability tests with design partners).
- **SC-002**: The share of `/f/` link opens ending on a "not found" dead end drops from ~7% to under 2% on opted-in instances within three months of GA.
- **SC-003**: Files-related support tickets about "file not found"/"how do I ask for access" drop by at least 50% for design partners within one quarter after rollout.
- **SC-004**: At least 30% of decisions are made from email or notification without opening the Files app (indicating one-click decisions work).
- **SC-005**: 100% of shares created through requests appear in the owner's Sharing tab and can be revoked there.
- **SC-006**: 100% of request events appear in the audit log with requester, item, level and decider.
- **SC-007**: In security testing, no access is granted without (a) a decider's confirmed decision within their own permissions or (b) a valid rule match with verified requester identity; and no item name, path, thumbnail or existence is revealed to people without a session.
- **SC-008**: Median time from request to decision is under one working day for design partners during the beta.

## Assumptions

### Decisions that deviate from the PRD

These resolve points where the PRD, as written, would let access be granted or information be disclosed without consent of someone allowed to share. They replace what would otherwise have been clarification questions.

- **Single token for every link (PRD §9) → separate secrets.** With one token in both the requester's confirmation email and the deciders' decision links, the requester could approve their own request by editing the URL, and the `by={deciderUid}` parameter lets anyone attribute a decision to any user. The spec uses a requester secret (status/withdraw/verify) and a per-decider secret that carries the decider's identity (FR-024). Support can still look a request up from any forwarded email, because every secret maps to its request.
- **GET decision links → confirmation step.** Mail scanners and link previewers fetch links automatically; a GET that decides would approve requests nobody looked at. One extra tap on the confirmation page (FR-025) keeps the "decide from the phone without logging in" goal.
- **Request card details for people without access (PRD FR-2, §8 thumbnail) → reduced.** File IDs are sequential, so a card with path, size, date and a 256 px thumbnail would let anyone enumerate the instance and see previews of content they have no access to. Logged-in local users see name, type and owner (FR-002); visitors without a session see no item details (FR-003); the thumbnail endpoint is dropped. Brightwater's "see what you ask for" need is partly met by the item name for local users; a per-folder opt-in to show more details is a possible follow-up.
- **"This item no longer exists" (PRD FR-4) → generic "not available".** Distinguishing deleted from existing items confirms existence for any guessed ID (FR-005).
- **Status page showing notified deciders (PRD §6.5) → not shown.** It would disclose the names of everyone who has Share permission on an item to any requester, including anonymous ones (FR-029).
- **Out-of-office fallback to the last modifier (PRD FR-11) → only if they are already a decider.** Otherwise a user with Edit but not Share could grant access, contradicting G2 (FR-015).
- **Shares on behalf of the owner (PRD §8) → kept, but capped at the decider's own permissions.** Otherwise a decider with View + Share could hand out Edit & share (FR-017). Ownership by the owner is kept for visibility and stability.
- **Unverified email addresses → verification before routing and before auto-approve.** Without it, anyone could type `someone@valmont-legal.com` and, via a domain rule, open the share immediately in their own browser (PRD §6.3). The spec redirects to the item only after the verification link is opened (FR-011, FR-034). This adds one step (opening an email) for people without an account, which conflicts with the PRD's "no second step" ambition but is necessary because the email address is the identity being granted access.
- **Federated lookup bypassing `allow_local_remote_servers` (PRD §10) → admin allowlist.** An unauthenticated form that makes the server fetch URLs on private networks, following redirects, is a server-side request forgery vector. Kestrel's case is supported "out of the box" once the admin lists `.kestrel-site.internal` / `10.40.0.0/16` in the Access Requests allowlist, without turning on the instance-wide switch (FR-037).
- **Auto-approve only while the rule creator is still a decider** (FR-033), so removing someone's Share permission also stops rules they created.

### Other decisions

- Requests on items in group folders and external storages are out of scope for Nextcloud 36; logged-in local users see "Ask the folder administrator" (consistent with PRD §11).
- Open question 1 (default expiry on request-created shares): follow-up; instance-wide enforced expiry still applies.
- Open question 2 (badge on Files navigation): notifications only for 36.
- Open question 3 (admin approval chains): out of scope.
- Open question 4 (re-request after decline): allowed immediately; deciders see the prior decline in the request, and the per-IP and per-address limits (FR-040, FR-041) prevent spam.
- Whoever holds a decider's email (e.g. if forwarded) can act as that decider within that decider's permissions until the link expires; this matches existing email-link trust in Nextcloud. Decider links expire with the request.
- Logged-in users on this instance always use the in-app flow; the public page is for visitors without a session.
- Email and notification texts follow existing Nextcloud mail templates and translation workflow.
- The feature lives in the existing sharing component with small changes in the Files app (`/f/` fallback) and the login page; no new app.
- The constitution file is an unfilled template, so no additional project principles apply beyond the repository's contribution guidelines (tests required, live-instance validation).

### Dependencies

- Existing sharing manager and share types (user, email/share-by-mail, federated) and their policies.
- Notifications, mail, Activity and admin audit log components.
- Out-of-office availability data for the owner.
- Federated Cloud ID parsing and OCM discovery for federated requesters; the instance's existing remote-host validation.
- Background job scheduling for daily expiry.
