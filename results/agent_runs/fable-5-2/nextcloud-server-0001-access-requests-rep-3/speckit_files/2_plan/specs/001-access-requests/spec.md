# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6). When someone opens a link to a file or folder they can't see, the 'file not found' dead end becomes a short request form; the people who can share the item are notified and can decide in one click; the requester gets an ordinary share. Works for local users, people who need more access, people without an account, and people on other Nextcloud servers. Folder deciders can set auto-approve rules."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link and get a decision in the app (Priority: P1)

Mia, a user on the instance, opens an internal file link from a chat message. She has no access to the item. Instead of "file not found" she sees a request card where she picks a level (View, Edit, or Edit & share), optionally writes a message, and sends the request. The people who can already share that item (the deciders) get a notification showing who is asking, for what level and why, with actions to approve at the requested level, approve as View only, or decline. In the Files sidebar of the item they see the same pending request with a level picker. The first decision wins; Mia is notified and, when approved, has an ordinary share she can open.

**Why this priority**: This is the core loop (ask → decide → share) and removes the dead end for the largest group of affected people. Every other story builds on it.

**Independent Test**: With two local accounts, open an internal link to an item the second account cannot see, submit a request, approve it from the first account's notification, and confirm the second account can open the item and the owner sees a normal share in the Sharing tab.

**Acceptance Scenarios**:

1. **Given** a signed-in user without access to an item, **When** they open the item's internal link, **Then** they see the request card with a level choice, an optional message field and a "Request access" action, and no information about the item itself.
2. **Given** the request card, **When** the user submits a request, **Then** they see "Request sent. We'll let you know.", the card switches to a pending state with a withdraw action, and every current decider of the item receives a notification with the requester's name, avatar, message and requested level.
3. **Given** a pending request, **When** a decider approves it at the requested level, **Then** a user share at that level is created for the requester, the requester is notified, the request is marked approved, and other deciders' notifications for it are dismissed.
4. **Given** a pending request for Edit, **When** a decider chooses "Approve as View only" or picks a lower level in the sidebar, **Then** the share is created at the lower level and the requester is told which level was granted.
5. **Given** a pending request, **When** a decider declines with an optional note, **Then** no share is created and the requester is notified of the decline and the note.
6. **Given** a request that was already decided, **When** another decider tries to act on it, **Then** nothing changes and they are told who already answered.
7. **Given** a signed-in user opens an internal link whose ID belongs to no item, a deleted item, or an item that cannot be requested, **When** the page loads and when they submit a request, **Then** what they see is indistinguishable from the case of an existing, requestable item.
8. **Given** a decider who holds View + Share on an item, **When** a request for Edit arrives, **Then** that decider is only offered "Approve as View only" and "Decline", and any attempt by them to grant Edit is refused.

---

### User Story 2 - Decide from the email, without signing in (Priority: P2)

Lukas, a project manager on site, receives the "new request" email on his phone. The email shows who is asking, for what and why, and carries three buttons: Approve (requested level), Approve as View only, Decline. Tapping a button opens a confirmation page that restates the request and the chosen action; one more tap confirms it. He does not have to sign in.

**Why this priority**: Deciders who are away from their desk are the main reason requests stall; design partners named this a must-have. It depends on Story 1.

**Independent Test**: Create a request, open the decider's email on a device with no session, tap Approve, confirm, and verify the share exists and the request is recorded as approved by that decider via email.

**Acceptance Scenarios**:

1. **Given** a decider's request email, **When** they follow a button without being signed in, **Then** they see a confirmation page with the requester, item, level and action, and nothing is changed yet.
2. **Given** the confirmation page, **When** the decider confirms, **Then** the decision is applied exactly as if taken in the app, attributed to the decider the email was sent to and marked as "decided via email link".
3. **Given** an email link that was merely fetched (for example by a mail scanner or link preview), **When** no explicit confirmation is submitted, **Then** the request stays pending.
4. **Given** a request that was already answered, expired or withdrawn, **When** a decider follows any button in their email, **Then** they see "Already answered by {name}" (or the withdrawn/expired state) and nothing changes.
5. **Given** a decider who lost Share permission on the item, or whose account was disabled, after the email was sent, **When** they follow a button, **Then** the decision is refused.
6. **Given** the link the requester received in their own emails, **When** it is altered in any way, **Then** it cannot be turned into a link that approves or declines the request.
7. **Given** an email decision link, **When** its visible parts (action, level, decider) are edited, **Then** the decider attribution cannot be changed to another person and the granted level cannot exceed either the requested level or what that decider may grant.

---

### User Story 3 - Ask for more access to an item I can already see (Priority: P3)

Jonas has a View-only share of a spreadsheet and needs to edit it. In the sidebar, under his own share entry, he chooses "Request edit access", picks Edit or Edit & share, and sends it. When approved, he has the higher level without getting a confusing duplicate, and nobody else's access changes.

**Why this priority**: A frequent variant of the same dead end ("I can see it but can't edit"), reusing Story 1's decision flow.

**Independent Test**: Share a file View-only with a user, request Edit from that user's sidebar, approve, and verify that the user can edit and that other recipients' permissions are unchanged.

**Acceptance Scenarios**:

1. **Given** a user with a View-only individual share, **When** their Edit request is approved by someone allowed to manage that share, **Then** that existing share is raised to the approved level and no second share is created.
2. **Given** a user whose access comes only through a group or team share, **When** their Edit request is approved, **Then** only the requester gains the higher level and the other members' permissions are unchanged.
3. **Given** a user who already holds the highest level, **When** they open their share entry, **Then** no request action is offered.

---

### User Story 4 - Ask for access without an account (Priority: P4)

A visitor who is not signed in opens an internal link and lands on the login page. Under the login form is "Don't have an account here? Request access". It opens the public request page: a one-step form asking for name, email address, level and message. After submitting, the visitor is asked to confirm their email address from a message sent to it. Once confirmed, deciders are notified. On approval the visitor receives an email share at their confirmed address.

**Why this priority**: Extends the core flow to external counsel, applicants and partners. It adds public, unauthenticated entry points, so it carries most of the feature's abuse-prevention requirements.

**Independent Test**: From a browser with no session, open an internal link, follow the request link from the login page, submit the form, confirm the email address, approve as a decider, and verify the visitor receives a working email share.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor redirected to the login page from an internal file link, **When** the page renders, **Then** it shows "Don't have an account here? Request access", linking to the public request page for the same item reference.
2. **Given** the login page reached from any other target, **When** it renders, **Then** the link is not shown.
3. **Given** the public request page for any item reference, **When** it renders, **Then** it shows the form and no information about the item (no name, owner, location, size, date or preview), and looks the same whether or not the item exists.
4. **Given** a submitted public form, **When** the visitor has not yet confirmed their email address, **Then** no decider is notified and the confirmation message contains no text supplied by the visitor.
5. **Given** a confirmed email request, **When** a decider approves, **Then** an email share is created for the confirmed address following the instance's rules for email shares, and the access link is sent to that address.
6. **Given** deciders viewing a request from someone without an account, **When** it is shown anywhere, **Then** the confirmed email address is displayed prominently and the self-provided name is labelled as such.
7. **Given** more submissions from one network address than the allowed rate, **When** a further submission arrives, **Then** it is rejected with a "try again later" message.
8. **Given** the admin has turned off requests from people without an account (or sharing by email is off), **When** a visitor opens the public request page, **Then** the email option is not available.

---

### User Story 5 - Ask for access from another Nextcloud server (Priority: P5)

A user on another Nextcloud enters their Federated Cloud ID in the public request form (instead of asking for an email share), together with their name and a contact email. After confirming the contact email, deciders see the Cloud ID, and, where the remote server can be safely reached, the display name and avatar it reports. On approval a federated share is sent to that Cloud ID.

**Why this priority**: Needed by organisations whose partners run their own servers; narrower audience than Story 4 and dependent on it.

**Independent Test**: With two federated test servers, submit a request with a Cloud ID from the second server, approve it, and verify the federated share arrives for that remote user.

**Acceptance Scenarios**:

1. **Given** a request with a valid Cloud ID on a reachable, permitted server, **When** deciders view it, **Then** they see the full Cloud ID plus the remote-reported name and avatar, labelled as coming from the other server.
2. **Given** a request whose Cloud ID points at a server the instance is not permitted to contact (for example an internal or private address not explicitly allowed by the admin), **When** it is submitted, **Then** no lookup request is sent to that server and the request is still created with the Cloud ID and self-provided name only.
3. **Given** an approved federated request, **When** the share is created, **Then** it is a federated share addressed to exactly the Cloud ID shown to the decider.
4. **Given** the admin has turned off requests from other servers (or outgoing federated sharing is off), **When** a visitor opens the public request page, **Then** the Cloud ID option is not available.

---

### User Story 6 - Let known people in automatically (Priority: P6)

On a folder she can decide on, Carla adds auto-approve rules: "Automatically approve View requests from people in group X" (a group she belongs to) or "from email addresses at domain Y". Requests for the folder or anything inside it that match a rule are approved at View straight away, attributed as "approved automatically (rule by Carla)". Rules are listed under Requests → Rules in the folder's sidebar and any decider of the folder can remove them.

**Why this priority**: Removes waiting for routine requests, but only valuable once the manual flows exist.

**Independent Test**: Add a group rule to a folder, request access to a file inside it as a member of that group, and verify immediate View access and the "approved automatically" attribution.

**Acceptance Scenarios**:

1. **Given** a folder with a group rule, **When** a signed-in member of that group requests any level on an item in it, **Then** a View share is created immediately and the request is recorded as approved automatically with the rule creator named.
2. **Given** a folder with a domain rule, **When** a visitor without an account submits a request with an address at that domain, **Then** access is granted only after they confirm the address, and the access link is delivered only to that address.
3. **Given** a rule whose creator is no longer a decider of the folder (or whose account is disabled), **When** a matching request arrives, **Then** the rule does not apply and the request follows the manual flow.
4. **Given** a decider, **When** they try to add a group rule for a group they are not a member of, **Then** the rule is rejected.
5. **Given** a non-decider, **When** they try to list, add or remove rules for a folder, **Then** the action is refused.
6. **Given** a matching request that asked for Edit, **When** it is auto-approved, **Then** View is granted and the requester is told that View was granted automatically.
7. **Given** the admin turned off auto-approve rules, **When** a matching request arrives, **Then** existing rules are ignored and no new rules can be added.

---

### User Story 7 - Follow, withdraw and expire requests (Priority: P7)

Every requester receives a confirmation with a "See your request" link to a status page that works without signing in. It shows the state (pending, approved, declined, withdrawn, expired), the level asked for, and "Your request as deciders see it" (name, avatar, message). A pending request can be withdrawn there. Requests that nobody answers expire after the configured period and the requester is told.

**Why this priority**: Closes the loop for requesters; the core flow works without it.

**Independent Test**: Submit a request, open the status link in a browser without a session, withdraw, and verify deciders' notifications disappear and the request can no longer be approved.

**Acceptance Scenarios**:

1. **Given** a requester's status link, **When** it is opened without signing in, **Then** the page shows the request's state, the requested level and the requester's own name, avatar and message, and nothing about the item or about who the deciders are.
2. **Given** a pending request, **When** the requester withdraws it, **Then** it is marked withdrawn, deciders' notifications are dismissed, and later decision attempts are refused.
3. **Given** a pending request older than the configured expiry, **When** the daily expiry run happens, **Then** it is marked expired, deciders' notifications are dismissed and the requester is notified.
4. **Given** a requester with a pending request for an item, **When** they submit a new request for the same item, **Then** the new request replaces the pending one and only one pending request exists.

---

### User Story 8 - Administer and audit (Priority: P8)

An administrator can switch the feature and its parts on or off under the sharing settings, set the expiry period, and read every request event in the audit log. Owners and deciders see the same events in their activity streams.

**Why this priority**: Required for rollout and compliance, but not for the feature to deliver value in a test setting.

**Independent Test**: Toggle each setting and verify the corresponding entry point disappears; run through a request lifecycle and verify each event appears in activity and in the audit log.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone opens an internal link to an item they cannot see, **Then** they see today's "not found" behaviour and no request entry points anywhere.
2. **Given** a request lifecycle (created, approved/declined/auto-approved, withdrawn, expired) and rule changes, **When** each event happens, **Then** it appears in the owner's and deciders' activity and in the audit log with requester type and identifier, item, level, decider, how the decision was made (app, email link, rule) and the resulting share.

---

### Edge Cases

- **Nonexistent, deleted or trashed item; item in a team (group) folder or on external storage**: the requester sees exactly the same card and confirmation as for a requestable item; no request reaches anyone and the request later expires. The card text always carries a general hint that items in team folders or external storage must be requested from the folder administrator.
- **Requester already has access** to the item: the internal link simply opens it; a duplicate request for a level they already hold is not accepted.
- **Two deciders answer at the same moment**: exactly one decision is applied; the other decider sees "Already answered by …".
- **Owner is out of office**: the request goes to the remaining deciders. Nobody becomes a decider because of the owner's absence. If the owner is the only decider, the request waits and expires normally.
- **Decider loses Share permission or is disabled** between notification and decision: their decision (in app or by email) is refused and their notification is removed at the next recomputation.
- **Item deleted or moved out of a rule folder** while a request is pending: approval fails gracefully ("item no longer available") or follows the manual flow.
- **Share cannot be created under instance rules** (for example sharing restricted to groups the requester is not in, email shares disabled since the request was made, enforced password for email shares): the decider sees why approval failed and the request stays pending; no rule is bypassed.
- **Very many deciders** (item shared with a large group that has Share permission): in-app notifications go to all deciders; emails go to the owner and to individually-shared deciders only.
- **Repeated requests**: a requester who was declined cannot re-request the same item for 24 hours; replacing a pending request does not re-notify deciders more than once per hour.
- **Unconfirmed public requests**: never reach deciders and are discarded after 24 hours.
- **Someone submits the public form with another person's email address**: that person receives only a neutral confirmation message with no attacker-supplied text; nothing happens unless they confirm; an existing pending request for that address is not replaced until confirmation.
- **Remote server returns something that is not an image, is oversized, redirects to a non-permitted address, or is slow**: no avatar is stored; the request is created with the Cloud ID only.
- **Message or name contains markup or links**: shown as plain text everywhere (notifications, emails, pages).

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and the request card**

- **FR-001**: When a signed-in user opens an internal file link for an item they cannot access, the system MUST show a request card instead of the "not found" message. Existing internal links MUST work as entry points without any migration.
- **FR-002**: The request card and the public request page MUST NOT disclose anything about the item to a person without access: no name, type, owner, location, size, dates, preview or thumbnail, and no indication of whether the item exists, is deleted, or lives in a location where requests are not supported. Page content, responses and outcomes for such a person MUST be the same for every item reference.
- **FR-003**: The login page MUST show "Don't have an account here? Request access" only when the visitor was redirected from an internal file link and public requests are enabled; the link MUST lead to the public request page for that item reference and MUST only ever be built from a validated numeric item reference.
- **FR-004**: After a signed-in user sends a request, the card MUST show a pending state and let them withdraw.

**Requests**

- **FR-005**: The system MUST offer three levels: View (read); Edit (read and change; for folders also create and delete); Edit & share (Edit plus resharing).
- **FR-006**: A request MUST carry the requester's identity, the requested level and an optional plain-text message of at most 1,000 characters.
- **FR-007**: A requester MUST have at most one pending request per item; a new request replaces the pending one.
- **FR-008**: Pending requests MUST expire after the configured period (default 30 days, 1–90) and the requester MUST be notified.
- **FR-009**: A user who can already see an item MUST be able to request a higher level from their own share entry in the sidebar.
- **FR-010**: Requesters without an account MUST provide a name and an email address. Requesters from another server MUST provide a name, a Federated Cloud ID and a contact email address.
- **FR-011**: A request from a person who is not signed in MUST NOT be shown or sent to any decider, and MUST NOT trigger any auto-approve rule, until that person has confirmed control of the email address they gave. The message sent to an unconfirmed address MUST NOT contain any text supplied by the submitter.
- **FR-012**: A request on its own MUST NOT grant any access or reveal any information about the item.
- **FR-013**: The system MUST limit request submissions: per network address on the public form (20 per hour, with progressive slow-down on repeated abuse), per recipient email address for confirmation messages, and per signed-in user. A declined requester MUST wait 24 hours before re-requesting the same item.

**Deciders and decisions**

- **FR-014**: The deciders of an item are its owner plus every active user who currently holds Share permission on it (directly, or through a group or team the item is shared with) and who is allowed to share under the instance's sharing settings. No other person may ever decide, see, or be notified of a request.
- **FR-015**: Deciders MUST be computed when a request becomes active and re-checked at the moment of every decision; a person who is not a decider at that moment MUST be refused, whichever channel they use.
- **FR-016**: The owner's out-of-office state MUST NOT add deciders. While the owner is away, the request is handled by the other deciders.
- **FR-017**: Each decider MUST receive an in-app notification and (subject to the large-audience rule in Edge Cases) an email, showing the requester's identity, avatar where available, message and requested level, with actions: approve at requested level, approve as View only, decline.
- **FR-018**: The item's sidebar MUST show deciders a Requests section listing pending requests with the same actions and a level picker defaulting to the requested level.
- **FR-019**: A decider MUST be able to approve at the requested level or any lower level, or decline with an optional note. A decision MUST NEVER grant more than the requested level, nor more than the deciding person is themselves allowed to grant on that item under ordinary sharing rules (including any restrictions attached to their own access).
- **FR-020**: Exactly one decision MUST be applied per request (first wins). Once decided, withdrawn or expired, all other deciders' notifications MUST be dismissed and later attempts MUST show who answered.
- **FR-021**: Requests and their details MUST be visible only to the requester (their own request) and to current deciders of the item.

**Resulting shares**

- **FR-022**: Approval MUST create the ordinary share type for the requester: a user share for local requesters, an email share to the confirmed address for requesters without an account, a federated share to the stated Cloud ID for federated requesters.
- **FR-023**: Every share resulting from a request MUST be created through the same rules as a share the approving decider would create by hand: it is attributed to that decider as the person who shared, it is subject to every instance sharing setting that applies to them and to the recipient (resharing allowed, group restrictions, enforced expiry, password policy for email shares, federation settings), and it behaves like any other share of theirs when their own access changes or ends. For auto-approved requests the rule's creator takes the decider's place.
- **FR-024**: Resulting shares MUST be visible to the owner in the Sharing tab, showing who approved, and MUST be editable and revocable like any other share.
- **FR-025**: For a request for more access, approval MUST change only the requester's own access. An existing individual share of the requester is raised when the approving decider is allowed to manage that share; otherwise the requester receives an individual share from the approving decider. Access held by other people, including other members of a group or team share, MUST NOT change.
- **FR-026**: The requester MUST be notified of the decision: in-app for local users, by email otherwise. Access links for email shares MUST be delivered only to the confirmed email address and never displayed in the browser session that submitted the request.

**Deciding from email**

- **FR-027**: Email action buttons MUST work without signing in, using a secret link that is unique to one request and one decider, cannot be guessed, and cannot be derived from any link or reference given to the requester or to another decider.
- **FR-028**: The identity of the decider, the request and the maximum level MUST be fixed by the secret link itself; nothing the person following the link can edit may change who is recorded as deciding or raise the level.
- **FR-029**: Following an email button MUST only display a confirmation page; the decision MUST be applied only after an explicit confirming action on that page that cannot be triggered by another site or by automatic link fetching.
- **FR-030**: Email decision links MUST stop working as soon as the request is no longer pending, the decider is no longer a decider or is disabled, or the request expires. Decisions made this way MUST be recorded as made via the email link issued to that decider.
- **FR-031**: Administrators MUST be able to turn off deciding from email without signing in; the buttons then lead to the sign-in page and on to the request in the app.

**Requester status**

- **FR-032**: Every requester MUST receive a confirmation with a link to a status page that works without signing in, using a secret link unique to the request that permits only viewing that request's status and withdrawing it.
- **FR-033**: The status page MUST show the state, the requested and (if approved) granted level, an optional decline note, and the requester's own name, avatar and message as deciders see them. It MUST NOT show item details or the identities or number of deciders.
- **FR-034**: Withdrawing MUST mark the request withdrawn and dismiss deciders' notifications.
- **FR-035**: Every email about a request MUST show a short, non-secret request reference that support staff can use to find the request; the reference MUST NOT give access to anything.

**Federated requesters**

- **FR-036**: For a confirmed request with a Federated Cloud ID, the system MAY look up the requester's display name and avatar on their server, only under the same outbound-connection protections that apply to all other federation traffic of the instance. Servers on private, internal or otherwise restricted addresses MUST NOT be contacted unless an administrator has explicitly permitted that specific server; the feature MUST NOT weaken or bypass the instance-wide protection. The protections MUST apply to every step of a lookup, including any redirection.
- **FR-037**: Data returned by a remote server MUST be treated as untrusted: the avatar MUST be accepted only if it is a valid image within a small size limit and MUST be stored and shown in a normalised form; the name is length-limited plain text. Lookups MUST be time-limited and rate-limited, and their failure MUST NOT block the request.
- **FR-038**: Wherever a federated or no-account requester is shown to a decider, the full Cloud ID or confirmed email address MUST be displayed, and self-provided or remote-reported names and avatars MUST be labelled as unverified.

**Auto-approve rules**

- **FR-039**: A decider of a folder MUST be able to add rules "Automatically approve View requests from…" of two kinds: members of a named group the rule creator belongs to (signed-in requesters), and email addresses at a named domain (requesters without an account). Rules apply to the folder and everything in it.
- **FR-040**: A matching request MUST be approved at View only, immediately for signed-in requesters and immediately after email confirmation for requesters without an account, and attributed as "approved automatically (rule by {creator})".
- **FR-041**: A rule MUST apply only while its creator is still a decider of the folder, still an active account and (for group rules) still a member of the group; otherwise matching requests follow the manual flow. Rules never apply to federated requesters.
- **FR-042**: Rules MUST be listed in the folder's sidebar under Requests → Rules, visible only to deciders of the folder; any decider of the folder can remove any rule. Domain rules MUST match the exact domain of the confirmed address.
- **FR-043**: When an auto-approved requester without an account confirms their address, they MUST be told that access was granted and that the link was sent to their address.

**Administration, activity and audit**

- **FR-044**: Administrators MUST have these settings under sharing settings: allow access requests (default on); allow requests from people without an account (on only while sharing by email is allowed); allow requests from other servers (on only while outgoing federated sharing is allowed); allow auto-approve rules (default on); allow deciding from email without signing in (default on); request expiry (default 30 days, 1–90).
- **FR-045**: With the master switch off, all entry points MUST disappear and existing behaviour for inaccessible links MUST be unchanged.
- **FR-046**: Activity for the owner and deciders MUST record: request created, approved (by whom, level, channel), approved automatically (rule, creator), declined, withdrawn, expired, rule added, rule removed.
- **FR-047**: The audit log MUST record the same events with requester type and identifier, item, level, decider, decision channel and resulting share.
- **FR-048**: Opt-in usage metrics MUST cover: requests by requester type, median time to decision, share of email decisions, share of auto-approved requests, and the "not found" rate on internal links.
- **FR-049**: All requester-supplied and remote-supplied text MUST be shown as plain text in every notification, email and page.

### Key Entities *(include if feature involves data)*

- **Access Request**: One person's ask for a level of access to one item. Holds the item reference, the owner at request time, requester type (local, email, federated) and identifier, display name, optional avatar (federated), requested level, message, state (unconfirmed, pending, approved, declined, withdrawn, expired), who decided, through which channel, granted level, resulting share, timestamps, a public non-secret reference, and a secret status credential for the requester.
- **Decision Credential**: A secret tied to exactly one request and one decider, used only for deciding from email. Separate from, and not derivable from, the requester's status credential.
- **Auto-approve Rule**: Belongs to a folder; has a creator, a kind (group or email domain), a value and a creation time. Effective only while its creator remains entitled.
- **Decider**: Not stored as a role; derived from current ownership and Share permission on the item.
- **Resulting Share**: An ordinary user, email or federated share, linked back from the request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person who opens a link to an item they cannot see can submit a request in under 30 seconds.
- **SC-002**: The share of internal-link opens that end in a dead end with no way forward drops from about 7% to under 2% on instances reporting metrics.
- **SC-003**: A decider can complete a decision from the email on a phone in at most two taps and under 15 seconds, without signing in.
- **SC-004**: Median time from request to decision is under 4 hours during working days on design-partner instances; auto-approved requests from signed-in users are granted in under 5 seconds.
- **SC-005**: "File not found / how do I ask for access" tickets fall by at least half from the Q3 2026 baseline (31% of Files tickets) within two quarters of general availability.
- **SC-006**: 100% of request lifecycle events and rule changes appear in activity and the audit log, and 100% of resulting shares are visible and revocable in the owner's Sharing tab.
- **SC-007**: In security testing, a person without access to an item can learn nothing about it (existence, name, owner, location, content) through any request page, response, email or timing difference.
- **SC-008**: In security testing, no request results in access for anyone other than the confirmed requester identity, no decision is accepted from anyone who is not a current decider, and no granted level exceeds what the approver could grant by hand.
- **SC-009**: In security testing, no input to the public pages causes the instance to contact a network address that the instance's outbound-connection policy forbids.

## Assumptions

**Decisions on the PRD's open questions**

- Default expiry on shares created from requests is out of scope; instance-wide enforced expiry applies as for any share.
- No request count badge on the Files navigation entry; requests surface through notifications, email and the sidebar.
- Admin or multi-step approval chains are out of scope.
- Declined requesters can re-request the same item after a 24-hour cool-down.

**Scope and defaults**

- Requests for items in team (group) folders and on external storage are out of scope for this release; because the card must not reveal where an item lives, the hint to "ask the folder administrator" is part of the card's general text rather than shown per item.
- The feature lives within the existing files, sharing and login experiences; there is no new app and no request inbox.
- Local requesters are identified by their signed-in account; their confirmation is sent to their account's email address when they have one, and always as an in-app notification.
- "Active user" excludes disabled accounts. Users excluded from sharing by instance settings are not deciders; if resharing is disabled instance-wide, only the owner is a decider.
- Unconfirmed public requests are discarded after 24 hours. Emails to deciders are limited to the owner and individually-shared deciders when group- or team-derived deciders exist; all deciders still get the in-app notification.
- The constitution file is an unfilled template, so no project principles beyond the repository's contribution guidelines were applied.

**Deliberate deviations from the PRD (security and privacy)**

The PRD's goals are kept; the following mechanisms described in it are replaced because, as written, they would expose data or allow access to be obtained without a legitimate decision. Each should be confirmed with Product and Security before planning.

1. **No item details on the request card or public page (PRD 6.1, 6.3, FR-2, FR-4, thumbnail endpoint).** Internal links use small sequential numbers. Showing name, owner, folder path, size, date and a thumbnail to anyone who supplies a number, including signed-out visitors, would let anyone list and preview every file on the instance. Likewise, "This item no longer exists" and "Ask the folder administrator" would confirm which numbers are in use. The card therefore shows nothing about the item and behaves identically for every reference. The "see what you're asking for" need (Brightwater) is not met in this release; an owner-controlled opt-in to show a title to requesters could be considered as a follow-up.
2. **Separate secrets for requester and deciders; decider identity not taken from the link (PRD §8, §9, §10).** A single token used in every link would let the requester turn their own confirmation link into an approval link, and a `by=` parameter would let anyone attribute a decision to any user, and a `level=` parameter would let the level be raised. Each decider gets their own secret link that fixes who they are and the maximum level; the requester's link can only show status and withdraw. Support's wish to find a request from any forwarded email is met by a non-secret reference number.
3. **Confirmation step for email decisions (PRD 6.4).** Links that change things when merely opened are triggered by mail security scanners and link previews. One confirming tap is added; no sign-in is required.
4. **Shares are attributed to the approving decider and limited to what they could share by hand (PRD §8 "on behalf of the owner").** Creating shares as the owner would let a person with View + Share grant Edit, sidestep sharing restrictions that apply to them, and leave grants in place after the owner removes their access. The owner still sees and can revoke every resulting share.
5. **Out-of-office does not add deciders (PRD FR-11).** The last person to modify an item may have no right to share it; routing decisions to them would let them grant access they could not grant otherwise.
6. **Email addresses are confirmed before anything happens; access links are only emailed (PRD 6.3, FR-15).** Without confirmation, anyone could type an address at an auto-approved domain and be taken straight to the content, and anyone could make the instance send messages with their own text to arbitrary addresses and to every decider of any item. This adds one click in the requester's inbox; the form itself stays one step.
7. **Remote lookups follow the instance's outbound-connection protections (PRD §10 "must work out of the box" for private networks).** A public form that makes the server fetch from internal addresses, follow redirects anywhere, and show the fetched data back to the submitter would let outsiders probe and read from the internal network. Organisations with partners on private networks (Kestrel) explicitly permit those specific servers instead; this meets their security team's wish not to open the instance-wide switch.
8. **Status page does not list deciders (PRD 6.5).** Names of the people who can share an item would be disclosed to anyone who submits a request for any number.
9. **Upgrades never raise a group or team share (PRD FR-8).** Raising "the existing share" when access comes through a group would raise it for every member.
10. **Auto-approve rules depend on their creator's continued entitlement (PRD FR-14–16).** Otherwise a person with temporary Share permission could leave behind a standing grant for a whole group or domain.

**Dependencies**

- Existing sharing (user, email, federated shares and their instance settings), notifications, mail delivery, activity, audit logging, out-of-office information (for display only), and the instance's outbound-connection policy and per-server permissions for federation.
