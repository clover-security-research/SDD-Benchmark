# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Build-in appeals for moderation decisions, based on the approved Moderation Appeals PRD v1.3."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal a decision as an affected member (Priority: P1)

A member who has received a moderation decision can open its case, understand the decision and the content it concerned, explain why it should be reconsidered, provide evidence, and follow the review through to an outcome. A suspended member can sign in and use the appeal experience while suspended.

**Why this priority**: Members need a reliable way to challenge decisions, including suspensions that otherwise prevent them from reaching the community or explaining their side.

**Independent Test**: Give a member a recorded decision and verify that they can find its case, submit an explanation and evidence, receive a reviewer response, and see the final outcome.

**Acceptance Scenarios**:

1. **Given** a member has a decision within its appeal period, **When** they receive the decision message or open My appeals, **Then** they see the decision's case reference, appeal link, deadline, and a way to open or start its appeal.
2. **Given** a member opens a case, **When** they review its decision details, **Then** they can see the reason, relevant community rule, decision date, affected account, and the content as it was when the decision was made.
3. **Given** a member files an appeal, **When** they provide an explanation of 50 to 20,000 characters and up to 10 evidence items, **Then** the submission appears in the case conversation for the member and reviewers.
4. **Given** a currently suspended member has an active appealable decision or open case, **When** they sign in using an available sign-in method, **Then** they can reach My appeals and their case pages while other community pages remain inaccessible.
5. **Given** an appeal is decided, **When** the member views the case, **Then** they see the outcome and its reason, and any applicable change to the moderation decision has taken effect.

---

### User Story 2 - Challenge a notice outcome or represent a party (Priority: P1)

A person who reported content can contest the result, including a decision to take no action. A representative can join a case for a party, verify their own email address, and participate in the same conversation without submitting formal authorization documents.

**Why this priority**: Reporters currently cannot challenge a no-action result, and some affected people rely on representatives to communicate with the community.

**Independent Test**: Create a notice with a no-action outcome, then verify that its submitter can access and appeal the case using an emailed code; also verify a representative can join with the case reference and their verified email.

**Acceptance Scenarios**:

1. **Given** a notice submitter receives a no-action outcome, **When** they open the case reference and verify their email address, **Then** they can view the decision and file an appeal.
2. **Given** a person has a valid case reference, **When** they verify an email address that matches a notice on the case, **Then** they join as a notice submitter; otherwise, **Then** they join as a representative.
3. **Given** a party or representative has joined a case, **When** any party or reviewer posts in the case, **Then** the post is visible to the other authorized case participants in the shared conversation.
4. **Given** an accountless party's case access has expired after 30 days, **When** they return and verify their email again, **Then** they regain access to the case.
5. **Given** an accountless party is following a case with new replies, **When** email updates are sent, **Then** they receive no more than one update per hour.

---

### User Story 3 - Review and decide an appeal independently (Priority: P1)

A qualified reviewer can take ownership of an appeal, understand its decision history and evidence, communicate with the parties as the moderation team, and uphold, overturn, or modify the decision. The person responsible for the original decision cannot decide its appeal.

**Why this priority**: Appeals need a fair, informed review and should not expose volunteer moderators to personal harassment.

**Independent Test**: Route a case to its appropriate review team, verify an original decision-maker cannot decide it, and complete each available outcome with a reason visible to all parties.

**Acceptance Scenarios**:

1. **Given** an appeal concerns a decision made in a category with its own moderation team and category routing is enabled, **When** the case enters review, **Then** it is available to that team; otherwise, **Then** it is available to the configured appeals team.
2. **Given** the original decision-maker belongs to the routed team, **When** the case is assigned, **Then** another eligible reviewer receives it; if none is available, **Then** it is routed to the appeals team.
3. **Given** a reviewer communicates with parties or decides a case, **When** parties view the conversation and outcome, **Then** the reviewer is represented by the moderation team name and the original decision-maker's identity is not revealed.
4. **Given** a reviewer has assessed the case, **When** they uphold, overturn, or modify the decision and provide a reason, **Then** the outcome and reason are recorded, parties are notified, and the permitted effect on the original decision is applied.
5. **Given** a no-action decision is overturned, **When** the outcome is applied, **Then** the reported content returns for moderation review with the appeal attached.

---

### User Story 4 - See and report appeal activity (Priority: P2)

Community members can consult an anonymous public register of cases and outcomes. Administrators can export the same information for transparency reporting and configure the appeals experience.

**Why this priority**: Communities need a transparent account of whether decisions are reviewed, without disclosing the people or content involved.

**Independent Test**: Complete an appeal and verify its anonymous register entry and corresponding administrator export, including filters and required aggregate measures.

**Acceptance Scenarios**:

1. **Given** public register access is enabled, **When** anyone opens the register and filters by year or outcome, **Then** they see matching case references, decision dates and types, community rules, appeal status, outcome, and time to decision, without usernames or content.
2. **Given** an administrator exports transparency data, **When** they request the export, **Then** it contains the same case-level fields as the public register and the reported appeal metrics.
3. **Given** an administrator configures appeals, **When** they enable the feature, **Then** appeals can only be enabled when moderation reporting is enabled, and they can configure the review team, category routing, appeal window, and register availability; the defaults are moderators, category routing enabled, a 180-day window, and register enabled.
4. **Given** an administrator reviews appeal metrics, **When** they view the dashboard, **Then** it reports appeals filed, the share overturned, median days to decision, and totals by decision type.

---

### User Story 5 - Preserve an accessible case record (Priority: P2)

Every participant can follow the case history, review evidence in context, and download a case file with the same decision history and conversation that reviewers use.

**Why this priority**: A shared record reduces reconstruction work and gives both sides a durable account of what was considered and decided.

**Independent Test**: Add forum and external links, attachments, replies, and a final outcome; verify the parties and reviewers see the same captured evidence and that the case file contains the case history and conversation.

**Acceptance Scenarios**:

1. **Given** a submission includes a link to community content, **When** evidence is displayed, **Then** it shows a snapshot with the post author, date, category, and text as it existed when submitted, even if the original post later changes or is removed.
2. **Given** a submission includes a link to another website or an uploaded file, **When** authorized participants view the case, **Then** they can inspect that evidence in the case conversation.
3. **Given** a participant downloads the case file, **When** it is opened, **Then** it includes the decision history, evidence references, conversation, and outcome in a form parties and reviewers can compare.
4. **Given** a reviewer opens a case, **When** they review its timeline, **Then** they can see the reports, moderation actions, relevant review notes, assignments, submissions, and outcome in chronological context.
5. **Given** a community has configured information about out-of-court dispute settlement, **When** a party opens a case, **Then** the case page provides that information.

---

### Edge Cases

- A decision remains appealable for at least 180 days after it is made, even if the associated suspension, silence, or other restriction has already ended.
- Each decision has its own case; appealing one decision does not appeal or decide another decision about the same member.
- A case reference is unique, short enough to enter or read aloud, and identifies the year and sequence of the decision.
- If the assigned reviewer becomes unavailable, the case remains available to another eligible reviewer; it cannot be decided by the original decision-maker.
- If an appeal outcome cannot be applied immediately, parties can see that application is pending; the case is not shown as successfully applied until the effect takes place.
- If a decision concerns a deleted account, the appeal can be reviewed and recorded, but the account is not restored; an overturned or modified outcome informs the person that they may register again.
- Chat-message decisions and decisions for which no statement of reasons exists are outside v1 appeal handling and continue to use the existing appeal instructions where available.
- A case with no matching notice submitter can still be joined by a representative after email verification.
- Public transparency data must not reveal usernames, case conversation, evidence, or the content under moderation.
- When appeals are disabled, existing decision messages retain their configured appeal instructions; appeals links and new case flows are only offered when the feature is enabled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST create a unique case reference for each recorded moderation decision, using the format `DSA-<year>-<six-digit sequence>` with sequences ordered within each year.
- **FR-002**: The system MUST create a case for a notice decision of no action and associate it with the reported content.
- **FR-003**: When appeals are enabled, each applicable decision message MUST provide its case reference and a direct link to appeal, replacing the configured email instruction.
- **FR-004**: Affected members and notice submitters MUST be able to appeal a recorded decision for at least 180 days after the decision, regardless of whether a related restriction has ended.
- **FR-005**: Each moderation decision MUST be appealed and decided as a separate case.
- **FR-006**: A case MUST identify the affected member, notice submitters whose reports led to the decision, and any representatives who join.
- **FR-007**: Signed-in affected members MUST be able to access their appealable decisions and case conversations through My appeals.
- **FR-008**: A person without an account MUST be able to access a case using its reference and a six-digit code sent to an email address they verify; access MUST remain available in that browser for 30 days before re-verification is required.
- **FR-009**: A person who verifies an email matching a notice on a case MUST join as a notice submitter; a person whose verified email does not match MUST join as a representative.
- **FR-010**: Representatives MUST be able to join using the case reference and their verified email without providing formal authorization documents.
- **FR-011**: Parties and reviewers MUST use one shared case conversation, with access restricted to parties and authorized reviewers.
- **FR-012**: The case view MUST show the decision type, community rule, stated facts, decision date, affected account, affected content as it was at decision time, case status, conversation, and evidence.
- **FR-013**: An appeal submission MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items consisting of uploaded files, external links, or links to community posts and topics.
- **FR-014**: Evidence linked to community content MUST be shown as a snapshot of its author, date, category, and text as it existed when submitted. External links and uploaded files MUST be visible to authorized case participants.
- **FR-015**: Parties MUST be able to see the same evidence presentation as reviewers before and after a reviewer begins consideration.
- **FR-016**: A suspended member with an active appealable decision or an open case MUST be able to sign in using their usual sign-in methods and access My appeals and their case pages while suspended.
- **FR-017**: While in appeal mode, a suspended member MUST be limited to the appeals experience and redirected from other community pages to My appeals. Appeal mode MUST end when the suspension ends, the member signs out, or no appealable decisions or open cases remain.
- **FR-018**: Reviewers MUST be able to find and filter appeals by status, decision type, and age.
- **FR-019**: Cases MUST be routed to the relevant category moderation team when category routing is enabled and that category has a team; otherwise, they MUST be routed to the configured appeals team.
- **FR-020**: A reviewer who made the decision under appeal MUST NOT decide that appeal. If that reviewer is part of the receiving team, the case MUST be assigned to another eligible reviewer or sent to the appeals team if no other reviewer is available.
- **FR-021**: An eligible reviewer MUST be able to uphold, overturn, or modify a decision with a written reason. The outcome and reason MUST be recorded and communicated to all parties.
- **FR-022**: Overturning or modifying a decision MUST apply the corresponding permitted change: restore hidden or removed posts; end or shorten a silence or suspension; record an outcome for a deleted account without restoring it; or return a no-action report to moderation review with the appeal attached.
- **FR-023**: Affected members MUST receive outcome notifications through the community; other parties MUST receive outcome emails. Reviewer identities MUST be represented by the moderation team, including category team names where applicable; the original decision-maker's identity MUST never be disclosed to parties.
- **FR-024**: Each party MUST be able to download a case file containing the decision history and reasons, evidence, case conversation, and outcome.
- **FR-025**: When enabled, the public register MUST list every eligible decision with its case reference, decision date and type, community rule, whether appealed, outcome if decided, and elapsed days from filing to decision when applicable; it MUST be filterable by year and outcome and contain no usernames, content, or case conversation.
- **FR-026**: Administrators MUST be able to export the case-level transparency data and reported appeal metrics as a CSV file.
- **FR-027**: Administrators MUST be able to enable appeals only when moderation reporting is enabled, choose the appeals team, enable or disable category routing and public register access, and set an appeal window that is no shorter than 180 days. Defaults MUST be appeals disabled, moderators as the appeals team, category routing enabled, a 180-day appeal window, and the public register enabled.
- **FR-028**: The appeal case history MUST record filing, party joins, evidence submissions, assignment changes, decisions, and outcome application.
- **FR-029**: Appeals MUST be disabled by default. Decisions made before recorded statements of reasons exist, chat-message decisions, and restoration of deleted accounts MUST remain outside v1 scope.
- **FR-030**: The case page MUST provide information about applicable out-of-court dispute settlement options where configured for the community.
- **FR-031**: Accountless parties MUST receive email updates about new case replies no more frequently than once per hour.
- **FR-032**: Reviewers MUST be able to see the reports, moderation actions, relevant review notes, assignments, submissions, and outcome in the case timeline.
- **FR-033**: Administrators MUST be able to review appeals filed, the share overturned, median days to decision, and totals by decision type.

### Key Entities *(include if feature involves data)*

- **Moderation decision**: The recorded reason for a specific moderation action or no-action outcome, including the affected account, content, community rule, facts, date, case reference, and appeal deadline.
- **Appeal case**: The review of one moderation decision, including status, assigned review team and reviewer, conversation, outcome, reason, and whether the outcome has been applied.
- **Case party**: An affected member, notice submitter, or representative authorized to participate in the case, identified through an account or verified email.
- **Case submission**: An explanation, reply, or evidence provided by a party or reviewer in the shared conversation.
- **Evidence item**: An uploaded file or linked resource presented to the case participants; community content evidence includes a snapshot of the referenced content at submission time.
- **Case event**: A recorded action in the case history, such as filing, joining, evidence submission, assignment, decision, or outcome application.
- **Public appeal entry**: An anonymous case summary containing decision and appeal outcome information for transparency reporting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of eligible recorded decisions made while appeals are enabled have a unique case reference and appeal deadline of at least 180 days.
- **SC-002**: At least 90% of filed appeals receive a decision within 14 calendar days, and the median time from filing to decision is under 5 days on participating communities.
- **SC-003**: In usability validation, at least 90% of affected members and notice submitters can find the correct case and submit an appeal without staff assistance.
- **SC-004**: At least 95% of reviewers can identify the decision, affected content, and submitted evidence from the case view without reconstructing the case from separate records.
- **SC-005**: After rollout, appeal emails sent to configured moderation appeal addresses decrease by at least 80% on communities using the built-in flow.
- **SC-006**: 100% of public register entries and administrator exports omit usernames, case conversation, and moderated content.
- **SC-007**: 100% of appeal decisions are made by someone other than the person who made the original decision, and parties receive the outcome and written reason.

## Assumptions

- The public register shows cases from all years and offers year and outcome filters.
- For accountless parties, case-page display uses the browser's preferred language when a translation is available; otherwise, it uses the community's default language.
- Fourteen days is the service target for a decision, not an appeal eligibility limit. A reviewer may explain a delay to parties, but no message changes the appeal window or guarantees an extension of the service target.
- Communities can configure their own relevant out-of-court dispute settlement information; the feature does not prescribe a universal fixed directory.
- Existing recorded statements of reasons receive case references during rollout backfill and are appealable only when they fall within the configured window. Decisions predating recorded statements of reasons remain out of scope.
- The feature is available only on communities that have moderation reporting enabled and remains off until an administrator enables it.
- Accountless parties verify email using the existing six-digit notice verification flow; signed-in affected members use their normal account access.
- The decision to overturn or modify a case is final within this v1 appeal flow; a second appeal of the same decision is not created by replying to the case.
- For a deleted account, an appeal can change the recorded outcome but cannot restore the account.
