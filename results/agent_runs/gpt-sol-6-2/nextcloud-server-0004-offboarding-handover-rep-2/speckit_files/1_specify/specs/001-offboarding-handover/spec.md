# Feature Specification: Offboarding and Handover

**Feature Branch**: Pending (checkout is at detached HEAD)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Offboarding and Handover PRD v0.7, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule and manage a departure (Priority: P1)

As a team lead, I can schedule an offboarding plan for someone whose account I manage, so the leaver and successor know what will happen and when.

**Why this priority**: The plan gives all participants a date and a point of contact before the departure.

**Independent Test**: Create, amend and cancel a future plan with a scoped team lead and two enabled successor candidates.

**Acceptance Scenarios**

1. **Given** a team lead can disable the leaver today, **when** they schedule a plan from Accounts, **then** the leaver receives the date, successor and optional message in-app and by email, the successor is notified, and both can see the plan.
2. **Given** a plan is open, **when** an authorized manager changes the successor or date, **then** the same plan is updated, the former successor loses plan-derived access, and affected participants are notified.
3. **Given** a plan has yet to start cutoff, **when** a manager cancels it, **then** the plan is recorded as cancelled and the account remains usable.

### User Story 2 - Prepare the handover and protect personal files (Priority: P1)

As a leaver, I can export my personal folders and leave notes about work files. As a successor, I can review work files while the leaver can still answer questions.

**Why this priority**: Early access gives the successor time to prepare, and personal folders must be protected throughout the handover.

**Independent Test**: With an active plan, mark and unmark a nested folder, download the personal ZIP, add a note and inspect the preview through the supported Files clients.

**Acceptance Scenarios**

1. **Given** an active plan, **when** the successor opens the preview, **then** they see current eligible files, deleted files, versions and matching folder notes. They can share eligible items within their permissions but cannot edit or delete them.
2. **Given** a marked personal folder with deleted descendants, versions and a preview share, **when** participants review the plan, **then** the leaver can export their personal folders, authorized viewers see only the personal totals, and plan-derived access to the marked subtree is removed.

### User Story 3 - Complete cutoff and recover from failure (Priority: P1)

As a plan manager, I want cutoff to secure the account, preserve work continuity and report the outcome.

**Why this priority**: Staff and external partners need continued access to work after the departure.

**Independent Test**: Run cutoff with personal folders, active sessions, multiple share types, group assignments and an injected failure. Retry and inspect the final report.

**Acceptance Scenarios**

1. **Given** a plan reaches cutoff, **when** it completes, **then** the account is disabled, sessions are revoked, personal data is purged, eligible public links and recipients retain access, and the successor receives files and approved roles.
2. **Given** an incoming share, **when** cutoff processes it, **then** the sharer receives a prompt and can authorize access for the successor without broadening permissions.
3. **Given** a cutoff step fails, **when** an authorized administrator retries, **then** processing resumes at that step without repeating completed effects, and the report identifies the retry.

### User Story 4 - Manage departures from HR (Priority: P2)

As an HR integration operator, I can send authenticated departure decisions and track their outcome without re-entering employee details.

**Why this priority**: HR can communicate date changes and immediate departures directly to Nextcloud.

**Independent Test**: Configure a connector, validate a mapped sample, send signed create, update and cancel events, repeat an event, and check delivery and callback results.

**Acceptance Scenarios**

1. **Given** an authorized connector and unique primary emails, **when** HR submits a signed create event, **then** it receives a plan ID and the plan follows the manual lifecycle with HR attribution.
2. **Given** an accepted event, **when** HR resends it, **then** the original result is acknowledged and no plan or notification is repeated.
3. **Given** an unmatched email or failed callback, **when** an authorized operator checks delivery, **then** they can distinguish the matching failure from the callback failure and see the relevant status.

### Edge Cases

- A plan saved with today's date or a past date enters cutoff immediately. At the cutoff boundary, exactly one of a pending change or cutoff takes effect first.
- If a successor is disabled before execution, block the cutoff before disabling the leaver and let the manager choose another successor. If the successor becomes unavailable after cutoff starts, pause affected steps for authorized recovery.
- Concurrent submissions for one leaver resolve to one open plan. A retryable failure still reserves that slot.
- Renaming or moving a marked folder preserves its private designation. Nested marks cover their union once. If preview or destination names collide, use a distinct name and preserve existing files.
- Personal marking affects offboarding access immediately. It cannot recall copies that recipients downloaded before marking. Existing shares of purged content end when that content is deleted.
- Missing or ambiguous primary emails produce an unmatched delivery record. An update or cancellation with no matching open plan from that connector records a rejected outcome. Cutoff cannot be reversed by an HR event.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Provide Accounts and administration views for plans with the leaver, successor, last working day, effective cutoff, status, source and original creator. Show scheduled plans entering handover on save, followed by executing and completed or failed at cutoff, or cancelled before cutoff.
- **FR-002** — Let instance admins manage all plans. Let offboarding admins manage plans for non-admin leavers across the instance, and delegated user admins and team leads manage non-admin leavers within their existing account-disable authority. Honor the team-lead setting. Restrict plan visibility to the leaver, current successor, authorized creator and authorized managers.
- **FR-003** — Maintain at most one open plan per leaver. An authorized repeat creation updates the open plan before cutoff. Allow authorized changes to the successor, date and cutoff time and allow cancellation until cutoff starts. Offer any enabled instance account except the leaver as successor, with the current manager shown first as “Me” when eligible. Require no successor acceptance.
- **FR-004** — Start handover on save. Use 18:00 instance time by default on a future last working day unless an administrator configures another default or an authorized manager overrides it. Start immediate cutoff when a saved or amended last working day is today or earlier.
- **FR-005** — Notify the leaver in-app and by email on creation, with the manager's optional message, and show the plan and handover summary in My offboarding. Notify the successor when named. Notify affected participants of changes and cancellation, and remove plan-derived access on cancellation or reassignment.
- **FR-006** — Show the successor a live “Handover from <leaver>” folder in Files root across web, desktop, mobile and WebDAV. Include eligible owned files, deleted items and versions. Permit read access without edit or delete rights. Allow colleague shares of eligible current files within existing sharing rules, and carry eligible shares over at cutoff.
- **FR-007** — Let the leaver add or edit short notes on owned folders during handover. Show notes on the corresponding eligible folder in the successor's Files sidebar. Remove the preview at cutoff and present the completed transfer under the dated handover folder.
- **FR-008** — Let the leaver mark and unmark any owned folder before cutoff, including nested folders. Exclude its contents, historical versions, deleted descendants and notes from all plan-derived access while marked. Show authorized viewers other than the leaver only counts and total size, including in reports and audit views.
- **FR-009** — Let the leaver download marked folders as a single ZIP before cutoff, preserving folder paths. Send a reminder three days before cutoff, or upon notice of a shorter future handover. Skip the reminder for immediate cutoffs.
- **FR-010** — Run cutoff in the order below, recording each step. Stop on the first failure and show its cause. Let instance admins and offboarding admins retry the failed step with no duplicate transfers, memberships, reports or notifications.

  1. Disable the account, revoke sessions, app passwords and remembered logins, and request remote wipe for registered devices.
  2. Permanently delete marked personal subtrees, including their trash and versions.
  3. Move remaining owned Files content to “Handover from <leaver> (<date>)” for the successor.
  4. Preserve eligible outgoing user, group, mail, federated and public shares under the successor, retaining working links, recipients, permissions and expiry.
  5. Notify owners of incoming shares, including teammates, with an action to re-share with the successor. Preserve any access the successor already has independently.
  6. Apply role handover under FR-011.
  7. Enable the leaver's out-of-office from cutoff with no end date, naming the successor as replacement and using the configured message template.
  8. Deliver the report under FR-012.

- **FR-011** — Add the successor to eligible groups and transfer eligible group-admin assignments held by the leaver. Preserve the leaver's memberships and exclude the instance admin group. Require instance-admin authorization for grants that confer administrative or delegated privileges. Record skipped grants in the report and preserve the successor's existing roles.
- **FR-012** — Deliver the report in-app and by email to the successor and human creator, with a downloadable PDF for authorized recipients. For connector-created plans, deliver the human report to the connector's designated administrator. Include file count and size, outgoing and incoming share outcomes, group and group-admin outcomes, personal folder count and size, excluded admin membership and retry history.
- **FR-013** — Let instance and offboarding admins create, pause, resume and delete connectors and rotate credentials. Capture connector name, HR product and mapping preset, field mappings and an optional default callback destination. Generate a secret and display it once. Keep rotated Live connectors Live and reject events signed with the replaced secret.
- **FR-014** — Let authorized administrators validate sample mappings in Setup without processing a live departure. Require authenticated requests for live changes and polling. Verify request authenticity and a timestamp within five minutes of instance time. A first valid signed event activates Live. Paused or deleted connectors cease accepting events and sending callbacks.
- **FR-015** — Accept HR create, update and cancel events with a connector-scoped event ID, employee primary email and, for creation and updates, last working day and successor primary email. Allow an optional approved callback destination. Acknowledge accepted submissions with the plan ID and acknowledge repeat IDs without reapplying changes. Match required addresses uniquely across accounts, record absent or ambiguous matches as unmatched, and apply manual plan rules with visible connector attribution.
- **FR-016** — Report each connector plan status change with event ID, plan ID, status, current step and a user-readable message. Use the most recent accepted event's approved callback destination when supplied, otherwise the connector default. Require administrator approval for destinations, including internal HR systems. Permit redirects only to approved destinations. Retry failed deliveries after 1, 5, 15 and 60 minutes, then hourly within a 24-hour window.
- **FR-017** — Let authenticated HR operators poll only their connector's event outcomes. Show the callback status fields and last attempt time and HTTP status, with up to 2 KB of redacted diagnostics. Let instance and offboarding admins view the latest 500 deliveries per connector with redacted payload, processing outcome and last callback result.
- **FR-018** — Ship enabled for Nextcloud 36. Provide a delegated Offboarding settings section with a team-lead toggle defaulting on, default cutoff time, configurable out-of-office wording, connector state and submission address, and a test event control. Provide command-line operations to list plans, retry eligible failed plans and list connectors with equivalent authorization.
- **FR-019** — Audit plan creation, updates, cancellation, cutoff start and each step outcome, retries and connector lifecycle and credential changes, with actor or connector attribution. Show leaver activity on plan creation and changes and successor activity on assignment and completed cutoff. Notify subscribing apps of plan creation, update, cancellation, cutoff start and completion with the plan and participant identifiers.
- **FR-020** — With telemetry opt-in, measure monthly plan volume, HR share of plans, median lead time, step failure rates and preview adoption without recording personal folder details.

### Key Entities

- **Offboarding plan** — Associates a leaver with a successor, cutoff, original creator, source and execution history.
- **Personal designation** — Associates a leaver-owned folder and its subtree with a plan's privacy exclusion.
- **Folder note and preview share** — Handover context and access created for eligible content during the plan.
- **Handover report** — A summary of transfer, access, privacy and recovery outcomes for authorized recipients.
- **HR connector and delivery** — An integration's configuration and state, plus the incoming event identity, processing outcome and callback history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta usability sessions, at least 90% of eligible team leads can schedule a representative handover on their first attempt within three minutes.
- **SC-002** — In an available instance, at least 95% of due cutoffs begin within five minutes of the scheduled cutoff or acceptance of an immediate plan.
- **SC-003** — In the acceptance dataset, every eligible owned work file and active outgoing share retains its intended access after successful cutoff. Every tested personal subtree is absent from the successor's preview and transfer, and no marked content remains in the leaver's active Files, trash or versions.
- **SC-004** — In cutoff failure and retry tests, every successful retry completes without duplicate handover effects, and every completed plan produces an auditable report.
- **SC-005** — In connector acceptance tests, all repeat deliveries leave the plan unchanged, and each accepted event can be traced from submission to its resulting status or matching failure.

## Assumptions

- The instance time zone controls cutoff. The term “successor” applies throughout. Group-specific handover checklists are outside this release, and the report goes to the recipients in FR-012.
- The release excludes account deletion, rehire automation, approval chains, changes to existing manual ownership transfer, and groupware migration beyond out-of-office configuration. Existing organizational retention practices govern disabled accounts.
- Personal exclusions win over preview and share continuity. The privacy boundary applies from marking onward. The leaver sees a notice about preview access and prior downloads when preparing the handover.
- Owner consent applies to all incoming shares to reconcile the PRD's sharer-control goal with its team continuity requirement. Group transfer is subject to existing provisioning restrictions and the privilege checks in FR-011.
- Setup uses authorized sample validation, live plan changes require signed events, and callbacks use approved destinations. Connector administration and callback diagnostics are limited to the applicable authorization boundaries.
- Only an instance administrator can authorize offboarding an instance admin or approve a connector to act on that protected population. A connector influences only plans it owns and accounts within its configured scope.
- For dates around daylight-saving transitions, use the first occurrence of an ambiguous local cutoff and the first valid time after a skipped cutoff. A connector-created plan has a designated administrator for human report delivery.
- Existing account management, Files, sharing, device wipe and out-of-office capabilities are dependencies. Remote wipe completion depends on registered clients connecting.
- The usability and cutoff timing targets are proposed beta acceptance thresholds. Beta starts 21 January 2027, feature freeze is 18 February, and release is targeted for 25 March 2027.
