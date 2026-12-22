# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Detached checkout

**Created**: 2026-12-30

**Status**: Draft

**Input**: Access Requests for Files and Folders PRD, draft v0.6

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from an existing link (Priority: P1)

A local user opens an internal file link, identifies the item, and asks for the access they need. A person who can share the item decides, and the requester can follow the result.

**Why this priority**: It replaces the dead end that sends colleagues to email or chat.

**Independent Test**: Open a supported internal link as a user without access, request Edit, approve as View from a notification, and reopen the item.

**Acceptance Scenarios**

1. **Given** a requestable item, **when** a local user without access opens its existing link, **then** they see the request card with the details they are authorized to see and can choose a level, add an optional message, and submit. The card shows pending and offers withdrawal.
2. **Given** a pending Edit request, **when** a current decider approves as View, **then** the requester receives a normal View share and a notification, and the other deciders' actions become inactive.
3. **Given** a pending request, **when** its requester opens the status link and withdraws it, **then** the page shows withdrawn and decider notifications are dismissed.

### User Story 2 - Request a higher permission level (Priority: P2)

A viewer requests editing or sharing rights from their own share entry in Files.

**Why this priority**: Users can ask for broader access in the context where they discover they need it.

**Independent Test**: Request Edit on a file shared directly as View and approve it from the sidebar. Verify that the same share now permits editing.

**Acceptance Scenarios**

1. **Given** a direct View share, **when** its recipient opens their share entry, **then** they can request Edit or Edit & share.
2. **Given** a pending upgrade, **when** a decider approves a level above the recipient's current level, **then** the existing share is upgraded and the share count stays the same.

### User Story 3 - Request access from outside the instance (Priority: P2)

A visitor uses the request link under the login form to ask for access using an email address or a Federated Cloud ID. A decider can answer from email on a phone without signing in.

**Why this priority**: External partners can use the same internal links as colleagues.

**Independent Test**: Submit one email request and one federated request as a signed-out visitor, then approve each using its decider email and verify the share types.

**Acceptance Scenarios**

1. **Given** a supported link and external requests enabled, **when** a visitor opens the request page from login, **then** they see the same request card with the details they are authorized to see and can submit name, one identity, level, and optional message on one page.
2. **Given** a pending external request, **when** an authorized decider explicitly approves it from email, **then** the requester receives the corresponding email or federated share and can see the outcome without signing in.

### User Story 4 - Automatically grant routine View requests (Priority: P3)

A folder decider sets rules that grant View access to eligible local group members or verified external email identities.

**Why this priority**: Known collaborators can gain routine access without waiting for someone to review each request.

**Independent Test**: Configure a group rule and a domain rule, then submit matching and nonmatching requests for a child item and verify which proceed to manual review.

**Acceptance Scenarios**

1. **Given** an enabled rule and a matching View request for a descendant, **when** the request is submitted with verified identity, **then** it is approved at View and Activity attributes the decision to the rule creator.
2. **Given** a verified email requester whose View request qualifies, **when** the share is created, **then** the request page opens the share in the same tab and the requester also receives the share link by email.
3. **Given** a folder with an active rule, **when** another current folder decider removes it from the sidebar, **then** later requests cannot qualify through that rule.

### Cross-cutting acceptance scenarios

1. **Given** an unauthorized visitor with an internal link, **when** they open and submit the form for a private item or an unavailable item, **then** neither path reveals item details or distinguishes the two outcomes.
2. **Given** a private requester status link and an email decision link, **when** the status link is used to attempt approval or the email link is opened by a mail preview, **then** the request stays pending. An explicit action by an authorized email recipient can resolve it.
3. **Given** an out-of-office owner and a last modifier without Share permission, **when** the modifier receives the request, **then** they can see the notification but cannot decide. Revoking another decider's Share permission also prevents subsequent decisions by that person.
4. **Given** a domain rule and a submitted address with unproven ownership, **when** the visitor submits a matching View request, **then** the browser receives no share link. Once ownership is verified, normal sharing policy still applies.
5. **Given** a permitted private partner instance and another destination without authorization, **when** external requests are submitted, **then** the partner can use federation while profile lookups remain restricted to authorized destinations.
6. **Given** the external email mode disabled, a configured one-day expiry, and a public submitter who reaches the hourly cap, **when** each limit is exercised, **then** email requests are blocked, overdue pending requests expire and notify requesters, and further public submissions from that source are rejected until allowed by the limit.

### Edge Cases

- Deleted or trashed items show “This item no longer exists” to visitors authorized to learn the item's state. Visitors without that authorization receive the same generic response as for other unavailable links.
- Group folders and external storage are excluded. Where the visitor is authorized to learn the storage type, show “Ask the folder administrator.”
- If a preview is unavailable or its disclosure is disallowed, use the type icon when the type can be disclosed.
- If an item becomes unavailable, an upgrade target changes, or sharing policy blocks the grant, report that approval could not complete and leave the request pending until it is withdrawn, declined, expires, or can be approved.
- Concurrent submissions for the same requester and item leave one pending request. If approval, decline, withdrawal, or expiry compete, only the first valid transition takes effect. Previously used or superseded actions cannot create or modify another share.
- If a decider loses permission after receiving a notification or email, their subsequent action fails without changing the request. If a request was already decided, authorized deciders can see who answered.
- If remote profile details are unavailable, identify the requester by the submitted name and Cloud ID, labeled as unverified, with a default avatar. A failed share delivery must remain distinguishable from a successful approval.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Existing numeric internal file links MUST remain entry points without migration. With requests enabled, signed-in users without access can start from the Files fallback. Signed-out users can follow the request link below login when their destination is an internal file link and at least one external request mode is enabled.
- **FR-002** — Before access is granted, the request surface MUST only disclose item details the viewer is already authorized to see or that the owner has explicitly made available for requesters. A numeric item ID alone MUST confer no disclosure rights. When authorized, the common card shows name, type icon, owner display name and avatar, containing path relative to the owner's home, size, last-modified date, and a 256-pixel thumbnail or type-icon fallback. Without disclosure authorization, offer a generic request form and an indistinguishable submission acknowledgement for eligible and unavailable items.
- **FR-003** — Requesters MUST choose View (read), Edit (read and update for files, plus create and delete for folders), or Edit & share (Edit plus Share). Messages are optional and limited to 1,000 characters. Local requests use the signed-in identity. External requests require a name and exactly one valid email address or Federated Cloud ID.
- **FR-004** — The system MUST keep at most one pending request per item and requester identity. A new submission from the same verified identity replaces the pending request, refreshes its expiry, and invalidates its old actions. An anonymous submission cannot replace another person's pending request merely by supplying their address. Pending requests expire at the configured deadline, and expiry notifies the requester and closes outstanding actions.
- **FR-005** — The system MUST notify the owner and each distinct user who can share the item at submission, including qualifying direct recipients and group or team members. If the owner is out of office, also notify the last known modifier when identifiable. That recipient can decide only if they independently qualify. Current authority MUST be checked again when acting.
- **FR-006** — Each decider MUST receive an in-app notification and email showing the item, requester identity and available avatar, message, and requested level. Each surface offers approval as requested, approval as View when meaningfully different, and decline. The Files sidebar lists pending requests and allows any valid level up to the requested level, defaulting to the requested level. The sidebar supports an optional decline note.
- **FR-007** — An email recipient MUST be able to decide without signing in. Each email action is bound to the intended decider, request, action, and level. A mail preview or automated link visit cannot commit a decision. Requester status links MUST authorize only status viewing and withdrawal for that requester, with separate authorization for decider actions. All decisions check current authority and sharing policy, and record the actual authorized decider.
- **FR-008** — A successful approval MUST create one ordinary user, email, or federated share on behalf of the owner, or upgrade the existing eligible direct user share. For upgrades the approved level must increase access without revoking existing permissions or increasing the rights of other recipients. The owner can view, edit, and revoke the resulting share in Sharing. Instance sharing settings govern every grant, including expiry, passwords, recipient restrictions, and allowed share types.
- **FR-009** — A request MUST resolve at most once. On resolution, decider notifications are dismissed and previously delivered decision links show the outcome to authorized recipients. Local requesters receive in-app approval notifications. External requesters receive approval by email where deliverable, with the share link for email shares. Declines and expiry are communicated through the requester's available channel.
- **FR-010** — Every requester MUST be offered private status access without signing in. Send a confirmation email with “See your request” when a deliverable email address is available. The page shows pending, approved, declined, withdrawn, or expired, the requested level, notified decider display names where disclosure is authorized, and the requester's name, avatar, and message as presented to deciders. A pending request can be withdrawn there or from the authenticated pending card. Show the decline note if supplied.
- **FR-011** — A current folder decider MUST be able to list, add, and remove rules in Requests → Rules. A group rule covers verified local requesters in a group the rule creator also belongs to. A domain rule covers email requesters who prove control of an address at the exact configured domain. Rules cover the folder and its descendants and may approve View requests only. At grant time the creator must still have authority for the affected item, and all sharing policies apply. Attribute automatic approval to the matching rule and its creator.
- **FR-012** — A verified external email requester whose View request is automatically approved MUST be taken to the new share in the same tab and emailed the link. An external request with unverified identity or no matching rule may proceed to manual review. An unverified submitter MUST receive no newly created share link in their browser.
- **FR-013** — Federated requests MUST support permitted remote Nextcloud instances, including private-network partner instances explicitly authorized by the administrator without globally enabling private remote access. Remote identity enrichment must stay within administrator-approved destinations, including after redirects, and must never be required to view an existing request. Use verified remote profile information when available and distinguish it from requester-supplied details.
- **FR-014** — Administrators MUST have Sharing settings for a master switch (on by default), email and federated requests (default to their corresponding sharing settings and require those settings), auto-approval (on by default), and pending request expiry (default 30 days, configurable from 1 to 90 days). Disabling a mode blocks new requests and grants through that mode while allowing authorized status viewing and withdrawal. The public form MUST accept at most 20 submissions per source IP per hour.
- **FR-015** — Activity for the owner and relevant deciders, and the administrator audit log when enabled, MUST record creation, replacement, approval, automatic approval, decline, withdrawal, expiry, and rule addition/removal. Audit events include applicable requester type and identifier, item ID and path, requested and granted levels, actor, rule and creator, and resulting share ID. Private authorization links are excluded.
- **FR-016** — Opt-in telemetry MUST measure request counts by requester type, median decision time, the proportion of decisions made by email, the proportion of requests automatically approved, and the internal link “not found” rate. Telemetry excludes request messages, identities, paths, and private links.
- **FR-017** — Nextcloud 36 MUST surface requests in Files, notifications, and email. Scope covers supported files and folders and ordinary shares. Group folders, external storage, non-file resources, approval chains, changes to existing public links or sharing semantics, and a dedicated request inbox are outside this release.

### Key Entities

- **Access request** — An item, its owner, requester identity and profile, requested level, message, submission and expiry times, state, notified deciders, resolution and resulting share.
- **Decider** — The current owner or user with Share permission on the item. An out-of-office fallback recipient may be notified independently of decision authority.
- **Auto-approval rule** — A folder, creator, eligible group or email domain, and creation time.
- **Share** — The ordinary owner-managed grant created or upgraded on approval.
- **Private request link** — A scoped authorization to view or withdraw a request, or to take a specific decision as its intended decider.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative users in a usability trial successfully submit a first request in under 30 seconds from the request card, excluding any time spent proving external identity.
- **SC-002** — Every successful approval in a trial covering all three requester types and local upgrades produces exactly one intended grant or upgrade. A simultaneous-decision trial produces one recorded outcome and one share mutation.
- **SC-003** — At least 90% of representative deciders in a phone usability trial complete approval or decline from the email without signing in or opening Files.
- **SC-004** — Reduce the “not found” rate for internal file links on opted-in instances from about 7% to below 2%, measured over the first full month after general availability.
- **SC-005** — Every lifecycle event and rule change exercised in an acceptance trial appears in the applicable Activity and enabled audit records with its expected attribution.

## Assumptions

- A forwarded internal link opens the request flow but establishes no authority to see item metadata, owner identity, or previews. Owner-controlled disclosure and generic acknowledgements resolve the PRD's conflict between pre-access previews and ordinary item privacy.
- Emails are personal authorization links for decisions. Explicit confirmation preserves the signed-out phone workflow and prevents mail scanners from acting. The out-of-office modifier is a notification recipient unless they already have Share permission.
- Domain matching requires verified email ownership. When no verified identity is already available, the visitor may request access in one step and complete verification separately before receiving any automatic grant. The immediate same-tab experience applies once verification and approval succeed.
- Federated identity details and status delivery depend on the remote instance. The submitter can save private status access from the acknowledgement when no deliverable email exists. Private partner deployments require administrator authorization specific to those destinations.
- Upgrades are offered for direct shares that can be changed for one recipient. Group and team members retain their shared grant and can request an individual share. An upgrade with no eligible lower level offers approval as requested or decline.
- The expiry setting applies at submission and to replacements. A decline permits immediate resubmission within the applicable rate limit. Existing sharing policies set share expiry. Request counts appear through notifications, with no Files navigation badge. Admin approval chains and request-specific share expiry are deferred.
- The planned rollout is a design-partner beta from 14 January 2027 and general availability with Nextcloud 36.0.0. The usability thresholds and post-launch measurement window are specification targets.


## Implementation validation

The disposable validation environment used PHP 8.4, Node 24, SQLite, PostgreSQL 17, Mailpit, and a second Nextcloud instance. The feature PHP suites passed on both databases, including independent-process submission and decision races. The files_sharing frontend tests and production build passed.

Live HTTP checks exercised a numeric link miss, generic and authenticated request entry, private status, sidebar approval, a signed-out email confirmation, and ordinary mail delivery captured in Mailpit. A matching domain rule granted an ordinary mail share after explicit mailbox verification. The server rejected a public submission without a CSRF token. A private HTTPS partner received one ordinary federated invitation. The test partner used a disposable CA and disabled inbound signature verification in its test configuration. The transport enforces the approved base URL, pins the checked address, and rejects redirects. Ambiguous delivery keeps the staged grant fenced until an authenticated federation acknowledgement resolves it.

The wider files_sharing suite failed CacheTest::testWatcherRootChange. The same test failed on the untouched checkout in the disposable environment. Chromium reached the login and request entry routes but timed out before interacting with the request card in the test environment, so the browser matrix remains open. Multi-provider fault injection and the representative-user trials also remain open. Measure SC-001 and SC-003 in the usability trial and SC-004 in the first full month after general availability.
