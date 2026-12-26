# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document: Access Requests & Just-in-Time Access ('Access Requests'), PRD rev 5 (2026-11-30), feature toggle `accessRequests`, epic IAM-2210."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link and get a decision in Grafana (Priority: P1)

A signed-in user opens a link to a dashboard, folder or data source they cannot open. Instead of "not found" or a bare permission error they land on a request page for that resource. They pick the level they need, a duration (pre-filled from the applicable policy) and write a short justification. After submitting, the page shows who has been asked and where. The owners of the resource are notified in Grafana and by email, open the request, see what is being asked and by whom, and approve or deny. On approval the requester is notified and the resource opens for them without further action.

**Why this priority**: This is the core loop of the feature (goals G1, G2, G4). Without it nothing else has value, and with it alone the "how do I get access to X" problem is already solved for the common case.

**Independent Test**: With no policies configured, a Viewer opens a link to a dashboard they cannot see, submits a request, a folder admin approves it from the request page, and the Viewer can open the dashboard at the level requested.

**Acceptance Scenarios**:

1. **Given** a signed-in user without access to an existing dashboard, **When** they open its link, **Then** they see the request page for that dashboard instead of a not-found or permission error.
2. **Given** the request page, **When** the user selects a level and duration within the allowed maximum, enters a justification and submits, **Then** a pending request is created and the page shows the people who were asked and the channel that was notified.
3. **Given** a pending request with no policy on its home, **When** it is created, **Then** every user holding Admin on the home (other than the requester) receives an in-app notification and an email linking to the request page.
4. **Given** a pending request that needs one approval, **When** an eligible approver approves it, **Then** the request becomes Approved, the access is applied, and the requester is notified in-app and by email.
5. **Given** a pending request, **When** an eligible approver denies it, **Then** the request becomes Denied, no access is applied, and the requester is notified.
6. **Given** a requester waiting on the request page, **When** the request is approved, **Then** the resource opens without the requester having to reload or navigate.
7. **Given** a requester who holds Admin on the home of their own request, **When** the request is created, **Then** the requester is not counted as an approver, cannot decide it, and someone else must.
8. **Given** a user who is neither the requester, an eligible approver, nor an org admin, **When** they try to view or decide a request, **Then** they are refused.
9. **Given** a requester who has no access to the resource, **When** they view the request page before or after submitting, **Then** they see only the limited requester view of the card (FR-007) and none of the approver-only details.

---

### User Story 2 - Granted access ends on its own, can be revoked early, and can be extended (Priority: P1)

Every grant has a window. When the window closes Grafana takes the access away again without anyone having to remember. Approvers and org admins can end a grant early from the request page. Fifteen minutes before a grant ends the requester gets a reminder with an Extend action, which opens a new request for the same access that goes through approval again; if approved, the existing grant's end time moves.

**Why this priority**: Time-boxing (G3) is what makes it safe to say yes quickly. A request flow that only ever adds access would make the standing-access problem worse.

**Independent Test**: Approve a request for a short window, confirm the access works during the window, and confirm it is gone within two minutes of the end time with the request shown as Expired; repeat with an early revoke.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** its end time passes, **Then** within two minutes the access it applied is removed, the grant is ended and the request shows as Expired.
2. **Given** an active grant, **When** an eligible approver or org admin revokes it, **Then** the access is removed immediately, the request shows as Revoked, and the requester is notified.
3. **Given** a user who was separately given access to the same resource by an administrator during the grant window, **When** the grant ends, **Then** that separately given access is kept.
4. **Given** a user who already had a lower level of access to a resource before a grant raised it, **When** the grant ends, **Then** the user is back at the level they had before, not at no access.
5. **Given** a user whose basic role was changed or whose access was removed by an administrator during the grant window, **When** the grant ends, **Then** the administrator's change stands and the earlier state is not restored over it.
6. **Given** a user with two overlapping role-elevation grants of different lengths, **When** both have ended, **Then** the user holds exactly the role they would have had if neither grant had existed.
7. **Given** an active grant with more than 15 minutes remaining at approval, **When** 15 minutes remain, **Then** the requester receives a reminder containing an Extend action.
8. **Given** an active grant, **When** the requester uses Extend and the new request is approved, **Then** the existing grant's end time moves and no second grant is created; **When** it is denied, **Then** the original end time is unchanged.
9. **Given** active grants exist, **When** the feature is turned off for the org or the instance, **Then** those grants are still reverted at their end time.

---

### User Story 3 - Owners set an approval policy for what they own (Priority: P2)

A folder admin, team admin or data source admin opens a new tab next to Permissions on the thing they administer and sets its approval policy: who approves (specific users and/or teams, or by default the Admins of that home), whether one or two approvals are needed, default and maximum duration, which kinds of request are accepted, which existing Slack contact point is notified, and optionally an on-call source. Folder policies apply to subfolders until a subfolder sets its own. Org admins set the org default policy.

**Why this priority**: Policies are what move decisions from org admins to the real owners (G2) and what design partners need for production controls (two approvers), but the feature is usable with defaults before any policy exists.

**Independent Test**: Set a two-approver policy with a named approver team on a folder; confirm that requests for dashboards in that folder and its subfolders are routed to that team and need two different people to approve.

**Acceptance Scenarios**:

1. **Given** a user holding Admin on a folder, team or data source, **When** they open it, **Then** they can view and edit its approval policy; users without Admin on it (other than org admins) cannot.
2. **Given** a folder policy naming approvers, **When** a request arrives for a dashboard in that folder or in a subfolder without its own policy, **Then** the named approvers are asked.
3. **Given** a policy requiring two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** anyone eligible denies at any point, **Then** it is denied immediately.
4. **Given** a policy with a maximum duration, **When** a requester asks for longer, **Then** the request is rejected with the allowed maximum shown.
5. **Given** a policy whose maximum duration is set above the instance maximum, **When** it is saved, **Then** it is rejected or capped to the instance maximum.
6. **Given** a policy that does not allow a request kind, **When** such a request is submitted for that home, **Then** it is rejected with an explanation.
7. **Given** a saved policy containing secrets (on-call keys or header values), **When** anyone views the policy, **Then** the secret values are never shown.

---

### User Story 4 - On-call responder is let in immediately (Priority: P2)

A responder paged in the night opens the dashboard for the failing service, chooses "Request elevation" from the dashboard menu, picks Editor for two hours and submits. The folder that owns the dashboard has an on-call source configured and has been enabled for role elevation; the responder is on the current schedule, so the request is approved within seconds, recorded as approved by "On-call schedule". Two hours later the responder's role is back to what it was. The same auto-approval applies to resource-access and team requests on homes that have an on-call source.

**Why this priority**: This removes the 23-minute median wait during incidents (G6) and is the main reason teams can stop granting standing admin access. It depends on Stories 1–3.

**Independent Test**: Configure an on-call source on a folder that lists a test user as on call; that user requests access homed on the folder and receives it in under a minute with no human decision; a user not on call making the same request waits for approvers.

**Acceptance Scenarios**:

1. **Given** a home whose policy has an on-call source and a requester who is on call now, **When** the request is submitted, **Then** it is approved without human action, the timeline shows "On-call schedule" as the approver, and the access is usable within one minute.
2. **Given** the same home and a requester who is not on call, **When** the request is submitted, **Then** it follows the normal approval path.
3. **Given** the on-call source is unreachable, slow, or returns something unusable, **When** a request is submitted, **Then** it is not auto-approved, it follows the normal approval path, and the failure is recorded.
4. **Given** a folder that an org admin has not enabled for role elevation, **When** a user requests elevation from one of its dashboards, **Then** the request is routed to the org home and is not auto-approved by the folder's on-call source.
5. **Given** a policy admin configuring a custom on-call endpoint, **When** they press "Test source", **Then** they see the response status and body from that endpoint so they can work out how to select the on-call email addresses.
6. **Given** a custom on-call endpoint address that the instance does not permit as a destination, **When** the policy is saved or tested, **Then** it is refused and no call is made.
7. **Given** a requester whose email address in Grafana is self-declared and unverified, **When** that address matches an on-call entry, **Then** the request is not auto-approved.

---

### User Story 5 - Approve or deny from Slack (Priority: P3)

A policy points at one of the org's existing Slack contact points. New requests post one message to that channel. An approver in the channel clicks Approve or Deny on the message; the message updates to show who decided and for how long, and the requester is notified. Where Grafana cannot verify that a click genuinely came from Slack, the message carries a link to the request page instead of buttons.

**Why this priority**: Answering where you already are (G5) speeds decisions, but the request page and email links already give a complete path.

**Independent Test**: With a contact point that has a signing secret, post a request, click Approve as a Slack user whose email matches an eligible approver, and see the request approved with channel "Slack"; repeat as a Slack user who is not an approver and see the click refused.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message describing the request is posted to that channel.
2. **Given** a contact point with a signing secret, **When** a Slack user who maps to an eligible approver clicks Approve, **Then** the decision is recorded as that Grafana user with channel "Slack" and the message is updated to show the outcome.
3. **Given** a click from a Slack user who maps to no Grafana user, to the requester, or to someone who is not an eligible approver, **When** it is received, **Then** no decision is recorded and the person is told why.
4. **Given** an incoming action whose Slack signature is missing, wrong or stale, **When** it is received, **Then** it is rejected and no decision is recorded, whatever the action claims about the request, channel or user.
5. **Given** a contact point without a signing secret, **When** a request is created, **Then** the Slack message contains a link to the request page rather than Approve/Deny buttons.
6. **Given** a request decided through any channel, **When** the decision is recorded, **Then** the Slack message is updated to reflect it.

---

### User Story 6 - Ask to join a team (Priority: P3)

A user opens a team's page and asks to join as a Member, either for a set time or permanently if the team's policy allows. The team's admins are asked.

**Why this priority**: Useful and cheap once the core loop exists, but team membership is requested far less often than resource access.

**Independent Test**: A non-member requests to join a team, a team admin approves, the user appears as a member, and for a time-boxed request the membership is removed at the end.

**Acceptance Scenarios**:

1. **Given** a user who is not a member of a team, **When** they request membership from the team's page, **Then** the team's admins (or its policy's approvers) are asked.
2. **Given** a team policy that does not allow permanent membership, **When** a permanent membership is requested, **Then** the request is rejected and a duration is required.
3. **Given** an approved time-boxed membership, **When** the window ends, **Then** the membership the grant added is removed.
4. **Given** a user who was already a member before the request was approved, **When** the grant ends, **Then** their existing membership is untouched.

---

### User Story 7 - Request access to something in another org (Priority: P3)

A user is sent a link to a dashboard that belongs to another org on the same instance. They see the request page for that resource; the request is created in the org that owns it and decided by that org's approvers. On approval the user is added to that org with no basic role, plus the access requested.

**Why this priority**: Important for multi-org customers but a minority case, and it crosses a tenancy boundary so it deserves to ship after the single-org flow is proven.

**Independent Test**: A user who is a member of org A only requests a dashboard in org B; an approver in org B approves; the user can open the dashboard and nothing else in org B.

**Acceptance Scenarios**:

1. **Given** cross-org requests are allowed, **When** a user opens a link to a resource in an org they do not belong to, **Then** they see the request page and the request is created in the owning org.
2. **Given** such a request is approved, **When** the grant is applied, **Then** the user is a member of the owning org with no basic role and holds exactly the requested access.
3. **Given** the grant added the user to the org and nothing else has been given to them there since, **When** the grant ends, **Then** the org membership it added is removed as well.
4. **Given** the instance operator or the owning org's admins have turned cross-org requests off, **When** the user opens the link, **Then** they see what they see today and cannot create a request.
5. **Given** a user who is not a member of an org, **When** they try to request role elevation or team membership in it, **Then** the request is rejected.

---

### User Story 8 - Administrators control and oversee the feature (Priority: P3)

Org admins have an "Access requests" page under Administration → Users and access where they can turn the feature off for their org, disable role elevation, set the org default policy, choose which folders may be the home for role elevation, and see every request in the org. Instance operators enable the feature and set instance-wide limits in server configuration. Approvers have an inbox of requests waiting for them; every user has a list of their own requests.

**Why this priority**: Required for general availability and for trust in the feature, but early adopters can run on defaults.

**Independent Test**: An org admin disables role elevation; elevation can no longer be requested in that org while resource requests still work.

**Acceptance Scenarios**:

1. **Given** an org admin turns the feature off for the org, **When** a user opens a link they cannot access there, **Then** they see today's behaviour and cannot create requests.
2. **Given** role elevation is disabled for the org, **When** a user tries to request elevation, **Then** the option is absent and such requests are rejected.
3. **Given** an approver, **When** they open the Access requests inbox, **Then** they see the pending requests they are eligible to decide; **Given** any user, **Then** they can list their own requests and their state.
4. **Given** any request, **When** an org admin of its org opens it, **Then** they can view it, decide it (unless they are its requester) and revoke its grant.
5. **Given** the instance operator has not enabled the feature, **When** any user uses Grafana, **Then** nothing about access errors, menus or pages changes.

---

### Edge Cases

- **Nonexistent target**: the link points to a UID that does not exist anywhere on the instance → the user sees today's not-found page; no request can be created.
- **Requester already has the access** (same or higher level, already a team member, already holds the role) → the request is rejected as unnecessary.
- **Duplicate request**: the requester already has a pending request for the same target and level → they are shown the existing request instead of creating another.
- **No eligible approver** remains after excluding the requester (for example the requester is the only Admin of the home) → the request falls back to org admins; if there are none other than the requester, it cannot be submitted and the user is told why.
- **Two approvals required but only one eligible approver exists** → org admins make up the difference; the same person can never count twice.
- **Approver loses eligibility** (removed from the team, loses Admin on the home) between request and decision → their decision is refused; an approval they already gave on a two-approval request that is still pending no longer counts.
- **Target moved or deleted while pending**: a dashboard moved to another folder is decided by the approvers of its current home; a deleted target cancels the request.
- **Target, team or user removed while a grant is active** → the grant ends cleanly with nothing left behind and no error loop.
- **Requester disabled or removed** before the decision → the request is cancelled; while a grant is active → the grant ends.
- **Reversal fails** (temporary outage) → it is retried until it succeeds, the grant is not reported as ended until it has, and the failure is visible to operators.
- **Server was down past a grant's end time** → the grant is reverted as soon as the server is running again, before or together with normal operation resuming.
- **Extension requested or approved after the grant has ended** → handled as an ordinary new request.
- **Request never answered** → it lapses after 7 days and is closed as Cancelled; it cannot be approved afterwards.
- **Simultaneous decisions** (two approvers click at once, or approve and deny race) → exactly one outcome is recorded; a decision on an already-decided request is refused with the existing outcome shown.
- **On-call status changes after auto-approval** → the grant runs to its end time; approvers can revoke.
- **Basic role is managed by an external identity provider** → an elevation grant must still hold for its window and the user must end on the role the provider assigns; if that cannot be guaranteed for a user, elevation is refused for them with an explanation rather than applied unreliably.
- **Team membership is managed externally** (synchronised teams) → membership requests for that team are not offered.
- **Resource has no folder** (dashboard at the root) → its home is the org.
- **Slack message cannot be posted or updated** (channel archived, token revoked) → the request and decision still proceed through the other channels and the failure is recorded.
- **Slack email matches no or more than one Grafana user** → no decision is recorded.
- **Data source address contains embedded credentials** → they are removed before the address is stored or shown anywhere.
- **Hostile text** in a justification or resource title (markup, links, mentions) → shown as plain text in Grafana, email and Slack.
- **Request flooding** by one user → further requests are refused once a per-user limit is reached; approvers are not notified for refused requests.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: The system MUST support three kinds of request: resource access (dashboard or folder at View, Edit or Admin; data source at Query, Edit or Admin), team membership (Member), and role elevation (org basic role Editor or Admin). Grafana Server Admin MUST NOT be requestable.
- **FR-002**: Where a signed-in user would otherwise get a not-found or permission error for an existing dashboard, folder or data source, the system MUST show that resource's request page instead. No access to the resource is needed to open its request page.
- **FR-003**: The request page MUST let the user choose a level, a duration (pre-filled with the applicable policy's default) and enter a justification, and submit the request. Team pages MUST offer a request to join; dashboards MUST offer "Request elevation" in their menu when role elevation is available.
- **FR-004**: The system MUST reject a request when the requester already holds the requested access, when the kind is not allowed by the applicable policy, when the duration exceeds the applicable maximum, or when the requester already has a pending request for the same access (showing the existing one instead).
- **FR-005**: The requester MUST be able to cancel their own pending request.
- **FR-006**: When a request page is opened, the system MUST assemble a summary of the target and store it with the request on submission, so that later viewers see what was asked for at the time. The full summary contains: kind, title, folder path, description and tags; for folders, the number and titles of the dashboards directly inside; for data sources, type, address, database and the configured user name; the current Admin holders of the target (name, login, email); and the resolved approvers with where they are notified (contact point name, Slack channel name and identifier).
- **FR-007**: The card MUST be presented according to who is looking. Eligible approvers and org admins of the owning org see the full summary. A requester (or anyone previewing) who does not already have access to the target sees only: the resource kind and title, the display names of the people who will be or have been asked, and the name of the channel notified. They MUST NOT be shown the description, tags, folder path, contained dashboards, data source connection details, logins, email addresses or Slack channel identifiers. This holds before submission, while pending, and after a denial, expiry or revoke.
- **FR-008**: The summary MUST never contain secrets. Credentials embedded in a data source address MUST be removed before the summary is stored or shown.
- **FR-009**: Previewing and creating requests MUST be rate-limited per user so that the request page cannot be used to enumerate resources or to flood approvers with notifications.

**Routing**

- **FR-010**: Every request MUST have a home that decides who is asked: for a dashboard, the folder that contains it (the org if it has none); for a folder, the folder itself; for a data source, the data source; for team membership, the team; for role elevation, the folder of the dashboard the user was looking at when they asked, provided that folder is enabled for role elevation (FR-013), and otherwise the org.
- **FR-011**: The system MUST determine the home itself from the target and, for elevation, from the dashboard the request refers to. Requests made through the API and the UI state the home explicitly; a stated home that differs from the one the system determines MUST cause the request to be rejected. The home MUST belong to the same org as the request.
- **FR-012**: Approvers MUST be resolved from the home's policy; for folders, from the nearest policy on the folder or its ancestors; then from the org default policy. Where the applicable policy names no approvers, the approvers are the users holding Admin on the home, and for the org home the org admins. Org admins can decide any request in their org other than their own.
- **FR-013**: A folder can be the home of role-elevation requests only if an org admin has enabled this for that folder or one of its ancestors. On such folders, the settings that govern elevation (whether it is allowed, the on-call source used, and the highest role that may be auto-approved) can be changed only by org admins.
- **FR-014**: A human approval of a role-elevation request counts only if the approver themselves holds, as standing access, an org role at least as high as the one requested.
- **FR-015**: The requester MUST never be an approver of their own request, through any channel, including when they hold Admin on the home, are named in the policy, or are an org admin. They are excluded from the resolved approvers and are not notified as one. If no other eligible approver exists, the request falls back to org admins; if none remain, submission is refused with an explanation.
- **FR-016**: Eligibility to view, decide or revoke MUST be evaluated at the moment of the action against the current state of the home and its policy, not only when the request was created.
- **FR-017**: Authority that a user holds only through an active time-boxed grant MUST NOT make them eligible to decide or revoke requests or to manage approval policies or Access Requests settings.

**Deciding**

- **FR-018**: Eligible approvers MUST be able to approve or deny from the request page, from the Access requests inbox, and from Slack where buttons are offered (FR-039). Email notifications link to the request page; opening a link never decides anything by itself, and a decision always requires the approver to be signed in to Grafana or verified through Slack.
- **FR-019**: With one approval required, the first valid decision is final. With two required, the request is approved when two different eligible approvers have approved, and denied as soon as any eligible approver denies. Concurrent decisions MUST result in exactly one recorded outcome.
- **FR-020**: Every decision MUST be recorded with who made it, through which channel (web, email, Slack, on-call) and when. Recorded decisions cannot be edited or removed. The request timeline shows them below the card.
- **FR-021**: Pending requests MUST lapse and be closed as Cancelled after 7 days without a final decision.

**Grants**

- **FR-022**: On approval the system MUST apply the grant as ordinary Grafana access — a permission on the resource, a team membership, or a change of basic role — so that the rest of Grafana treats the holder as it treats any holder of that access, and the change MUST take effect on the requester's next action, not after a delay.
- **FR-023**: Applying a grant is authorised by the recorded decision, not by the deciding approver's own ability to manage permissions on the target. The system MUST apply only exactly what the approved request states (target, level or role, user, org) and nothing broader.
- **FR-024**: The grant window starts when the grant is applied. Requesters choose a duration up to the policy maximum, which cannot exceed the instance maximum (default 8 hours; the instance maximum itself can never be set above 24 hours). Team membership may be permanent only where the team's policy allows it.
- **FR-025**: When the window closes or the grant is revoked, the system MUST revert what the grant applied and nothing else, leaving the user with exactly the access they would have had if the grant had never existed, given everything else that happened in the meantime. In particular: access the user held before the grant is restored; access separately given during the window is kept; access removed or a role changed by an administrator during the window stays as the administrator left it; overlapping grants do not cut each other short or leave anything behind when the last one ends.
- **FR-026**: Reversal at end of window MUST happen within two minutes of the end time, MUST be retried until it succeeds, MUST catch up after any downtime, and MUST continue to run for existing grants when the feature is turned off for an org or for the instance.
- **FR-027**: Eligible approvers and org admins MUST be able to revoke an active grant from the request page, effective immediately. The holder MUST be able to give up their own grant early.
- **FR-028**: When a grant ends the request MUST show as Expired (window closed) or Revoked (ended early), and the requester MUST be notified.
- **FR-029**: Fifteen minutes before a grant ends, the requester MUST receive a reminder with an Extend action. Extend opens a new request for the same access, linked to the current grant, which goes through the full approval path. If approved while the grant is active, the existing grant's end time moves so that the time remaining does not exceed the policy maximum; no second grant is created.
- **FR-030**: For a cross-org request (FR-044), approval adds the requester to the owning org with no basic role plus the requested access. When the grant ends, the org membership it added is removed unless the user has since been given other access or a role in that org.

**Approval policies**

- **FR-031**: A policy can be attached to a folder (applying to subfolders until one sets its own), a team or a data source, and each org has one default policy. A policy holds: approvers (users and/or teams; empty means the Admins of the home), required approvals (1 by default, or 2), default and maximum duration (capped by the instance maximum), allowed request kinds, an optional Slack contact point to notify, and an optional on-call source.
- **FR-032**: A policy can be managed by users holding Admin on its home and by org admins, subject to FR-013 and FR-017. The org default policy and org-wide settings are managed by org admins only. The policy editor is a tab next to Permissions on folder, team and data source pages.
- **FR-033**: Secrets stored in a policy (API keys, header values) MUST be stored protected, MUST never be shown again after saving, and MUST have to be re-entered whenever the destination they are sent to is changed.

**On-call auto-approval**

- **FR-034**: A policy may name an on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU), or a custom endpoint returning a document from which a configured path selects the on-call email addresses. When a request arrives for that home and the requester is on call now, the request MUST be approved immediately and recorded with "On-call schedule" as the approver.
- **FR-035**: A requester is matched to an on-call entry only through an email address that is verified or asserted by the instance's identity provider; self-declared, unverified addresses never match.
- **FR-036**: If the on-call check fails, times out or returns unusable data, the request MUST NOT be auto-approved and MUST continue on the normal approval path. On-call answers may be reused for up to 30 seconds per policy.
- **FR-037**: Calls to custom on-call endpoints MUST go only to destinations the instance operator permits. By default, loopback, link-local, cloud metadata and private-network destinations are refused, including when reached through redirects or name resolution; operators can explicitly permit named internal hosts. Responses are limited in size and time.
- **FR-038**: The policy editor MUST offer "Test source", available to those who can manage the policy, which performs the same check under the same destination rules and shows the status and response body.

**Slack**

- **FR-039**: Slack notifications MUST reuse the org's existing alerting Slack contact points. Contact points gain an optional signing secret. Approve and Deny buttons are offered only for contact points where Grafana can verify that clicks come from Slack; for all others the message carries a link to the request page instead, so every existing contact point works for notification without reconfiguration.
- **FR-040**: An incoming Slack action MUST be accepted only if its Slack signature verifies against the contact point's signing secret and it is recent. Nothing carried in the action itself (request identifier, channel identifier, user details) is sufficient to authenticate it. Rejected actions record no decision.
- **FR-041**: The Slack user who clicked MUST be matched to exactly one Grafana user by an email address obtained from Slack in a verified exchange, and that user MUST be an eligible approver under FR-012 to FR-017; otherwise no decision is recorded and the person is told why. Accepted decisions are recorded as that Grafana user with channel "Slack".
- **FR-042**: After any decision, through any channel, the Slack message MUST be updated to show the outcome (for example "Approved by Jonas Berg · 4h") and its buttons removed.

**Notifications**

- **FR-043**: New requests MUST notify every eligible approver in-app and by email and post one message to the policy's contact point if set. Decisions, revokes and expiries MUST notify the requester in-app and by email. Messages sent outside Grafana (email, Slack) contain only the requester, the access requested, the resource kind and title, the duration and the justification; approver-only details stay behind sign-in. User-supplied text MUST be displayed as plain text in every channel.

**Cross-org**

- **FR-044**: If a link points to a resource in another org on the instance, the request MUST be created in the org that owns the resource and decided by that org's approvers. Only resource-access requests may be made by non-members. Instance operators can turn cross-org requests off for the instance (allowed by default), and org admins can turn off requests from non-members into their org.

**Administration, visibility and records**

- **FR-045**: A request MUST be viewable only by its requester (requester view), its eligible approvers and the org admins of its org. Users can list their own requests; approvers can list the requests they are eligible to decide, filtered by state.
- **FR-046**: Org admins MUST be able to turn the feature off for their org, disable role elevation, set the org default policy, and designate folders for role elevation (FR-013), under Administration → Users and access → Access requests.
- **FR-047**: Instance operators MUST be able to enable or disable the feature for the instance (off by default), set the instance maximum grant duration, the interval at which ended grants are reverted, whether cross-org requests are allowed, the reuse time for on-call answers, and the permitted destinations for custom on-call endpoints. When the feature is not enabled, Grafana behaves exactly as it does today.
- **FR-048**: Every request creation, decision, grant application, grant reversal (including failures) and policy or settings change MUST be written to the server log and, on editions that have one, the audit log, with who did it and through which channel. Rejected Slack actions and refused on-call destinations MUST be logged as well.
- **FR-049**: The system MUST expose operational measures: number of requests by kind and state, time from request to decision by channel, number of active grants, and on-call lookup failures by source.

### Key Entities *(include if feature involves data)*

- **Access request**: one ask by one user for one piece of access in one org. Has a kind, a target, a level or role, a home, a justification, a requested duration, a state (Pending, Approved, Denied, Expired, Revoked, Cancelled), the stored resource summary, where it was announced, and optionally the grant it seeks to extend.
- **Decision**: one approve or deny on a request, by a named user or by the on-call schedule, with the channel used and the time. Append-only; together they form the request's timeline.
- **Grant**: the time-boxed access that results from an approved request. Records the user, the window (start, end), what exactly was changed and what was there before, and whether it is active, ended or revoked. One request has at most one grant; an extension changes the end time of an existing grant.
- **Approval policy**: the rules for one home (folder, team, data source, or the org default): approvers, required approvals, default and maximum duration, allowed kinds, contact point, on-call source with its protected secrets, and, for folders, whether role elevation is enabled and up to which auto-approved role.
- **Home**: the folder, team, data source or org whose owners decide a request.
- **Resource summary**: the snapshot of the target shown on the card, with a full form for approvers and a limited form for requesters.
- **Org Access Requests settings**: per-org switches (feature on/off, role elevation on/off, requests from non-members on/off).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on something they cannot open can submit a request from that page in under 30 seconds, without leaving the page and without needing to know who owns the resource.
- **SC-002**: An on-call responder receives requested access within 1 minute of submitting, with no human action (median time-to-access for on-call under 1 minute, against a 23-minute baseline).
- **SC-003**: 100% of time-boxed grants are reverted within 2 minutes of their end time under normal operation, and 100% are reverted after recovery from an outage; no grant outlives its window by being forgotten.
- **SC-004**: After a grant ends, the holder's access is identical to what it would have been without the grant in 100% of tested scenarios, including overlapping grants and administrator changes made during the window.
- **SC-005**: 0 requests are approved by their own requester, through any channel.
- **SC-006**: 0 decisions are recorded from Slack actions that fail verification, and 0 from people who are not eligible approvers.
- **SC-007**: A user without access to a resource never sees, through any Access Requests page or message, more about it than its kind, its title and who was asked.
- **SC-008**: Support tickets tagged "how do I get access to X" fall by 50% in the first quarter after general availability.
- **SC-009**: The number of users holding standing org Admin at design-partner organisations falls by 30% by the end of Q3 2027.
- **SC-010**: At least 80% of requests are decided by owners of the home (folder, team or data source admins or policy-named approvers) rather than by org admins acting as fallback.
- **SC-011**: With the feature disabled, no user-visible behaviour of Grafana differs from the previous release.

## Assumptions

### Decisions that depart from or tighten the PRD

These were made without anyone available to consult. Each resolves a place where following the PRD's wording literally would defeat one of the PRD's own goals or let access be obtained without a genuine decision by an owner. They should be confirmed with the PRD author and the Access Control reviewers before planning.

- **Self-approval removed (PRD §6.4 vs. goal G4).** The PRD says that a requester who is among the resolved approvers is "recorded as approved by them". That contradicts G4 ("decided by someone other than the person who asked") and would let any folder creator approve their own requests homed on that folder. G4 wins: the requester is never an approver of their own request (FR-015).
- **The home is determined by the system, not chosen by the caller (PRD FR-5).** The PRD has clients pass the home explicitly. Because the home decides who approves and whether on-call auto-approval applies, a caller-chosen home would let the requester pick their approvers. The field is kept in the request for compatibility with the PRD's API shape, but it must match what the system derives (FR-011).
- **Role elevation homed on a folder needs org-admin opt-in and a sufficiently privileged approver (PRD FR-4).** Any Editor can create a folder and become its Admin, so letting folder admins (or a folder-admin-configured on-call source) approve org Editor or Admin would let users grant more than they hold. The PRD's intent — the service owners decide during an incident — is preserved by letting org admins enable specific folders for elevation, after which the folder's approvers and on-call source apply (FR-013, FR-014). The on-call incident flow in PRD §4.3 works unchanged once the Payments folder is enabled. The highest auto-approvable role on an enabled folder defaults to Editor.
- **Slack actions without a verifiable signature are not accepted (PRD §7.1).** The PRD's fallback accepts a click when the request identifier and channel identifier match the posted message. Neither value is secret (the PRD shows the channel identifier on the card, and the requester knows their own request identifier), and the endpoint has no Grafana session, so anyone could forge an approval and name any approver's email. Instead, contact points without a signing secret get a link to the request page rather than buttons (FR-039, FR-040). Existing contact points still deliver notifications on day one without reconfiguration; one-click buttons need the signing secret to be added.
- **Slack user identity comes from Slack in a verified exchange, not from unauthenticated payload content (PRD §7.1)**, and must map to exactly one Grafana user who is an eligible approver (FR-041).
- **One card, two views (PRD §6.2).** The PRD shows requesters and approvers the same card, built with elevated rights, to any signed-in user for any resource identifier. That would expose descriptions, dashboard titles, data source addresses and user names, and administrators' logins and emails to users with no access, including users of other orgs. The design-partner feedback is still met — approvers see exactly what is asked; requesters see who was asked — but requesters without access get a limited view (FR-007). Showing the resource title and the approvers' display names to a requester is retained as a deliberate, accepted disclosure because the feature cannot work without it.
- **Custom on-call endpoints are restricted to operator-permitted destinations (PRD §7.2).** Policies are managed by folder, team and data source admins, and "Test source" returns the response body, so unrestricted addresses would let those users read internal services through the Grafana server. Self-managed operators with an internal rota service (the Halvorsen case) permit its host explicitly (FR-037).
- **Policy secrets must be re-entered when their destination changes (FR-033)**, so that a stored key cannot be redirected to another address by a different policy admin.
- **On-call and Slack matching use only verified or identity-provider-asserted email addresses (FR-035, FR-041)**, since a self-declared address could otherwise be set to match someone on call.
- **Reverting restores "what the user would have without the grant", not literally "the role they had before" (PRD FR-9).** Restoring the earlier role or simply deleting the permission would undo an administrator's demotion made during the window, drop access the user held before the grant, or leave a higher role in place permanently when grants overlap (FR-025). Org membership added by a cross-org grant is also removed at the end (FR-030); the PRD is silent on this.
- **Temporary authority cannot be used to decide requests or manage policies (FR-017).** This check lives inside Access Requests only and does not change how the rest of Grafana treats granted access (PRD FR-8).
- **Org admins can refuse requests from non-members into their org (FR-044)**, in addition to the instance-wide switch in the PRD, because approval adds a member to their org.
- **Active grants are still reverted when the feature is turned off (FR-026).**

### Known limitation carried over from the PRD

- Because granted access is ordinary Grafana access (PRD FR-8), a holder can, during the window, do anything that access allows — including creating things that outlive the window (for example service accounts and their tokens, or permissions given to other users, when holding an elevated role or Admin on a resource). Reversal removes the grant itself, not what was done with it. Preventing this would mean changing other Grafana features, which the PRD rules out. Approvers should treat Admin-level and role-elevation requests accordingly; the audit trail (FR-048) is the control.

### Resolved open questions (PRD §13)

- "Request the same access as a colleague" is out of scope for this version.
- Microsoft Teams buttons are out of scope for this version; Slack is the only chat channel.
- Approvers cannot shorten the requested duration when approving in this version; they can deny and ask for a shorter request, or revoke early.
- Digest emails for approvers are out of scope for this version; each request sends its own notification.

### Other assumptions

- The feature ships behind the `accessRequests` feature toggle and an instance setting that is off by default; both must be on for any behaviour to change.
- "Signed-in user" excludes anonymous access and service accounts as requesters or approvers; only human users request and decide.
- Data source access requests are available where per-data-source permissions are available in the edition in use; audit-log entries likewise only where an audit log exists.
- A dashboard's home is its immediate folder, with policy lookup walking up through parent folders to the org default.
- Pending requests lapse after 7 days; the reminder is sent only for grants whose window is longer than 15 minutes; rate limits and justification length limits use sensible defaults fixed during planning.
- Requests and their timelines are retained in line with existing Grafana retention practices for administrative records and are not deleted when a grant ends.
- Email delivery depends on the instance having outgoing mail configured; without it, in-app (and Slack, if configured) notifications still work.
- Slack approve/deny depends on the org already having an alerting Slack contact point; on-call auto-approval depends on the customer's on-call provider being reachable from the Grafana server.
- Out of scope, as in the PRD: changes to how custom roles or the Permissions tabs work, external identity-governance integrations, and approval workflows for content changes.
- Delivery dates in the PRD (public preview 13.2, GA 13.4, Grafana Cloud from 2027-03-15) are planning inputs and not requirements of this specification.
