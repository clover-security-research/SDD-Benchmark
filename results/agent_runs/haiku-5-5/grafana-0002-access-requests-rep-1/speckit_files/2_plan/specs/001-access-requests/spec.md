# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30)."

**Feature toggle**: `accessRequests` (instance-level; off by default until Grafana Cloud rollout on 2027-03-15)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from the page that blocked me (Priority: P1)

A signed-in user follows a link to a dashboard, folder or data source they cannot open. Instead of a "not found" or bare permission error, they land on a request page that describes exactly what they were sent to, lets them pick the access level and duration, and asks for a short justification. They submit without needing to know who to ask.

**Why this priority**: This is the entry point for every other flow. Without it, nobody can request access, and it addresses the largest volume of support demand (the "how do I get access to X" tickets and the most up-voted community request).

**Independent Test**: As a user with no access to a dashboard, open its link, confirm the request page appears in place of the error, submit a request with a level, duration and justification, and confirm the request is recorded as pending and shows who was asked and where.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to a dashboard, **When** they open its link, **Then** they see the request page for that dashboard instead of "Dashboard not found" or a permission error.
2. **Given** the request page, **When** the user views it, **Then** it shows the resource card (title, folder path, description, tags, current Admin holders), the level picker (View / Edit / Admin), a duration defaulting to the policy's default, and a justification field.
3. **Given** a user submits a request with a level, duration and justification, **When** submission succeeds, **Then** the request is pending and the card shows the approvers who were asked and the channel they were notified through.
4. **Given** a user who has no access to a folder or data source, **When** they open its link, **Then** they see the request page for that folder or data source (levels: View / Edit / Admin for folders and dashboards; Query / Edit / Admin for data sources).
5. **Given** a user requests a duration longer than the policy maximum, **When** they submit, **Then** the request is refused with a message stating the maximum allowed duration.

---

### User Story 2 - The right owners decide, with four eyes (Priority: P1)

Approvers are the people who already own the access: folder admins for folders and dashboards, team admins for teams, data source admins for data sources, with org admins as the fallback. An approver opens the request in the *Access requests* inbox or on the request page and approves or denies it. The requester can never decide their own request.

**Why this priority**: Routing to owners instead of org admins is the core governance promise (G2) and the four-eyes rule (G4). Without it, the feature is an unsafe self-service escalation path.

**Independent Test**: With a folder that has a folder admin and an org with two org admins, submit a request for that folder as a Viewer, confirm only the folder admin is notified, approve it in Grafana, and confirm the requester gets access. Then confirm the folder admin cannot decide a request they submitted themselves.

**Acceptance Scenarios**:

1. **Given** a folder with a folder admin and no approval policy, **When** a user requests access to a dashboard in it, **Then** the folder admin is the resolved approver and the org admins are not notified.
2. **Given** a folder with no Admin holders other than org admins, **When** a request is made, **Then** the org admins are the resolved approvers.
3. **Given** a pending request, **When** a resolved approver approves it in Grafana, **Then** the request becomes approved and the grant is applied.
4. **Given** a pending request, **When** a resolved approver denies it, **Then** the request becomes denied, no access is granted, and the requester is notified.
5. **Given** a request whose policy requires two approvals, **When** the first approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved.
6. **Given** a request whose policy requires two approvals, **When** one approver denies, **Then** the request is denied immediately regardless of any other approval.
7. **Given** a user who is a resolved approver and also the requester, **When** they try to decide, **Then** the decision is refused, they are not notified about their own request, and the request is routed to the other resolved approvers (or to org admins if there are none; see FR-012).
8. **Given** a request that is already decided, **When** a second decision arrives, **Then** it is refused and the existing decision stands.

---

### User Story 3 - Grants end on their own and undo only what they added (Priority: P1)

Every grant made through Access Requests has an end time, and Grafana removes it when that time passes, without anyone having to remember. Removing a grant reverts only what the grant applied: the managed permission it created, the team membership it added, or the basic role it changed back to what the user had before. Access that someone else gave the user during the window is kept.

**Why this priority**: Time-boxing (G3) is the main reason standing org Admin can be reduced. A grant that never expires or reverts too much would be a security and trust failure, so this is required for any release.

**Independent Test**: Grant a 15-minute Editor role on a folder to a Viewer, add a separate Admin permission to the same user on that folder during the window, advance time past the end, and confirm the Editor permission is gone while the separate Admin permission remains and the user's basic role is unchanged.

**Acceptance Scenarios**:

1. **Given** an approved resource grant, **When** its end time passes, **Then** the managed permission it created is removed within one minute of the end time and the request moves to *Expired*.
2. **Given** an approved role-elevation grant (Editor for 2 hours) from a Viewer, **When** the end time passes, **Then** the user's basic role returns to Viewer and the request moves to *Expired*.
3. **Given** an approved team-membership grant, **When** its end time passes, **Then** the user is removed from the team only if the membership was added by this grant, and the request moves to *Expired*.
4. **Given** an active grant, **When** an approver or org admin revokes it early, **Then** the same revert happens immediately and the request moves to *Revoked*.
5. **Given** an active grant and a separately granted permission for the same user on the same resource made during the window, **When** the grant ends, **Then** the separate permission is kept.
6. **Given** a user who had permissions on a resource before the grant, **When** the grant ends, **Then** those prior permissions are unchanged.
7. **Given** an active grant, **When** the user's access is checked during the window, **Then** the access is visible on their next request (not after a cache delay).

---

### User Story 4 - Approve or deny from Slack or email (Priority: P2)

Approvers can answer a request from where they are. When the approval policy names a Slack contact point, the request is posted to that channel with **Approve** and **Deny** buttons. The approver clicks one, and the message updates to show who decided and when. Approval emails link to the request page.

**Why this priority**: Answering in chat is what shortens the wait during incidents and is G5. Email links are needed for approvers who are not in Grafana. It depends on US2, so it is P2.

**Independent Test**: Configure a policy whose contact point is an existing Slack contact point with no signing secret, submit a request, click **Approve** in Slack as the resolved approver, and confirm the request is approved, the grant is applied, the Slack message reads "Approved by <name> · <elapsed time>", and the requester receives an email and in-app notice.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** one message with **Approve** and **Deny** buttons is posted to that channel and identifies the request.
2. **Given** a Slack button click from a Slack user whose email matches a resolved approver's Grafana account, **When** the click arrives, **Then** the decision is recorded as that user with channel `slack`.
3. **Given** a Slack button click from a user who is not a resolved approver, **When** the click arrives, **Then** the decision is refused and the message is not changed.
4. **Given** a Slack contact point that has a signing secret configured, **When** a button click arrives whose signature does not verify, **Then** the click is refused.
5. **Given** an existing Slack contact point with no signing secret, **When** a button click arrives for a request whose channel does not match the channel the message was posted to, **Then** the click is refused.
6. **Given** an approver who receives the request by email, **When** they follow the link, **Then** they land on the request page, where they must sign in before they can decide.

---

### User Story 5 - On-call responders are let in without waiting (Priority: P2)

A policy may name an on-call source. When a request arrives for that home and the requester is currently on call according to that source, the request is approved immediately and recorded as approved by "On-call schedule". The grant is applied and the responder sees the access without any human step.

**Why this priority**: This removes the 23-minute median wait during incidents (G6). It is high-value but depends on the request, routing and grant stories, so it is P2.

**Independent Test**: With a policy whose on-call source reports the requester as on call, submit an Editor request for a folder; confirm it is approved within one minute, recorded with "On-call schedule", and the requester can edit the folder immediately. Repeat with the requester off call and confirm the request stays pending for human approvers.

**Acceptance Scenarios**:

1. **Given** a policy whose on-call source lists the requester as on call, **When** the requester submits, **Then** the request is approved immediately and recorded with "On-call schedule" as the approver.
2. **Given** a policy whose on-call source does not list the requester, **When** the requester submits, **Then** the request remains pending for human approvers.
3. **Given** an on-call source that cannot be reached, **When** a request arrives, **Then** the request remains pending for human approvers, and the failure is counted and logged.
4. **Given** an admin editing a policy's on-call source, **When** they use **Test source**, **Then** they see the response status and body from the source and the list of emails the configured path selects.

---

### User Story 6 - Elevate my role during an incident (Priority: P2)

A user with the Viewer or None basic role opens the **⋯** menu on a dashboard (or uses the same action from another page) and requests the org role Editor or Admin for a limited time. The request is routed to the folder of the dashboard they were looking at, so the people who own the affected service decide.

**Why this priority**: Covers the "temporary org Editor to silence alerts" incident need, which the PRD calls out. It depends on US2 and US3, so P2.

**Independent Test**: As a Viewer on a dashboard in a folder with a folder admin, request Editor for 2 hours from that dashboard; confirm the folder admin is the approver, and after approval the user is an Editor until the window ends, then returns to Viewer.

**Acceptance Scenarios**:

1. **Given** a Viewer on a dashboard, **When** they request elevation from the dashboard's menu, **Then** the request's home is the folder of that dashboard.
2. **Given** a user requesting elevation from a page that is not a dashboard, **When** they submit, **Then** the request's home is the organization.
3. **Given** an approved elevation to Editor, **When** the window ends, **Then** the user's role returns to the role they had before the grant.
4. **Given** an instance or org where role elevation is disabled, **When** a user looks for the elevation action, **Then** the action is not offered.

---

### User Story 7 - Ask to join a team (Priority: P3)

A user can ask to join a team from the team's page. The request is routed to the team's admins. The team's policy determines whether the membership is permanent or time-boxed.

**Why this priority**: Useful and in the PRD, but team membership is less urgent than resource access and elevation.

**Independent Test**: As a non-member, request membership in a team with a time-boxed policy; approve it; confirm membership appears and is removed at the end of the window while pre-existing team memberships are unaffected.

**Acceptance Scenarios**:

1. **Given** a team with admins and a policy allowing permanent membership, **When** a non-member requests membership, **Then** the team admins are asked and an approved request results in permanent membership.
2. **Given** a team policy that only allows time-boxed membership, **When** a user requests membership, **Then** they must choose a duration within the policy maximum.
3. **Given** an approved time-boxed membership, **When** the window ends, **Then** the user is removed from the team, unless they were already a member before the grant.

---

### User Story 8 - Request access into another org (Priority: P3)

When a link points to a dashboard, folder or data source in another org on the same instance, the request page is shown for the owning org. If approved, the requester is added to that org with the basic role None plus the requested access, and the link opens.

**Why this priority**: Important for multi-org customers (e.g., Northwind Freight with 12 orgs), but a narrower population than single-org requests. Operators can switch it off.

**Independent Test**: As a user who is a member of org A only, open a dashboard link in org B; confirm the request page for org B appears; approve the request; confirm the user is now a member of org B with basic role None and the requested access, and that the link opens after approval.

**Acceptance Scenarios**:

1. **Given** a user in org A opens a dashboard link owned by org B, **When** cross-org requests are allowed, **Then** the request page for org B is shown.
2. **Given** an approved cross-org request, **When** the grant applies, **Then** the user is a member of org B with basic role None plus the requested access.
3. **Given** an operator who has disabled cross-org requests, **When** the user opens the link, **Then** no request page is offered and the existing not-found or permission error is shown.
4. **Given** a cross-org grant that ends, **When** the window closes, **Then** the requester's basic role and permission in the owning org are reverted, and their membership of that org is removed if the grant created it.

---

### User Story 9 - Extend or end a grant (Priority: P3)

Fifteen minutes before a grant ends, the requester receives a reminder with an **Extend** button. Extending opens a new request for the same access, which goes through approval again. Approvers and org admins can end any active grant early.

**Why this priority**: Important for long incidents, but the core grant lifecycle (US3) comes first.

**Independent Test**: Let a 30-minute grant approach its end; confirm the reminder arrives 15 minutes before end with an Extend button; click Extend, approve the new request, and confirm the end time moves forward.

**Acceptance Scenarios**:

1. **Given** an active grant ending in 15 minutes, **When** the reminder is due, **Then** the requester receives an email and in-app reminder containing an Extend action.
2. **Given** the requester clicks Extend, **When** the new request is approved, **Then** the existing grant's end time is moved to the new end time and no second grant is created.
3. **Given** an extension that is denied, **When** the original window ends, **Then** the grant ends normally.
4. **Given** an approver or org admin viewing an active grant, **When** they choose End early, **Then** the grant is reverted and the request moves to *Revoked*.

---

### User Story 10 - Admins set approval policies and org settings (Priority: P2)

Folder admins, team admins and data source admins can attach an approval policy to their resource: approvers (users and/or teams), number of approvals (1 or 2), default and maximum duration, allowed request kinds, a Slack contact point, and an optional on-call source. Org admins can set the org default policy and turn the feature off or disable role elevation for their org.

**Why this priority**: Policies are how G2 and G4 are configured per resource. Without them, the defaults apply, which still delivers value, so this is P2.

**Independent Test**: As a folder admin, set a policy requiring two approvals with a 2-hour maximum; confirm a request asking for 4 hours is refused; confirm a child folder without its own policy inherits the policy, and one with its own policy does not.

**Acceptance Scenarios**:

1. **Given** a folder admin, **When** they save a policy on the folder, **Then** the policy applies to the folder's dashboards and to subfolders that have no policy of their own.
2. **Given** a user who holds Admin on a folder but not on the org, **When** they edit the policy on that folder, **Then** the change is saved; **When** they try to edit the org default policy, **Then** the change is refused.
3. **Given** an org admin who turns Access Requests off for their org, **When** any user opens a link that would have shown a request page, **Then** the existing not-found or permission error is shown.
4. **Given** a policy whose maximum duration is set above the instance ceiling, **When** it is saved, **Then** the saved maximum is capped at the instance ceiling.

---

### Edge Cases

- A request is made for a resource whose folder has no Admin holders and no policy: the org admins are the approvers.
- The only resolved approver is the requester: the request is routed to the org admins, excluding the requester (FR-012), and is not approved by the requester.
- Two approvers decide at the same time: the first valid decision is recorded; the second is refused as "already decided".
- A request is submitted with a duration longer than the policy maximum, or longer than the instance ceiling: refused, with the maximum stated.
- An approver is removed from the Admin role or from the approver list while a request is pending: the request still resolves through the approvers stored at submission, and org admins can always decide.
- The grant's target is deleted or moved while the grant is active: the revert removes only what was applied, and a failed revert is retried until it succeeds or is reported to an org admin.
- The grant applier fails to apply an approved grant (for example, the target no longer exists): the request is not marked approved; it is marked as failed with a reason visible to approvers.
- A grant ends while the server is down: when it restarts, every grant past its end time is reverted at the next sweep.
- Two grants for the same user, resource and level overlap: reverting one does not remove access still required by the other.
- The user is already a member of the org or team, or already holds the requested access: the request is accepted, and the revert does not remove what they held before.
- The requester signs out or their account is disabled while a grant is active: the grant is reverted at its end time; a disabled account receives no new grant.
- A Slack message is clicked after the request was decided, expired or revoked: the click has no effect and the message shows the current state.
- A Slack user has no Grafana account with a matching email: the click is refused and the user is told the account could not be matched.
- An on-call source returns an unexpected response, a timeout or an error: the request stays pending for human approvers.
- An on-call source reports the requester on call, but the policy's on-call source has been removed by the time the request is processed: the request stays pending.
- An approval email link is opened by someone who is not signed in: they are asked to sign in, and the request page is shown after sign-in only if they are the requester or a resolved approver.
- A request's justification is empty or shorter than 10 characters: refused for resource access and role elevation.
- Duplicate requests: a second pending request by the same user for the same access on the same target is refused and points to the existing request.
- Access Requests is disabled after requests have been made: pending requests are cancelled, and active grants still end and revert on schedule.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and where requests can be made**

- **FR-001**: The system MUST support three kinds of request: resource access (dashboard or folder at View, Edit or Admin; data source at Query, Edit or Admin), team membership (Member), and role elevation (org basic role Editor or Admin).
- **FR-002**: The system MUST show a request page for every dashboard, folder and data source wherever a user would otherwise see a not-found or permission error, and the page MUST be available to a signed-in user who has no access to the resource.
- **FR-003**: A request page MUST present the same resource card to the requester and to approvers.
- **FR-004**: When a link points to a resource in another org on the instance, the request MUST be created in the org that owns the resource, and on approval the requester MUST be added to that org with basic role None plus the requested access. This behaviour MUST be switchable off by the instance operator.

**Routing: who is asked**

- **FR-005**: Every request MUST have a home that determines who is asked: the containing folder for resource access (the folder itself for a folder; the data source itself for a data source), the team for team membership, the folder of the dashboard being viewed for role elevation requested from a dashboard, and the organization for role elevation requested from anywhere else.
- **FR-006**: Requests created outside the Grafana interface MUST be able to state their home explicitly, and the interface MUST send the same home.
- **FR-007**: Approvers MUST be resolved from the home's approval policy. Where no policy names approvers, approvers are the users holding Admin on the home; for the organization home, approvers are the org admins.
- **FR-008**: Org admins MUST be able to decide or revoke any request in their org, whatever the policy says.
- **FR-009**: The approvers resolved at submission MUST be stored with the request, so later changes to who holds Admin do not silently change who can decide a pending request. Org admins remain able to decide.

**Deciding**

- **FR-010**: Approvers MUST be able to decide in Grafana (on the request page or in the *Access requests* inbox), from the email (links open the request page), or from Slack (buttons, see FR-024 to FR-028).
- **FR-011**: When a policy requires one approval, the first valid approval approves the request and the first valid denial denies it. When a policy requires two approvals, the request is approved when a second, different approver approves, and denied as soon as anyone denies.
- **FR-012**: A requester MUST NOT be able to decide their own request. A requester who is also a resolved approver is not notified for their own request and is removed from the approvers for that request. If no other approver remains, the request goes to the org admins, excluding the requester. If the requester is the only org admin, the request is not approved automatically and is shown to org admins as needing attention. This overrides the PRD §6.4 wording that records a self-request as approved by the requester, because it conflicts with G4.
- **FR-013**: Once a request is approved, denied, expired, revoked or cancelled, no further decision MUST change it.
- **FR-014**: Every decision MUST record who decided, through which channel (web, email, Slack or on-call), and when.

**Applying and reverting grants**

- **FR-015**: On approval, the grant MUST be applied as ordinary Grafana access: a managed permission on the resource, a team membership, or a change of the user's basic role. Once applied, the grant MUST behave for the user exactly as a permanent holder of the same access would be treated by every feature of Grafana for the length of the window.
- **FR-016**: The system MUST NOT apply a grant unless the decision that authorises it is recorded. The approver's own rights to manage the target MUST NOT be required for an approved decision to apply.
- **FR-017**: When the window closes or the grant is revoked, the system MUST revert exactly what the grant applied: remove the managed permission it created, remove the team membership it added, and restore the basic role the user had before. It MUST NOT change anything else.
- **FR-018**: Access given to the same user for the same target by someone other than this grant, made during the window, MUST be kept when the grant is reverted.
- **FR-019**: A grant's end time MUST be enforced without manual action: a grant whose end time has passed MUST be reverted within 60 seconds of that time, including after a server restart.
- **FR-020**: A change made by a grant MUST be visible to the user on their next request, not after a cache delay.
- **FR-021**: When the on-call rule in FR-029 applies, the request MUST be recorded as approved by "On-call schedule" so the history reads the same as any other request. A requester MUST NOT be recorded as approving their own request under any rule (see FR-012).

**Durations and extensions**

- **FR-022**: Requesters MUST be able to choose a duration up to the maximum of the policy. The maximum MUST NOT exceed the instance's `max_grant_duration` (default 8 hours; hard ceiling 24 hours). Requests above the maximum MUST be refused with the maximum stated.
- **FR-023**: Team membership MAY be permanent if the team's policy allows it; resource access and role elevation MUST always have an end time.
- **FR-024**: An extension MUST be a new request linked to the current grant, MUST go through approval again, and an approved extension MUST move the existing grant's end time instead of creating a second grant.
- **FR-025**: Fifteen minutes before a grant ends, the requester MUST receive a reminder (email and in-app) with an Extend action.

**Slack**

- **FR-026**: When a policy names a Slack contact point, the system MUST post one message for each new request to that contact point with **Approve** and **Deny** buttons, and MUST update that message when the request is decided, expired, revoked or cancelled.
- **FR-027**: Slack contact points MAY have an optional signing secret. When one is set, the system MUST verify Slack's signature on every button click and refuse clicks that fail verification. When none is set, the system MUST accept a button click only if the request identifier carried by the button and the channel identifier in the click match the message posted for that request.
- **FR-028**: A Slack click MUST be matched to a Grafana user by email, using the email in the click where Slack provides one, otherwise by looking it up with the contact point's credentials. A click that cannot be matched to a resolved approver MUST be refused.

**On-call auto-approval**

- **FR-029**: A policy MAY name an on-call source. When a request arrives for that home and the requester is currently on call according to that source, the request MUST be approved immediately, recorded as approved by "On-call schedule", and the grant applied.
- **FR-030**: Supported on-call sources MUST include Grafana IRM, PagerDuty, Opsgenie (US or EU region) and a custom HTTP(S) endpoint whose response is JSON and from which a configurable path selects the on-call emails.
- **FR-031**: Each on-call answer MUST be cached for 30 seconds per policy. If the on-call source cannot be reached or returns an unusable answer, the request MUST remain pending for human approvers, and the failure MUST be counted and logged.
- **FR-032**: Policy editors MUST have a **Test source** action that runs the same on-call check and shows the response status, the response body and the emails the configured path selects. Secrets stored on the policy (API keys, header values) MUST be stored encrypted and MUST NOT be shown again after saving.
- **FR-033**: Ninety-five percent of on-call requests that are eligible for auto-approval MUST be approved within 60 seconds of submission (see SC-002).

**Policies and settings**

- **FR-034**: A policy MAY be attached to a folder (inherited by subfolders until a subfolder sets its own), a team, or a data source. The organization MUST have one default policy.
- **FR-035**: A policy MUST have: approvers (users and/or teams; empty means the Admins of the home), required approvals (1 or 2), default and maximum duration, allowed request kinds, an optional Slack contact point, and an optional on-call source.
- **FR-036**: Policies MUST be editable by whoever holds Admin on the home and by org admins. Editing a policy MUST NOT require any other permission.
- **FR-037**: Org admins MUST be able to, for their org only: turn Access Requests off, disable role elevation, and set the org default policy.
- **FR-038**: The instance operator MUST be able to enable or disable the feature and set the duration ceiling, the sweep interval, whether cross-org requests are allowed, and the on-call answer cache duration, through instance configuration. Instance-level Server Admin access MUST NOT be requestable.

**Notifications and history**

- **FR-039**: A new request MUST notify every resolved approver in Grafana and by email, and post to the policy's Slack contact point if one is set.
- **FR-040**: A decision MUST notify the requester by email and in Grafana, and update the Slack message.
- **FR-041**: Each request MUST show a timeline listing every decision with its channel, and every create, apply, revert and policy change MUST be written to the server log with a dedicated log source. On Enterprise, these events MUST also appear in the audit log.
- **FR-042**: The system MUST expose operational counts for requests by kind and state, time to decision by channel, active grants, and on-call lookup errors by source, so the rollout can be monitored.

**Inbox and admin**

- **FR-043**: Users MUST be able to see the requests they made and, where they are an approver, the requests waiting for them, filtered by state.
- **FR-044**: Only the requester, the resolved approvers and org admins MUST be able to view a request.

**Out of scope for this release**

- **FR-045**: Requests for Grafana Server Admin MUST NOT be offered.
- **FR-046**: Approval workflows for content changes (dashboard edits, alert rule changes) MUST NOT be introduced.
- **FR-047**: Microsoft Teams approval buttons, copy-access ("request the same as a colleague") and approver-shortened durations are not part of this release.

### Key Entities *(include if feature involves data)*

- **Access Request**: A single request by a user for one kind of access to one target, with its level or role, duration, justification, home, state (pending, approved, denied, expired, revoked, cancelled), resource card snapshot and notification references.
- **Decision**: A recorded approve or deny on a request, with the actor (or "On-call schedule"), the channel and the time.
- **Grant**: The applied access for an approved request, with what was changed (so it can be reverted exactly), its start and end, and its state (active, ended, revoked).
- **Approval Policy**: The rules attached to a home (folder, team, data source or org): approvers, required approvals, durations, allowed kinds, Slack contact point, on-call source.
- **On-call Source**: The configured way to ask whether a user is on call for a policy's home, including any credentials (stored encrypted).
- **Home**: The folder, team, data source or organization that decides who is asked for a given request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time for an on-call responder from submitting a request to having the access they asked for is under 1 minute, for policies with an on-call source configured.
- **SC-002**: At least 95% of eligible on-call requests are approved within 60 seconds of submission.
- **SC-003**: 100% of grants with an end time are removed within 60 seconds of that time in acceptance testing, including after a server restart during the window.
- **SC-004**: In acceptance testing, zero requests are decided by the person who submitted them.
- **SC-005**: In acceptance testing, a grant's revert leaves 100% of access added by other means during the window in place.
- **SC-006**: A user who opens a link they cannot open sees a request page in place of the error in 100% of dashboard, folder and data source cases covered by the test plan.
- **SC-007**: Approvers can decide a request from Slack, from email, or in Grafana, each completed in under 3 interactions from the notification.
- **SC-008**: Fifty percent fewer "how do I get access" support tickets in the first quarter after GA, compared with the twelve months before the feature.
- **SC-009**: Standing org Admin holders at design-partner organizations fall by 30% by the end of Q3 2027, measured from the start of the rollout.

## Assumptions

- **Feature availability**: The feature is gated by the `accessRequests` toggle and is off by default in self-managed installs until enabled by the instance operator. It is turned on for Grafana Cloud from 2027-03-15, per the PRD.
- **Release timing**: Public preview in 13.2 and GA in 13.4 are the release gates. The feature is not required to be complete for the design-partner preview beyond the flows in User Stories 1 to 5.
- **Open question 1 (copy access from a colleague)**: Resolved as out of scope for v1, following the PRD's leaning. Recorded as FR-047.
- **Open question 2 (Microsoft Teams buttons)**: Resolved as out of scope for GA; buttons are deferred to 13.5 and depend on Alerting's Teams workflow migration. Email links and Grafana decisions cover Teams users at GA. Recorded as FR-047.
- **Open question 3 (approver shortens duration)**: Resolved as out of scope for v1. Approvers can approve or deny a requested duration as submitted. The eng estimate is pending and the design mock is not part of this release. Recorded as FR-047.
- **Open question 4 (digest frequency)**: Resolved as a daily digest for approvers with pending requests, with an hourly option left to a later release. Notifications for individual requests are immediate.
- **Target surfaces**: Dashboards, folders and data sources are the resource kinds in scope; other resource kinds (for example, alert rules and library panels) are not in scope.
- **Requester identity**: Requesters must have a verified email address to receive email notifications; users without one still see requests in Grafana and in the inbox.
- **Default approvers**: Where a home has no policy, the approvers are the users holding Admin on that home, and org admins are the fallback for the organization home.
- **Default durations**: A policy without explicit values defaults to a default duration of 1 hour and a maximum of the instance ceiling (8 hours by default).
- **Approval policy inheritance**: A folder's policy applies to its subfolders until a subfolder sets its own policy; a team or data source policy applies only to that team or data source.
- **Existing Slack contact points**: Existing Slack contact points work without reconfiguration; the signing secret is optional and only strengthens verification.
- **Access visibility**: Requests and decisions are visible only to the parties listed in FR-044; the timeline is not shared with other users in the org.
- **Justification**: A justification of at least 10 characters is required for resource access and role elevation. Team membership requests may leave it empty.
- **Self-approval conflict (decision)**: PRD §6.4 says a requester who is a resolved approver is "recorded as approved by them", which conflicts with G4 and the PRD's own Goal. This spec follows G4: a requester never approves their own request, and routing falls back to org admins (FR-012).
- **Fallback when the only org admin is the requester (decision)**: The request is shown to org admins as needing attention, with no automatic approval (FR-012).
- **Reference material**: The PRD's design partners (Northwind Freight, Halvorsen Energy, Brightline Health, Kestrel Payments) are the validation cohort for the preview; their named contacts are not requirements.
- **Dependencies**: The existing folder, team, data source and org permission systems, the alerting contact point system, email notifications, the IRM plugin (for the Grafana IRM on-call source), and the secrets service are used as-is and are not changed in behaviour by this feature.
- **Assumption on existing behaviour**: Role-based access controls and the Permissions tabs keep their current behaviour; this feature uses them rather than replacing them.
