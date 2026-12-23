# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Moderation Appeals — built-in appeals for moderation decisions” (approved v1.3).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal a moderation decision (Priority: P1)

A member affected by a recorded moderation decision opens its case, reviews the decision and the content involved, explains why it should be reconsidered, and follows the conversation through to a decision. A member can appeal each decision separately during its appeal period, even after the restriction has ended.

**Why this priority**: This is the central value of the feature: a person can challenge a decision through a traceable process tied to the decision itself.

**Independent Test**: Create a recorded decision for a member, open its case through the decision message, submit an explanation and evidence, and verify that a reviewer can respond and decide that case without requiring another case or workflow.

**Acceptance Scenarios**:

1. **Given** a member has an eligible decision, **When** they open its appeal link, **Then** they see the case reference, decision details, relevant content, case status, and conversation.
2. **Given** the decision is within its appeal period, **When** the member submits an explanation of 50–20,000 characters with up to 10 evidence items, **Then** the appeal and evidence appear in the case conversation for the parties and assigned reviewers.
3. **Given** a member has multiple eligible decisions, **When** they open My appeals, **Then** each decision appears as a separate case with its own reference and appeal action.
4. **Given** a decision is older than the configured appeal period, **When** the affected member tries to file an appeal, **Then** the case remains viewable but a new appeal cannot be submitted.

---

### User Story 2 - Appeal while suspended (Priority: P1)

A suspended member signs in using their usual sign-in method and is taken to an appeals-only experience. They can review eligible decisions, write and submit an appeal, attach evidence, and receive and answer reviewer messages while their suspension continues.

**Why this priority**: Suspended members currently cannot explain themselves through the community, and their decisions are among the most consequential.

**Independent Test**: Suspend a member who has an appealable decision, sign in as that member, and verify that the member can access My appeals and the case conversation while other site areas remain unavailable.

**Acceptance Scenarios**:

1. **Given** a suspended member has an appealable decision, **When** they sign in, **Then** they reach My appeals instead of a suspension error.
2. **Given** the member is in the appeals-only experience, **When** they navigate to another site area, **Then** they are returned to My appeals.
3. **Given** the member's suspension ends, their last appeal window expires, or they sign out, **When** the appeals-only access condition no longer applies, **Then** that access ends.

---

### User Story 3 - Contest a notice outcome or join as a representative (Priority: P1)

A notice submitter can challenge a decision about content they reported, including a decision to take no action. A representative can join a party’s case using its reference and their own verified email address, then take part in the shared conversation.

**Why this priority**: Reporters otherwise have no way to contest a no-action outcome, and representatives need to help parties without a separate paperwork process.

**Independent Test**: Close a notice with no action, verify that its submitter can open and appeal the resulting case by email code, and separately verify that a representative can join another case with its reference and a verified email.

**Acceptance Scenarios**:

1. **Given** a notice submitter receives a no-action outcome, **When** they open the case link and verify their email, **Then** they can review the decision and file an appeal.
2. **Given** a person has a case reference and access to an email address, **When** they enter the reference and verify that address, **Then** they join the case as a notice submitter if the address matches a notice on that case, otherwise as a representative.
3. **Given** a representative joins a case, **When** either the representative or affected member views the conversation, **Then** they see the same case submissions and replies.
4. **Given** an accountless party has verified access in a browser, **When** 30 days pass, **Then** they must verify their email again to continue using that case in that browser.

---

### User Story 4 - Review and decide an appeal (Priority: P1)

A qualified reviewer receives a case routed to the appropriate moderation team, reviews the decision history and case submissions, communicates with the parties, and upholds, overturns, or modifies the original decision with a reason.

**Why this priority**: An appeal needs an independent, accountable review and a clear resolution that parties can understand.

**Independent Test**: File an appeal for a decision in a category with its own moderation team, assign an eligible reviewer other than the original decision-maker, and verify that the reviewer can communicate and issue each supported outcome with a reason.

**Acceptance Scenarios**:

1. **Given** a case concerns content in a category with moderation groups and category-based appeal routing is enabled, **When** it is filed, **Then** it is routed to that category’s team; otherwise it is routed to the configured appeals team.
2. **Given** the original decision-maker belongs to the receiving team, **When** a reviewer is assigned, **Then** the original decision-maker cannot decide the appeal and it is assigned to another eligible reviewer or routed to the appeals team.
3. **Given** a reviewer decides a case, **When** they select Uphold, Overturn, or Modify, **Then** they must provide a reason and the outcome and reason are shared with all parties.
4. **Given** an outcome overturns or modifies an eligible decision, **When** the outcome is applied, **Then** the related content or account restriction reflects that outcome and the parties are notified.
5. **Given** a case involves an account deletion, **When** the decision is overturned, **Then** the outcome is recorded and the person is invited to register again; the deleted account is not restored.
6. **Given** a no-action decision is overturned, **When** the outcome is applied, **Then** the reported content is returned for review with the appeal context.
7. **Given** a removed-post, silence, or suspension decision is modified, **When** the outcome is applied, **Then** the post is recovered and hidden or the restriction ends earlier, as applicable; Modify is unavailable for hidden-post, account-deletion, and no-action decisions.
8. **Given** the reviewer sends a message or decides a case, **When** a party sees it, **Then** it is attributed to the relevant moderation team and does not reveal the individual reviewer or original decision-maker.
9. **Given** an accountless party is entitled to a case update, **When** a reviewer replies or decides the case, **Then** the party receives an email, with reply digests sent no more than once per hour.

---

### User Story 5 - Review evidence and keep a case record (Priority: P2)

Parties and reviewers can inspect the same evidence and case history. Forum links show a captured view of the referenced post as it existed when submitted, while other website links and uploaded files remain available with the case.

**Why this priority**: Shared evidence and an accessible record reduce reconstruction work and let both sides understand what was considered.

**Independent Test**: Submit an appeal with a forum post link, an external link, and an uploaded file; verify the party and reviewer views contain the same evidence, then download the case file.

**Acceptance Scenarios**:

1. **Given** a party submits a link to a post or topic on the forum, **When** the evidence is displayed, **Then** it shows the referenced content, author, date, and category as captured when submitted, even if the original content later changes or is removed.
2. **Given** a party submits an external link or upload, **When** parties and reviewers view the case, **Then** the link or upload is available alongside the case conversation.
3. **Given** a case has decision history and conversation, **When** a party downloads its case file, **Then** the file contains the same decision history and case messages available to the parties.

---

### User Story 6 - See appeal transparency information (Priority: P2)

A member of the public can review a privacy-preserving register of decisions and appeal outcomes. An administrator can export the same information for the site’s annual transparency reporting.

**Why this priority**: Public visibility helps communities and regulators understand whether decisions are being reviewed, while administrators need reportable figures.

**Independent Test**: Record decisions with different appeal statuses and outcomes, inspect the public register, and export its information as a CSV as an administrator.

**Acceptance Scenarios**:

1. **Given** the public register is enabled, **When** any visitor opens it, **Then** they can view decision reference, date, type, community rule, appeal status, outcome, and days to decision, with filters for year and outcome.
2. **Given** a decision appears in the public register, **When** a visitor views it, **Then** no username or content is disclosed.
3. **Given** an administrator exports transparency information, **When** the export is generated, **Then** it contains the same register data in CSV form.

### Edge Cases

- A decision’s restriction has already ended, but its appeal period remains open: the affected member can still file an appeal.
- A reviewer is unavailable or is the person who made the original decision: the case is assigned to another eligible reviewer or the configured appeals team.
- A decision concerns a deleted account: the appeal can be decided and recorded, but the account is not restored.
- A case reference or verification code is invalid or expired: access is denied with a clear way to retry verification or correct the reference.
- A party attempts to access a case without being an affected member, verified case participant, or reviewer: case details and evidence are not disclosed.
- An evidence link refers to a post or topic that cannot be found: the item is reported as unavailable and does not prevent the rest of the appeal from being submitted.
- An outcome cannot be applied immediately: the case remains visibly pending application, and responsible staff are notified until the result is resolved.
- Appeals are disabled or reporting is disabled: new appeal workflows are unavailable and existing email appeal instructions continue to be used.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When appeals are enabled, every eligible recorded moderation decision MUST receive a unique case reference in the form `DSA-<year>-<six-digit number>`, assigned in decision order within that year.
- **FR-002**: A decision made after the feature is enabled MUST be appealable for at least 180 days from its decision date. An administrator may configure a longer period but not a shorter one.
- **FR-003**: Existing recorded decisions that fall within the appeal period when the feature is enabled MUST receive references and be available for appeal. Decisions without a recorded explanation are outside the feature’s initial scope.
- **FR-004**: Each decision MUST be appealable as its own case. An appeal of one decision MUST NOT automatically appeal or change another decision.
- **FR-005**: Decision messages for hidden or removed posts, silences, suspensions, and notice outcomes MUST include the case reference and a link to the case. When appeals are enabled, these links MUST replace the email-only appeal instructions.
- **FR-006**: Closing a notice with no action MUST create an appealable decision record linked to the notice and reported content, and the notice submitter MUST be told how to open its case.
- **FR-007**: The case MUST include the decision type, community rule, recorded reasons and facts, decision date, affected account, and the content as it appeared at the time of the decision when applicable.
- **FR-008**: Signed-in affected members MUST be able to see their appealable decisions and cases from My appeals. Accountless parties and representatives MUST be able to open a case using its reference and a verified email address.
- **FR-009**: A case opened with a verified email matching a notice submitter MUST identify that person as a notice submitter; other verified email participants MUST be identified as representatives. Representatives are not required to submit formal authorization documents.
- **FR-010**: Email verification MUST use a six-digit code. Accountless access to a case in a browser MUST expire after 30 days and require verification again.
- **FR-011**: A case MUST provide one shared conversation for its affected member, notice submitters, representatives, and authorized reviewers. Only case parties and authorized reviewers may view or contribute to it.
- **FR-012**: Parties MUST be able to file an appeal with a written explanation of 50–20,000 characters and up to 10 evidence items, including uploads, external links, or links to forum posts or topics.
- **FR-013**: Evidence linked to forum content MUST show a captured view containing the content, author, date, and category as it existed when submitted. Parties and reviewers MUST see the same evidence. External links and uploads MUST be available in the case.
- **FR-014**: A suspended member with an open case or a decision within its appeal period MUST be able to sign in using their usual sign-in method and use My appeals and case conversations, including submitting explanations, adding uploads, receiving notifications, and using drafts.
- **FR-015**: While in the suspended-member appeals experience, the member MUST be limited to appeal-related pages and redirected to My appeals from other site areas. This access MUST end on sign-out, when the suspension ends, or when no decision remains within its appeal period.
- **FR-016**: Authorized reviewers MUST be able to find and filter cases by status, decision type, and age; review a case timeline showing who reported the content, which moderator acted and when, review notes, assignments, party submissions, evidence, and the outcome; and communicate with the parties.
- **FR-017**: Cases MUST be routed to the relevant category moderation team when category-based routing is enabled and available; otherwise they MUST be routed to the configured appeals team.
- **FR-018**: The person who made the original decision MUST NOT decide its appeal. If no other eligible reviewer is available in the receiving team, the case MUST be routed to the appeals team.
- **FR-019**: A reviewer MUST be able to uphold, overturn, or modify a decision to a lighter measure. Each outcome MUST include a reason and be recorded in the case.
- **FR-020**: Overturning or modifying a decision MUST apply the corresponding outcome: overturning a hidden post MUST unhide it; overturning a removed post MUST recover it; modifying a removed-post decision MUST recover and hide it; overturning a silence or suspension MUST end it; modifying a silence or suspension MUST set an earlier end date; overturning an account deletion MUST record the result and invite the person to register again without restoring the deleted account; and overturning a no-action outcome MUST return the content to review with its appeal attached. Modify MUST be available only for removed-post, silence, and suspension decisions.
- **FR-021**: Member parties MUST receive notifications when a reviewer replies or decides a case; accountless parties MUST receive email updates, with reply digests sent no more than once per hour. Messages and outcomes shown to parties MUST be signed by the moderation team, not an individual moderator.
- **FR-022**: A party MUST be able to download a case file containing the decision history and case conversation available to that party.
- **FR-023**: When enabled, the public appeals register MUST list decisions across all years with their reference, date, type, community rule, appeal status, outcome, and days to decision. It MUST support filtering by year and outcome and MUST NOT include usernames or content.
- **FR-024**: Administrators MUST be able to export the register data as CSV for transparency reporting.
- **FR-025**: Appeals MUST be off by default and MUST require the site’s reporting feature to be enabled. When appeals are off, existing email appeal instructions MUST remain available.
- **FR-026**: Administrators MUST be able to select the appeals team, enable or disable category-based routing, configure an appeal period of at least 180 days, and enable or disable the public register. The public register MUST be enabled by default when appeals are enabled.
- **FR-027**: The case history MUST record when an appeal is filed, a party joins, evidence is added, a case is assigned or reassigned, a decision is made, and an outcome is applied.
- **FR-028**: A reviewer MUST be able to tell parties when the review is taking longer than the 14-day target and provide an update. The target MUST be measurable for site reporting.
- **FR-029**: Administrators MUST be able to configure links to out-of-court dispute settlement information for display on relevant case pages.

### Key Entities *(include if feature involves data)*

- **Moderation decision**: A recorded action and explanation, including its reference, decision date, community rule, facts, affected account, and related content.
- **Appeal case**: The appealable record for a decision, including its status, review team, assigned reviewer, submissions, and final outcome.
- **Case party**: An affected member, notice submitter, or representative who is permitted to participate in a case.
- **Case submission and evidence**: An appeal explanation or reply, with any files or links submitted to support it; forum evidence includes a captured view of the referenced content.
- **Review outcome**: The uphold, overturn, or modify result, its reason, and whether the corresponding action has taken effect.
- **Public register entry**: A privacy-preserving summary of a decision and its appeal status or outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of eligible recorded moderation decisions receive a short reference and remain appealable for at least 180 days.
- **SC-002**: At least 90% of filed appeals receive a decision within 14 days, and median time to decision is under 5 days on design-partner sites.
- **SC-003**: 100% of appeals are decided by someone other than the person responsible for the original decision.
- **SC-004**: 100% of supported overturned or modified outcomes are reflected in the related post or account restriction, or remain visibly pending with staff alerted until resolved.
- **SC-005**: At least 90% of parties can open their case, understand the decision under review, and submit an appeal without contacting support.
- **SC-006**: Appeals sent to site-configured appeal email addresses decrease by at least 80% after enabled sites adopt the built-in flow.
- **SC-007**: Every public register entry omits usernames and content while providing the specified decision and appeal summary; administrators can export the same fields.

## Assumptions

- The feature is available only when both moderation reporting and appeals are enabled. Existing email instructions remain the fallback when appeals are disabled.
- Previously recorded decisions with an explanation and still inside the appeal period when the feature is enabled are included; decisions made before recorded decision explanations existed are excluded.
- The public register includes all years and supports year and outcome filters.
- Accountless case pages use the visitor’s browser language when available, with the site’s default language as fallback.
- The 14-day review period is an operational target, not a hard case closure deadline. Reviewers may send an update explaining that a case is taking longer.
- Out-of-court dispute-settlement information is shown as links configured by site administrators; v1 does not adjudicate or submit cases to those bodies.
- If an automatic outcome cannot be completed immediately, the case remains visibly pending and responsible staff are notified until it is resolved.
- The case reference and verified email together are sufficient for an accountless person to join as a notice submitter or representative; no additional identity or representation documents are required.
- Account deletion appeals do not restore deleted accounts.
