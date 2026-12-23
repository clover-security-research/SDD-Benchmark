# Feature Specification: Offboarding and Handover

**Feature Branch**: Not created (specification only)

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Offboarding and Handover, Draft v0.7 (3 December 2026).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule an offboarding plan (Priority: P1)

An authorized team lead or administrator creates a plan for a departing person, selects an enabled successor, and sets the last working day. The plan is visible to the people involved, and the successor can prepare before the cutoff.

**Why this priority**: A clear, authorized plan is the starting point for predictable offboarding and avoids last-minute ownership transfers.

**Independent Test**: Create a plan for an accessible account and verify that the plan, successor, date, status, and notices are visible to the appropriate people.

**Acceptance Scenarios**:

1. **Given** an authorized team lead can manage a person's account, **When** they create a plan with an enabled successor other than the leaver, **Then** the plan is scheduled, the leaver and successor are notified, and the successor can view the handover preview.
2. **Given** an actor cannot manage the leaver's account, **When** they try to create or change a plan for that person, **Then** the change is denied and no plan data is exposed to them.
3. **Given** an open plan already exists for a leaver, **When** an authorized actor creates another plan for that leaver, **Then** the existing open plan is updated rather than a second open plan being created.
4. **Given** a plan has not reached cutoff, **When** an authorized actor changes its successor or cutoff details or cancels it, **Then** the plan and its visible status reflect that change.

---

### User Story 2 - Prepare the handover (Priority: P1)

Before cutoff, the successor reviews the leaver's current work and notes, while the leaver identifies personal folders, can export them, and can leave useful context for the successor.

**Why this priority**: Early access gives the successor time to ask questions and protects personal data while the leaver can still prepare.

**Independent Test**: Create a plan and verify that the successor can inspect current work without changing it, while the leaver can mark, unmark, and export personal folders and add folder notes.

**Acceptance Scenarios**:

1. **Given** an open plan names the current user as successor, **When** they open the handover preview, **Then** they can browse current files, deleted items, and older versions, but cannot change or delete preview content.
2. **Given** the successor is preparing work with colleagues, **When** they share an item from the preview, **Then** the share is available on the corresponding transferred item after cutoff.
3. **Given** the leaver has an open plan, **When** they mark or unmark a folder as personal or add or update a note for a folder, **Then** the personal designation or note is reflected in the plan and matching preview.
4. **Given** personal folders have been marked, **When** the leaver requests an export before cutoff, **Then** they receive one archive containing those folders and their nested contents.
5. **Given** personal folders exist, **When** a team lead, administrator, or successor views the plan, **Then** they see only their aggregate count and size, not folder names or contents.

---

### User Story 3 - Complete cutoff and continue work (Priority: P1)

At the planned cutoff, the organisation disables the leaver's access, removes personal data, transfers work and relevant sharing relationships, hands over team roles, sets an out-of-office reply, and gives the plan creator and successor a report.

**Why this priority**: The core value is that the account is disabled on time while work, links, and team responsibilities continue with the successor.

**Independent Test**: Run a plan through cutoff and verify access is revoked, personal folders are permanently removed, retained work and shares remain usable by the successor, group responsibilities are handed over, and the report accounts for the result.

**Acceptance Scenarios**:

1. **Given** a scheduled plan reaches cutoff, **When** cutoff processing begins, **Then** the leaver is disabled, active sessions and credentials are revoked, and registered devices receive a remote-wipe request.
2. **Given** personal folders were marked, **When** cutoff processes the plan, **Then** those folders and their versions are permanently removed without appearing in deleted files or being transferred.
3. **Given** the leaver owns work and has created shares, **When** cutoff completes, **Then** retained files move to the successor under a handover folder and user, group, mail, federated, and public shares continue under the successor where supported.
4. **Given** the leaver received shares from people outside their own groups, **When** cutoff completes, **Then** those sharers are notified and can re-share with the successor; incoming shares from members of the leaver's own groups are transferred to the successor.
5. **Given** the leaver belongs to groups and administers some groups, **When** cutoff completes, **Then** the successor receives those memberships and group-admin assignments, the `admin` membership is not transferred, and the leaver's memberships remain attached to the disabled account.
6. **Given** cutoff completes, **When** the leaver's account receives a message, **Then** the configured out-of-office reply identifies the successor as the replacement.
7. **Given** any cutoff step fails, **When** an administrator reviews the plan, **Then** the plan is marked failed with the failed step and progress recorded, and an authorized administrator can retry from that step.

---

### User Story 4 - Let an HR system manage plans (Priority: P2)

An organisation connects its HR system so approved departures, date changes, and cancellations can create and update the same plans used by administrators and team leads. HR can receive status updates or retrieve them later.

**Why this priority**: HR integration reduces re-entry and helps ensure that Nextcloud follows the organisation's source of truth.

**Independent Test**: Configure a connector, submit a valid signed event, and verify plan creation, duplicate handling, updates or cancellation, and status delivery or retrieval.

**Acceptance Scenarios**:

1. **Given** a connector is in setup, **When** it receives an event for an unambiguous leaver and successor, **Then** it processes the event and creates or updates a plan with an HR source label.
2. **Given** an event identifier has already been processed, **When** the same event is delivered again, **Then** it is acknowledged without applying the change twice.
3. **Given** an event refers to an email address that matches no account or multiple accounts, **When** it is processed, **Then** it is recorded as unmatched and shown to authorized administrators without creating an incorrect plan.
4. **Given** a connector is live, **When** it receives an absent, invalid, or expired signature, **Then** the event is rejected; a valid first signature moves a setup connector to live.
5. **Given** an HR event changes a date or cancels a termination, **When** the event is processed before cutoff starts, **Then** the corresponding plan is updated or cancelled and its status is reported to HR.
6. **Given** a status callback fails, **When** the callback is retried or HR polls for the event, **Then** HR can retrieve the plan status and the latest callback result.
7. **Given** an authorized administrator manages connectors, **When** they pause, delete, or rotate a connector secret, **Then** its delivery behavior and authentication follow the connector's resulting state.

---

### User Story 5 - Oversee, audit, and report offboarding (Priority: P2)

Administrators can manage plans within their authority, inspect connector deliveries, retry failed cutoff work, and review an auditable report of each completed handover.

**Why this priority**: Visibility and traceability let organisations detect problems, assign responsibility, and verify that work was handed over.

**Independent Test**: Review an open, completed, failed, and HR-created plan as the relevant roles and verify access boundaries, audit history, and report contents.

**Acceptance Scenarios**:

1. **Given** a user has delegated offboarding administration, **When** they manage plans or connectors, **Then** they can act across the instance and review connector deliveries.
2. **Given** a team lead administers only some groups, **When** they view and manage plans, **Then** they can do so only for accounts they are authorized to manage.
3. **Given** a plan reaches cutoff, **When** the creator and successor receive the report, **Then** it accounts for moved files and size, recreated and incoming shares, transferred groups and group-admin assignments, removed personal folders, and any retries.
4. **Given** a plan or connector is created, changed, cancelled, executed, retried, or has its authentication state changed, **When** an administrator reviews the audit history, **Then** the actor and relevant outcome are recorded.

## Edge Cases

- A plan created for a last working day that is today or in the past enters cutoff immediately; plans created for a future date remain in handover until their configured cutoff.
- The leaver cannot be selected as their own successor, and a disabled account cannot be selected as a successor.
- A cancelled plan stops future cutoff processing; it does not re-enable an account or restore data already removed by an already-started cutoff.
- Once cutoff has started, changes and cancellation are unavailable; a failed cutoff is continued only through an authorized retry.
- Nested personal folders are treated as private as a whole, even when they sit within a non-personal parent; overlapping selections do not cause retained parent content to be deleted.
- Ambiguous HR identity matches do not select an account automatically; repeated event identifiers do not create duplicate plans or callbacks as new events.
- If one cutoff step fails, later steps do not run until retry succeeds; completed earlier steps are not repeated in a way that duplicates their effects.
- The leaver's `admin` role is never assigned to the successor; the report calls out that an administrator must arrange any needed instance-admin access separately.
- Connector events with timestamps more than five minutes old are rejected, and a paused connector does not process new events.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized instance administrators, delegated offboarding administrators, and team leads with existing authority over the leaver MUST be able to create, view, edit, and cancel offboarding plans within their authority.
- **FR-002**: A plan MUST identify one leaver, one enabled successor other than the leaver, a last working day, a cutoff time, a status, a source, and its creator.
- **FR-003**: The system MUST allow at most one open plan per leaver; a new authorized request for that leaver MUST update the existing open plan.
- **FR-004**: A plan MUST become visible to involved people when saved, and its handover period MUST last until cutoff begins.
- **FR-005**: The default cutoff MUST be 18:00 in the instance time zone on the last working day; a plan for today or an earlier date MUST enter cutoff immediately.
- **FR-006**: Before cutoff starts, authorized actors MUST be able to change the successor, last working day, and cutoff time, or cancel the plan.
- **FR-007**: The leaver, successor, plan creator, authorized team leads, delegated offboarding administrators, and instance administrators MUST be able to see plans according to their roles; users MUST NOT see plans outside those permissions.
- **FR-008**: The leaver and successor MUST be notified when a plan names them, and relevant parties MUST be notified when a plan changes, is cancelled, or completes.
- **FR-009**: During handover, the successor MUST be able to browse a live, read-only view of the leaver's files, deleted items, and older versions through the successor's usual Files access contexts.
- **FR-010**: The successor MUST be able to share items from the preview for handover collaboration, and those shares MUST carry over to the corresponding transferred items.
- **FR-011**: The successor MUST be able to read the leaver's notes alongside the matching folders in the preview.
- **FR-012**: At cutoff, the handover preview MUST disappear and be replaced by the transferred content.
- **FR-013**: Until cutoff starts, the leaver MUST be able to mark and unmark any folder as personal and add or update notes for folders.
- **FR-014**: Before cutoff, the leaver MUST be able to download one archive containing all marked personal folders and their nested contents.
- **FR-015**: The leaver MUST receive a reminder three days before cutoff when personal folders are marked.
- **FR-016**: People other than the leaver MUST see only the count and combined size of personal folders, never their names or contents.
- **FR-017**: At cutoff, personal folders MUST be permanently removed, including their versions, without entering deleted files or being transferred to the successor.
- **FR-018**: Cutoff MUST disable the leaver's account, revoke active sessions, app passwords, and remembered logins, and request remote wipe for registered devices.
- **FR-019**: Cutoff MUST transfer the leaver's remaining files to the successor in a dated handover folder, preserving their usable folder structure.
- **FR-020**: Cutoff MUST recreate the leaver's outgoing user, group, mail, federated, and public shares under the successor where the corresponding recipient or link remains valid.
- **FR-021**: Cutoff MUST transfer incoming shares from members of the leaver's own groups to the successor and notify other incoming-share owners that they can re-share with the successor.
- **FR-022**: Cutoff MUST add the successor to the leaver's groups and transfer group-admin assignments, except for membership in the instance-admin group; the leaver's group memberships MUST remain on the disabled account.
- **FR-023**: Cutoff MUST set an out-of-office reply for the leaver with no end date, identifying the successor as replacement and using the configured message template.
- **FR-024**: The system MUST record cutoff progress in ordered steps; a failed step MUST stop later steps, mark the plan failed, and allow authorized administrators to retry from the failure without duplicating completed work.
- **FR-025**: On completion, the plan creator and successor MUST receive an in-app and email report, downloadable as a PDF, that accounts for file count and size, shares, incoming shares, group and group-admin changes, deleted personal folders, and retries.
- **FR-026**: Instance administrators and delegated offboarding administrators MUST be able to configure whether team leads can start plans, the default cutoff time, and the out-of-office template.
- **FR-027**: Authorized administrators MUST be able to create, inspect, pause, delete, and rotate credentials for HR connectors, and inspect a connector's recent event deliveries and callback results. Connector credentials MUST be shown only at creation or rotation.
- **FR-028**: An HR connector MUST accept departure-created, departure-updated, and departure-cancelled events and apply their outcomes to plans using the same validation and cutoff rules as manual plans.
- **FR-029**: HR event processing MUST identify the leaver and successor by their primary email addresses; zero or multiple matching accounts MUST result in a visible unmatched event and no incorrect plan.
- **FR-030**: HR event submission MUST be idempotent by event identifier, and a duplicate MUST be acknowledged without applying its change again.
- **FR-031**: A connector in setup MUST accept unsigned events for setup use and process them normally; its first valid signed event MUST move it to live. A live connector MUST reject events without a valid signature.
- **FR-032**: Signed HR events MUST use a timestamped HMAC-SHA256 signature over the raw event body; events more than five minutes old MUST be rejected.
- **FR-033**: For every status change to an HR-created plan, the system MUST send the event, plan, status, step, and message to the event-specific callback address when supplied, otherwise to the connector's default callback address.
- **FR-034**: Failed HR callbacks MUST be retried with increasing delays for up to 24 hours; authorized HR clients MUST be able to retrieve the status and most recent callback attempt details by polling.
- **FR-035**: The system MUST record plan creation, changes, cancellation, cutoff start, each cutoff step result, and connector creation, pause, deletion, credential rotation, and state changes in the administrative audit history.
- **FR-036**: The leaver and successor MUST receive activity updates for relevant plan creation, change, and completion events.
- **FR-037**: Administrators MUST be able to inspect plan status, list plans and connectors, and retry a failed plan using available administrative tools.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: The scheduled relationship between a leaver and successor, including cutoff date and time, source, creator, lifecycle status, and completed or failed cutoff steps.
- **Personal folder designation**: A private-data selection associated with a plan and one of the leaver's folders, including when it was marked.
- **Handover note**: A short message from the leaver associated with a folder and visible to the successor during preparation.
- **HR connector**: An organization-managed link to an HR system, including product and field mapping, authentication state, delivery settings, and credential.
- **HR event**: A unique HR instruction and its processing status, account matches, related plan, callback destination, and latest callback result.
- **Handover report**: A completion summary covering transferred work, sharing and role changes, personal data removal, and retries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability evaluation, at least 90% of authorized team leads can create a plan with a valid successor and date in under three minutes without administrator assistance.
- **SC-002**: In design-partner evaluation, at least 90% of successors can locate the handover preview and identify the files and notes relevant to their handover before cutoff.
- **SC-003**: 100% of completed handover reports account for every required cutoff category, including personal folders removed and any retries.
- **SC-004**: 100% of repeated HR events with the same event identifier are acknowledged without applying the instruction a second time.
- **SC-005**: 100% of cutoff step failures are visible on the plan with a recorded step and retry outcome; no later step is reported as complete before earlier required steps succeed.
- **SC-006**: After rollout, support requests about lost files, broken outgoing shares, or missing successor access following offboarding decrease by at least 30% compared with the organisation's pre-rollout baseline over a comparable period.

## Assumptions

- The instance time zone is the source for cutoff scheduling; a user's individual time zone does not change the configured cutoff.
- Plans for a last working day that is today or in the past enter cutoff immediately, consistent with the PRD's immediate-termination behavior, even if the default cutoff hour has not yet arrived.
- “Successor” is the product term used for the receiving colleague; no alternate “Deputy” or “Replacement” label is required in this release.
- Handover checklist templates, rehire workflows, account deletion, groupware data transfer, and emailing reports to a leaver's personal address are outside this release's scope.
- Existing account, file, sharing, group, notification, email, audit, and out-of-office capabilities are available to support the user-visible outcomes in this specification.
- The numeric usability and support-reduction targets are proposed evaluation thresholds because the PRD does not specify success thresholds; they should be checked against design-partner beta baselines.
- A cancelled plan prevents cutoff only if cutoff has not started; restoring effects after cutoff begins requires an administrator's separate recovery actions.
