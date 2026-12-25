# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders" (Draft v0.6, Lea Hoffmann, 1 December 2026, target release Nextcloud 36). References such as "PRD FR-6" or "PRD §6.3" point to that document.

> **For reviewers**: this specification deliberately departs from the PRD in several places, mostly where a described mechanism would let people see or grant access they are not entitled to. Each departure is listed under [Deviations from the PRD](#deviations-from-the-prd) and needs product sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A colleague asks for access and a decider answers (Priority: P1)

Mia opens an internal link to an item she can't see. Instead of "file not found" she gets a request card, picks a level, adds a message and sends the request. The people who can share the item (the deciders) are notified. Lukas approves from his notification or from the item's sidebar, and Mia gets an ordinary share.

**Why this priority**: It removes the dead end behind most of the support tickets and is a complete feature on its own.

**Independent Test**: With two local accounts and an unshared file, open the file's internal link as the second account, send a request, approve it as the owner, and check that the second account can open the file at the approved level.

**Acceptance Scenarios**:

1. **Given** Mia has no access to an item, **When** she opens its internal link, **Then** she sees a request card with a level choice, an optional message and a **Request access** button, and no details about the item unless its owner has chosen to show them.
2. **Given** Mia has sent a request, **When** she opens the link again, **Then** the card shows the request as pending and lets her withdraw it.
3. **Given** a pending request for Edit, **When** a decider who can edit and share the item approves it, **Then** Mia gets an Edit share, is notified, and the share appears in the owner's Sharing tab.
4. **Given** a decider who can view and share but not edit, **When** they open a request for Edit, **Then** they can approve View or decline, but cannot approve Edit.
5. **Given** two deciders, **When** both answer, **Then** only the first answer takes effect and the second person sees who already answered.
6. **Given** a decider lost Share permission after being notified, **When** they try to answer, **Then** the answer is refused and the request stays pending.
7. **Given** a link to an item that does not exist, **When** Mia opens it and sends a request, **Then** the wording is identical to that for an item she can't see.

---

### User Story 2 - Deciding from the email on a phone (Priority: P1)

A project manager on a construction site receives an email about a request. They tap **Approve**, see a page summarising who gets access to what, and tap once to confirm. They never log in.

**Why this priority**: Deciders are often away from a desk. Without this, requests stall and the old workaround returns.

**Independent Test**: Send a request, open the decider's email on a device with no session, tap a button, confirm, and check the share and its attribution.

**Acceptance Scenarios**:

1. **Given** a decider email, **When** the decider taps **Approve** and confirms, **Then** the request is approved without a login and the decision is attributed to that decider.
2. **Given** a decider email, **When** a mail scanner or link preview opens every link in it, **Then** nothing is decided.
3. **Given** a requester holding every link and email they were sent, **When** they try to use them to decide the request, **Then** it is impossible.
4. **Given** a decider's link, **When** someone alters it to name another decider or a higher level, **Then** it is refused or has no effect on attribution or level.
5. **Given** the request was already answered, withdrawn, replaced or expired, **When** a decider taps a button, **Then** they see its current state (such as "Already answered by Lukas") and nothing changes.

---

### User Story 3 - Asking without an account (Priority: P2)

External counsel opens an internal link and lands on the login page. They follow **"Don't have an account here? Request access"**, fill in a one-step form, and receive an email share once approved.

**Why this priority**: It extends the feature to external partners, a main ask of two design partners, and depends on the decision flow above.

**Independent Test**: In a private browser window, follow the link from the login page, submit a request by email address, approve it as the owner, and open the item from the email received.

**Acceptance Scenarios**:

1. **Given** a visitor sent to the login page by an internal link, **When** the page loads, **Then** the request link is shown and leads to the public request page for the same item.
2. **Given** the public request page, **When** the visitor submits name, email address, level and message, **Then** they see "Request sent" and receive a confirmation email with a link to the status page.
3. **Given** an approved request, **When** the decision is made, **Then** the access link goes only to the email address on the request.
4. **Given** a visitor trying many item numbers, **When** they compare the pages and responses, **Then** they cannot learn names, owners, folders, thumbnails, or which numbers exist, except for items whose owner chose to show details publicly.
5. **Given** requests from people without an account are turned off, **When** a visitor reaches the login page, **Then** the request link is absent and the form does not accept such requests.

---

### User Story 4 - Asking for more access (Priority: P2)

Jonas can view `Q1 Budget.xlsx` and needs to edit it. He asks from his share entry in the sidebar. On approval, his own access is raised.

**Why this priority**: A common need, but these users are not at a complete dead end.

**Independent Test**: Share a file View-only with a user, request Edit as that user, approve, and check that they still have one share, now with Edit.

**Acceptance Scenarios**:

1. **Given** Jonas has a direct View share, **When** his Edit request is approved, **Then** that share is raised to Edit and no second share is created.
2. **Given** Jonas has access only through a group, team or parent folder share, **When** his request is approved, **Then** only Jonas gets more access, only to the requested item, and nobody else's access changes.
3. **Given** Jonas can already share the item and asks for a higher level, **When** deciders are determined, **Then** Jonas is not one of them and cannot answer his own request.

---

### User Story 5 - Auto-approving routine requests (Priority: P3)

A lecturer adds a rule to a course folder so that View requests from the course group are approved at once. A practice manager adds a rule for a known law firm's email domain.

**Why this priority**: It saves effort on frequent requests, but the feature works without it.

**Independent Test**: Add one rule of each kind, submit matching and non-matching requests, and compare results.

**Acceptance Scenarios**:

1. **Given** a group rule on a folder, **When** a member of the group asks for View on anything in it, **Then** they get View access immediately and Activity shows "approved automatically (rule by Lukas)".
2. **Given** a domain rule, **When** someone submits an address at that domain, **Then** the access link is sent to that address and never shown on the page.
3. **Given** a matching rule, **When** the request is for Edit or Edit & share, **Then** it waits for a decider.
4. **Given** the rule's creator can no longer share the folder, or has left the group named in the rule, **When** a request arrives, **Then** the rule does not apply.

---

### User Story 6 - Asking from another Nextcloud (Priority: P3)

A subcontractor gives their Federated Cloud ID on the public request page. Deciders see their name and picture, and approval creates a federated share.

**Why this priority**: Essential for one partner segment, and builds on the public request page.

**Independent Test**: With two servers, submit a request using a Cloud ID from the second one, approve it, and check that the share arrives there.

**Acceptance Scenarios**:

1. **Given** a valid Cloud ID on a publicly reachable server, **When** the request is submitted, **Then** deciders see the Cloud ID, display name and picture, and approval creates a federated share.
2. **Given** a Cloud ID on an internal network address the administrator has not listed, **When** the request is submitted, **Then** the server does not contact that address and the visitor sees no difference.
3. **Given** the administrator has listed the subcontractors' servers for access requests, **When** one of their users asks, **Then** lookup and share delivery work without allowing internal addresses for the rest of the instance.
4. **Given** the remote server is slow, unreachable or returns something other than a picture, **When** the request is submitted, **Then** it is still created, with a placeholder picture.

---

### User Story 7 - Following and withdrawing a request (Priority: P3)

A requester opens the status page from the confirmation email, checks the state and withdraws the request if it is no longer needed.

**Why this priority**: Reassures requesters and saves deciders' time, but isn't needed to get access.

**Independent Test**: Send a request, open the status link in a browser with no session, and withdraw it.

**Acceptance Scenarios**:

1. **Given** a status link, **When** it is opened without logging in, **Then** the page shows the state, the level asked for, and the requester's name, picture and message as deciders see them.
2. **Given** a pending request, **When** the requester withdraws it and confirms, **Then** it closes and deciders' notifications disappear.
3. **Given** a request that has not been approved, **When** the status page is open, **Then** it does not show the item's name, location, owner or deciders.

---

### User Story 8 - Administering the feature (Priority: P3)

An administrator turns access requests, or parts of them, on or off, sets the expiry, lists trusted internal servers and reviews requests in the audit log.

**Why this priority**: Defaults suit most instances, but regulated ones need control.

**Independent Test**: Change each setting and check that the related entry point, form and pending links follow it immediately.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone uses an entry point, email link or notification action, **Then** no request or decision is processed and internal links behave as they do today.
2. **Given** a request was decided, **When** the administrator reads the audit log, **Then** they find who asked, who decided, how, at what level, and the resulting share.

### Edge Cases

- **Item deleted or moved to trash while pending**: the request closes for deciders, and their links say it can no longer be answered. A requester without access keeps seeing it as pending until it expires, exactly as for an item that never existed (FR-007).
- **Owner changes while pending**: the current owner and current deciders apply.
- **No eligible decider**: the request is accepted, stays pending and expires; the requester is not told why.
- **Requester gains access another way**: approval never lowers or duplicates existing access. If they already have the requested level, the request closes.
- **Sharing rules forbid the share** (e.g. sharing limited to common groups): no share is created, the decider sees the reason, and the request stays pending.
- **Request replaced while a decider holds an old email**: old links never apply to the new request.
- **Two decisions at the same moment**: exactly one succeeds and at most one share is created.
- **Someone types another person's email address**: that person gets at most a limited number of neutral emails containing none of the submitter's text.
- **A name imitates a colleague** ("Lukas, IT"): deciders always see the real identifier and that the name is unverified.
- **Names and messages containing markup, links or line breaks**: shown as plain text everywhere.
- **Large groups with Share permission**: emails are capped; every decider can still answer in the sidebar.
- **Group folders and external storage**: not supported in this release and indistinguishable to requesters from an unknown item.
- **Email delivery fails**: the request remains valid and can be answered in Nextcloud.
- **Feature or requester type switched off while requests are pending**: they cannot be approved until it is switched on again. Existing shares are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: Opening an internal link as a signed-in user without access MUST show the request card instead of "not found". Existing links MUST work unchanged.
- **FR-002**: The login page MUST show "Don't have an account here? Request access" when the visitor came from an internal link and at least one kind of external request is allowed. It MUST lead to the public request page for that item.
- **FR-003**: By default, the request card and public request page MUST NOT reveal the item's name, type, owner, folder, size, date or thumbnail to anyone without access.
- **FR-004**: The owner MUST be able to choose, per file or folder, to show item details to people asking: **Nobody** (default), **Signed-in users**, or **Anyone with the link**. The choice on a folder covers its contents, and the screen MUST explain that links can be guessed. **Anyone with the link** MUST be offered only when the owner is allowed to create public links.
- **FR-005**: Where details are shown, the card MUST show name, type icon, owner display name and picture, size, last-modified date, thumbnail (type icon if there is none) and the folder path starting at the folder where the owner made the choice. Names of folders above it MUST NOT be shown.
- **FR-006**: Thumbnails MUST follow the same check as the rest of the card, applied each time one is requested.
- **FR-007**: Items that don't exist, are in the trash, are unsupported, or exist without shown details MUST get the same page, the same submission response and the same confirmation. Wording: "If this item exists and can be requested, the people who can share it will be asked."
- **FR-008**: A signed-in user opening the public request page MUST be taken to the signed-in flow. Anyone who already has access MUST be taken to the item.

**Requests**

- **FR-009**: Levels MUST be **View** (read), **Edit** (for folders: read, update, create, delete; for files: read, update) and **Edit & share** (Edit plus Share). **Edit & share** MUST NOT be offered to requesters without an account.
- **FR-010**: Signed-in requests MUST always be made as the signed-in account. Requesters without an account MUST give a name and one valid email address; federated requesters a name and a Federated Cloud ID.
- **FR-011**: Messages MUST be limited to 1,000 characters and names to 100. Both MUST be treated as untrusted plain text wherever they appear, including email subjects.
- **FR-012**: A requester MUST have at most one pending request per item. A new request from a signed-in user replaces their pending one.
- **FR-013**: A new public submission for an email address or Cloud ID with a pending request on the item MUST leave that request unchanged, because the submitter's identity is unverified. To change it, the requester withdraws it from the status page and asks again.
- **FR-014**: Pending requests MUST expire after the configured period (default 30 days), and the requester MUST be told.
- **FR-015**: After a decline, the same requester MUST wait 24 hours before asking for the same item again. Public submissions during that time MUST get the normal response.
- **FR-016**: A user who can see an item but lacks a higher level MUST be able to request it from their share entry in the sidebar.
- **FR-017**: A request on its own MUST NOT grant any access.

**Deciders and decisions**

- **FR-018**: Deciders MUST be the owner and every active local account that currently has Share permission on the item and is allowed to share on this instance. The requester MUST never be a decider on their own request.
- **FR-019**: Deciders MUST be determined when the request is created and checked again when a decision arrives, before anything changes, whichever way it arrives.
- **FR-020**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. The sidebar level picker defaults to the highest level that is both requested and allowed for that decider.
- **FR-021**: A decider MUST NOT grant more than they hold on the item at that moment, including any download restriction on their own access. Options above their limit MUST NOT be offered and MUST be refused if submitted.
- **FR-022**: Requests MUST be answerable from the notification, the item's sidebar (**Requests** section) and the email. For new access, each offers approve as requested, approve as View only, and decline. For upgrade requests, View only is not offered.
- **FR-023**: The first valid decision MUST win. Other notifications MUST be dismissed, and later attempts MUST show who already answered.
- **FR-024**: If the owner has an active out-of-office period, the local user who last modified the item MUST get a heads-up that a request is waiting, provided they still have access and are not the requester. Unless they are already a decider, it MUST carry no actions and MUST NOT include the requester's message or contact details.
- **FR-025**: All deciders MUST be able to see and answer requests in the sidebar. Notifications and emails for one request MUST go to at most 50 deciders: owner first, then direct recipients, then group and team members.
- **FR-026**: Pending requests and requester details MUST be visible only to the item's current deciders.

**Email decisions**

- **FR-027**: Decider emails MUST allow a decision without logging in. The email button opens a confirmation page showing requester, item and level; a decision MUST be made only by an explicit confirmation there, never by opening a link.
- **FR-028**: Each decider MUST get their own secret decision link, valid only for that decider and that exact request. Attribution MUST come from the link's secret, never from an editable value.
- **FR-029**: Decision links MUST stop working once the request is decided, withdrawn, replaced or expired, or when the decider no longer qualifies.
- **FR-030**: The requester's status link MUST be separate from decision links. Nothing sent or shown to a requester may allow, or help to derive, a decision.
- **FR-031**: Every email about a request MUST show a short reference number so support staff can find the request. The number MUST NOT grant access to anything.
- **FR-032**: Secret links MUST be unguessable, MUST NOT appear in logs, Activity or the audit log, and MUST NOT be passed to other sites by the pages they open. Repeated invalid attempts MUST be slowed down.

**Resulting shares**

- **FR-033**: Approval MUST create an ordinary share of the normal type: user share for local requesters, email share for people without an account, federated share for Cloud IDs.
- **FR-034**: Shares MUST be created on behalf of the item's owner, appear in the owner's Sharing tab, be editable and revocable there, and keep working if the decider later loses access.
- **FR-035**: Shares MUST follow all instance sharing rules, including expiry, passwords and group limits. Rules MUST be satisfied for both the owner and the decider, so creation on the owner's behalf never bypasses a restriction on the decider.
- **FR-036**: For an upgrade, if the requester has a direct personal share of that exact item, it MUST be raised to the approved level. Otherwise a personal share of the requested item MUST be created. Group, team and parent folder shares MUST NOT be changed.
- **FR-037**: Approving MUST NOT reduce existing access.
- **FR-038**: The requester MUST be told the outcome: by notification for local users, by email for requesters without an account, and on the status page for all. Federated requesters also receive the share on their own server.
- **FR-039**: An email share's access link MUST be delivered only to the address on the request, and never shown on the request page or status page.

**Auto-approve rules**

- **FR-040**: A decider of a folder MUST be able to add rules approving View requests from **people in a group they belong to** (local requesters) or **email addresses at a domain** (requesters without an account). Rules cover the folder and everything in it.
- **FR-041**: Rules MUST only match requests for View and only ever grant View. Higher requests wait for a decider.
- **FR-042**: A rule MUST apply only while its creator is a decider for the requested item and, for group rules, a member of the group. FR-021 and FR-035 apply as if the creator had approved.
- **FR-043**: Domain rules MUST match the exact domain, ignoring case. Subdomains and look-alike domains do not match. The screen MUST state that anyone with an address at the domain gets access.
- **FR-044**: The public page MUST respond identically whether or not a rule matched.
- **FR-045**: Rules MUST be listed in the folder's sidebar under Requests → Rules, visible to and removable by any decider of the folder.

**Status page**

- **FR-046**: Local requesters and requesters without an account MUST receive a confirmation email linking to the status page. Federated requesters, who give no email address, MUST be shown the link after submitting.
- **FR-047**: The status page MUST work without logging in and show the state, the level asked for, any decline note, and the requester's name, picture and message as deciders see them. It MUST NOT name the deciders.
- **FR-048**: Until a request is approved, nothing sent to a requester without access may reveal details withheld by FR-003, including via decline or expiry messages.
- **FR-049**: Requesters MUST be able to withdraw a pending request from the card or status page with an explicit confirmation. Withdrawing dismisses deciders' notifications.
- **FR-050**: Confirmation emails MUST NOT contain the submitted name or message.

**Federated requesters**

- **FR-051**: On submission, the system MUST look up the requester's display name and picture on their server and store them with the request, so later views don't contact it again.
- **FR-052**: Lookups MUST refuse internal, private and local addresses by default, for the initial address and every redirect. The check MUST apply to the address actually contacted.
- **FR-053**: Administrators MUST be able to list trusted internal servers (by host name or domain, and address range) for access requests only. A destination MUST match both. The list MUST apply only to lookups and to delivering shares from approved requests, MUST NOT depend on or change the instance-wide setting for local servers, and MUST never permit the server itself or link-local addresses.
- **FR-054**: Lookups MUST be limited in time (5 seconds in total), size (1 MB) and number of redirects (3). Only valid raster pictures may be stored, converted to a safe standard format.
- **FR-055**: A failed or refused lookup MUST NOT block the request or be visible to the submitter. Deciders see the Cloud ID with a placeholder picture.
- **FR-056**: Deciders MUST always see the requester's type and actual identifier (account, email address or Cloud ID). For external requesters, names MUST be marked as unverified.

**Abuse limits**

- **FR-057**: Public submissions MUST be limited to 20 per hour per network address, and signed-in submissions to 30 per hour per user. Request pages and thumbnails MUST also be rate-limited against bulk probing.
- **FR-058**: One external email address MUST receive at most 5 confirmation emails per day, and one item MUST have at most 100 pending external requests. Submissions over these two limits MUST get the normal response.

**Administration, logging and data**

- **FR-059**: Admin settings → Sharing → **Access requests** MUST offer:

  | Setting | Default |
  |---|---|
  | Allow access requests | On |
  | Allow requests from people without an account | On when sharing via email is allowed |
  | Allow requests from other Nextcloud servers | On when sending shares to other servers is allowed |
  | Allow auto-approve rules | On |
  | Request expiry | 30 days (1–90) |
  | Trusted internal servers for access requests | Empty |

- **FR-060**: Settings MUST be enforced on every action, not only by hiding controls. A requester type MUST be unavailable whenever the matching share type is not allowed.
- **FR-061**: Activity for the owner and deciders MUST show requests created, approved (by whom, level), approved automatically (rule creator), declined, withdrawn and expired, and rules added or removed.
- **FR-062**: The audit log MUST record the same events, plus changes to detail visibility (FR-004), with requester type and identifier, item, level, decider, resulting share, and whether the decision came from a signed-in session, an email link or a rule.
- **FR-063**: Opt-in telemetry MUST be limited to aggregates: requests by requester type, median time to decision, shares of email and automatic decisions, and "not found" rate on internal links.
- **FR-064**: Closed requests, including stored pictures and messages, MUST be deleted 90 days after closing. Requests and rules of deleted accounts, and those for permanently deleted items, MUST be removed. Audit entries follow the instance's own retention.
- **FR-065**: All pages MUST work on phones, with keyboard and screen readers, and be translatable.

### Key Entities *(include if feature involves data)*

- **Access request**: one person's ask for a level of access to one item. Has requester type, identifier, name and picture, level, message, state (pending, approved, declined, withdrawn, replaced, expired, closed), reference number, decision (who, how, level, note), resulting share and dates.
- **Decision link**: a secret belonging to one decider for one request.
- **Status link**: a secret belonging to the requester that allows only viewing status and withdrawing.
- **Auto-approve rule**: belongs to a folder; has a kind (group or domain), a value, a creator and a creation date.
- **Detail visibility choice**: the owner's choice, on a file or folder, of who may see item details before having access.
- **Trusted internal server entry**: a host name or domain with an address range, applying only to access requests.
- **Share**: the existing Nextcloud share, created or raised by an approval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of people who open a link to an item they can't see and choose to ask send their request in under 30 seconds.
- **SC-002**: Deciders can answer from an email on a phone in under 15 seconds and at most two taps, without logging in.
- **SC-003**: Internal link opens that end in "not found" fall from about 7% to under 2% on opted-in instances.
- **SC-004**: "File not found" and "how do I ask for access" tickets fall from 31% to under 15% of Files-related tickets within two quarters of release.
- **SC-005**: 95% of requests matching an auto-approve rule result in access, or a sent access email, within one minute.
- **SC-006**: In security testing, no requester can approve their own request, and no decision can grant more than the decider holds.
- **SC-007**: In security testing, probing 10,000 item numbers with and without an account reveals no details and no difference between existing and missing items, except where owners chose to show details.
- **SC-008**: Automated opening of every link in 1,000 decider emails causes no decisions.
- **SC-009**: Every decision in testing can be traced in Activity and the audit log to a decider or rule and its resulting share.
- **SC-010**: At least three of the four design partners retire their manual access process during the beta.

## Assumptions

### Deviations from the PRD

These follow from the PRD's own principles: a request grants nothing, and decisions stay with people who can already share. They change visible behaviour and need sign-off from product and the affected design partners.

| # | PRD says | This specification | Why |
|---|---|---|---|
| D1 | The card shows name, owner, path and thumbnail to everyone, by numeric ID (§6.1, §6.3, FR-2) | Details are hidden unless the owner opts in (FR-003 to FR-006) | Item numbers are guessable. Anyone, even without an account, could browse names and thumbnails of every file. Brightwater can opt in for syllabus folders. |
| D2 | "This item no longer exists" for missing items (FR-4); "Ask the folder administrator" for group folders (§11) | One neutral response for all (FR-007) | Different answers reveal which items exist. The cost is that people with a dead link are not told so. |
| D3 | One token in every link about a request (§9) | Separate requester and per-decider secrets, plus a harmless reference number (FR-028 to FR-031) | The requester's own confirmation email would let them approve themselves. The reference number meets the helpdesk need. |
| D4 | The decider is named in the link's `by` value (§10) | Identity is tied to the secret link (FR-028) | Anyone could edit the value, making Activity and the audit log unreliable. |
| D5 | Email buttons act immediately (§6.4) | One confirmation tap, still no login (FR-027) | Mail scanners and previews open links automatically and would approve requests. |
| D6 | A domain rule match opens the share in the browser at once (§6.3, FR-15) | The access link is only emailed (FR-039, FR-044) | Anyone could type an address at a trusted domain and get in. Receiving the email proves the address. |
| D7 | Requests go to the last modifier when the owner is away (FR-11) | Heads-up only, unless they are already a decider (FR-024) | Someone who can edit but not share would otherwise gain the power to share. |
| D8 | Deciders approve up to the requested level, on behalf of the owner (FR-12, §8) | Still on behalf of the owner, but capped at the decider's own access and restrictions (FR-021, FR-035) | A View-and-share recipient could otherwise hand out Edit access they don't have. |
| D9 | An upgrade raises the existing share (FR-8) | Only a direct personal share is raised; otherwise a personal share is created (FR-036) | Raising a group or folder share would give everyone in it more access. |
| D10 | Lookups reach Kestrel's internal servers out of the box (§10) | An administrator lists trusted servers once (FR-052, FR-053) | Otherwise any visitor could make the server probe the internal network. Kestrel needs one entry: `.kestrel-site.internal` with `10.40.0.0/16`. The instance-wide switch stays off. |
| D11 | The status page lists deciders by name (§6.5) | Deciders are not named (FR-047) | It would tell unverified outsiders who has access to an item. |
| D12 | Every requester gets a confirmation email (§6.5); a new request replaces the pending one (FR-6) | Federated requesters see the status link on screen; public submissions don't replace (FR-013, FR-046) | Federated requesters give no email address. Anyone could otherwise overwrite someone else's request by typing their address. |
| D13 | Every decider is notified and emailed (§6.4) | At most 50 per request (FR-025) | An anonymous form must not trigger thousands of emails. |

### PRD open questions, resolved for this release

- **Default expiry on resulting shares**: not included; existing instance expiry rules apply. Follow-up candidate.
- **Request count badge in Files navigation**: not included; notifications and the sidebar are enough.
- **Admin or multi-step approval chains**: out of scope.
- **Asking again after a decline**: possible after 24 hours (FR-015).

### Scope and interpretation

- Out of scope: non-file resources, a separate request inbox, group folders, external storage, and changes to how existing shares and public links behave.
- A request for a higher level that would match a rule at View is not partly approved; it waits for a decider.
- Anyone holding a decision link can use it, as with other emailed links. This is accepted because the link is limited to one request, one decider's current rights and the request's lifetime, and because the audit log marks email decisions.
- A person who types someone else's Cloud ID or email address gains nothing, because access is delivered to the real account or mailbox.
- For a federated requester, not receiving a new status link after a duplicate submission can reveal that a request is already open. This is accepted as minor.
- Numeric limits not given in the PRD (24-hour wait, 50 deciders, 100 pending, 5 emails, 90-day retention, lookup limits) are starting values that may be tuned in the beta.

### Dependencies

- Email and federated requests depend on the instance's existing email sharing and federated sharing, and email decisions on a working mail server.
- Sharing rules, thumbnails, out-of-office periods, notifications, Activity and the audit log are reused as they exist today.
- Today, contacting servers on internal addresses is blocked unless allowed instance-wide. Planning must confirm that share delivery to trusted internal servers (FR-053) can be allowed for access requests alone.
- The project constitution is still an unfilled template, so only the repository's contribution guidelines were applied. Given the size, the work should be discussed in a ticket first and delivered as several focused pull requests, for which the user stories are natural boundaries.
