# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Offboarding and Handover' (Draft v0.7, 3 December 2026, target Nextcloud 36): planned offboarding plans with a successor and last working day, a read-only handover preview, personal folders, an ordered cutoff (disable, delete personal, transfer files and shares, role handover, out of office, report) and HR connectors that drive plans through signed events with status callbacks and polling."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead plans an offboarding and cutoff hands everything over (Priority: P1)

Ana is the group admin of *Sales-North*. Ben, a member of that group, is leaving on 15 February. In **Accounts**, Ana chooses **Start offboarding** for Ben. She picks the last working day, names a successor (herself, shown at the top as *Me*, or any other enabled account) and can add a message for Ben. Ben is notified in-app and by email. The successor is told they were named. At the cutoff time, Nextcloud disables Ben's account and signs out all his devices. Ben's files then land in the successor's Files under *Handover from Ben (2027-02-15)*, his shares and public links keep working under the successor, the successor takes over Ben's team roles, an out-of-office reply naming the successor is turned on, and Ana and the successor get a handover report.

**Why this priority**: This is the core value (goals G1, G2, G3, G7). Without plans and cutoff, nothing else in the feature matters. On its own it already replaces the manual "transfer ownership + disable" routine, which accounts for 15% of admin support tickets.

**Independent Test**: As a group admin, create a plan for a member of the group with a cutoff a few minutes in the future and wait for the cutoff. Check that the account is disabled and its sessions are revoked, that the files are under the successor's handover folder, that the public links still resolve, that the successor is in the leaver's groups, that out of office is set and that both people received the report.

**Acceptance Scenarios**:

1. **Given** Ana is group admin of *Sales-North* and Ben is a non-admin member of it, **When** Ana starts offboarding for Ben with last working day 2027-02-15 and successor Ana, **Then** a plan is saved with status `in_handover`, cutoff 2027-02-15 18:00 instance time, source `manual`, creator Ana. Ben gets a notification and an email, and the plan shows in Ben's **My offboarding** settings.
2. **Given** Ana is group admin of *Sales-North* only, **When** she tries to start offboarding for an account that is not in any group she administers, or for an instance admin, **Then** the request is refused before any plan is stored, the same way she could not disable that account today.
3. **Given** an open plan exists for Ben, **When** someone with permission over Ben starts another plan for Ben, **Then** the existing open plan is updated (no second open plan exists) and the change is audited.
4. **Given** a plan with last working day today or in the past, **When** it is saved, **Then** cutoff starts at the next scheduler run, without waiting for the default cutoff time.
5. **Given** a plan whose cutoff time has passed, **When** cutoff runs, **Then** the steps run in this order: disable and sign out, delete personal folders, transfer files, transfer outgoing shares, handle incoming shares, role handover, out of office, report. Each step is recorded on the plan.
6. **Given** a cutoff step fails, **When** the failure happens, **Then** the run stops, the plan becomes `failed` and records the failed step. An instance or offboarding admin can then retry, and the retry resumes from the failed step without repeating completed steps.
7. **Given** cutoff has completed, **When** an external partner opens one of Ben's public links, **Then** the link still works and serves the same content, now owned by the successor.
8. **Given** a plan in `scheduled` or `in_handover`, **When** an authorised person changes the successor, date or cutoff time, or cancels the plan, **Then** the change takes effect. **Given** cutoff has started, **Then** such changes and cancellation are refused.

---

### User Story 2 - Leaver keeps personal things personal (Priority: P1)

Ben opens **My offboarding** and sees his date, his successor and a summary of what will be handed over. He marks his folder *Private* and the nested folder *Projects/2019 personal review* as **Personal**. He can download all his personal folders as one ZIP at any time before cutoff, and he gets a reminder 3 days before cutoff. At cutoff, personal folders are deleted permanently and are never handed over. Nobody but Ben ever sees their names or contents.

**Why this priority**: Goal G4. The data protection officer of one design partner made this a precondition for adoption. Because the successor preview (Story 3) exists, personal data must be protected from the first moment a plan exists. This story ships together with Story 1.

**Independent Test**: As a leaver with an open plan, mark two folders as personal and download the ZIP. Check that the successor, the team lead and the admins see only the count and total size. Run cutoff and check that the folders, their trashed copies and their versions are gone and were not transferred.

**Acceptance Scenarios**:

1. **Given** Ben has an open plan, **When** he marks a folder that he owns in his own Files as Personal, **Then** it is recorded, and the plan shows other viewers only "2 personal folders, 1.2 GB" (count and total size).
2. **Given** a folder that Ben received through a share, a team or group folder, or external storage, **When** he tries to mark it as Personal, **Then** the action is refused, because only content owned by Ben in his own home can be personal.
3. **Given** Ben has personal folders, **When** the successor, the team lead or an admin views the plan, the handover preview, its deleted files or its versions, **Then** no name, path, content, deleted item or version from a personal folder is visible or downloadable to them.
4. **Given** cutoff runs, **When** the "delete personal folders" step completes, **Then** the personal folders, any of their items in Ben's deleted files and all their versions are removed permanently. None of that content reaches the successor.
5. **Given** the plan's cutoff is 3 days away, **When** the reminder time passes, **Then** Ben gets a reminder to download his personal folders.
6. **Given** cutoff has started, **When** Ben (or anyone) tries to mark, unmark or download personal folders, **Then** the action is refused.

---

### User Story 3 - Successor previews the handover and reads notes (Priority: P2)

As soon as the plan is saved, the successor sees a read-only folder **Handover from Ben** in the root of their Files, on the web, desktop, mobile and WebDAV. It shows Ben's files live, including his deleted files and older versions, so the successor can ask questions while Ben is still there. Ben's notes for a folder appear in the sidebar of that folder in the preview. The successor can share items from the preview with internal colleagues who help with the handover, and those shares carry over at cutoff. At cutoff the preview folder disappears and the transferred files replace it.

**Why this priority**: Goal G3 and an explicit design-partner ask. It is valuable, but cutoff (Story 1) still works without it.

**Independent Test**: Create a plan and log in as the successor. Check that the preview folder appears, reflects changes Ben makes, refuses every write and delete, shows Ben's notes and hides personal folders. Share an item with a colleague, run cutoff, and check that the share survives on the transferred item.

**Acceptance Scenarios**:

1. **Given** a saved plan, **When** the successor lists their root folder, **Then** *Handover from <leaver display name>* is present. No other user sees it.
2. **Given** the preview, **When** the successor tries to create, edit, rename, move, delete or restore any item, **Then** the operation is refused.
3. **Given** the preview, **When** the successor shares an item with an internal user or group, **Then** the share is created. **When** they try to create a public link, a mail share or a federated share from the preview, **Then** it is refused.
4. **Given** Ben wrote a note on a folder, **When** the successor opens that folder's sidebar in the preview, **Then** the note is shown as plain text.
5. **Given** the plan is cancelled, or the successor is changed, **When** the former successor next accesses their Files, **Then** the preview is gone, and so are any shares they created from it.
6. **Given** cutoff completes, **Then** the preview folder is gone, and the transferred folder *Handover from Ben (<date>)* is in its place, with the shares made from the preview still in effect.

---

### User Story 4 - Role handover keeps teams working (Priority: P2)

When a lecturer leaves, the successor is added to every group the lecturer belonged to and takes over the lecturer's group-admin assignments. Student groups, group folders and links keep working the next morning. The leaver keeps their memberships while disabled, so a mistaken plan is easy to undo.

**Why this priority**: Goal G3 and the primary ask of one design partner. It is a single cutoff step that builds on Story 1.

**Independent Test**: Make the leaver a member of groups A and B and group admin of group C. Run cutoff and check that the successor is a member of A and B and group admin of C, and that the leaver is still a member of A, B and C. Check that privileged groups are reported and not handed over.

**Acceptance Scenarios**:

1. **Given** the leaver is in groups A and B and group admin of C, **When** role handover runs, **Then** the successor joins A and B and becomes group admin of C. The leaver's own memberships remain.
2. **Given** the leaver is in `admin` or in any group that grants admin or delegated-admin rights, **When** role handover runs, **Then** those groups are not handed over and the report lists them for manual handling.
3. **Given** a team lead (not an instance admin or offboarding admin) created the plan, **When** role handover runs, **Then** the successor gets only memberships and group-admin assignments for groups that this team lead administers. All other groups are listed in the report for manual handling.

---

### User Story 5 - Sharers decide about shares they gave the leaver (Priority: P3)

Some shares the leaver received come from people outside the leaver's own groups. Those people are told at cutoff and can re-share the item with the successor in one click. Shares the leaver received from members of their own groups move to the successor automatically, so team work continues.

**Why this priority**: Goal G5. It matters for trust, but the core handover does not depend on it.

**Independent Test**: Give the leaver one incoming share from a member of their group and one from a user outside their groups. Run cutoff and check that the first now targets the successor. Check that the second sharer receives a *Re-share with successor* notification, and that accepting it creates the share for the successor.

**Acceptance Scenarios**:

1. **Given** an incoming share from a member of one of the leaver's groups, **When** cutoff handles incoming shares, **Then** the share is moved to the successor.
2. **Given** an incoming share from someone outside the leaver's groups, **When** cutoff handles incoming shares, **Then** it is not moved. The sharer gets a *Re-share with successor* notification, and one click creates an equivalent share with the successor.
3. **Given** the sharer ignores the notification, **Then** nothing is shared with the successor.

---

### User Story 6 - HR system drives plans through a connector (Priority: P3)

An instance or offboarding admin creates an HR connector and gets its secret, which is shown once. The HR system sends `leaver.created`, `leaver.updated` and `leaver.cancelled` events. Plans appear labelled *From HR (<product>)* and behave like manual plans. Nextcloud reports each status change back to the HR system, and HR systems that cannot receive callbacks poll for the status instead.

**Why this priority**: Goal G6. Only some organisations run an HR system, and every outcome can also be reached manually, so this layer comes last.

**Independent Test**: Create a connector, send a sample event in Setup, then send a signed `leaver.created` event. Check that the connector turns Live and the plan is created. Send `leaver.updated` and `leaver.cancelled`. Check that callbacks reach the configured HR endpoint and that polling returns the status.

**Acceptance Scenarios**:

1. **Given** a connector in **Setup**, **When** an unsigned or invalidly signed event arrives, **Then** it is stored and shown in the delivery log as a sample for field mapping, marked "unverified". No plan is created, changed or cancelled, no callback is sent, and no account data is returned in the response.
2. **Given** a connector in Setup or Live, **When** an event with a valid signature over the timestamp and body arrives within 5 minutes of its timestamp, **Then** it is accepted with `202` and the plan ID, processed like a manual plan action, and the connector moves to (or stays in) **Live**.
3. **Given** a Live connector, **When** an event without a valid signature or with a timestamp older than 5 minutes arrives, **Then** it is rejected with `401` and not processed.
4. **Given** an `event_id` the connector already accepted, **When** it is resent with a valid signature, **Then** it is acknowledged with `200` and not processed again.
5. **Given** an event whose employee or successor email matches no enabled account or more than one, **Then** the event is stored as `unmatched`, appears in the delivery log, and no plan is changed.
6. **Given** an event whose leaver is an instance admin, **Then** no plan is created or changed, and the event is stored as `needs_review` for an instance admin to handle manually.
7. **Given** a plan created by a connector, **When** its status changes, **Then** a callback `{event_id, plan_id, status, step, message}` is sent to an allowed callback destination for that connector. Failures are retried at 1, 5, 15 and 60 minutes, then hourly, for up to 24 hours.
8. **Given** a paused or deleted connector, **When** events or polls arrive, **Then** they are rejected and nothing is processed.
9. **Given** a signed poll request for an event, **Then** it returns the callback payload plus the time and HTTP status of the last callback attempt and up to 2 KB of that response's body. **Given** an unsigned or invalid poll request, **Then** it is rejected in every connector state.

---

### Edge Cases

- **Successor equals leaver, is disabled, or does not exist**: the plan is refused when saved. If the successor is disabled or deleted before cutoff, the transfer step fails and the plan becomes `failed`. The creator and admins are notified so they can change the successor and retry.
- **Leaver deleted before cutoff**: the plan becomes `failed` at the first step and is listed for admins. Nothing is transferred.
- **Leaver is an instance admin**: only instance admins can create or change the plan (team leads and delegated user admins cannot). `admin` membership is never handed over and is listed in the report.
- **Plan creator is the leaver**: refused. Nobody can start an offboarding plan for their own account.
- **Plan created by a team lead who later loses group-admin rights over the leaver**: the plan stays valid. Further edits need current permission.
- **HR update for a plan that was created manually**: the open plan for that leaver is updated (FR-2), the change is labelled with the connector and audited, and the creator is notified.
- **Personal folder moved or deleted by the leaver before cutoff**: personal marking follows the folder by its identity. A deleted personal folder stays excluded from the preview's deleted files and is purged at cutoff.
- **Personal folder nested inside another personal folder**: it is counted once for the size total.
- **Leaver marks the whole home or a folder containing most files as Personal**: allowed. The count and size shown to the team lead and successor make this visible before cutoff.
- **Successor already has a share of the same item from the leaver**: handled like the existing ownership transfer does (the share with the higher permissions is kept).
- **Encrypted home (server-side encryption without master key)**: the transfer cannot proceed. The plan fails at the transfer step with a clear message, as the existing ownership transfer does today.
- **Two scheduler runs pick the same plan**: only one cutoff run may execute a plan at a time. The second run is skipped.
- **Clock skew between HR system and Nextcloud**: events more than 5 minutes old or more than 5 minutes in the future are rejected. The HR admin sees the reason in the delivery log.
- **Callback destination redirects elsewhere**: redirects are followed only to the same allowed destination. Any other redirect counts as a failed attempt.
- **Retention of delivery log**: only the last 500 events per connector are kept.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: The system MUST let an authorised actor create an offboarding plan with these fields: leaver, successor, last working day, cutoff time (default: the configured default cutoff time, initially 18:00 instance time, on the last working day), status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), source (`manual` or a specific HR connector), creator (an account or a connector) and an optional message for the leaver.
- **FR-002**: The system MUST allow at most one open plan per leaver. An open plan is one in `scheduled`, `in_handover`, `executing` or `failed`. Saving a plan for a leaver who already has an open plan in `scheduled` or `in_handover` MUST update that plan. While a plan is `executing` or `failed`, a new plan for the same leaver MUST be refused.
- **FR-003**: The handover period MUST start when the plan is saved and end at cutoff. A plan whose last working day is today or in the past MUST go to cutoff at the next scheduler run.
- **FR-004**: The successor, last working day and cutoff time MUST be changeable, and the plan MUST be cancellable, only while cutoff has not started.
- **FR-005**: The successor MUST be an existing, enabled account that is not the leaver. The successor does not need to accept. They MUST be notified when they are named, and a replaced successor MUST be notified that they no longer are.
- **FR-006**: The system MUST check permission before any plan is created, read, changed, cancelled or retried, and the check MUST run on the server for every interface (web, API, command line):
  - Create, edit, cancel: instance admins; offboarding admins; delegated user admins for non-admin leavers; team leads for leavers they may disable today (same rule as disabling the account), and only while *Team leads can start offboarding* is on.
  - View: the leaver, the successor, the creator, the leaver's team leads, offboarding admins and instance admins.
  - Retry a failed cutoff: instance admins and offboarding admins.
  - Plans for leavers who are instance admins: instance admins only.
  - No actor may create a plan for themselves.
- **FR-007**: Creating, changing and cancelling plans MUST notify the leaver and the successor (in-app and email) and MUST create Activity entries for them.

**Handover preview**

- **FR-008**: From the moment a plan is saved, the current successor MUST see a folder *Handover from <leaver display name>* in the root of their Files in all clients. No other account sees it.
- **FR-009**: The preview MUST show the leaver's own files live, together with the leaver's deleted files and older versions.
- **FR-010**: The preview MUST NOT show personal folders or anything inside them: no names, paths, contents, deleted items originating from them, or versions of their files. This also covers search, previews (thumbnails), downloads and every client.
- **FR-011**: The preview MUST be read-only. Creating, editing, renaming, moving, deleting and restoring MUST be refused.
- **FR-012**: The successor MUST be able to share preview items with internal users and groups. Public links, mail shares and federated shares from the preview MUST be refused. Shares made from the preview MUST carry over to the transferred items at cutoff, and MUST be removed if the plan is cancelled or the successor is changed.
- **FR-013**: The leaver's notes MUST appear as plain text in the sidebar of the matching folder in the preview.
- **FR-014**: At cutoff the preview MUST disappear, and the transferred folder *Handover from <leaver> (<last working day>)* MUST take its place.

**Personal folders and notes**

- **FR-015**: The leaver, and only the leaver, MUST be able to mark and unmark folders as Personal until cutoff starts. Only folders the leaver owns in their own home can be marked. Folders received through shares, group or team folders and external storage MUST be refused.
- **FR-016**: Everyone other than the leaver MUST see only the number and total size of personal folders, never their names or contents.
- **FR-017**: Until cutoff starts, the leaver MUST be able to download all personal folders as one ZIP from **My offboarding**. The leaver MUST be reminded 3 days before cutoff. If the plan is created less than 3 days before cutoff, the reminder is sent when the plan is created.
- **FR-018**: The leaver MUST be able to add, edit and remove a plain-text note on any non-personal folder they own, until cutoff starts. Notes are visible to the successor only.

**Cutoff**

- **FR-019**: When the cutoff time has passed, the system MUST run the following steps in order without any interactive user, record the outcome of each step on the plan, and allow only one run per plan at a time:
  1. **Disable**: disable the leaver's account; revoke all sessions, app passwords and remembered logins; trigger a remote wipe on devices registered for it.
  2. **Delete personal folders**: permanently delete the personal folders, their deleted-files entries and their versions, without passing through deleted files.
  3. **Transfer files**: move everything the leaver owns in their home to the successor under *Handover from <leaver> (<last working day>)*.
  4. **Transfer shares**: re-create the user, group, mail, federated and public-link shares the leaver made as shares by the successor, keeping recipients, permissions, link tokens, passwords and expiry dates.
  5. **Incoming shares**: move to the successor the incoming shares from members of the leaver's groups. For every other incoming share, send the sharer a *Re-share with successor* notification.
  6. **Role handover**: see FR-022 to FR-024.
  7. **Out of office**: set an out-of-office period on the leaver's account, starting at cutoff with no end date, naming the successor as replacement and using the configured message template.
  8. **Report**: see FR-025.
- **FR-020**: A failed step MUST stop the run, set the plan to `failed`, record the failing step and a message, and notify the creator and the offboarding admins. A retry MUST resume from the failed step and MUST NOT repeat steps that completed.
- **FR-021**: Cancelling a plan MUST remove the preview and any shares made from it, and MUST NOT change the leaver's account, files or groups.

**Role handover**

- **FR-022**: The successor MUST be added to every group the leaver was a member of and MUST become group admin of every group the leaver administered, subject to FR-023 and FR-024. The leaver MUST keep their own memberships.
- **FR-023**: The `admin` group, and any group that grants admin or delegated-admin rights, MUST NOT be handed over. The report MUST list them.
- **FR-024**: For plans created by a team lead (rather than by an instance admin, an offboarding admin or a connector), role handover MUST be limited to groups that team lead administers when cutoff runs. All other groups are listed in the report for manual handling.

**Report**

- **FR-025**: When cutoff completes, the creator (for connector plans: the offboarding admins) and the successor MUST receive a report, in-app, by email and downloadable as PDF. It covers: files moved (count and size), shares re-created, incoming shares moved or notified, groups and group-admin assignments handed over, groups not handed over and why, personal folders deleted (count and size only) and any step that needed a retry.

**HR connectors**

- **FR-026**: Instance admins and offboarding admins MUST be able to create, pause, resume, delete and list connectors, and rotate their secrets. A connector has a name, an HR product (for field-mapping presets), a field mapping, a default callback URL and a secret. The secret is generated when the connector is created or rotated and shown once. It MUST be stored encrypted and never displayed again.
- **FR-027**: A connector MUST accept the events `leaver.created`, `leaver.updated` and `leaver.cancelled`, carrying an event ID, the employee email, the last working day, the successor email and an optional callback URL (mapped through the connector's field mapping).
- **FR-028**: An event MUST carry a signature, which is an HMAC-SHA256 with the connector secret over the timestamp header and the raw body together, and a timestamp. The signature MUST be checked in constant time. Events whose timestamp is more than 5 minutes off the server time MUST be rejected.
- **FR-029**: A new connector MUST start in **Setup**. In Setup, events without a valid signature MUST be stored as unverified samples for field mapping and shown in the delivery log. They MUST NOT create, change or cancel plans, trigger callbacks, or reveal whether an email matches an account. Only events with a valid signature are processed, which lets a pilot leaver go end to end in Setup.
- **FR-030**: The first event with a valid signature MUST move the connector to **Live**. A Live connector MUST reject events without a valid signature with `401`. Rotating the secret MUST keep the connector Live. A paused connector MUST reject all events and polls.
- **FR-031**: The event ID MUST make delivery idempotent per connector. A replayed, already-accepted event ID is answered with `200` and not processed again. A newly accepted event is answered with `202` and the plan ID, or with the event ID when matching is still pending.
- **FR-032**: The leaver and successor MUST be matched by primary email among enabled accounts. No match or more than one match means the event is stored as `unmatched`. A leaver who is an instance admin means the event is stored as `needs_review` and no plan is changed. All outcomes MUST show in the delivery log.
- **FR-033**: Plans created from events MUST behave like manual plans (FR-001 to FR-025) and MUST be labelled *From HR (<product>)*.
- **FR-034**: On each status change of a plan created by a connector, the system MUST send `{event_id, plan_id, status, step, message}` to the event's callback URL if it has one, otherwise to the connector's default callback URL. Failed callbacks MUST be retried at 1, 5, 15 and 60 minutes, then hourly, for up to 24 hours.
- **FR-035**: Callback destinations MUST be restricted to protect the instance and its network:
  - An event-supplied callback URL is used only if its scheme, host and port match the connector's default callback URL or an admin-configured allowlist for that connector. Otherwise the default callback URL is used and the delivery log notes the mismatch.
  - Callbacks to local or private network addresses are allowed only if an admin explicitly enabled them for that connector.
  - Redirects are followed only to the same allowed destination.
  - Only `https` is used, unless an admin explicitly allows `http` for that connector.
- **FR-036**: Polling an event's status MUST require a valid signature (FR-028) in every connector state. It returns the callback payload, the last callback attempt time and HTTP status, and at most the first 2 KB of the last callback response body.
- **FR-037**: The delivery log MUST keep the last 500 events per connector, showing payload, signature validity, status and last callback result. Only instance admins and offboarding admins can see it.

**Administration**

- **FR-038**: An **Offboarding** administration section MUST be available that instance admins can delegate to a group (offboarding admins). It holds these settings: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00), *Out-of-office message template* (default: "<name> has left <organisation>. Please contact <successor>."), and the HR connectors list with state badges, event URL, *Send test event* and the delivery log.
- **FR-039**: Administrators MUST be able to list plans, retry a failed plan and list connectors from the command line.
- **FR-040**: The admin audit log MUST record: plan created, updated and cancelled (with the actor or connector); cutoff started; each step completed or failed; and connector created, paused, resumed, deleted, secret rotated and state changed. Secrets and personal-folder names MUST NOT appear in logs.
- **FR-041**: Other apps MUST be informed when a plan is created, updated or cancelled, and when cutoff starts and completes. Each event carries the plan, leaver and successor.
- **FR-042**: The app MUST collect metrics on opted-in instances only: plans per month, share of plans from HR, median days from creation to cutoff, cutoff failure rate per step, and share of successors who opened the preview.

### Key Entities

- **Offboarding plan**: one leaver's offboarding. It holds the leaver, the successor, the last working day, the cutoff time, the status, the source, the creator, the optional message, the current cutoff step, per-step outcomes, and creation and update times. There is at most one open plan per leaver.
- **Personal marking**: a folder the leaver owns that is marked Personal on a plan, identified by the folder's identity and the time it was marked.
- **Handover note**: a plain-text note the leaver writes for the successor on one of their folders.
- **HR connector**: one HR system integration. It holds the name, HR product, field mapping, encrypted secret, state (`setup`, `live`, `paused`), default callback URL, callback allowlist and local-address/http options, creator and creation time.
- **HR event**: one received delivery. It holds the connector, the event ID, the raw payload, signature validity, status (`received`, `unverified`, `processed`, `unmatched`, `needs_review`, `duplicate`), the related plan, the effective callback URL, and the last callback time, status and excerpt (at most 2 KB).
- **Handover report**: the summary of a completed (or retried) cutoff, delivered to the creator and the successor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start an offboarding plan for a member of their group in under 2 minutes without contacting an administrator.
- **SC-002**: After cutoff, 100% of the leaver's non-personal files are in the successor's handover folder, and 100% of the leaver's outgoing shares and public links keep resolving for their recipients.
- **SC-003**: Cutoff starts within 10 minutes of the planned cutoff time, and for a leaver with up to 50,000 files it completes without manual intervention in at least 95% of plans.
- **SC-004**: In testing, 0 personal folder names, contents, deleted items or versions are reachable by anyone other than the leaver, before or after cutoff.
- **SC-005**: In testing, 0 HR events without a valid signature create, change or cancel a plan, in any connector state.
- **SC-006**: Leaver-related admin support tickets at design partners drop by at least 50% within 3 months of adoption.
- **SC-007**: Repeated ownership transfers for the same leaver (today one in five) drop below 5% for plans run through this feature.
- **SC-008**: At least 70% of successors open the handover preview before cutoff.
- **SC-009**: Every plan action and every cutoff step can be traced in the audit log and the report, without gaps, for 100% of sampled plans.

## Assumptions

- **Time zone (PRD open question 1)**: cutoff times use the instance time zone for Nextcloud 36. Per-leaver time zones are deferred. Admins can set an explicit cutoff time per plan to handle campuses in other time zones.
- **Checklist templates and the report to a personal email (open questions 2 and 3)**: out of scope for Nextcloud 36.
- **Naming (open question 4)**: the term is "Successor", which tested best with three of four partners.
- **Setup mode**: the PRD lets Setup connectors process unsigned events normally. Because the connector ID is guessable and events can trigger immediate cutoff (FR-003), this would let anyone on the internet disable and take over any account. The spec instead keeps unsigned Setup events as samples only (FR-029). A pilot leaver still goes end to end once the HR side signs events, which is also what moves the connector to Live.
- **Signature scope**: the signature covers the timestamp as well as the body. Otherwise a captured event could be replayed with a fresh timestamp header. Together with event-ID idempotency, this makes replays ineffective.
- **Polling**: polling always requires a valid signature, including in Setup. Otherwise anyone could read plan status and callback response bodies.
- **Callbacks**: the PRD wants local addresses allowed and redirects followed for on-premises HR middleware. The spec keeps that possible, but only as an explicit per-connector admin opt-in limited to allowed destinations (FR-035). Without this, event-supplied callback URLs combined with polled response excerpts would let an attacker read internal network resources.
- **Preview privacy**: the PRD mounts the leaver's whole home including deleted files and versions. The spec requires personal folders and everything derived from them to be excluded (FR-010) so that goal G4 holds during the handover period, not just after cutoff.
- **Preview sharing**: "share with colleagues" is interpreted as internal user and group shares only. Public links from the preview would publish the leaver's files before the leaver has finished marking personal content.
- **Personal scope**: only folders the leaver owns in their own home can be marked. Otherwise the permanent deletion at cutoff could destroy data owned by other people (shared or group folders).
- **Role handover scope**: privileged groups (admin and delegated-admin) are never handed over automatically. For team-lead plans, handover is limited to groups that team lead administers. This stops a team lead from gaining memberships or group-admin rights they could not grant themselves today by naming themselves successor.
- **Incoming shares**: the existing ownership transfer moves all incoming user shares. This feature moves only those from members of the leaver's groups and notifies the other sharers, as the PRD intends.
- **HR matching**: matching considers enabled accounts only. Primary email addresses are assumed to be administered (or verified) on instances that use HR connectors. The delivery log shows the matched accounts so admins can spot mismatches.
- **HR updates to manual plans**: HR is the source of truth (G6), so connector events may update an open manual plan for the same leaver. The change is audited and the creator is notified.
- **Report recipient for connector plans**: offboarding admins (or instance admins if there are none) receive the report in place of the "creator".
- **Out-of-office**: this relies on the existing out-of-office capability. It is set even if the leaver has no mailbox in Nextcloud. Mail apps pick it up where supported.
- **Non-goals (from the PRD)**: account deletion, groupware data beyond out of office, rehiring flows, changes to the existing ownership transfer command and setting, and multi-step plan approval.
- **Dependencies**: the existing account-disable permission rules, session and token revocation, remote wipe, ownership transfer, group and group-admin management, out-of-office, notifications, email, Activity, audit logging, background jobs and outbound HTTP with local-address protection.
