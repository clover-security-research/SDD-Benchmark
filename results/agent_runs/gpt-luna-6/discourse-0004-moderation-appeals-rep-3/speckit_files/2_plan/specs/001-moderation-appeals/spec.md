# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for built-in appeals of moderation decisions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An affected member appeals a decision (Priority: P1)

An affected member can find a recent moderation decision, understand the reasons and evidence behind it, submit an appeal with supporting material, and follow the review in one private case conversation. A suspended member can still sign in and use this flow while suspended. The case remains available for at least 180 days after the decision, including after the restriction has ended.

**Why this priority**: Giving people affected by moderation a usable route to challenge decisions is the central purpose of the feature and addresses the largest current support burden.

**Independent Test**: Create an appealable decision for a member, sign in as that member, submit an appeal with evidence, and verify the member and reviewer can see the same decision context and conversation.

**Acceptance Scenarios**:

1. **Given** an affected member has a decision within its appeal period, **When** they open My appeals, **Then** they see the decision, its case reference, the appeal deadline, and a way to open or start its appeal.
2. **Given** the member is suspended and has an appealable decision, **When** they sign in, **Then** they can access My appeals and the case while other site areas remain unavailable.
3. **Given** the member opens a case, **When** they review its decision details, **Then** they can see the decision type, rule, reasons, date, account concerned, and the content as it appeared when the decision was made.
4. **Given** the appeal period is open, **When** the member submits an explanation of 50 to 20,000 characters and up to 10 evidence items, **Then** the case is filed and the member can follow replies in the same conversation.
5. **Given** a reviewer overturns a suspension or a post restriction, **When** the outcome is applied, **Then** the restriction ends or the content is restored as appropriate and the member is notified.

---

### User Story 2 - A notice submitter or representative joins a case (Priority: P2)

A person who submitted a notice, or a representative acting for a party, can open a case using its short reference and verify an email address. They can read the decision, contribute evidence and messages, and see the same conversation as the affected member and reviewer.

**Why this priority**: Notice submitters need a way to challenge a decision to take no action, and representatives need to act for affected members who may need help.

**Independent Test**: Close a notice with no action, use the case reference and email verification as the notice submitter, then join with a different verified email as a representative and confirm both can participate in one case conversation.

**Acceptance Scenarios**:

1. **Given** a notice submitter receives a no-action outcome, **When** they open the linked case and verify the email address used for their notice, **Then** they join as a notice submitter and can appeal the outcome.
2. **Given** a person has a case reference and a verified email address that is not associated with a notice on the case, **When** they open the case, **Then** they join as a representative without being asked for proof of authority.
3. **Given** a non-account party has verified access to a case, **When** they return within 30 days, **Then** they can resume access without verifying again; after that period they must verify again.
4. **Given** multiple parties have joined a case, **When** any party or reviewer posts a message, **Then** all authorized parties see it in the same case conversation and the reviewer can answer once for everyone.
5. **Given** a new reply is posted for a party without an account, **When** an email notification is sent, **Then** replies are grouped to no more than one digest per hour and link back to the case.

---

### User Story 3 - A reviewer independently decides an appeal (Priority: P1)

A reviewer can find cases assigned to their team, see the decision history and submissions, communicate with the parties, and uphold, overturn, or modify the original decision with a reason. The original decision-maker cannot decide the appeal.

**Why this priority**: Appeals require a fair review and a clear, actionable outcome; independent review and automatic application are essential to trust in the process.

**Independent Test**: Route an appealed decision to its reviewing team, confirm the original decision-maker cannot decide it, then decide the case and verify the available outcomes, party-facing reason, notification, and case status.

**Acceptance Scenarios**:

1. **Given** a case is filed for a decision made in a category with category moderation groups and category routing is enabled, **When** the case is assigned, **Then** it is routed to that category's moderators; otherwise it is routed to the configured appeals group.
2. **Given** the person who made the original decision is in the receiving team, **When** reviewers select a case to decide, **Then** that person cannot decide it and another eligible reviewer is selected; if no other team member is available, the case is routed to the appeals group.
3. **Given** a reviewer has authority to handle the case, **When** they uphold, overturn, or modify the decision, **Then** they must provide a reason and the selected outcome is recorded and applied to the relevant restriction or content.
4. **Given** the appealed decision was account deletion, **When** a reviewer overturns it, **Then** the outcome is recorded and the affected person is told they may register again; the deleted account is not restored.
5. **Given** the appealed decision was no action on reported content, **When** a reviewer overturns it, **Then** the content is returned for review with the appeal attached.
6. **Given** a case outcome is applied, **When** the case parties are notified, **Then** messages identify the responsible moderation team and do not reveal the original decision-maker or appeal reviewer.

---

### User Story 4 - The public and administrators review appeal activity (Priority: P3)

Anyone can consult an anonymous public register of decisions and appeal outcomes. Administrators can export the same information for transparency reporting.

**Why this priority**: Aggregate public information supports transparency and reporting without disclosing parties or moderated content.

**Independent Test**: Record decisions with different appeal statuses and outcomes, view and filter the public register, then export the same fields as an administrator.

**Acceptance Scenarios**:

1. **Given** the public register is enabled, **When** a visitor opens it, **Then** it lists case reference, decision date and type, community rule, whether it was appealed, outcome, and days to decision without usernames or content.
2. **Given** register entries span multiple years and outcomes, **When** a visitor filters by year or outcome, **Then** only matching entries are shown.
3. **Given** an administrator requests the transparency export, **When** the export is generated, **Then** it contains the same data as the public register in CSV form.
4. **Given** a party opens the case file, **When** it is downloaded, **Then** it contains the decision timeline and case conversation as visible to authorized case participants.

### Edge Cases

- A person tries to file after the appeal deadline; the case remains readable to authorized parties but cannot accept a new appeal.
- The appealed restriction has already expired; the appeal remains available and can still produce a recorded outcome.
- A suspended member signs out or loses their final appealable decision; appeal mode ends and they can no longer use the appeals-only access path.
- A decision-maker is the only member of the initially routed team; the case must be moved to the appeals group for independent review.
- A forum post linked as evidence is later edited, hidden, or deleted; the case must continue to show the captured version submitted as evidence.
- An email code is invalid or expired, or the 30-day case access period has elapsed; access is not granted until a valid code is verified.
- An outcome cannot be applied immediately; parties must not be told it has been applied until application succeeds, and the case must remain identifiable for follow-up.
- A decision concerns a chat message or predates appeals being enabled or its statement of reasons; it is outside the built-in appeals flow and uses the existing fallback where available.
- An account deletion is overturned; the former account remains deleted, and the person is advised that they may register again.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Appeals MUST be available only when an administrator enables appeals on a site that has moderation reporting enabled. Appeals MUST be off by default.
- **FR-002**: Every moderation decision with a statement of reasons recorded while appeals are enabled MUST receive a unique, short reference in the form `DSA-<year>-<6-digit number>`, numbered in order within that year. At rollout, existing decisions with a statement of reasons and still within the appeal period MUST also receive a reference.
- **FR-003**: Closing a notice with a no-action outcome MUST create an appealable decision record and reference associated with the reported content.
- **FR-004**: Decision messages for eligible moderation decisions MUST include the case reference and a link to its appeal. When appeals are enabled, this link MUST replace the configured email-only appeal instruction.
- **FR-005**: Each eligible decision MUST be appealable for the administrator-configured appeal window, which MUST be at least 180 days from the decision date. Appeal access MUST remain available if the original restriction ends before that deadline.
- **FR-006**: Each moderation decision MUST be appealed as its own case, with its own reference and outcome.
- **FR-007**: A case MUST identify the affected member and any notice submitters whose reports led to the decision. A verified person who joins without matching a notice email MUST be identified as a representative.
- **FR-008**: Affected members MUST be able to reach their cases while signed in. People without an active account, including people whose account was deleted, and representatives MUST be able to join using a case reference and a verified email address.
- **FR-009**: Email verification for case access MUST use a six-digit code. Verified browser access for a person without an account MUST last 30 days, after which verification is required again.
- **FR-010**: A person with the case reference and a verified email MUST be allowed to join as a party without submitting proof of representation.
- **FR-011**: All parties and authorized reviewers MUST participate in one conversation per case. Every authorized party MUST see the same case submissions and reviewer replies.
- **FR-012**: The case page MUST show the decision type, community rule, reasons, decision date, affected account, content as it appeared at decision time, case status, conversation, and submitted evidence.
- **FR-013**: An appeal submission MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items. Evidence items MAY be uploaded files, external links, or links to posts or topics on the same community.
- **FR-014**: Evidence links to community content MUST display a snapshot with the referenced content's author, date, category, and text as it existed when submitted. Parties MUST see the same evidence display as reviewers. External links MUST remain available as links with their preview where one is available.
- **FR-015**: A suspended member with an appealable decision MUST be allowed to sign in using their usual sign-in methods and access appeals while the suspension is active.
- **FR-016**: During appeal mode, the member MUST see the appeals experience and be redirected from other site areas to My appeals. Appeal mode MUST end on sign-out, when the suspension ends, or when the member has no remaining decision within its appeal period.
- **FR-017**: Reviewers MUST have an appeals queue with filters for case status, decision type, and age. Case statuses MUST distinguish open, under-review, and decided cases. Cases MUST be routed to the category moderation team for the decision's category when category routing is enabled and the category has such a team; otherwise cases MUST be routed to the configured appeals group.
- **FR-018**: The person who made the decision under appeal MUST NOT decide that appeal. If no other eligible reviewer is available in the routed team, the case MUST be routed to the appeals group.
- **FR-019**: An authorized reviewer MUST be able to uphold or overturn any eligible decision, and MUST be able to modify a removed post, silence, or suspension. Modify MUST NOT be offered for a hidden post, account deletion, or no-action decision. Upholding MUST leave the original decision in effect. The reviewer MUST provide a reason, and the reason and outcome MUST be shared with all case parties.
- **FR-020**: Overturning a hidden post MUST unhide it; overturning a removed post MUST recover it; modifying a removed post MUST recover and hide it; overturning a silence or suspension MUST end it; and modifying a silence or suspension MUST set an earlier end date.
- **FR-021**: Overturning an account deletion MUST record the outcome and tell the person they may register again without restoring the account. Overturning a no-action notice outcome MUST return the content to the review process with the appeal attached.
- **FR-022**: Parties MUST be notified when a case is decided. Signed-in members MUST receive a notification, and parties without accounts MUST receive email. Parties MUST see messages attributed to the moderation team, not individual moderators.
- **FR-023**: The case history MUST record decision context, assignments, submissions, reviewer actions, and outcome events. Reviewers MUST be able to see the decision history, staff identities, and relevant review notes alongside the appeal. Party-facing history MUST omit staff identities and internal-only notes.
- **FR-024**: A party MUST be able to download a case file containing the party-facing case history and conversation, with staff identities and internal-only notes omitted.
- **FR-025**: When enabled, the public appeals register MUST list each eligible referenced decision, whether or not an appeal was filed, with its reference, decision date and type, community rule, whether it was appealed, outcome, and days from filing to decision. It MUST support filtering by year and outcome, leave outcome and days to decision blank when no appeal was decided, and MUST NOT include usernames or moderated content.
- **FR-026**: Administrators MUST be able to export the register data as CSV for transparency reporting.
- **FR-027**: Administrators MUST be able to configure the appeals group, whether category moderators receive applicable cases, the appeal window, and whether the public register is enabled. The appeals group MUST default to moderators, category routing MUST be enabled by default, the appeal window MUST default to 180 days and cannot be set below 180 days, and the public register MUST be enabled by default.
- **FR-028**: The appeals case page MUST provide a link to relevant out-of-court dispute settlement information. Administrators are assumed to maintain these links for their site.
- **FR-029**: Appeals MUST NOT restore deleted accounts or provide a built-in appeal flow for chat-message decisions. Decisions made before appeals were enabled and that have no statement of reasons MUST remain outside the flow.
- **FR-030**: Appeal and outcome communications MUST identify the site or applicable category moderation team and MUST NOT reveal the identity of the original decision-maker or appeal reviewer to any party.

### Key Entities *(include if feature involves data)*

- **Moderation decision**: A recorded action and its reasons, date, affected account, related content, community rule, case reference, and appeal deadline.
- **Appeal case**: The appeal record for one referenced moderation decision, including whether it has been appealed, its status, assigned team and reviewer, outcome, outcome reason, and case history.
- **Case party**: An affected member, notice submitter, or representative authorized to read and contribute to a case.
- **Case submission**: An appeal explanation or follow-up message, including any files and evidence links submitted by a party or reviewer.
- **Evidence item**: A file or link submitted in a case; community links include a record of the referenced content as it appeared when submitted.
- **Case event**: A timestamped event such as filing, joining, assignment, evidence submission, decision, or outcome application.
- **Case reference**: A short, unique identifier assigned to each eligible moderation decision, whether or not anyone files an appeal.
- **Appeals register entry**: Anonymous decision and appeal outcome information published for transparency reporting, including eligible decisions that have not been appealed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of eligible decisions recorded while appeals are enabled, and eligible existing decisions included at rollout, have a unique case reference, a working appeal link, and an appeal period of at least 180 days.
- **SC-002**: On design-partner sites, the median time from filing an appeal to decision is under 5 days, and at least 90% of appeals reach a decision within 14 days.
- **SC-003**: Within six months of rollout, appeal emails sent to site-configured appeal addresses decrease by at least 80% on participating sites.
- **SC-004**: In usability checks, at least 90% of affected members and notice submitters can find the relevant decision, understand how to appeal it, and submit an appeal without staff assistance.
- **SC-005**: 100% of public register entries omit usernames and moderated content while exposing the specified decision and appeal outcome fields.
- **SC-006**: 100% of completed overturns or modifications result in the specified restriction or content outcome; account-deletion overturns are recorded without restoring the account. All parties receive a team-attributed notice of the result.

## Assumptions

- The public register includes all years of eligible cases and can be filtered by year and outcome.
- Days to decision in the register means elapsed days from appeal filing to the appeal decision; it is blank for cases without a filed appeal or a decision.
- Case pages for people without accounts use the browser's preferred language where a translation is available; otherwise they use the site's default language.
- Fourteen days is the target for decision completion. Reviewers may send progress messages, but the target does not change the appeal deadline or require a separate extension workflow.
- Administrators maintain the relevant out-of-court dispute settlement links for their site; these links are shown from the case page.
- Existing sign-in methods, notification and email verification experiences, message composer, uploads, and moderation records remain the basis for the corresponding appeals experience.
- Existing statements of reasons still within the appeal period are given references during rollout. Decisions made before appeals are enabled and without a statement of reasons remain excluded.
- Appeal mode is limited to the member's appeals and case pages; it does not grant access to general site areas while the member remains suspended.
- If an outcome cannot be applied immediately, the case remains pending application and parties are told it has been applied only after successful completion.
