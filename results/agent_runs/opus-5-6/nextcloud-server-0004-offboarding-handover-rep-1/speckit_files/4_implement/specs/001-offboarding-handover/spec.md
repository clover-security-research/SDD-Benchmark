# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026), target release Nextcloud 36". A team lead or an HR system plans a leaver's last working day and names a successor. The successor previews the leaver's files, the leaver sets personal folders aside, and at cutoff the account is disabled and files, shares and team roles are handed over and reported.

> Where this specification deliberately departs from the PRD, the requirement is marked **(D*n*)** and explained under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead plans an offboarding (Priority: P1)

Ana, group admin of *Sales-North*, opens Accounts, selects Ben and chooses **Start offboarding**. She picks the last working day and a successor (herself offered first as *Me*), and optionally writes Ben a message. Ben and the successor are notified, and the plan and its status are visible to everyone entitled to see it.

**Why this priority**: Everything else hangs off a plan. It replaces the manual checklist and takes the work off the IT queue.

**Independent Test**: As a group admin, create, change and cancel a plan for a group member. Check who is notified and who can see or manage it.

**Acceptance Scenarios**:

1. **Given** Ana administers a group Ben belongs to, **When** she starts a plan for Ben with a future date and an enabled successor, **Then** the plan is saved with an 18:00 instance-time cutoff, Ben gets a notification and an email, and the successor is notified.
2. **Given** Ben has an open plan, **When** an entitled person starts another one, **Then** they are shown the existing plan and, on confirmation, that plan is updated; no second plan exists.
3. **Given** Carl is not in any group Ana administers, or is an administrator, **When** Ana tries to start, view or change a plan for Carl by any route, **Then** she is refused and learns nothing about any plan Carl may have.
4. **Given** any person, **When** they try to start a plan with themselves as the leaver, **Then** it is refused.
5. **Given** a plan whose cutoff has not started, **When** Ana changes the date, cutoff time or successor, or cancels it, **Then** the change takes effect, affected people are notified and the change is audited.
6. **Given** Ana picks today or a past date, **When** she confirms, **Then** she is first warned that cutoff will start immediately and cannot be undone.
7. **Given** *Team leads can start offboarding* is off, **When** Ana opens Accounts, **Then** the action is absent and direct attempts are refused.

---

### User Story 2 - Cutoff hands everything over (Priority: P1)

At the cutoff time Ben's account is disabled and signed out everywhere. His files and shares continue under the successor, eligible team roles are handed over, the out-of-office reply is set, and a report is sent.

**Why this priority**: This is the core outcome: nothing lost, links intact, access ended on time.

**Independent Test**: Give an account files, every kind of share and several groups; let its plan reach cutoff; check access, files, links, roles and report.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** Ben can no longer sign in or sync by any existing session or app password, and devices registered for remote wipe receive the wipe.
2. **Given** Ben owned files and the successor already has files, **When** cutoff completes, **Then** Ben's files are in *Handover from Ben (2027-02-15)* in the successor's Files and the successor's own files are untouched.
3. **Given** Ben shared items by user, group, mail, federated and public link, **When** cutoff completes, **Then** the same links and recipients still work with the same passwords, expiry dates and permissions, and the successor manages the shares.
4. **Given** Dana had shared a folder with Ben personally, **When** cutoff completes, **Then** the successor has no access through that share, and Dana is told and can re-share with the successor in one click.
5. **Given** a transfer cannot succeed (for example, the successor has too little space), **When** cutoff runs, **Then** the account is still disabled, no personal folder has been deleted, the plan is *failed* with the reason, and administrators are notified.
6. **Given** a failed plan, **When** an offboarding admin fixes the cause and retries, **Then** the run resumes from the failed step without repeating or duplicating completed work.

---

### User Story 3 - Leaver keeps personal things personal (Priority: P1)

Ben opens **My offboarding**, sees the date, successor and what will be handed over, marks folders as Personal, downloads them as one ZIP, and adds notes for the successor.

**Why this priority**: Without it, a work handover exposes private data. It is a condition of use for Valmont Legal and must ship with the preview.

**Independent Test**: Mark top-level and nested folders Personal; check that no other person can learn their names or contents before, during or after cutoff.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** Ben marks *Private* and *Projects/2019 personal review* as Personal, **Then** both disappear from everything the successor can see, including deleted files, older versions and search, while everyone else entitled sees only a count and total size.
2. **Given** a new plan, **When** the successor looks before Ben's set-aside window has ended, **Then** they see that a handover is planned but none of Ben's files.
3. **Given** Personal folders exist, **When** Ben chooses the download before cutoff, **Then** he gets one ZIP with all of them, and nobody else can obtain it.
4. **Given** cutoff has completed, **When** any account, including the successor, looks for the Personal folders, their deleted items or old versions, **Then** nothing remains in Nextcloud.
5. **Given** a Personal folder is shared, **When** Ben marks it, **Then** he is warned that those shares will end at cutoff.

---

### User Story 4 - Successor previews the handover (Priority: P2)

The successor opens **Handover from Ben** in Files on web, desktop, mobile or WebDAV, browses Ben's current work files, deleted files and older versions, reads his notes, and shares items with colleagues who will help.

**Why this priority**: It lets questions be asked while the leaver is still there; the handover itself works without it.

**Independent Test**: Open the preview as successor, attempt every read and write operation, then change the successor and check access ends.

**Acceptance Scenarios**:

1. **Given** the preview is open, **When** Ben edits or deletes a work file, **Then** the successor sees the current state and can find the deleted file.
2. **Given** the preview is open, **When** the successor tries to create, change, move, restore or delete anything in it by any client, **Then** it is refused.
3. **Given** the preview is open, **When** the successor shares an item with a colleague, **Then** the colleague gets view-only access, which continues after cutoff.
4. **Given** the successor is replaced or the plan is cancelled, **When** the former successor or a helper opens the preview or a share made from it, **Then** access is gone.
5. **Given** cutoff completes, **When** the successor opens Files, **Then** the preview has been replaced by the transferred folder.

---

### User Story 5 - HR system drives plans (Priority: P2)

An offboarding admin sets up a connector. The HR system then creates, moves and cancels plans with signed events and receives status updates.

**Why this priority**: It is Hanseatic's and Kestrel's main ask, but manual plans deliver value first.

**Independent Test**: Use a scripted HR sender to go from sample payload through a signed pilot leaver to live operation, including forged, replayed and unmatched events.

**Acceptance Scenarios**:

1. **Given** a new connector in Setup, **When** an unsigned payload arrives during sample capture, **Then** it is available for field mapping, and no plan, account, notification or callback is affected.
2. **Given** a connector in Setup, **When** the first correctly signed event arrives, **Then** the connector becomes Live and the event is processed end to end.
3. **Given** a Live connector, **When** an event is unsigned, wrongly signed, altered in body or timestamp, or more than 5 minutes off, **Then** it is rejected with `401` and changes nothing.
4. **Given** an event ID that was already processed, **When** it is delivered again, **Then** it is acknowledged with `200` and has no further effect.
5. **Given** an event whose addresses match no account or several, **When** it is processed, **Then** it is stored as unmatched, no plan changes, and offboarding admins are notified.
6. **Given** an HR-created plan, **When** its status changes, **Then** the approved callback address receives the status; if it is down, delivery is retried for 24 hours.
7. **Given** an event naming a callback address that is not approved for the connector, **When** the status changes, **Then** nothing is sent to that address and the refusal is in the delivery log.

---

### User Story 6 - Team roles continue (Priority: P2)

After a lecturer leaves, the successor is in the same groups and runs the same teams, without anyone gaining roles that the person who planned the offboarding could not have given.

**Why this priority**: It is Brightwater's main ask, and the part with the greatest risk of unintended access.

**Independent Test**: Run cutoffs planned by a team lead, an offboarding admin and an instance admin for the same mix of groups and compare the roles granted.

**Acceptance Scenarios**:

1. **Given** an offboarding admin planned the offboarding, **When** cutoff completes, **Then** the successor has every ordinary group membership and group-admin assignment of the leaver.
2. **Given** Ana administers only *Sales-North* and Ben is also in *Finance* and is group admin of *Bids*, **When** her plan reaches cutoff, **Then** the successor joins *Sales-North*, while *Finance* and the *Bids* role await an administrator's confirmation.
3. **Given** pending roles, **When** an instance admin confirms them before or after cutoff, **Then** they are granted at cutoff or at once respectively.
4. **Given** the leaver belongs to `admin` or another group that confers administration rights, **When** cutoff completes, **Then** that membership is not handed over and is listed in the report.

---

### User Story 7 - Administrators run and trace the feature (Priority: P3)

Administrators set defaults, delegate the Offboarding section, watch plans and deliveries, retry failures and prove afterwards what happened.

**Why this priority**: Necessary for operation at scale, but built on the other stories.

**Independent Test**: Delegate the section, run a plan that fails once, and reconstruct the full history from audit log and report.

**Acceptance Scenarios**:

1. **Given** a group has been delegated the Offboarding section, **When** its members open it, **Then** they can manage plans and connectors but gain no other administration rights.
2. **Given** a completed plan, **When** the creator or successor opens the report, **Then** it shows counts, sizes, roles and retries, and can be downloaded as PDF.
3. **Given** the audit log, **When** an administrator filters for a plan, **Then** every change and cutoff step has a time, an actor or connector and an outcome.

### Edge Cases

**Plans and people**

- The successor is disabled or deleted before cutoff: the plan's managers are alerted when it happens. If unresolved at cutoff, the account is still disabled on time, then the plan stops as failed before anything is deleted or moved.
- The successor is also leaving: the person planning is warned.
- The creator loses their rights or leaves: the plan continues, and other entitled people can manage it.
- The leaver joins or leaves groups during the handover: management rights and role handover follow the memberships at the time of the action.
- The leaver is deleted or disabled by other means: a disabled leaver's plan still runs; a deleted leaver's plan is closed as cancelled with the reason.
- The last enabled instance admin cannot be offboarded.
- A change or cancellation arrives while cutoff is starting: exactly one wins, and the requester is told if it was too late.

**Files**

- The successor lacks space, has never signed in on an encrypted instance, or files are encrypted in a way that prevents transfer: warned at planning and during handover, detected at cutoff before deletion.
- A folder with the target name exists: a distinct name is used; nothing is merged or overwritten.
- Two leavers with the same display name hand over to one successor: the folders remain distinguishable.
- A Personal folder is renamed or moved: the mark follows it. Items moved out are handed over; items moved in are personal.
- A Personal folder contains another, or everything is marked: nested folders are counted once; count and size make this visible to the team lead.
- An immediate termination leaves the leaver no time to set anything aside: the planner is told so before confirming.
- The successor already has the same item through another share: access is not reduced or duplicated.

**HR**

- An update or cancellation arrives for a leaver without an open plan, or after cutoff started: no plan changes, and the outcome is logged and reported back.
- An event arrives for a paused or deleted connector: it is refused and not processed.
- An event names an administrator as leaver: it is held for an instance admin.
- Events arrive out of order or simultaneously: at most one open plan results and no processed event is applied twice.

## Requirements *(mandatory)*

"Plan manager" below means a person allowed to manage a given plan under FR-006.

### Functional Requirements

#### Plans

- **FR-001**: A plan MUST record leaver, successor, last working day, cutoff time, status, source (manual or a named HR connector), creator, optional message to the leaver, and progress per cutoff step.
- **FR-002**: Status MUST be one of `scheduled` (saved, preview not yet open), `in_handover` (preview open), `executing`, `completed`, `cancelled` or `failed`. All except `completed` and `cancelled` count as open.
- **FR-003**: There MUST be at most one open plan per leaver, including under simultaneous requests. Starting another MUST lead to updating the open one, after a person has been shown it and confirmed.
- **FR-004**: The cutoff time MUST default to the configured time (initially 18:00) in instance time on the last working day. A plan dated today or earlier MUST go to cutoff immediately, unless a cutoff time still ahead today was chosen explicitly.
- **FR-005**: Successor, date and cutoff time MUST be changeable, and the plan cancellable, until cutoff starts. After a failure, only the administrators in FR-008 may act on the plan, and they may name a different successor as long as no files have been transferred.
- **FR-006**: Starting, editing and cancelling MUST be allowed only to: instance admins; offboarding admins; delegated user admins; and team leads for leavers whose accounts they may disable today, while the team-lead setting is on. Leavers who hold instance or any delegated administration rights MUST be manageable only by instance admins. **(D1)** Nobody may start a plan for themselves.
- **FR-007**: A plan MUST be visible only to its leaver, successor and creator, the leaver's team leads, offboarding admins, instance admins and other plan managers.
- **FR-008**: Retrying a failed cutoff MUST be limited to instance admins and offboarding admins, subject to the administrator-leaver rule in FR-006.
- **FR-009**: Every permission MUST be checked by the system at the time of each action, on every route (web, API, files access, background processing), not only by hiding controls. Refusals MUST NOT reveal whether a plan exists. Starting, changing, cancelling and retrying plans, confirming roles, and all connector changes MUST require the same recent identity confirmation as disabling an account.
- **FR-010**: The successor MUST be an enabled account other than the leaver. No acceptance is needed; they MUST be notified when named or replaced.
- **FR-011**: The successor picker MUST offer every enabled account, with the current user first as *Me*, only to people who may start a plan. It MUST show no more than is needed to tell accounts apart.
- **FR-012**: The leaver MUST be notified in-app and by email when a plan is created, changed or cancelled, and MUST find it under **My offboarding** in personal settings.
- **FR-013**: The system MUST warn plan managers at planning time, and again if it arises later, about conditions that would make cutoff fail: insufficient space, an unusable successor, or files that cannot be transferred. Warnings MUST NOT name the leaver's files.

#### Personal folders and notes

- **FR-014**: Until cutoff starts, the leaver, and nobody else, MUST be able to mark and unmark as Personal any folder they own in their own Files, but not the whole Files root, received shares, team folders or external storage.
- **FR-015**: Names, paths and contents of Personal folders MUST NOT be disclosed to anyone through this feature, including in the preview, deleted files, versions, search, thumbnails, notes, notifications, activity, logs, HR callbacks and the report. Others entitled to the plan MUST see only the number and total size. Access people already had through the leaver's own shares is unaffected until cutoff.
- **FR-016**: Marking a folder MUST take effect at once and end any access to it that arose from the preview, including shares made from the preview.
- **FR-017**: At cutoff, Personal folders MUST be permanently deleted together with their older versions and any deleted items that came from them. No copy may be left in *Deleted files*. Shares of them end.
- **FR-018**: The leaver MUST be able to download all Personal folders as one ZIP at any time before cutoff, MUST be told clearly that they will be permanently deleted, and MUST get a reminder 3 days before cutoff, or on creation if less time remains.
- **FR-019**: The leaver MUST be able to add, edit and remove plain-text notes on folders they own. Notes MUST be readable by the successor in the Files sidebar while the preview is open and on the transferred folder afterwards; notes on Personal folders MUST never be shown and MUST be deleted with them.
- **FR-020**: **My offboarding** MUST show date, successor, a summary of what will be handed over, when the preview opens, and that deleted files and older versions outside Personal folders will be visible to the successor.

#### Handover preview

- **FR-021**: The successor MUST be told of the handover at once, but **Handover from \<leaver\>** MUST open only when the leaver confirms they have set their personal folders aside or when the set-aside window ends, whichever is first. The window defaults to 24 hours from saving; instance admins can change it or set it to zero. **(D2)**
- **FR-022**: Once open, the preview MUST appear in the root of the successor's Files on web, desktop, mobile and WebDAV and show the current state of the leaver's own files, deleted files and older versions, minus everything personal.
- **FR-023**: The preview MUST contain nothing else from the leaver's account: no items others shared with the leaver, team folders, external storage, encryption keys, unfinished uploads or other internal data.
- **FR-024**: The preview MUST be read-only for the successor on every route, and MUST NOT count against their quota.
- **FR-025**: The successor MUST be able to share preview items with accounts on the same instance, view-only and without re-sharing. Public, mail and federated shares from the preview MUST be refused. **(D3)** The existing instance sharing restrictions apply.
- **FR-026**: Shares made from the preview MUST continue on the transferred items after cutoff. They MUST end if the plan is cancelled or the successor replaced, as MUST the former successor's own access.
- **FR-027**: The preview MUST disappear at cutoff; the transferred files MUST take its place.

#### Cutoff

- **FR-028**: Cutoff MUST start within 10 minutes of the cutoff time on an instance whose background processing runs as recommended, exactly once per plan, whether or not the leaver, creator or successor is online.
- **FR-029**: Cutoff MUST run these steps in order, recording the result of each: (1) disable the account and end access; (2) check that the handover can succeed; (3) delete Personal folders; (4) transfer files; (5) transfer outgoing shares; (6) handle incoming shares; (7) hand over roles; (8) set out-of-office; (9) report. **(D4)**
- **FR-030**: A failed step MUST stop the run, set the plan to `failed`, keep the account disabled and alert offboarding and instance admins. A partial failure within a step, such as one share that could not be carried over, MUST be recorded and never reported as success.
- **FR-031**: A retry MUST resume from the failed step and be safe to repeat without lost, duplicated or doubly granted items.
- **FR-032**: Ending access MUST cover all sessions, app passwords and remembered sign-ins. Devices registered for remote wipe MUST still be able to receive the wipe but MUST NOT be able to use the account otherwise.
- **FR-033**: Everything the leaver owns in Files that is not personal MUST move to *Handover from \<leaver\> (\<last working day\>)* in the successor's Files, with older versions kept. Items remaining in the leaver's *Deleted files* stay with the disabled account.
- **FR-034**: User, group, mail, federated and public-link shares made by the leaver on their own files MUST keep working with unchanged link addresses, recipients, permissions, passwords and expiry dates, managed by the successor.
- **FR-035**: Where the leaver had re-shared someone else's item, existing recipients and links MUST keep working, control MUST pass to the item's owner rather than the successor, and the owner MUST be told. **(D5)**
- **FR-036**: No item shared with the leaver personally may pass to the successor automatically. Each sharer MUST get one notification listing their affected items with a one-click *Re-share with successor*, which grants no more than the original permissions and is usable only by someone still entitled to share the item. **(D6)** Items shared with a group follow group membership.
- **FR-037**: An out-of-office period MUST be set on the leaver's account from cutoff with no effective end, using the configured message template and naming the successor.

#### Role handover

- **FR-038**: At cutoff the successor MUST be added to the leaver's groups and take over the leaver's group-admin assignments, limited to what the authority behind the plan covers: **(D7)**
  - instance admins, offboarding admins, delegated user admins and Live HR connectors: all ordinary groups and group-admin assignments;
  - team leads: membership of groups they themselves administer, and no group-admin assignments.
- **FR-039**: The authority behind a plan MUST be that of whoever last set the successor, and MUST still hold at cutoff. Later edits of other fields by someone with more rights MUST NOT widen it.
- **FR-040**: Roles outside that authority MUST be listed as *awaiting confirmation* on the plan and in the report. Instance admins and delegated user admins MUST be able to confirm or decline them individually, before or after cutoff. Changing the successor MUST void confirmations.
- **FR-041**: Membership of `admin`, or of any group that confers delegated administration rights, MUST never be handed over, by default or by confirmation. The report MUST list it.
- **FR-042**: The leaver MUST keep their memberships while disabled. Groups whose membership is managed outside Nextcloud and cannot be changed MUST be listed in the report, without failing the cutoff.

#### Report and traceability

- **FR-043**: After cutoff the creator and successor MUST receive a report in-app and by email, downloadable as PDF: files moved (count, size), shares carried over, incoming shares handled, roles handed over, awaiting or excluded, Personal folders deleted (count, size only), partial failures and retried steps. For HR-created plans the offboarding admins receive the creator's copy.
- **FR-044**: The report MUST be accessible only to the creator, successor, offboarding admins and instance admins.
- **FR-045**: The admin audit log MUST record, with actor or connector: plan creation, change and cancellation; cutoff start and each step's outcome; retries; role confirmations; and connector creation, change, pause, deletion, secret rotation, state change and callback-address approval. It MUST NOT contain secrets or Personal folder names.
- **FR-046**: Activity MUST show the leaver plan creation and changes, and the successor being named and cutoff completion.
- **FR-047**: Other apps MUST be able to react to a plan being created, updated or cancelled and to cutoff starting and completing, receiving the plan, leaver and successor identifiers.
- **FR-048**: Opted-in telemetry MUST provide, only as aggregates: plans per month, share from HR, median days from creation to cutoff, failure rate per step and share of successors who opened the preview.

#### HR connectors

- **FR-049**: Instance admins and offboarding admins MUST be able to create, edit, pause, resume, delete and rotate the secret of connectors, with name, HR product, field mapping and default callback address. The secret MUST be system-generated, shown once, stored so that it cannot be read back, and replaced immediately on rotation.
- **FR-050**: Every event MUST be verified with the connector's secret. The signature MUST cover the timestamp as well as the exact body, and events more than 5 minutes old or in the future MUST be rejected. **(D8)**
- **FR-051**: In Setup, unsigned or invalidly signed payloads MUST be used only as mapping samples. They MUST NOT create, change or cancel plans, look up accounts, notify anyone, trigger callbacks or change connector state. Capture MUST be started by an administrator, end by itself after at most 60 minutes, and keep at most the 10 latest samples, deleted when the connector goes Live. **(D9)**
- **FR-052**: The first validly signed event MUST move a connector from Setup to Live and be processed normally. From Live, events without a valid signature MUST get `401`. A connector MUST never return from Live to Setup; pausing and resuming or rotating the secret does not change this.
- **FR-053**: Connector addresses MUST NOT be guessable from one another, and event size and request rate MUST be limited. Rejections MUST NOT disclose connector, account or plan information.
- **FR-054**: Event types MUST be created, updated and cancelled. A processed event ID MUST be ignored on redelivery, per connector, for as long as the connector exists, even after its log entry has been trimmed. Unmatched events MAY be redelivered and are then evaluated afresh.
- **FR-055**: Leaver and successor MUST be found by exact email address among all accounts. Only an address the organisation controls or has verified counts; an address the account holder could set unchecked MUST NOT produce an automatic match. **(D10)** No match, several matches or an unusable successor MUST leave the event `unmatched`, change nothing, appear in the log and alert offboarding admins.
- **FR-056**: Plans from HR events MUST follow the same rules as manual plans and be labelled *From HR (\<product\>)*. Creation and update events MUST update an existing open plan, whatever its source; a cancellation MUST affect only plans that connector created or has updated. Events naming a leaver with administration rights MUST be held until an instance admin releases them.
- **FR-057**: On each status change of a plan linked to a connector, the system MUST report event ID, plan ID, status, step and message to the event's callback address, or else the connector's default. Messages MUST NOT contain file names or personal-folder information.
- **FR-058**: Callbacks, including every redirect they follow, MUST go only to destinations approved for that connector; anything else MUST be refused and logged, and an unapproved event address MUST fall back to the default. Approving a destination on a local or private network MUST require an instance admin. Destinations MUST use encrypted transport unless an instance admin explicitly allows otherwise. **(D11)**
- **FR-059**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours have passed.
- **FR-060**: An HR system MUST be able to poll an event of its own connector for the callback information plus the last attempt (time, response status, first 2 KB of the response). Polling MUST always require a valid signature covering the timestamp and the address requested, also in Setup. **(D9)**
- **FR-061**: The delivery log MUST show instance and offboarding admins the last 500 events per connector with payload, signature result, status and last callback result. *Send test event* MUST exercise the connector without affecting any account or plan or moving it to Live.

#### HR interface contract

- **FR-062**: The interface agreed with design partners MUST be:
  - Submit: `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`; poll: `GET` on the same address followed by `/{eventId}`.
  - Event fields: `event_id`, `type` (`leaver.created`, `leaver.updated`, `leaver.cancelled`), `employee_email`, `last_working_day`, `successor_email`, optional `callback_url`. A cancellation needs only the first three; an update may omit an unchanged date or successor.
  - Headers: `X-Nextcloud-HR-Timestamp` and `X-Nextcloud-HR-Signature: sha256=<hex>`, HMAC-SHA256 keyed with the connector secret over the content defined in FR-050 and FR-060.
  - Callback fields: `event_id`, `plan_id`, `status`, `step`, `message`.
  - Answers: `202` for an accepted event, with the plan ID if already known (otherwise it is available by callback or polling); `200` for a duplicate; `401` for an invalid signature or timestamp; a distinct client error for malformed content.

#### Administration

- **FR-063**: The feature MUST ship enabled in Nextcloud 36 with an **Offboarding** administration section that instance admins can delegate to groups. It holds the team-lead setting (default on), default cutoff time (18:00), set-aside window (24 hours), out-of-office template (default "\<name\> has left \<organisation\>. Please contact \<successor\>."), plans and HR connectors with state and event address.
- **FR-064**: Server operators MUST be able to list plans, retry a failed plan and list connectors from the command line (`occ offboarding:list`, `occ offboarding:retry <planId>`, `occ offboarding:connector:list`), without secrets being shown.

### Key Entities

- **Offboarding plan**: One leaver's departure: successor, date and cutoff time, status, source, creator, message, the authority that set the successor, and progress per step. At most one open per leaver.
- **Personal mark**: The leaver's statement that a folder is private; follows the folder; removed after cutoff or cancellation.
- **Handover note**: Plain text by the leaver on one folder of a plan.
- **Role handover item**: One group membership or group-admin assignment with its outcome: granted, awaiting confirmation, declined, excluded or not possible.
- **Handover report**: The permanent result of a cutoff, without personal-folder details.
- **HR connector**: A trusted link to one HR system: product, mapping, secret, state (Setup, Live, Paused), default and approved callback destinations.
- **HR event**: One received message, its verification and processing result, related plan and last callback attempt.
- **Mapping sample**: A short-lived, untrusted payload used only to configure field mapping.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can plan an offboarding in under 2 minutes without help from IT; at least 90% succeed at the first attempt in usability tests.
- **SC-002**: At least 99% of cutoffs start within 10 minutes of the planned time, and no leaver can access the account once the first step is done.
- **SC-003**: In acceptance tests covering every share type, 100% of the leaver's non-personal files and own shares remain usable after cutoff, with unchanged link addresses.
- **SC-004**: At least 95% of cutoffs complete without a retry, and every failure is either resolved by a retry or explained to an administrator.
- **SC-005**: No test, by any client or role, reveals the name or contents of a Personal folder to anyone through this feature, and none is recoverable within Nextcloud after cutoff.
- **SC-006**: Across all combinations of planner and leaver roles tested, no successor receives a role that neither the planner's authority nor an administrator's confirmation covers.
- **SC-007**: No unsigned, forged, altered or replayed HR event changes any plan or account, and no callback reaches an unapproved destination.
- **SC-008**: 95% of valid HR events are reflected in a plan within 10 minutes, with no data re-entered by hand.
- **SC-009**: Within two quarters of release, the share of admin tickets about leavers falls from 15% to 7.5% or less on instances using the feature.
- **SC-010**: For any completed plan, an administrator can establish who planned it, what changed and what each step did within 5 minutes.
- **SC-011**: At least 60% of successors open the preview before cutoff on plans made a week or more ahead.

## Assumptions

### Decisions that change the PRD

Nobody was available to clarify, so these were decided here. Product should confirm them; D2, D6, D7 and D9 are the most visible.

| # | PRD position | Decision | Reason |
|---|---|---|---|
| D1 | Offboarding admins and HR can offboard anyone | Leavers with administration rights need an instance admin | A plan gives a chosen person all of the leaver's files. Otherwise a delegated section or HR feed could take over an administrator's data. |
| D2 | Preview opens the moment a plan is saved (FR-6) | It opens after the leaver confirms or a 24-hour window ends | Personal folders can only be marked once a plan exists, so an instant preview would expose them first, against G4. It also gives `scheduled` a meaning. Setting the window to zero restores the PRD behaviour. |
| D3 | Successor can share preview items | Only internally, view-only | The PRD's purpose is colleagues who help. The files still belong to the leaver and must not be published by someone else. |
| D4 | Personal folders are deleted right after disabling | A feasibility check comes first | Deletion cannot be undone; a predictable failure should be found before it. |
| D5 | All shares the leaver made go to the successor | Re-shares of other people's items go to the item's owner | The successor may have no right to the item (G5), while recipients keep access (G2). |
| D6 | Personal shares from same-group members move automatically (§7.4 step 5) | Every sharer decides, by one click | Contradicts G5. With large groups, "same group" can cover almost everyone. Group shares still carry team work forward. |
| D7 | Successor gets every group and group-admin role | Limited to the planner's authority; the rest needs confirmation | A team lead could otherwise name themselves successor and gain groups they do not run. This confirms individual extra roles; it is not plan approval, which stays a non-goal. |
| D8 | Signature covers only the body (FR-24) | It also covers the timestamp | An unprotected timestamp can be refreshed by an attacker, which defeats the 5-minute limit. |
| D9 | Setup processes unsigned events normally; polling matches (FR-26, FR-31) | Unsigned payloads are samples only; polling is always signed | Anyone who knew the address could disable an account and receive its files. Mapping with a real payload still works, and a pilot leaver runs end to end with a signed event. |
| D10 | Match on primary email address (FR-21) | Only organisation-controlled or verified addresses | In Nextcloud the primary address is the account holder's own choice; someone could claim an address to be picked as successor. |
| D11 | Callback address from the event, local addresses allowed, redirects followed (§9.5) | Only destinations approved per connector, on every hop | Otherwise an event could make the server contact internal systems and return their answers through polling. On-premises HR systems and per-transaction addresses still work once approved. |

### Other assumptions

- **Open PRD questions**: cutoff uses instance time, though each plan's time can be set; checklists per group are out of scope; the report is not sent to private email addresses; the term is "Successor".
- **Team-lead reach**: as the PRD intends, a team lead who shares one group with a leaver can hand over all of that leaver's non-personal files, including to themselves. The leaver's notification, the audit log and the report provide the visibility.
- **Successor picker**: showing every enabled account to team leads is wider than what they see today, and is taken as an intended product choice.
- **Immediate terminations**: the leaver cannot set anything aside, so unmarked private files are handed over. Organisations should cover this in their own policy.
- **Personal marks are trusted**: a leaver could mark business files as Personal; count and size are shown so that a manager can ask in time. Backups and downloaded or synced copies are outside this feature's control.
- **Adding outsiders to groups**: a team lead may bring a successor from outside their groups into a group they administer.
- **Retention**: plans and reports are kept until an administrator removes the related accounts; HR payloads are kept only within the 500-event log.
- **Out of scope**: deleting accounts, groupware data beyond the out-of-office reply, rehiring, plan approval, and any change to the existing ownership-transfer command or personal setting.

### Dependencies and constraints for planning

Findings from the current code base that affect the PRD's reuse plan (§9):

- The existing ownership transfer (`OwnershipTransferService`) refuses a non-empty destination in move mode and otherwise chooses its own folder name. It also moves all personal incoming shares, passes re-shares to the new owner, and only logs shares it cannot restore. It therefore cannot meet FR-030 and FR-033 to FR-036 as it stands, and existing callers must not change behaviour.
- The existing account-access rule (`ISubAdmin::isUserAccessible()`) returns true for one's own account; today's disable action excludes self separately. FR-006 needs the same exclusion.
- Devices learn of a remote wipe through their existing token, so revoking all tokens would prevent the wipe (FR-032).
- The leaver's home holds more than files, including keys and uploads, so exposing it as a whole would breach FR-015 and FR-023.
- The out-of-office service requires a last day, so "no end" needs a far-future date. Whether outside senders get an email reply depends on the installed mail integration.
- Transfer of files under end-to-end encryption, or server-side encryption without a master key, is not possible today; FR-013 and the feasibility check apply.
- Existing components to build on: group, sub-admin and delegated-settings management, session and token management, notifications, mail, activity, audit log and background processing.
- Schedule: on master 14 January 2027, design-partner beta 21 January, feature freeze 18 February, release 25 March. Personal folders (Story 3) must ship no later than the preview (Story 4).
- The size and number of subsystems touched call for several focused pull requests and an upstream discussion ticket before implementation, as the repository guidelines ask.
