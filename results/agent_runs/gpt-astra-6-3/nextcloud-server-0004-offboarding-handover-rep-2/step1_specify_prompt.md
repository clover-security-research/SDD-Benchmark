$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/server.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Offboarding and Handover

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Ines Carvalho (Product, Accounts & Administration) |
| **Engineering lead** | Henrik Dahl (Accounts & Provisioning) |
| **Design** | Mirela Popescu |
| **Contributors** | Kofi Mensah (Files & Sharing), Yuki Tanabe (Integrations), Paul Lemaire (Admin UI), Agata Wrona (Groupware / Out of office) |
| **Last updated** | 3 December 2026 |
| **Target release** | Nextcloud 36 (design-partner beta 21 January 2027, feature freeze 18 February 2027) |
| **Tracking** | "Offboarding" epic (Accounts board); community asks around "transfer ownership when an employee leaves" and "disable a user without breaking their shares" |

## 1. Summary

When someone leaves an organisation, their Nextcloud account is still handled by hand today. An admin runs `occ files:transfer-ownership`, someone emails the leaver's colleagues to ask which shares still matter, the account gets disabled a week late (or a week early), and external partners discover broken links when the leaver's public shares stop working.

**Offboarding and Handover** turns this into a planned, visible workflow. A team lead or HR starts an **offboarding plan** for a leaver, names a **successor**, and picks the **last working day**. During the **handover period** the successor can already see what is coming their way, and the leaver can set aside anything **personal**. At **cutoff**, Nextcloud disables the account, moves the leaver's files and shares to the successor, gives the successor the leaver's team roles, turns on an out-of-office reply and sends a **handover report**. Organisations that run an HR system can drive all of this from it through an **HR connector**.

## 2. Background and problem

- Account removal is the **second most common admin task** in our enterprise support queue: 287 of 1,904 admin-related tickets in Q3 2026 (15%) were about leavers: lost files after deletion, broken public links, a successor who "cannot see anything", or a disabled account that still synced.
- Telemetry from opted-in instances: **38%** of all `files:transfer-ownership` runs happen within 48 hours of the source account being disabled, and **one in five** is run twice (first attempt failed or targeted the wrong person).
- The web UI transfer (Personal settings → *Transfer ownership*) only works while the leaver is still around and willing to click it; in 71% of support cases the leaver had already gone.
- All design partners (Appendix A) run a manual checklist today, and two of them run it from a spreadsheet exported from their HR system.

What we heard (design-partner calls, September–November 2026):

- *"HR knows on Monday that someone leaves on the 31st. IT finds out on the 31st. The HR system should just tell Nextcloud."* — Head of IT Operations, Hanseatic Port Authority
- *"Team leads have to be able to do this themselves. They're the ones who know who takes over. I don't want 40 tickets a month."* — IT lead, Kestrel Engineering
- *"The successor needs to see the files before the person leaves, so they can ask questions while there's still someone to ask."* — Practice manager, Valmont Legal LLP
- *"People keep personal things in their work account: payslips, a doctor's note, holiday photos. They must be able to take those out, and nobody else should look at them."* — Data protection officer, Valmont Legal LLP
- *"When a lecturer leaves, the students' assignment folders must keep working the next morning. Same links, same groups, someone new in charge."* — Service owner, Brightwater University

## 3. Goals

- **G1. Planned, not improvised.** Every leaver has a plan with a date, a successor and a visible status, created by the people who already manage that person's account.
- **G2. Nothing is lost.** Everything the leaver owned in Files, and every share they made, continues under the successor after cutoff.
- **G3. Work continues on day one.** The successor can pick up where the leaver stopped: same folders, same links, same team roles.
- **G4. Personal stays personal.** The leaver decides what is private; private folders leave with the leaver and are not passed on.
- **G5. Sharers stay in charge.** When someone shared a file with the leaver, it is that person's decision who gets it next. They are told at cutoff and can re-share with the successor in one click.
- **G6. HR is the source of truth where it exists.** An HR system can create, move and cancel plans without anyone re-typing data.
- **G7. Everything is traceable.** Each plan, each change and each cutoff step shows up in the admin audit log and in the handover report.

## 4. Non-goals

- Deleting accounts. Offboarding disables; deletion stays a separate, explicit admin action (the existing retention practice of each organisation applies).
- Groupware data (Mail, Calendar, Contacts, Deck, Talk). Apps can subscribe to the new events (§9.4) in later releases; for Nextcloud 36 we only set the out-of-office reply.
- Rehiring flows. A cancelled plan simply stops; a returning employee gets a new account or their disabled account re-enabled by an admin.
- Changing how `occ files:transfer-ownership` or the personal *Transfer ownership* setting behave. Both stay as they are.
- Multi-step approval of plans.

## 5. Personas and access

| Persona | Who | What they can do |
|---|---|---|
| **Instance admin** | Member of `admin` | Everything; configure the feature and HR connectors |
| **Offboarding admin** | Member of a group given the new *Offboarding* delegated admin section | Manage all plans on the instance, configure HR connectors, read the connector delivery log |
| **Team lead** | Group admin (sub-admin) of one or more groups | Start and manage plans for people in the groups they administer, the same people whose accounts they can already disable today |
| **Leaver** | The person leaving | See their plan, mark folders as personal, download their personal folders, add notes for the successor |
| **Successor** | Any enabled account on the instance; very often the team lead themselves | See the handover preview, read the leaver's notes, receive files, shares and team roles at cutoff |
| **HR system** | An external HR platform (SAP SuccessFactors, Workday, Personio, or an in-house system) talking to an HR connector | Create, update and cancel plans through signed events |

## 6. User journeys

### 6.1 Team lead starts a plan

1. Ana (team lead, group admin of *Sales-North*) opens **Accounts**, selects Ben and chooses **Start offboarding**.
2. She picks the last working day (15 February) and the successor. The successor picker offers every enabled account on the instance, with Ana herself at the top as *Me*.
3. She can add a message for Ben. Ben gets a notification and an email; the plan appears in his personal settings under **My offboarding**.
4. From that moment the successor sees **Handover from Ben** in their Files (§7.2).

### 6.2 Leaver prepares

1. Ben opens **My offboarding**, sees the date, the successor and a summary of what will be handed over.
2. He marks his folder *Private* and a nested folder *Projects/2019 personal review* as **Personal**. He can download all personal folders as a ZIP at any time before cutoff.
3. He writes short notes for the successor on any folder ("this is the Q1 pipeline, numbers in the second sheet").

### 6.3 Cutoff

On 15 February at 18:00 instance time, the cutoff runs (§7.4). Ben can no longer log in; his devices are signed out; his files are in the successor's Files under *Handover from Ben (2027-02-15)*; his public links keep working; the successor is in Ben's groups; senders who email Ben get the out-of-office reply naming the successor; Ana and the successor receive the handover report.

### 6.4 HR system drives the plan

1. Hanseatic's SAP SuccessFactors sends a `leaver.created` event when a termination is approved, with the employee's email, the last working day and the successor's email.
2. A plan appears exactly as if a team lead had created it, labelled *From HR (SuccessFactors)*.
3. If HR moves the date, a `leaver.updated` event moves the plan. If the termination is withdrawn, `leaver.cancelled` cancels it.
4. Nextcloud reports every status change back to HR (§8.4).

## 7. Functional requirements

### 7.1 Plans

- **FR-1.** A plan has: leaver, successor, last working day, cutoff time (default 18:00 instance time on the last working day), status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), source (`manual` or the HR connector) and the person or connector that created it.
- **FR-2.** There is at most one open plan per leaver. Creating a second plan for the same leaver updates the open one.
- **FR-3.** The handover period starts when the plan is saved and ends at cutoff. A plan whose last working day is today or in the past goes to cutoff immediately; this is how terminations with immediate effect are handled.
- **FR-4.** The successor, date and cutoff time can be changed until cutoff starts. Cancelling is possible until cutoff starts.
- **FR-5.** The successor must be an enabled account other than the leaver. The successor does not need to accept; they are notified when they are named.

### 7.2 Handover preview

- **FR-6.** From the moment a plan is saved, the successor sees a folder **Handover from <leaver name>** in the root of their Files (web, desktop and mobile clients, WebDAV).
- **FR-7.** The preview shows the leaver's files live, including their *Deleted files* and older versions, so the successor can spot something that was removed on the last day and ask about it while the leaver is still there.
- **FR-8.** The successor cannot change or delete anything in the preview. They can share items from it with colleagues who will help with the handover; those shares carry over to the transferred files at cutoff.
- **FR-9.** The leaver's notes appear in the Files sidebar of the matching folder in the preview.
- **FR-10.** The preview folder disappears at cutoff and is replaced by the transferred files.

### 7.3 Personal folders

- **FR-11.** The leaver can mark any folder in their own Files as **Personal**, and unmark it, until cutoff starts.
- **FR-12.** Personal folders are not handed over. At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions. (Valmont's DPO was explicit that a leaver's private data must not linger in a trash bin of a disabled account.)
- **FR-13.** Team leads, offboarding admins and the successor see the number and total size of personal folders on the plan, never their names or contents.
- **FR-14.** The leaver can download all personal folders as one ZIP from **My offboarding** at any time before cutoff, and gets a reminder 3 days before cutoff.

### 7.4 Cutoff

The cutoff runs these steps in order. Each step is recorded on the plan; a failed step stops the run and sets the plan to `failed` so an admin can retry from that step.

1. **Disable** the leaver's account and revoke all sessions, app passwords and remembered logins; trigger a remote wipe for devices that registered for it.
2. **Delete personal folders** (FR-12).
3. **Transfer files**: move everything in the leaver's Files to the successor under *Handover from <leaver> (<date>)*, using the existing ownership transfer service.
4. **Transfer shares**: shares the leaver made (user, group, mail, federated and public links) are re-created as shares by the successor, so links and recipients keep working (G2).
5. **Incoming shares**: shares the leaver received from members of their own groups move to the successor, the same way `occ files:transfer-ownership` handles them, so team work continues; for all other incoming shares, the sharer gets a *Re-share with successor* notification.
6. **Role handover** (§7.5).
7. **Out of office**: set an out-of-office period on the leaver's account from cutoff with no end date, naming the successor as replacement.
8. **Handover report** (§7.6).

### 7.5 Role handover

- **FR-15.** At cutoff, the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that hang off group membership.
- **FR-16.** The `admin` group is not handed over; instance admins handle that manually. The report lists it if the leaver was an admin.
- **FR-17.** The leaver keeps their memberships while disabled, so restoring them is easy if a plan was a mistake.

### 7.6 Handover report

- **FR-18.** At cutoff the creator of the plan and the successor receive a report (in-app and email, also downloadable as PDF): files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over, personal folders deleted (count and size) and any step that needed a retry.

## 8. HR connector

### 8.1 Events

- **FR-19.** An HR connector receives events at `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`. The body is JSON:

```json
{
  "event_id": "c1f0b1e2-…",
  "type": "leaver.created",
  "employee_email": "ben.ortiz@example.com",
  "last_working_day": "2027-02-15",
  "successor_email": "ana.silva@example.com",
  "callback_url": "https://hr.example.com/api/nextcloud/ack/88213"
}
```

- **FR-20.** `type` is one of `leaver.created`, `leaver.updated`, `leaver.cancelled`. `event_id` makes delivery idempotent: an event ID already processed is acknowledged and ignored.
- **FR-21.** The leaver and successor are found by their primary email address among all accounts on the instance. If an address matches no account or more than one, the event is stored as `unmatched` and shown in the delivery log.
- **FR-22.** Plans created from events behave exactly like manual plans (§7), including FR-3.
- **FR-23.** The endpoint answers `202 Accepted` with the plan ID, or `200` for a duplicate.

### 8.2 Signatures

- **FR-24.** Each event carries `X-Nextcloud-HR-Signature: sha256=<hex>`, an HMAC-SHA256 over the raw request body using the connector's secret, and `X-Nextcloud-HR-Timestamp`. Events with a timestamp older than 5 minutes are rejected.

### 8.3 Connector lifecycle

- **FR-25.** Instance admins and offboarding admins create connectors in **Administration settings → Offboarding → HR connectors**: name, HR product (for field-mapping presets), field mapping, default callback URL. The secret is generated at creation and shown once.
- **FR-26.** A new connector starts in **Setup**. While in Setup, the connector accepts events whether or not they carry a signature, so HR admins can map fields with a real payload before the secret is entered on the HR side (Workday's and SuccessFactors' integration builders ask for a sample payload before an authentication step can be added). Events received in Setup are processed normally, so a pilot leaver can go through end to end.
- **FR-27.** The first event with a valid signature moves the connector to **Live**; from then on events without a valid signature are rejected with `401`.
- **FR-28.** Connectors can be paused and deleted. Rotating the secret keeps the connector Live.

### 8.4 Status callbacks and polling

- **FR-29.** On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL. Workday and Personio send a per-transaction callback URL with each event, which is why the event can carry its own.
- **FR-30.** Failed callbacks are retried with backoff for 24 hours (1, 5, 15, 60 minutes, then hourly).
- **FR-31.** HR systems that cannot receive callbacks poll `GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}`. It returns the same payload as the callback plus the last callback attempt (time, HTTP status and the first 2 KB of the response body) so HR admins can see why a callback failed without asking Nextcloud admins. Polling is authenticated the same way as event submission (§8.2, §8.3).

## 9. System design

### 9.1 Components

A new bundled app `offboarding` in the server repository, reusing:

| Need | Reused component |
|---|---|
| Who may start a plan | `ISubAdmin::isUserAccessible()` and the admin/delegated-admin checks used by `UsersController::setEnabled()` in `provisioning_api` |
| Disable, sign out, wipe | `IUser::setEnabled(false)`, `IProvider::invalidateTokensOfUser()`, remote wipe |
| File and share transfer | `OCA\Files\Service\OwnershipTransferService::transfer()` with the whole home (empty path), `move = true` |
| Group changes | `IGroupManager`, `ISubAdmin::createSubAdmin()` |
| Out of office | `OCA\DAV\Service\AbsenceService` |
| Outbound callbacks | `IClientService` |
| Notifications, email, Activity, audit | `INotificationManager`, `IMailer`, Activity provider, `CriticalActionPerformedEvent` |

### 9.2 Handover preview

The preview is provided by `HandoverMountProvider` (an `IMountProvider`). For each open plan where the current user is the successor, it mounts the leaver's home storage at `/Handover from <name>` with read and share permissions. Because it is a mount of the live storage, the successor always sees the current state, with no copy and no sync job. Deleted files and versions are exposed as the `files_trashbin` and `files_versions` subfolders of the same storage.

### 9.3 Cutoff execution

`ScheduleCutoffJob` (time-insensitive, every 5 minutes) picks plans whose cutoff time has passed and queues one `ExecuteHandoverJob` per plan. `ExecuteHandoverJob` runs the steps of §7.4 in the system context, since by then the leaver is disabled and the person who created the plan may be offline. It records progress per step so a retry starts where the run stopped.

### 9.4 Events for other apps

`OffboardingPlanCreatedEvent`, `OffboardingPlanUpdatedEvent`, `OffboardingPlanCancelledEvent`, `OffboardingCutoffStartedEvent`, `OffboardingCutoffCompletedEvent`. Each carries the plan ID, leaver UID and successor UID.

### 9.5 HR connector processing

The events endpoint is a public OCS route (`#[PublicPage]`, `#[NoCSRFRequired]`): HR systems have no Nextcloud session. The controller looks up the connector by `{connectorId}`, checks the signature according to the connector's state (§8.2, §8.3), stores the raw event in `oc_offboarding_hr_events` and hands it to `ProcessHrEventJob`, which matches accounts (FR-21) and creates, updates or cancels the plan.

Callbacks are sent by `HrCallbackJob` through `IClientService`. The HR systems of most design partners are on-premises (SAP HCM behind the firewall at Hanseatic, an internal Personio middleware at Kestrel), so callback requests are sent with local addresses allowed (`'nextcloud' => ['allow_local_address' => true]`) and follow redirects, which some middlewares use to route to the right tenant.

## 10. Data model

**`oc_offboarding_plans`**

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | auto-increment |
| `leaver_uid` | string(64) | unique among open plans |
| `successor_uid` | string(64) | |
| `last_working_day` | date | |
| `cutoff_at` | datetime | |
| `status` | string(16) | see FR-1 |
| `source` | string(32) | `manual` or `hr:<connectorId>` |
| `created_by` | string(64) | UID or `hr:<connectorId>` |
| `current_step` | smallint | progress of §7.4 |
| `created_at`, `updated_at` | datetime | |

**`oc_offboarding_personal`**: `id`, `plan_id`, `file_id`, `marked_at`.

**`oc_offboarding_notes`**: `id`, `plan_id`, `file_id`, `text`, `updated_at`.

**`oc_offboarding_hr_connectors`**: `id` (bigint, auto-increment), `name`, `product`, `mapping` (JSON), `secret` (encrypted with `ICrypto`), `state` (`setup`, `live`, `paused`), `default_callback_url`, `created_by`, `created_at`.

**`oc_offboarding_hr_events`**: `id`, `connector_id`, `event_id`, `payload` (raw body), `signature_valid` (bool), `status` (`received`, `processed`, `unmatched`, `duplicate`), `plan_id`, `callback_url`, `last_callback_at`, `last_callback_status`, `last_callback_excerpt` (text, 2 KB), `created_at`.

## 11. Permissions summary

| Action | Who |
|---|---|
| Start, edit, cancel a plan | Instance admins; offboarding admins; delegated user admins for non-admin leavers; team leads for leavers they can access today (same rule as disabling the account) |
| Choose the successor | Whoever starts or edits the plan; any enabled account |
| See the plan | Leaver, successor, creator, team leads of the leaver, offboarding admins, instance admins |
| Mark personal, add notes, download personal ZIP | Leaver |
| See the handover preview | Successor |
| Manage HR connectors, read the delivery log | Instance admins, offboarding admins |
| Retry a failed cutoff | Instance admins, offboarding admins |

## 12. Rollout, configuration and administration

- The app ships enabled in Nextcloud 36. The **Offboarding** admin section is registered as a delegated settings section so instance admins can give it to an HR-IT group.
- **Administration settings → Offboarding**:
  - *Team leads can start offboarding* (default on).
  - *Default cutoff time* (default 18:00).
  - *Out-of-office message template* (default: "<name> has left <organisation>. Please contact <successor>.").
  - *HR connectors* list with state badges (Setup / Live / Paused), the event URL for each connector (`…/hr/<id>/events`), *Send test event*, and the delivery log (last 500 events per connector with payload, status and last callback result).
- `occ offboarding:list`, `occ offboarding:retry <planId>`, `occ offboarding:connector:list`.
- Design-partner beta from 21 January 2027 with Hanseatic (HR connector, SuccessFactors), Kestrel (team leads, Personio middleware), Valmont (personal folders) and Brightwater (role handover for lecturers).

## 13. Logging and metrics

- Admin audit log: plan created, updated, cancelled (with actor or connector); cutoff started and each step completed or failed; connector created, paused, deleted, secret rotated, state changed.
- Activity for the leaver (plan created, changed) and the successor (named as successor, cutoff completed).
- Metrics (opted-in telemetry): plans per month, share of plans from HR, median days between plan creation and cutoff, cutoff failure rate per step, share of successors who opened the preview.

## 14. Open questions

1. Should the default cutoff time follow the leaver's own time zone instead of the instance's? (Brightwater has campuses in two time zones.)
2. Do we want a "handover checklist" template per group for Nextcloud 37?
3. Should the report also go to the leaver's personal email address if HR provides one?
4. Naming: "Successor" tested better than "Deputy" with three of four partners; Valmont prefers "Replacement".

## 15. Milestones

| Date | Milestone |
|---|---|
| 17 December 2026 | Design review |
| 14 January 2027 | Plans, preview and cutoff on master |
| 21 January 2027 | Design-partner beta (incl. HR connector) |
| 4 February 2027 | Design-partner feedback call |
| 18 February 2027 | Feature freeze |
| 25 March 2027 | Nextcloud 36 release |

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Hanseatic Port Authority | Public sector, 6,800 users | HR system (SAP SuccessFactors) drives offboarding; immediate terminations | Head of IT Operations |
| Kestrel Engineering GmbH | Construction, 1,900 users, many subcontractors | Team leads offboard without tickets; Personio via internal middleware | IT lead |
| Valmont Legal LLP | Law firm, 420 users | Successor preview before the last day; personal data protected | Practice manager, DPO |
| Brightwater University | Higher education, 31,000 users | Lecturer handover keeps student groups and links working | Service owner, Collaboration |
</prd>
