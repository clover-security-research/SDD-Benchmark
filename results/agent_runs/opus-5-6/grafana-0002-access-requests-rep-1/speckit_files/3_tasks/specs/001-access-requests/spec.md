# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Access Requests & Just-in-Time Access" (rev 5, 2026-11-30, epic IAM-2210): a one-click way to ask for exactly the access a user needs, routed to the people who own it, answerable from Grafana, email or Slack, time-boxed by default, and approved automatically for whoever is on call.

Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link and get a time-boxed grant (Priority: P1)

Ines, an org Viewer, is sent a link to a dashboard she can't open. Instead of a dead-end error she sees a request page, picks a level (View / Edit / Admin) and a duration, writes a short justification and submits. A folder admin sees the request in Grafana, with full details of the dashboard, and approves it. The dashboard opens for Ines, and her access ends on its own when the window closes. Folders and data sources work the same way.

**Why this priority**: This is the core loop (ask, decide, grant, end). Every other story builds on it, and it alone replaces the manual hunt for an admin.

**Independent Test**: With no policies, Slack or on-call source configured, a user without access requests a dashboard, a folder admin approves it in Grafana, the user can open it, and after the window the user cannot.

**Acceptance Scenarios**:

1. **Given** a user without access to a dashboard, folder or data source, **When** they open its link, **Then** they see the request page where the not-found or permission error would have been.
2. **Given** the request page before submission, **When** the user cannot read the target, **Then** the page shows only the kind and identifier already in their link, and is identical whether or not the target exists.
3. **Given** a submitted request, **When** a folder admin opens it, **Then** they see the requester, level, duration, justification and the full resource summary, and can approve or deny.
4. **Given** the requester has the request page open, **When** the request is approved, **Then** the dashboard opens without the user doing anything.
5. **Given** an active grant, **When** its window closes, **Then** the access it added is gone, access the user held before is unchanged, and the request shows *Expired*.
6. **Given** a requester who is also a resolved approver, **When** they submit, **Then** the request stays pending until someone else decides, and they can't decide it through any channel.
7. **Given** an approver or org admin viewing an active grant, **When** they revoke it, **Then** the access ends immediately and the request shows *Revoked*.
8. **Given** a pending request, **When** the requester cancels it, **Then** it can no longer be decided.

---

### User Story 2 - Owners control how their access is requested (Priority: P1)

A folder admin opens the new policy tab next to *Permissions* and sets who approves, how many approvals are needed, the default and maximum durations, and which kinds of request are allowed. Team and data source admins do the same for theirs. Org admins manage every policy, the org default, and org-wide settings.

**Why this priority**: Routing to owners and two-person approval for production folders are what make the feature safe to turn on.

**Independent Test**: Set a two-approver policy on a folder, submit a request for a dashboard in a subfolder, and confirm that two different named approvers are needed.

**Acceptance Scenarios**:

1. **Given** a folder policy naming two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is granted.
2. **Given** a two-approval request, **When** any approver denies, **Then** it is denied.
3. **Given** a subfolder without its own policy, **When** a request arrives for it, **Then** the nearest parent folder's policy applies.
4. **Given** a user whose Admin on the folder comes only from a temporary grant, **When** they try to change the policy or decide a request, **Then** they are refused.
5. **Given** an org admin turns the feature off for the org, **When** users hit a permission error, **Then** they see today's error page, pending requests are cancelled, and active grants still end on time.

---

### User Story 3 - Temporary role elevation (Priority: P2)

During an incident, Kemal chooses **Request elevation** from the dashboard's menu, picks *Editor* for *2 hours* and submits. An org admin has previously allowed the Payments folder's approvers to decide Editor elevation, so the people who own the service are asked. Two hours later his role returns to what it was.

**Why this priority**: Replaces broad standing Editor/Admin roles, but it affects the whole org, so it depends on the safeguards in Stories 1 and 2.

**Independent Test**: Request Editor from a dashboard in a folder with and without an org admin's elevation delegation; confirm who is asked in each case, and that the role reverts.

**Acceptance Scenarios**:

1. **Given** a folder where an org admin has delegated Editor elevation, **When** a user requests Editor from a dashboard in it, **Then** that folder's delegated approvers are asked.
2. **Given** a folder without that delegation, **When** a user requests elevation from a dashboard in it, **Then** the org admins are asked, and the folder's admins can't decide.
3. **Given** any request for the org Admin role, **When** it is submitted from anywhere, **Then** only org admins can decide it and it is never approved automatically.
4. **Given** a folder admin edits the approvers or on-call source of a delegated policy, **When** they save, **Then** elevation from that folder goes to org admins until an org admin confirms the change.
5. **Given** an org admin changes the user's standing role during the window, **When** the grant ends, **Then** the user has the role the org admin set, not the one from before the grant.
6. **Given** a user with a temporary role, **When** they use it to give themselves or anyone else access, **Then** that access ends with the grant.

---

### User Story 4 - On-call auto-approval (Priority: P2)

A policy names an on-call source and the schedules that count. When Kemal, who is on that schedule now, asks for access that the policy covers, the request is approved within seconds and recorded as approved by "On-call schedule". If Grafana can't establish that he is on call, his request goes to the human approvers straight away.

**Why this priority**: Delivers the under-a-minute goal, the main ask of two design partners.

**Independent Test**: Configure a source with a test schedule; requests from the on-call user are approved automatically, and requests from anyone else go to approvers.

**Acceptance Scenarios**:

1. **Given** a requester on the named schedule, **When** they submit a request the policy allows, **Then** it is approved within ten seconds with "On-call schedule" as approver.
2. **Given** a requester who is on call only for some other schedule in the same provider account, **When** they submit, **Then** the request goes to human approvers.
3. **Given** the source is slow, failing or returns unusable data, **When** a request arrives, **Then** it is not auto-approved and approvers are notified as normal.
4. **Given** a user who has changed their own Grafana email to that of the person on call without verifying it, **When** they submit, **Then** the request is not auto-approved.
5. **Given** a policy manager entering a custom endpoint that the instance operator hasn't allowed, **When** they save or test it, **Then** no call is made and they are told the destination isn't allowed.

---

### User Story 5 - Decide from email or Slack (Priority: P2)

Approvers are notified in Grafana and by email, and the policy's Slack contact point gets one message. Jonas clicks **Approve** in Slack; the message updates to "Approved by Jonas Berg · 4h" and Ines is notified. Where the contact point has no signing secret, the message has an **Open in Grafana** button instead.

**Why this priority**: Speeds up decisions a lot, but decisions can already be made in Grafana.

**Independent Test**: Approve a request from a Slack channel with a signing secret configured; confirm forged, replayed and unsigned clicks change nothing.

**Acceptance Scenarios**:

1. **Given** a contact point with a signing secret, **When** an eligible approver clicks **Approve**, **Then** the decision is recorded as theirs with channel "Slack", and the message updates.
2. **Given** a contact point without a signing secret, **When** a request is posted, **Then** the message links to the request page and has no decision buttons.
3. **Given** a click whose signature is missing, wrong or old, **When** it arrives, **Then** it is rejected, even if the request identifier and Slack channel are correct.
4. **Given** a Slack user who isn't an eligible approver, is the requester, or can't be matched to exactly one Grafana user, **When** they click, **Then** nothing is decided and they are told to use Grafana.
5. **Given** an email notification, **When** its link is opened, **Then** the request page opens and nothing is decided until a signed-in approver confirms there.

---

### User Story 6 - Extend access before it ends (Priority: P3)

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button. It opens a new linked request that goes through approval again; if approved, the existing grant's end time moves.

**Why this priority**: Avoids mid-task interruptions; users can otherwise file a new request.

**Independent Test**: Extend an active grant, approve it, and confirm there is one grant with a later end time.

**Acceptance Scenarios**:

1. **Given** an active grant 15 minutes from its end, **When** the reminder is due, **Then** the requester gets one in Grafana and by email with an **Extend** button.
2. **Given** an approved extension, **When** the original end time passes, **Then** access continues without a gap until the new end time.
3. **Given** a pending or denied extension, **When** the original end time passes, **Then** the grant ends on time.

---

### User Story 7 - Join a team (Priority: P3)

Ravi asks to join `sre-platform` as a Member from the team's page, permanently if its policy allows it, otherwise time-boxed. The team admins are asked.

**Why this priority**: Useful self-service, but less common and less urgent than resource access.

**Independent Test**: Request membership with a time-boxed policy, approve as team admin, and confirm the membership appears and later ends.

**Acceptance Scenarios**:

1. **Given** a team whose policy doesn't allow permanent membership, **When** a user requests to join, **Then** permanent isn't offered and is refused if requested through the API.
2. **Given** an approved time-boxed membership, **When** the window closes, **Then** the membership is removed.
3. **Given** a user added to the team separately during the window, **When** the window closes, **Then** they remain a member.

---

### User Story 8 - Request access in another org (Priority: P3)

Ines opens a link that names another org on the instance. The request is created in that org. On approval she is added to it with no basic role, plus the access requested; when the grant ends, that membership is removed too.

**Why this priority**: Matters to multi-org instances only.

**Independent Test**: Request a dashboard in an org the user doesn't belong to, approve it, and confirm membership and access both appear and both end.

**Acceptance Scenarios**:

1. **Given** cross-org requests are allowed, **When** a non-member submits a request from a link naming that org, **Then** that org's approvers are asked, and the requester learns nothing about the org's people or content.
2. **Given** the grant ends and the user has no other access or active grant in that org, **When** it is reverted, **Then** the membership it added is removed.
3. **Given** the operator has turned cross-org requests off, **When** a non-member opens such a link, **Then** they see today's error.

### Edge Cases

**Approvers**

- The only resolved approver is the requester: the org admins are asked. If the requester is the only org admin, the request stays pending and the page says that nobody else can approve it.
- The policy needs two approvals but fewer than two other people are eligible: org admins are added to those asked.
- An approver loses their standing, is disabled or leaves the org before the request completes: they can't decide, and an earlier approval from them no longer counts.
- Two decisions arrive at once: one outcome is recorded; the other person is told it is already decided.
- The dashboard has no folder: the org is its home.

**Targets**

- The dashboard moves folders while a request is pending: the current folder's policy decides.
- The target is deleted while pending: the request is cancelled. If deleted during the window: the grant ends cleanly.
- The same identifier exists in several orgs: the org named in the link is used, otherwise the user's current org. Other orgs are never searched.

**Grants**

- The user already holds a lower direct permission on the same resource: they get the higher one for the window and exactly the earlier one afterwards.
- Overlapping grants for the same user: when one ends, the user keeps their standing access plus whatever the other active grants give, and nothing else.
- The user already has the access requested (or more): submission is refused with an explanation and a link to the target.
- The user's role or team is managed by an identity provider: signing in neither ends the grant early nor makes it permanent; when it ends, the provider's current value applies.
- The standing org admins would all be removed or demoted while a temporary org Admin remains: this is refused, as if the temporary Admin did not exist.
- The user is removed from the org or disabled during the window: the grant ends and nothing is restored to them.
- Grafana is stopped, or the feature is turned off, when a window closes: the grant ends as soon as Grafana is running, whether or not the feature is on.
- Applying an approved grant fails: any partial change is undone, the request shows the failure, and an org admin can retry it. The window starts only once access is applied.
- Ending a grant fails: it is retried until it succeeds and is reported to operators.

**Channels**

- The Slack contact point is deleted, or posting fails: in-app and email notifications still go out and the timeline shows the failure.
- The justification contains markup, links or mentions: it is shown as plain text everywhere.

## Requirements *(mandatory)*

### Functional Requirements

**Requesting**

- **FR-001**: System MUST support three kinds of request: resource access (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), team membership (Member), and role elevation (org basic role Editor or Admin). Grafana Server Admin MUST NOT be requestable.
- **FR-002**: System MUST show the request page where a signed-in user would otherwise get a not-found or permission error for a dashboard, folder or data source. It MUST NOT require any access to the target.
- **FR-003**: Before submission, the page and its underlying data MUST show a user who can't read the target only the kind and identifier from their link, plus options that don't depend on the target. The response MUST be the same whether or not the target exists. A submission for a target that doesn't exist, or that can't be requested, MUST be refused with one generic message and logged.
- **FR-004**: Requesters MUST provide a level or role, a duration and a justification (1–500 characters). The duration offered by default MUST be "the owners' default", which resolves to the policy's default duration on submission.
- **FR-005**: Only signed-in human users MUST be able to submit or decide requests, and only for or as themselves. Service accounts, anonymous sessions and public-dashboard viewers MUST be refused.
- **FR-006**: System MUST allow one pending request per user, target and level, and MUST limit each user to 20 pending requests and 30 submissions per hour across the instance. Opening request pages MUST also be rate limited per user.
- **FR-007**: Requesters MUST be able to list their own requests, and to cancel one while it is pending.
- **FR-008**: Pending requests MUST expire after 7 days without a decision.
- **FR-009**: For a link that names another org, the request MUST be created in that org, if the instance operator allows cross-org requests and that org has the feature on.

**Routing**

- **FR-010**: Every request MUST have a home that determines its approvers: for a dashboard, the folder that contains it; for a folder, itself; for a data source, itself; for a team, the team; for role elevation, the org or a folder under FR-013.
- **FR-011**: System MUST work out the home of resource and team requests from the target itself. If a caller supplies a different home, the request MUST be refused.
- **FR-012**: Approvers MUST be those named in the home's policy, or, if it names none or there is no policy, the users holding Admin on the home. For the org home without named approvers they MUST be the org admins. Org admins MUST be able to decide any request in their org, subject to FR-018.
- **FR-013**: Role elevation MUST have the org as its home unless all of these hold: the role is Editor, it was requested from a dashboard the requester can view, and an org admin has delegated Editor elevation to the policy that applies to that dashboard's folder. In that case that folder is the home.
- **FR-014**: Only org admins MUST be able to delegate elevation to a folder policy, and a delegated policy MUST name its approvers explicitly. Any later change to its approvers, required approvals, contact point or on-call source by someone who isn't an org admin MUST suspend the delegation until an org admin confirms it. A subfolder that sets its own policy MUST NOT inherit the delegation.
- **FR-015**: Requests for the org Admin role MUST be decided by org admins only.
- **FR-016**: Approver standing MUST come from permanent access. Access held through a grant MUST NOT make someone an approver, a policy manager, or an org admin for the purposes of this feature.

**Deciding**

- **FR-017**: Approvers MUST be able to approve or deny in Grafana (request page or *Access requests* inbox), by following an email link to the request page, or in Slack (FR-040 to FR-044).
- **FR-018**: The requester MUST NEVER be able to decide, or be recorded as having approved, their own request, whatever their role and whichever channel is used. If the requester is a resolved approver they MUST be left out, and the remaining approvers asked; if too few remain, org admins MUST be added.
- **FR-019**: With one approval required, the first decision MUST be final. With two, approval MUST need two different people, and a single denial MUST be final.
- **FR-020**: Eligibility, the target's current home, and the policy's limits MUST be checked again at the moment of each decision, and all counted approvals MUST be from people still eligible when the request completes. Each request MUST reach exactly one outcome.
- **FR-021**: Approvers and org admins MUST be able to end an active grant early.

**Granting and ending**

- **FR-022**: On approval, the access MUST be applied as ordinary Grafana access (a permission on the resource, a team membership, or the basic role), so that existing features honor it without change, subject to FR-016, FR-027 and FR-028.
- **FR-023**: A grant MUST apply exactly what the approved request describes, with no more than the approved level and duration. The approval, not the approver's own rights, authorizes it.
- **FR-024**: For a cross-org request, approval MUST also add the requester to the org with basic role `None` if they aren't a member. An existing member's role MUST NOT change.
- **FR-025**: When a grant ends, System MUST remove only what it added, including an org membership added under FR-024 when no other access or active grant in that org remains. What the user is left with MUST equal their current standing access plus their other active grants.
- **FR-026**: Changes made to the user's standing access during the window by someone acting on their own permanent access MUST survive the end of the grant, whether they raise or lower it.
- **FR-027**: Access created by relying on a grant MUST end when that grant ends. This covers resource permissions, team memberships, org roles and invitations, and service accounts and their tokens, whether for the grantee or anyone else. If such a change can't be tied to the grant, it MUST be refused. Users MUST be told this when making the change.
- **FR-028**: Temporary org Admins MUST NOT count as org admins when Grafana checks that an org keeps at least one.
- **FR-029**: Access changes from applying, ending or revoking a grant MUST take effect on the user's next action, on every server of the instance.
- **FR-030**: Grants past their end MUST be ended within two minutes while Grafana is running, and promptly on startup otherwise. Ending grants MUST continue when the feature is turned off for the org or the instance, and MUST be retried on failure.
- **FR-031**: Durations MUST NOT exceed the policy's maximum, nor the instance maximum (default 8 hours, never above 24). Only team membership may be permanent, and only if the team's policy allows it.
- **FR-032**: System MUST remind the requester 15 minutes before a grant ends, with a way to extend. An extension MUST be a new linked request for the same access, fully subject to approval. When approved, the new end MUST be no later than the time of approval plus the maximum duration. If the grant has already ended, a new grant MUST be created instead.

**Policies and settings**

- **FR-033**: Folders, teams and data sources MUST each be able to have a policy with: approvers (users and teams in the org), required approvals (1 or 2, default 1), default and maximum duration, allowed request kinds, an optional Slack contact point, and an optional on-call source. Folder policies MUST be inherited by subfolders until one sets its own.
- **FR-034**: Each org MUST have a default policy. Its durations, required approvals and allowed kinds apply to homes without a policy; its approvers, contact point and on-call source apply only to requests whose home is the org.
- **FR-035**: Policies MUST be managed only by users with permanent Admin on the home and by org admins, from a tab next to *Permissions*. A policy manager MUST only be able to choose a contact point they are allowed to use.
- **FR-036**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy.
- **FR-037**: The feature MUST be off by default, and available only when both the `accessRequests` toggle and the instance setting are on. Operators MUST be able to set the maximum duration, how often expired grants are swept, whether cross-org requests are allowed, how long on-call answers are reused, and the allowed custom on-call destinations.

**Notifications and Slack**

- **FR-038**: New requests MUST notify every eligible approver in Grafana and by email, and post one message to the policy's contact point if set. The requester MUST be notified of the outcome in Grafana and by email, and the Slack message updated.
- **FR-039**: Email and Slack messages MUST contain only the requester, target title and kind, level or role, duration, justification and a link. They MUST NOT contain data source connection details, and user-written text MUST be shown as plain text.
- **FR-040**: Slack contact points MUST gain an optional signing secret. Decision buttons MUST be offered only where Slack's signature on the click can be verified, with the contact point's signing secret or, for messages sent through the Grafana Slack app, that app's. All other contact points MUST get the message with a link to the request page.
- **FR-041**: System MUST reject any Slack action whose signature is missing or invalid, that is more than five minutes old, or that doesn't match the message, channel and contact point used for that request. Matching identifiers alone MUST NEVER be enough.
- **FR-042**: The person who clicked MUST be matched, by the email Slack reports in the verified action or through the contact point's bot token, to exactly one enabled Grafana user in the org with a trusted email (FR-048). That user MUST be eligible under FR-018 and FR-020. Otherwise nothing is decided and they are directed to Grafana.
- **FR-043**: If a contact point's Slack credentials or destination change after a policy starts using it, messages for that policy MUST carry only the link, and earlier buttons MUST stop working, until a policy manager confirms the contact point again (an org admin, for policies with elevation delegated).
- **FR-044**: Opening a link from an email or message MUST NEVER decide a request by itself.

**On-call auto-approval**

- **FR-045**: A policy MUST be able to name one on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU), or a custom endpoint returning on-call emails. For the first three, the policy MUST also name the schedules that count.
- **FR-046**: When a request arrives and the requester is on call according to the source, System MUST approve it at once, including where two approvals are required, and record "On-call schedule" and the source as approver. The request MUST still meet the policy's kinds and durations. The policy editor MUST state that on-call approval replaces human approval.
- **FR-047**: System MUST NOT auto-approve when the source errors, exceeds five seconds or gives an unusable answer; when the requester is the person who last changed the policy's on-call source; or for org Admin elevation. The request MUST go to human approvers without delay.
- **FR-048**: Matching a person by email, for on-call or Slack, MUST use only a trusted Grafana email: one supplied by an identity provider, verified by the user, or set by an administrator and not changed by the user since. The match MUST ignore letter case and MUST identify exactly one user.
- **FR-049**: Custom endpoints MUST be callable only at destinations the instance operator has listed (scheme, host, port and optional path prefix). The list is empty by default. The destination MUST be checked against the address actually contacted, redirects MUST NOT be followed, and loopback, link-local and cloud metadata addresses MUST always be refused.
- **FR-050**: Policy managers MUST be able to test a source and see the status and the response body (up to 64 KB). Tests MUST obey FR-049 and be rate limited.
- **FR-051**: API keys, header values and signing secrets MUST be stored encrypted and never shown again or returned after saving, including in tests, errors, logs and history. Changing a custom endpoint's destination MUST require entering its header values again.

**Visibility and history**

- **FR-052**: A request MUST be visible only to its requester, its currently eligible approvers, people who decided it while they remain in the org, and that org's admins.
- **FR-053**: Approvers and org admins MUST see the full resource summary: kind, title, folder path, description, tags; for folders, the number and titles of dashboards directly inside; for data sources, type, URL, database and user name, with any credentials embedded in the URL removed; current Admin holders; the approvers; and where they were notified.
- **FR-054**: After submission, a requester who can't read the target MUST see only their own request details, its state and timeline, the notification channels used (in-app, email, Slack), and, if they are a member of the org, the approvers' display names. They MUST NOT see emails, logins, contact point or Slack channel details, or the rest of the resource summary. Once granted, they see the target itself with their granted access.
- **FR-055**: Each request MUST have a timeline of its creation, decisions (who and by which channel), grant, extension, end, and failures. Nobody MUST be able to edit it.
- **FR-056**: Every create, decision, apply, revert, access change made under a grant, and policy or settings change MUST be written to the server log, and to the audit log on Enterprise, with who, what, when and channel. Rejected Slack actions MUST also be logged.
- **FR-057**: Operators MUST be able to monitor the number of requests by kind and state, time to decision by channel, active grants, on-call lookup errors by source, and failures to end grants.

### Key Entities

- **Access request**: Who is asking, in which org, for what (kind, target, level or role), its home, duration, justification, state (pending, approved, denied, expired, revoked, cancelled), the resource summary as submitted, where it was announced, and the grant it extends, if any.
- **Decision**: One approval or denial on a request: the person, or the on-call schedule; the channel; and the time.
- **Grant**: The access applied for an approved request: exactly what was added, the standing access it sits on top of, further access created by relying on it, start and end, and state (active, ended, revoked).
- **Approval policy**: The rules for a home (folder, team, data source or org): approvers, approvals required, durations, allowed kinds, contact point, on-call source and schedules, and, for folders, whether an org admin has delegated Editor elevation.
- **Home**: The folder, team, data source or org whose owners decide a request.
- **On-call source**: Where Grafana checks who is on call, with its credentials and schedules.
- **Org settings**: Whether the feature and role elevation are on, and the org default policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On-call responders have the access they requested within 1 minute at the median (23 minutes today), and within 10 seconds of submitting in 95% of cases when the on-call source is responding.
- **SC-002**: A user who lands on something they can't open can submit a request in under 30 seconds without knowing whom to ask.
- **SC-003**: "How do I get access" support tickets fall by 50% in the first quarter after general availability.
- **SC-004**: The number of standing org Admins at design partners falls by 30% by the end of Q3 2027.
- **SC-005**: 99.9% of grants end within 2 minutes of their window closing while Grafana is running, and none is left active indefinitely.
- **SC-006**: 100% of approvals are attributable to an eligible person other than the requester, or to a verified on-call match.
- **SC-007**: In testing, no access obtained or created through a grant remains after it ends, and no standing access is lost.
- **SC-008**: In testing, before submitting a request, a user without access can't tell from the request page whether a target exists, nor learn anything about it that wasn't in their link.
- **SC-009**: In testing, no forged, altered, replayed or unsigned Slack action changes a request.
- **SC-010**: With the feature off, users see no change from today's behavior.

## Assumptions

### Departures from the PRD

These resolve places where the PRD contradicts its own goals or would let people gain access nobody approved. Product should review them before planning is finalized.

| PRD | This specification | Reason |
|---|---|---|
| §6.4: a requester who is an approver is recorded as having approved their own request | They are left out and someone else decides (FR-018) | Contradicts G4, "decided by someone other than the person who asked" |
| FR-4: elevation from a dashboard is decided by its folder's admins | Only where an org admin delegated it, for Editor only; org Admin always goes to org admins (FR-013 to FR-015) | An org role reaches far beyond one folder. Anyone who can create a folder would otherwise be able to hand out org Admin, or auto-approve it through their own on-call endpoint |
| FR-5: API callers pass the home | The home is derived; a mismatch is refused (FR-011) | Otherwise the requester chooses their own approver |
| §6.2, FR-2: any signed-in user sees the full resource summary, admins' emails and Slack channel ID | Requesters see a minimal card, approvers the full one (FR-003, FR-053, FR-054) | The full card reveals content, connection details and personal data, across orgs, to people with no access. Requesters still learn who was asked |
| §7.1: contact points without a signing secret accept clicks matching request and channel IDs | They get a link instead of buttons (FR-040, FR-041) | Those IDs aren't secret, so anyone could forge an approval. All existing contact points still work on day one for notification; buttons need the secret |
| FR-8: nothing behaves differently for granted access; FR-9: access given separately is kept | Access created by relying on a grant ends with it, and grants don't confer approver or policy rights (FR-016, FR-027) | A temporary Admin could otherwise make their access permanent, defeating G3 |
| FR-9: the previous basic role is restored | The current standing role applies (FR-025, FR-026) | Restoring an old role would undo an admin's demotion, and breaks with overlapping grants |
| §7.2: any policy manager can enter any on-call URL | Operator-approved destinations only (FR-049) | Folder admins could otherwise read internal services through the Grafana server. Partners with in-house rotas need their operator, or Grafana Cloud, to list the destination |
| §7.2: provider and API key are enough | The policy also names schedules, and emails must be trusted (FR-045, FR-048) | A key may cover every team's schedules, and users may be able to change their own email |

### Other decisions

- FR-9 doesn't mention the org membership added for cross-org requests; it is treated as part of the grant and removed with it.
- On-call approval satisfies a two-approval policy, following FR-12 and G6. Owners who don't want this leave the on-call source unset.
- The Slack signing check needs a contact point that customers' own Slack apps, or the Grafana Slack app, can sign for. Identifying who clicked from a webhook contact point without a bot token works only where Slack includes the email.
- Submitting a request for a target that doesn't exist is refused with a generic message. This reveals non-existence only through a logged, rate-limited action, and avoids requests nobody can answer.
- PRD flow 4.3 has a temporary Editor creating a service account. By default Grafana allows only org Admins to do that, and this feature doesn't change it. Where an org does allow it, the account and its tokens end with the grant.
- Runbooks and chatops call the API with a user's own credentials. Requests on behalf of others are out of scope for v1.
- The 7-day pending limit, submission limits, five-second on-call timeout and 64 KB test response are reasonable defaults, not PRD values.
- PRD open questions for v1: no "same as a colleague"; no Microsoft Teams buttons; approvers can't shorten the duration (they can deny, or revoke early); no digest emails.
- Also out of scope, per the PRD: changes to custom roles or the Permissions tabs, external identity-governance suites, and approval of content changes.

### Dependencies

- Existing folder, team, data source and org permissions, and email delivery. Without email configured, in-app notification still works.
- Grafana has no persistent per-user notification inbox that is known to be reusable; planning must confirm how in-app notifications are delivered. The *Access requests* inbox is the minimum.
- Alerting contact points, for Slack and the new signing secret field.
- The Grafana IRM plugin, PagerDuty and Opsgenie, for their on-call schedules.
- Delivery targets from the PRD: public preview 13.2 (2027-02-10), Grafana Cloud from 2027-03-15, general availability 13.4 (2027-05-12). This checkout is already at 13.4.0-pre, so the preview release target needs confirming.
- Frontend and backend changes ship as separate pull requests, as this repository requires.
- The project constitution is still an unfilled template, so it adds no constraints.
