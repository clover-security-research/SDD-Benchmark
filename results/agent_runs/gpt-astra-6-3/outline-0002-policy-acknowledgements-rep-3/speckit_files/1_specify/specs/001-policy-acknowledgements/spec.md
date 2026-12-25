# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout (feature directory `001-policy-acknowledgements`)

**Created**: 2026-12-23

**Status**: Draft

**Input**: Policy Acknowledgements PRD v0.7 for Outline 1.15. Policy owners need to collect attestations where staff read policies and give auditors evidence tied to the text each person confirmed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a policy campaign (Priority: P1)

A team lead requests confirmation of a handbook from staff and contractors without asking an administrator for help.

**Why this priority** — Accurate targeting and access are prerequisites for collecting evidence.

**Independent Test** — Send a handbook to a group and a guest who also belongs to it. Compare the preview with recipients and their document access.

**Acceptance Scenarios**

1. **Given** an eligible editor and published chapters, **When** they select the pack, message, typed name and overlapping audiences, **Then** the count includes each person once and each receives one invitation with access to every chapter.
2. **Given** an open group request, **When** a viewer joins and another leaves, **Then** the newcomer receives access and an invitation, while the leaver stops owing work unless independently included.
3. **Given** a restricted chapter the editor cannot share, **When** they send the pack, **Then** the campaign stops before anyone gains access or receives mail and the editor sees how to resolve the restriction.

### User Story 2 - Confirm on a phone or in Outline (Priority: P1)

A viewer or guest reads a policy, confirms it and can tell what remains.

**Why this priority** — Frontline workers rarely sign in and need a short, intentional confirmation flow.

**Independent Test** — Use a signed-out phone and a signed-in tablet to complete separate chapters of one request.

**Acceptance Scenarios**

1. **Given** a valid invitation, **When** the recipient explicitly confirms from email, **Then** they see a receipt and the confirmed text without an Outline sign-in. Previewing the message alone records nothing.
2. **Given** a two-document pack requiring a name, **When** the reader submits a blank name, **Then** nothing changes. **When** they supply their name and confirm one chapter, **Then** the banner shows one of two and links to the other.
3. **Given** the final chapter is confirmed, **When** the reader revisits it, **Then** they see their confirmation date, the sidebar task is gone and no further reminder is sent for that round.

### User Story 3 - Prove what people confirmed (Priority: P1)

An owner tracks overdue staff, requests a fresh round after material changes and gives an external auditor evidence without granting workspace access.

**Why this priority** — A record loses its value if later edits change what it appears to prove.

**Independent Test** — Collect confirmations before and after an edit, start another round, close it and compare both exports with the original texts.

**Acceptance Scenarios**

1. **Given** a typo correction, **When** another person confirms, **Then** both confirmations count and each points to the version that person saw.
2. **Given** an owner chooses **Ask everyone again**, **When** the new round opens, **Then** all eligible people owe every chapter again and earlier results remain available separately.
3. **Given** a reader and an owner viewing progress, **When** a guest confirms, **Then** both see updated totals but only the owner can inspect the guest’s record.
4. **Given** a deleted policy and departed signer, **When** an admin exports the earlier round, **Then** the auditor can still match that person, date and method to the exact text.

### User Story 4 - Record a staff briefing (Priority: P2)

A charge nurse records attendance individually or from a sign-in sheet.

**Why this priority** — This includes workers who attend briefings away from a device.

**Independent Test** — Import a sheet containing an attendee, a duplicate, an unknown email and someone outside the manager’s group.

**Acceptance Scenarios**

1. **Given** a manager of an included group, **When** they submit the sheet, **Then** only the eligible attendee receives a new record, with the manager and briefing date, and skipped rows are explained.
2. **Given** an Everyone request, **When** a manager selects people manually, **Then** only current members of their managed group in the audience are available and saving twice preserves the first record.

### User Story 5 - Stop outreach and retain history (Priority: P2)

Owners correct mistaken sends and admins control workspace participation.

**Why this priority** — Teams need to stop unwanted contact immediately without losing evidence.

**Independent Test** — Withdraw a partially completed request, close another and disable the feature with a third open.

**Acceptance Scenarios**

1. **Given** a withdrawn request, **When** recipients revisit it, **Then** prompts disappear and old invitations cannot record responses. Authorized reviewers can recover the withdrawal history.
2. **Given** a closed request, **When** an owner opens Report, **Then** results remain exportable and further confirmations are refused.
3. **Given** an admin disables acknowledgements, **When** a reminder falls due, **Then** no reminder or banner appears and existing records survive reactivation.

### Edge Cases

- Simultaneous sends covering the same chapter allow only one open request. Simultaneous confirmations through different channels return the first saved result unchanged.
- A late invitation from an earlier round, a removed recipient or a closed request cannot confirm a different obligation or reveal policy text.
- If the displayed text has changed before submission, show the updated text and require fresh confirmation. Never silently assign an unseen version.
- If nobody remains eligible, show zero eligible people without claiming full completion. Preserve historical rows.
- An oversized sheet produces no responses. An invalid date skips just that row. A failed export offers a retry without changing evidence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** — Offer acknowledgements on Business and Enterprise cloud workspaces during enabled rollout stages and every self-hosted edition. Default the workspace setting on. Only admins can change it in Settings → Features. While disabled, hide prompts, block new activity and stop outreach, retaining records and honoring closure dates.
- **FR-02** — Current document editors and workspace admins can start and manage requests. Viewers and guests can participate but cannot initiate. Allow only published, active, non-template documents and exclude public share pages. Enforce one open request per covered document.
- **FR-03** — Show **Request acknowledgement** in the document menu with people, groups, Everyone, live unique count, future due date defaulting to 14 days, optional message, typed-name requirement and optional inclusion of nested documents. Preview every covered title and new view grant before Send.
- **FR-04** — Resolve 1–10,000 distinct active workspace users including viewers and guests. Reject invalid audiences and oversized sends or updates as a whole. Keep all inclusion reasons so removing one cannot cancel another.
- **FR-05** — Give newly included people missing view access to each covered document only within the requester’s sharing authority and workspace restrictions. Show grants in sharing history. Preserve existing permissions. Never invite before access is available. Flag blocked later additions to owners for resolution.
- **FR-06** — Owners can edit audience, message and deadline while open. Reconcile group joins and departures and Everyone membership throughout. Invite new eligible participants once. Remove obligations on loss of the last inclusion reason, retain prior evidence and end only access granted solely for the expired obligation.
- **FR-07** — Show requester, message, deadline, live overall progress and personal status on each covered document. List unfinished requests in **To confirm**. Offer **I’ve read and understood**, then show confirmation date. Show chapter progress and next unfinished document. Count a person complete only after every covered document.
- **FR-08** — Accept self-confirmation only from an active audience member for the specified open round and covered document. Require a nonblank typed name when configured. Preserve one immutable response per person, document, request and round. Repeats return the original without additional credit or notifications.
- **FR-09** — Record person, workspace, request, round, document, exact reviewed version and text, recording time, method (app, email or in person), supplied name, submitting device IP address and browser details. Distinguish a recorder’s device from an attendee’s.
- **FR-10** — Send initial and reminder emails independent of notification preferences. Include title and deadline in the subject, owner message, deadline, first 600 characters of the relevant policy, **Open policy** and **Acknowledge**. Respect inbox and existing chat preferences for request notifications.
- **FR-11** — Support deliberate one-tap email confirmation without sign-in for ordinary requests. Require name entry when configured. Bind each invitation to its intended recipient, request, round and chapter. Keep first invitations usable while eligible in that round. Prevent automatic previews from confirming. On shared or forwarded mail require proof of access to the original mailbox before showing restricted text or accepting an unverified recipient’s action. Show a named receipt and read-only confirmed version on success or authorized repeat.
- **FR-12** — Remind unfinished recipients three days before due, on the due date and every seven days thereafter until closure. **Nudge** targets only unfinished people. Limit combined reminders to one per person per request per day. Recheck eligibility before delivery, reschedule future slots on deadline changes and skip missed slots.
- **FR-13** — Managers may record in person from the banner only for active audience members currently in a group they manage that is targeted, including any managed group for Everyone. Check authority at submission for each attendee and chapter. Limit picker visibility to eligible names without response details.
- **FR-14** — Support selection and CSV upload with email and optional date, up to 2,000 data rows. Match exact workspace email ignoring case. Report recorded, duplicate, invalid and unmatched or ineligible rows without revealing other accounts. Store recorder, recording time and briefing date (today by default). Reject future dates and dates before the round. Require the manager to identify the version briefed for each selected chapter.
- **FR-15** — Edits never reset confirmations. **Ask everyone again** starts a new numbered round on the same open request, preserves prior audiences and responses, resets all current obligations and sends fresh invitations. Require a new future deadline if the old one has passed.
- **FR-16** — Document readers may see request summaries, aggregate progress and their own status only. Reserve identifiable results, device details, reports and exports for current authorized owners and workspace admins. Apply these limits to history, live changes, downloads and connected assistants. Support listing, inspecting and explicitly self-confirming through Outline’s MCP assistant under the same rules.
- **FR-17** — Place **Report** beside History with open and closed requests, current round and collapsed earlier rounds. Show one row per person with chapter detail, response fields from FR-09 and FR-14, and filters for status, group and method. Show Confirmed, Outstanding, Overdue after deadline, or Left the workspace for suspended or deleted users. Exclude departed and removed people from live totals and reminders while retaining historical outcomes and marking removals.
- **FR-18** — Prepare a selected round’s ZIP in the background, defaulting to current, and email the authorized requester a download link when ready. Include acknowledgements.csv with title and last-updated date in the header, one row per person with name, email, status, time, method, recorder and typed name. Include round, chapter, briefing date and version references for each response. Include policy.pdf with current titles and text at export (last available if deleted), plus clearly labeled copies of every distinct confirmed version keyed to the CSV. Exclude device details from the standard export.
- **FR-19** — Close manually or automatically 30 days after due. Stop prompts, confirmations and reminders, freeze results and retain reporting. Withdrawal also removes the request from ordinary lists and marks it withdrawn in restricted history. Keep requests, audience history, versions and responses immutable as historical evidence for at least seven years after closure or withdrawal, including after archival, deletion or departure. Provide admins access independent of a surviving document.
- **FR-20** — Show admins audit entries for creation, changes, confirmations with method, in-person recording, new rounds, manual and automatic closure, withdrawal and export, including actor, time and affected request.
- **FR-21** — Measure requests per active workspace, median time to 90% completion, confirmation share by method, reminders per confirmation and exports per closed request without including names, device details or policy content.

### Key Entities *(include if feature involves data)*

- **Request** — A workspace campaign rooted in a policy, with covered documents, creator, audience selections, message, name rule, deadline and lifecycle.
- **Round** — One numbered collection period with its own audience history and results.
- **Audience member** — A person with inclusion reasons, eligibility dates, access and chapter obligations.
- **Response** — A permanent attestation linking one person and chapter in a round to a preserved policy version and circumstances of confirmation.
- **Evidence package** — A dated report and matching policy texts for one round, suitable for an external auditor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — At least three of four design partners complete their annual policy cycle in Outline by general availability, with zero open priority-one defects.
- **SC-02** — Tallis’s auditor accepts the export without rework. In a seven-year retention simulation, reviewers match 100% of sampled responses to the correct person, time, method and text after edits, deletion and departure.
- **SC-03** — At least 90% of frontline pilot participants complete a standard phone email confirmation in under one minute without signing in. Email accounts for at least 40% of frontline confirmations.
- **SC-04** — In a 10,000-person exercise a non-admin editor completes setup without admin assistance, with no duplicate invitations for overlapping selections and no reminders after completion.
- **SC-05** — A manager processes a 2,000-row sheet with every row accounted for and zero unauthorized or duplicate attestations. Across role tests, no unauthorized reader receives another person’s response details.

## Assumptions

- Evidence integrity takes precedence over destructive withdrawal and export-time text alone. Withdrawal hides ordinary results but preserves restricted evidence. Archived or deleted covered documents close the entire pack. Admins retain historical access. The retention clock starts at final disposition.
- Pack membership is fixed at send, covering the root and eligible published descendants. Later additions need a subsequent request. Each email targets the next unfinished chapter and the receipt offers navigation to the next. Managers explicitly select chapters briefed. A manager’s named attestation substitutes for the attendee’s typed name in person.
- A forwarded link alone cannot establish identity. The one-tap target applies where recipient identity is already established by the mail experience. Otherwise use passwordless mailbox verification. Email proves mailbox control only. An excerpt stays in the source language.
- Everyone follows active workspace membership. Removed people with responses remain in historical reporting only. Rejoining restores existing credit within the round. Later additions above the cap wait for owner resolution. Request-only access ends on removal, closure or withdrawal.
- Use end of day in the workspace time zone, falling back to UTC, for due dates and daily limits. Re-enabling resumes future reminders only. Connected assistant confirmations count as app confirmations.
- Dependencies include workspace roles and sharing rules, preserved document history, group membership, notification delivery, audit history and downloadable exports. The 90% usability threshold is a proposed pilot measure.
- Release 1.15 excludes qualified signatures, quizzes, approval workflows, direct compliance integrations, age-based selective re-attestation, dedicated Slack workflows and Teams cards. Rollout proceeds from internal use to design partners on February 18, 2027 and eligible cloud workspaces on April 6, 2027.
