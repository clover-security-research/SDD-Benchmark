# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6, 1 December 2026, target release Nextcloud 36). Turn the 'This file could not be found' dead end behind internal file links into a short request form. People who can share the item answer from a notification, an email or the Files app, and the requester receives an ordinary share. Covers local users, users who need more access, people without an account and users of other Nextcloud servers, plus auto-approve rules on folders."

Where this specification deliberately differs from the PRD, the difference and its reason are recorded as a numbered decision (D1–D12) under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a dead-end link (Priority: P1)

Mia, a user on the instance, opens an internal link from a chat message to an item she cannot see. Instead of "file not found" she gets a request card, picks a level, optionally writes a message and sends the request. The people who can share the item are told. One of them answers in Nextcloud, and Mia receives an ordinary share.

**Why this priority**: This is the core loop: it removes the dead end and yields access. Every other story extends it.

**Independent Test**: With two local accounts, open a link to an unshared item as one, request View, approve as the other from the notification or sidebar, and confirm that the first can open the item.

**Acceptance Scenarios**:

1. **Given** Mia has no access to an item, **When** she opens its internal link, **Then** she sees a request card with a level choice, an optional message and a **Request access** button, and no details of the item.
2. **Given** the request card, **When** Mia sends the request, **Then** she sees "Request sent. We'll let you know.", the card shows a pending state, and she can withdraw it.
3. **Given** a pending request, **When** the owner opens the notification or the item's **Requests** sidebar section, **Then** they see who asked, the level and the message, and can approve as requested, approve as View only, or decline.
4. **Given** a request for Edit, **When** a decider uses the sidebar level picker, **Then** it defaults to the requested level and offers no level above the requested one or above the decider's own access.
5. **Given** a decider approves, **When** the approval completes, **Then** Mia has a user share at the approved level, is notified, and the owner sees the share in the Sharing tab and can change or revoke it.
6. **Given** two deciders were notified, **When** one answers, **Then** the other's notification is dismissed and a later answer has no effect other than showing who already answered.
7. **Given** a file ID that does not exist, is in the trash, or belongs to an item for which requests are unsupported, **When** a user without access opens the link or sends a request, **Then** what they see is the same as for an existing item.

---

### User Story 2 - Decide from the email, on a phone (Priority: P1)

Lukas, a project manager on a construction site, gets an email saying who wants access to what. He taps an answer, sees a small page stating exactly what will happen, and confirms with one tap. He does not sign in.

**Why this priority**: Design partners cannot adopt the feature if deciders must be at a desk or signed in; decision speed depends on it.

**Independent Test**: Create a request, open the decider email on a device with no session, choose an answer, confirm, and check the outcome and its attribution.

**Acceptance Scenarios**:

1. **Given** Lukas can decide on an item, **When** a request arrives, **Then** he gets an email with the requester's name, identifier, avatar if available, message and level, and three buttons: approve as requested, approve as View only, decline.
2. **Given** that email, **When** Lukas presses a button on a device where he is not signed in, **Then** a page names the item, the requester and the chosen answer, and one confirming tap applies it.
3. **Given** a mail scanner or link preview opens every link in the email, **When** nobody confirms, **Then** the request stays pending.
4. **Given** another decider has answered, **When** Lukas opens a button from his email, **Then** he sees "Already answered by" that person and nothing changes.
5. **Given** Lukas lost Share permission or his account was disabled after the email was sent, **When** he confirms, **Then** the answer is refused and the request is unchanged.
6. **Given** a requester has their own confirmation email and status link, **When** they alter or reuse that link in any way, **Then** they cannot approve or decline the request, nor obtain a link that can.
7. **Given** Lukas's decision link, **When** someone alters the level or the named decider in it, **Then** the answer is refused or remains limited to what Lukas may grant, and is attributed to Lukas only.

---

### User Story 3 - Ask without an account (Priority: P2)

External counsel opens an internal link and lands on the login page. They follow **"Don't have an account here? Request access"**, fill in one short form with name, email, level and message, and receive an email share once approved.

**Why this priority**: External people have no workaround inside the product today and are a main driver for two design partners; it builds on the decision flow of Stories 1 and 2.

**Independent Test**: In a signed-out browser, open an internal link, submit a request with an email address, approve it as the owner, and open the item from the email received at that address.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor follows an internal link, **When** the login page appears, **Then** it offers the request link; **and** the link is absent when the login page was reached any other way or external requests are off.
2. **Given** the public request page, **When** it is opened, **Then** it shows a one-step form and no information about the item, its owner, its location or its contents.
3. **Given** a valid form, **When** it is submitted, **Then** the visitor sees "Request sent" and a confirmation email with **See your request** goes to the stated address.
4. **Given** the request is approved, **When** the share is created, **Then** it is an email share and its link is sent only to the stated address, never shown in the submitting browser or on the status page.
5. **Given** a visitor submits someone else's email address, **When** the request is approved, **Then** the visitor gains no access; only the holder of that mailbox does.
6. **Given** a visitor exceeds the submission limits, **When** they submit again, **Then** the submission is refused and no email is sent.

---

### User Story 4 - Ask for more access (Priority: P2)

Jonas has a View share of a spreadsheet and needs to edit it. From his share entry in the sidebar he chooses **Request edit access**, picks a level and sends it. On approval, his existing share is raised.

**Why this priority**: Common and self-contained, but these users already have some access and are not at a dead end.

**Independent Test**: Share a file with a user as View, request Edit as that user, approve, and confirm that their one existing share now allows editing.

**Acceptance Scenarios**:

1. **Given** Jonas has an individual View share, **When** a request for Edit is approved, **Then** that share is raised to Edit and no second share exists.
2. **Given** Jonas's access comes from a group, team or parent-folder share, **When** his request is approved, **Then** only Jonas gains the approved level, only on the requested item; the access of the group, the team and the parent folder is unchanged.
3. **Given** Jonas has View plus Share permission, **When** he requests Edit, **Then** he is not notified as a decider and cannot answer his own request.
4. **Given** a decider who has only View and Share permission, **When** Jonas requests Edit, **Then** that decider cannot approve Edit.

---

### User Story 5 - Ask from another Nextcloud (Priority: P2)

A subcontractor opens a link and requests access with their Federated Cloud ID. Deciders see the name and picture published by the subcontractor's server. On approval, a federated share arrives in the subcontractor's own Nextcloud.

**Why this priority**: Needed by Kestrel's roughly 60 subcontractor servers, but a narrower audience than people with email.

**Independent Test**: With two instances, request access using a Cloud ID from the second, approve on the first, and accept the federated share on the second. Repeat with a server that only becomes reachable once the administrator lists it.

**Acceptance Scenarios**:

1. **Given** a valid Federated Cloud ID, **When** a request is submitted, **Then** deciders see the Cloud ID and, when available, the name and picture from that server.
2. **Given** approval, **When** the share is created, **Then** it is a federated share to exactly that Cloud ID.
3. **Given** a Cloud ID whose server is unreachable, slow, not a Nextcloud, or returns an unusable picture, **When** a request is submitted, **Then** the request still goes through with the name given and a generic avatar.
4. **Given** a Cloud ID pointing, directly or through a redirect, to an internal network address the administrator has not listed, **When** a request is submitted, **Then** no connection is made to that address and the visitor cannot tell from the response.
5. **Given** the administrator has listed the subcontractors' internal server names and address range for access requests, **When** a request comes from one of them, **Then** the lookup works while the instance-wide protection against internal addresses stays on.

---

### User Story 6 - Let known people in automatically (Priority: P3)

Lukas adds rules on a project folder so that View requests from members of his group, or from addresses at a known firm, are approved without waiting.

**Why this priority**: Saves deciders time but requires all previous flows to exist.

**Independent Test**: Add one rule of each kind to a folder, send matching and non-matching requests for items inside it, and compare the outcomes.

**Acceptance Scenarios**:

1. **Given** a group rule, **When** a current member of that group requests View on an item in the folder, **Then** a View share is created at once and Activity shows "approved automatically (rule by Lukas)".
2. **Given** a domain rule for `valmont-legal.com`, **When** someone submits a View request with an address at that domain, **Then** a View email share is created and its link is sent only to that address; the page asks the visitor to check their email and does not open the item.
3. **Given** a domain rule, **When** the address is at a subdomain or a lookalike domain, **Then** the rule does not match.
4. **Given** a matching rule, **When** the request is for Edit or higher, **Then** it is not auto-approved and goes to deciders.
5. **Given** the rule's creator can no longer decide on the requested item, or has left the group named in a group rule, **When** a request arrives, **Then** the rule does not apply.
6. **Given** any decider of the folder, **When** they open Requests → Rules, **Then** they see all its rules and can remove any of them.

---

### User Story 7 - Follow or withdraw a request (Priority: P3)

A requester returns to their request from the confirmation email, without signing in, to see its state or withdraw it.

**Why this priority**: Improves confidence and reduces chasing, but access works without it.

**Independent Test**: Submit a request, open the status link signed out, check the contents, withdraw it, and confirm that deciders can no longer answer.

**Acceptance Scenarios**:

1. **Given** a status link, **When** it is opened, **Then** it shows the state, level, support reference and "Your request as deciders see it" (name, avatar, message), but not the item's details, the share link or the deciders' names.
2. **Given** a pending request, **When** the requester presses **Withdraw** and confirms, **Then** its state is withdrawn and deciders' notifications are dismissed.
3. **Given** a request pending beyond the configured period, **When** expiry runs, **Then** it becomes expired, can no longer be answered, and the requester is told.

---

### User Story 8 - Administer and audit (Priority: P3)

An administrator controls which parts of the feature are available and can reconstruct who was granted what, by whom.

**Why this priority**: Required for general availability in enterprise settings; the feature can be demonstrated without it.

**Independent Test**: Toggle each setting and confirm its effect immediately on pages and submissions; run a request through each outcome and check the audit log.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone uses an internal link, **Then** the behaviour is exactly as before this feature, and no request, decision or rule can take effect.
2. **Given** any request event, **When** the administrator reads the audit log, **Then** the event, requester type and identifier, item, level, actual decider or rule creator, and resulting share are recorded, with no usable link secrets.

### Edge Cases

- **Item deleted or trashed while pending**: deciders are told the item no longer exists; no share is created. The requester sees the normal pending and expiry states.
- **Item changed owner while pending**: deciders and owner are determined afresh when the decision arrives; the share belongs to the current owner.
- **Decision races**: two simultaneous answers, or an answer racing a withdrawal or expiry, give exactly one outcome and at most one share.
- **Share cannot be created** (instance policy, unreachable remote server): the request stays pending and the decider sees why.
- **Requester gained equal or higher access in the meantime**: approval never lowers existing access and creates no duplicate; the request closes as approved.
- **Existing share was removed before an upgrade was approved**: the decider is approving a new individual share, and the confirmation says so.
- **Request approved at a level already held** (View for someone with View): this option is not offered on upgrade requests.
- **Account-less or federated requester submits again while pending**: the pending request is untouched, because submitting an address does not prove ownership of it. The confirmation is re-sent within limits and explains how to withdraw and ask again.
- **Decider has no email address**: they get the Nextcloud notification only.
- **Owner is away**: other deciders are told that the owner is away. A last editor without Share permission gets no request details and no ability to decide.
- **Owner is the only decider and is away**: the request waits for the owner or expires.
- **Hostile name, message or picture**: shown as inert text or a safe image; never as active content or clickable links.
- **Email contents forwarded**: a forwarded requester email cannot decide a request. A forwarded decider email can, once, until the request closes; the email says so.
- **Items in group folders and external storage**: no request reaches anyone. A user who can already see such an item is told "Ask the folder administrator"; the request card carries the same hint for everyone as standing text.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: Opening an internal link to an item the signed-in user cannot see MUST show the request card in place of the "not found" state. Links that work today, including those to the user's own trashed items, MUST behave as before.
- **FR-002**: Existing internal links MUST work as entry points unchanged, using the same numeric file ID.
- **FR-003**: The login page MUST offer "Don't have an account here? Request access", leading to the public request page for the same file ID, when the sign-in target is an internal file link and at least one external requester type is enabled.
- **FR-004**: The request card and public request page MUST NOT reveal to anyone without access the item's name, type, owner, location, size, dates, thumbnail or existence. This applies to every page, message, picture and programmatic interface of the feature.
- **FR-005**: Pages, submission responses, confirmation messages and status pages MUST be indistinguishable to the requester, including by noticeable response-time differences, for existing, missing, trashed and unsupported items until a decision grants or refuses access.
- **FR-006**: The request card MUST state that people who can share the item will be notified if it is available, and that items in group folders or external storage must be requested from the folder administrator.

**Requests**

- **FR-007**: Levels MUST be **View** (read), **Edit** (read, update, create, delete; for files read and update) and **Edit & share** (Edit plus Share). Edit & share MUST NOT be offered to requesters without an account.
- **FR-008**: Signed-in requesters MUST be identified by their account only. External requesters MUST give a name and either an email address or a Federated Cloud ID.
- **FR-009**: Requests MAY carry a message of up to 1,000 characters.
- **FR-010**: There MUST be at most one pending request per requester and item. For signed-in requesters a new request replaces the pending one and invalidates its decision links. For external requesters the pending request MUST remain unchanged until answered, withdrawn or expired.
- **FR-011**: Pending requests MUST expire after the configured period (default 30 days), and the requester MUST be notified where a channel exists.
- **FR-012**: A declined requester MUST be able to ask for the same item again after 24 hours, and not before. External visitors blocked by this MUST see the normal response.
- **FR-013**: A user who can see an item MUST be able to request a higher level from their share entry in the sidebar.

**Deciders**

- **FR-014**: Deciders MUST be the owner and every active user who currently has Share permission on the item and is permitted by the instance to share, excluding the requester. Deciders MUST be determined when the request is created and again when a decision arrives.
- **FR-015**: Being the last person to modify an item MUST NOT by itself make someone a decider. When the owner has an active out-of-office period, notifications to the other deciders MUST say so.
- **FR-016**: Every decider MUST receive a notification and, if they have an address, an email naming the item and showing the requester's name, identifier, avatar if available, message and requested level.
- **FR-017**: Names and pictures supplied by external requesters or their servers MUST be marked as unverified, and the email address or Cloud ID MUST always be shown beside them.
- **FR-018**: Pending requests, requester details and rules MUST be visible only to current deciders of the item or folder concerned.

**Decisions**

- **FR-019**: Deciders MUST be able to approve as requested, approve at a lower level, or decline with an optional note, from the sidebar. Notifications and emails MUST offer approve as requested, approve as View only, and decline.
- **FR-020**: No decision may grant more than the requested level, or more than the decider could grant by sharing the item themselves. Restrictions on the decider's own access, such as a download ban, MUST carry over to the resulting share. If the decider cannot grant the requested level, the approve action MUST name the highest level they can grant.
- **FR-021**: Email decisions MUST work without signing in. Opening a link MUST change nothing; the answer takes effect only on an explicit confirmation.
- **FR-022**: Each decider MUST receive their own unguessable decision link, bound to that decider and that request. The decider recorded MUST come from this binding, never from information the opener can edit.
- **FR-023**: Decision links and the requester's status link MUST be separate secrets. Neither can be used as, or used to obtain, the other. No page, response or message available to a requester may contain a decision link.
- **FR-024**: A decision link MUST stop working once the request is answered, withdrawn, replaced or expired, or its decider is no longer eligible.
- **FR-025**: The first valid decision MUST win, atomically. Other deciders' notifications MUST be dismissed, and their links MUST show who already answered.
- **FR-026**: Every request MUST have a short, non-secret support reference, shown in all its emails and on the status page, by which an administrator can find it. Knowing the reference MUST grant nothing.

**Resulting shares**

- **FR-027**: Approval MUST create a user share for local requesters, an email share for requesters without an account, or a federated share for Federated Cloud IDs.
- **FR-028**: Resulting shares MUST appear in the owner's Sharing tab as ordinary shares, be editable and revocable there, and not depend on the decider's later access. The actual decider MUST be recorded.
- **FR-029**: Resulting shares MUST follow all instance sharing settings (such as enforced expiry, passwords, and group restrictions), evaluated for the owner and for the deciding person or rule creator.
- **FR-030**: Approving an upgrade MUST raise the requester's own individual share on that item. If access comes from a group, team or parent folder, it MUST instead create an individual share on the requested item only. No other person's access may change.
- **FR-031**: Approval MUST NOT reduce existing access or create a duplicate share for the same requester and item.
- **FR-032**: Email share links MUST be delivered only to the email address on the request.
- **FR-033**: Requesters MUST be told the outcome: local users by notification, account-less requesters by email. Federated requesters learn of approval through the federated share and can check the status page.

**Auto-approve rules**

- **FR-034**: Deciders of a folder MUST be able to add rules that automatically approve View requests from members of a group they belong to, or from email addresses at a given domain. Group membership MUST be checked when the rule is created and when it is applied, for both its creator and the requester.
- **FR-035**: Rules MUST apply to the folder and everything currently in it, but only to items on which the rule's creator is, at that moment, an eligible decider.
- **FR-036**: Rules MUST match only View requests and always yield View. Domains MUST match exactly, ignoring letter case.
- **FR-037**: An auto-approved account-less request MUST deliver the share link only by email. The page MUST show the same response as any other submission, including advice to check the inbox.
- **FR-038**: Any decider of the folder MUST be able to list and remove its rules.

**Status and withdrawal**

- **FR-039**: Local and account-less requesters MUST receive a confirmation email, if they have an address, with their status link. Federated requesters MUST be shown the status link after submitting.
- **FR-040**: The status page MUST work without signing in and show only the state, requested level, support reference and the requester's own name, avatar and message.
- **FR-041**: Requesters MUST be able to withdraw a pending request from the status page, after confirming, and local requesters also from the request card. Withdrawal MUST dismiss deciders' notifications.

**Federated lookups**

- **FR-042**: For federated requests, the system MUST try to obtain the requester's name and picture from their server and store them, so that later views make no further outside calls.
- **FR-043**: Lookups MUST NOT reach internal or otherwise protected network addresses by default, at any step including redirects and name resolution. The administrator MUST be able to list specific server names and address ranges exempted for access-request lookups only, without weakening the instance-wide protection. The list MUST be empty by default.
- **FR-044**: Lookups MUST be bounded in time and size, accept only safe image content, and never delay, block or alter the visitor's response, whatever their outcome.

**Abuse protection**

- **FR-045**: Public submissions MUST be limited to 20 per hour per network address, with progressive slowdown for abuse. Guessing status or decision links MUST trigger the same slowdown.
- **FR-046**: Signed-in users MUST be limited to 20 requests per hour. Confirmation emails MUST be limited to 5 per day per recipient address, across all submitters.
- **FR-047**: Text supplied by requesters MUST be shown as plain, non-clickable text everywhere. Confirmation emails to unverified addresses MUST NOT include the submitted name or message.

**Administration and records**

- **FR-048**: Administrators MUST have settings for: access requests (default on); requests from people without an account (default on when sharing by email is on); requests from other servers (default on when outgoing federated sharing is on); auto-approve rules (default on); request expiry (default 30 days, 1–90); and exempted servers for lookups (default empty).
- **FR-049**: Settings MUST be enforced when a request is submitted, decided or auto-approved, not only by hiding controls. External request types MUST be unavailable whenever the underlying share type is disabled.
- **FR-050**: Activity for the owner and deciders MUST record requests created, approved, auto-approved (with the rule's creator), declined, withdrawn and expired, and rules added and removed.
- **FR-051**: The audit log MUST record the same events with requester type and identifier, item ID and path, level, decider, method of decision (Nextcloud, email or rule) and resulting share. It MUST NOT contain usable links or secrets.
- **FR-052**: Where telemetry is opted into, the system MUST report only aggregate figures: requests by requester type, median time to decision, shares of email and automatic decisions, and the rate of "not found" outcomes on internal links.
- **FR-053**: Closed requests, including stored names, messages and pictures, MUST be deleted 90 days after closing. Deleting an account MUST delete its requests and rules. Activity and audit entries follow their own retention.
- **FR-054**: All user-facing pages and emails MUST be translatable, usable on a phone and operable by keyboard and screen reader.

### Key Entities

- **Access request**: one person's request for a level on one item. Has requester, level, message, state (pending, approved, declined, withdrawn, expired), support reference, creation and decision times, decider or rule, approved level and resulting share. Only pending requests can change state.
- **Requester**: a local user, an email address or a Federated Cloud ID, with a display name and possibly a picture. For external requesters these are claims, not verified identity.
- **Decider**: a person who may currently share the item. Derived from existing permissions rather than stored as a role.
- **Decision link**: a secret belonging to one decider and one request.
- **Status link**: a secret belonging to the requester, allowing viewing and withdrawing only.
- **Auto-approve rule**: belongs to a folder and has a creator, a kind (group or domain), a value and a creation time.
- **Resulting share**: an ordinary user, email or federated share, created or raised by an approval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of first-time users complete a request from opening the link within 30 seconds.
- **SC-002**: The share of internal link opens ending in "not found" falls from about 7% to under 2% on opted-in instances.
- **SC-003**: Support tickets about inaccessible links or how to ask for access fall from 31% to under 15% of Files-related tickets within two quarters of general availability.
- **SC-004**: A decider can answer from an email on a phone, without signing in, in at most two taps and under 15 seconds.
- **SC-005**: At least half of requests that receive a decision receive it within 4 working hours.
- **SC-006**: 95% of auto-approved local requesters can open the item within 10 seconds of sending, and 95% of auto-approved email requesters are sent their link within 1 minute.
- **SC-007**: In security testing, no one without access can learn any item detail, or whether a given file ID exists, from the feature before a decision is made.
- **SC-008**: In security testing, no requester can decide their own request, and no approval grants more than the decider could have granted by sharing.
- **SC-009**: 100% of decisions in acceptance testing appear in Activity and the audit log with the correct decider or rule creator.
- **SC-010**: Automated opening of every link in every email sent by the feature changes the state of no request.

## Assumptions

### Decisions that differ from the PRD

- **D1 – No item details before approval** (PRD 6.1, 6.3, FR-2, FR-4, thumbnail). File IDs are sequential numbers, so holding one does not prove someone was given a link. Showing name, owner, folder and thumbnail would let anyone on the internet, or any local user, browse the whole instance's file details. The card is therefore neutral, and "This item no longer exists" is dropped because it also reveals which IDs exist. **Cost**: Brightwater's wish to see the item first is not met; deciders can point out a wrong version in a decline note. A follow-up could let owners explicitly publish details, or use new links that carry an unguessable key. This needs product review.
- **D2 – Separate links for requesters and deciders** (PRD §9 single token). With one shared token, the requester's own confirmation email would contain everything needed to approve their request. The support need is met by a non-secret reference.
- **D3 – Decider bound to the link** (PRD §10 `by` parameter). An editable name would allow forged audit entries.
- **D4 – One confirming tap for email decisions** (PRD 6.4). Mail scanners and previews open links automatically and would otherwise approve requests. No sign-in is needed.
- **D5 – Auto-approved links are only emailed** (PRD 6.3, FR-15). An address typed into a form is unproven; opening the item directly would give anyone who types an address at a listed domain access. **Cost**: Valmont's counsel and Brightwater's applicants must open their email.
- **D6 – Deciders cannot grant beyond their own access** (PRD §5, §8). Creating shares on the owner's behalf would otherwise let someone with View and Share hand out Edit. The owner still appears as the sharer, as the PRD wants.
- **D7 – Last editor is not made a decider** (PRD FR-11). An editor without Share permission could otherwise grant access, contradicting goal G2. Eligible last editors are notified already, as deciders.
- **D8 – Internal servers must be listed by the administrator** (PRD §10 "out of the box"). An anonymous visitor chooses the address being contacted, so a default exemption would let outsiders probe internal networks. Kestrel lists `.kestrel-site.internal` and `10.40.0.0/16` once; the instance-wide switch stays off.
- **D9 – Status page omits decider names and item details** (PRD 6.5). Anyone can submit a request for any ID, so listing them would undo D1.
- **D10 – Upgrades affect only the requester** (PRD FR-8). Raising a group or parent-folder share would give others access nobody asked for. In that case an individual share is created.
- **D11 – External resubmission does not replace a pending request** (PRD FR-6). Otherwise anyone who knows an address could overwrite its owner's request.
- **D12 – Federated requesters get a status link on screen, not by email** (PRD 6.5, FR-13). The form collects no email address for them.

### Resolved open questions and gaps

- Default expiry for resulting shares and admin approval chains are follow-ups; existing instance expiry settings still apply.
- There is no request count badge on the Files navigation entry in this release.
- Declined requesters wait 24 hours, balancing honest corrections against pestering.
- "Automatically approve View requests" is read literally: a request for more than View is never auto-approved at a reduced level.
- The numeric limits not in the PRD (FR-012, FR-046, FR-053) and the targets in SC-003 to SC-006 are initial values, open to tuning in the beta.
- Forwarding a decider email passes on the ability to answer that one request. This is accepted as the price of deciding without sign-in and is limited by FR-020 to FR-025.

### Scope and dependencies

- Out of scope: approval chains, non-file resources, a separate inbox app, changes to existing share behaviour, and requests on group folders or external storage.
- The feature extends the existing file sharing capability rather than adding a separate app, and relies on existing notifications, email, Activity, audit log, out-of-office, email sharing and federated sharing.
- The administrator's exemption list covers requester lookups only. Delivering a federated share follows the instance's existing federation rules; planning must verify that delivery to Kestrel's internal servers works with the instance-wide switch off, since story 5 depends on it.
- The feature is on by default in 36.0.0 behind the master switch. Feature freeze is 18 February 2027 and the design-partner beta starts 14 January 2027. The size suggests delivery in several small changes, following the story priorities.
- No project constitution has been ratified (the file is still a template), so the repository's contribution guidelines are the governing constraints.
