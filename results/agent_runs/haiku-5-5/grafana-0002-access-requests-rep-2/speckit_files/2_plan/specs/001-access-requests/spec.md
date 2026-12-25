# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Feature toggle**: `accessRequests` (instance-gated; off by default on self-managed instances)

**Input**: User description: "Access Requests & Just-in-Time Access (PRD rev 5, 2026-11-30): one-click access requests from the page a user cannot open, routed to the owners of that access, decided in Grafana, from email or from Slack, with time-boxed grants, four-eyes approval, and automatic approval for on-call responders."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one can be built, tested and demonstrated on its own.
-->

### User Story 1 - Request access from the page I cannot open (Priority: P1)

A signed-in user who opens a link to a dashboard, folder or data source they cannot see is shown a request page instead of "Dashboard not found" or a bare permission error. The page shows what the link points to, lets the user choose the level of access (View / Edit / Admin for dashboards and folders; Query / Edit / Admin for data sources), a duration up to the approval policy's maximum (defaulting to the policy's default), and a short justification. After submitting, the user sees who has been asked and where. When the request is approved, the user can open the resource immediately without reloading into a different flow.

**Why this priority**: This is the core value of the feature: it turns a dead end into a request and removes the need to know who to ask (G1). Without it nothing else in this feature is reachable.

**Independent Test**: As a user with no access to a folder, open a dashboard link inside it. Confirm the request page appears instead of a not-found error, submit a request, and confirm the page shows the pending request and the people notified. Approve it as an owner and confirm the dashboard opens for the user without any other action.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to a dashboard, **When** they open its link, **Then** they see the request page for that dashboard instead of a not-found or permission error.
2. **Given** the request page is open, **When** the user submits a request with a level, a duration within the policy maximum and a justification, **Then** the request is recorded as pending and the page lists the approvers who were asked and the channels they were reached through.
3. **Given** a pending request, **When** an approver approves it, **Then** the requester can open the resource at the requested level without signing out or retrying, and receives an email and an in-app notification.
4. **Given** a user who asks for a duration longer than the policy maximum, **When** they submit, **Then** the request is rejected with a message stating the maximum allowed duration.
5. **Given** a user who has no access to a data source, **When** they open its link, **Then** they see a request page for that data source, and a user with no access to a folder sees the same for that folder.

---

### User Story 2 - Owners decide the request (Priority: P1)

Approvers are the people who already own the access: folder admins for folder and dashboard requests, team admins for team membership, data source admins for data sources, with org admins as the fallback and as approvers of last resort. An approver sees pending requests in an inbox, opens the request card (what is being asked for, current owners, the requester's justification and the requested window), and approves or denies. The requester is never one of the people who can decide on their own request. Denying a request notifies the requester.

**Why this priority**: Routing to owners instead of to org admins (G2) and the four-eyes rule (G4) are what make the feature safe enough to ship. Equal priority with Story 1 because a request that cannot be decided is useless.

**Independent Test**: Create a folder whose only Admin is user A, and a requester B. B requests View on a dashboard in that folder. Confirm A (and not an unrelated org admin) sees the request, and that B cannot approve it. Approve as A and confirm B gains access; deny a second request and confirm B is notified and gains nothing.

**Acceptance Scenarios**:

1. **Given** a dashboard inside a folder whose Admins are user A, **When** user B requests access to it, **Then** user A is notified and can decide the request, and org admins who are not Admins of the folder are not asked first.
2. **Given** a folder with no approval policy, **When** a request arrives, **Then** the approvers are the users holding Admin on that folder, or the org admins for an org-level request.
3. **Given** a pending request, **When** the requester tries to approve or deny it, **Then** the action is refused.
4. **Given** a policy that needs two approvals, **When** the first approver approves, **Then** the request stays pending and no access is granted yet; **When** a second, different approver approves, **Then** the request is approved.
5. **Given** a policy that needs two approvals, **When** any approver denies, **Then** the request is denied immediately and the requester is notified.
6. **Given** two approvers decide at nearly the same time, **When** the first decision is recorded, **Then** the second decision is refused with a message that the request is already decided.

---

### User Story 3 - Time-boxed access that ends on its own (Priority: P1)

Every grant made through an approved request has a start and an end time. When the window closes, the user loses exactly the access the grant gave them and nothing else: a permission created for the grant is removed, a team membership added by the grant is removed, and an organization role changed by the grant is restored to what the user had before. Access that someone else gave the user during the window is kept. The request then shows as *Expired*. An approver or org admin can end a grant early, which shows the request as *Revoked*.

**Why this priority**: Time-boxing is the feature's main promise (G3) and the main reason standing org Admin can be removed. It is P1 because a grant that never ends is a regression against the status quo.

**Independent Test**: Approve a 15-minute Editor grant for a user on a dashboard. Confirm the user can edit during the window, and that after the window closes (or after early revoke) the user is back to their previous access. Separately, give the user View via another route during the window and confirm it remains after the grant ends.

**Acceptance Scenarios**:

1. **Given** an active grant of Editor on a dashboard that ends at a set time, **When** that time passes, **Then** the user can no longer edit that dashboard, and the request shows *Expired* within one minute of the end time.
2. **Given** an active grant that gave a user an organization role of Editor when their role was Viewer, **When** the grant ends, **Then** the user's role is Viewer again.
3. **Given** an active grant, **When** an approver revokes it early, **Then** the access is removed immediately (within one minute) and the request shows *Revoked*.
4. **Given** a user who was given View on a folder by another admin during an active grant for Editor on the same folder, **When** the grant ends, **Then** the user still has View on the folder.
5. **Given** a requested duration, **When** the request is approved, **Then** the granted window is the approved duration and never longer than the instance's maximum grant duration.

---

### User Story 4 - Approve from Slack or email (Priority: P2)

When a policy names a Slack contact point, approvers receive a message in that channel with the request card and **Approve** and **Deny** buttons. Clicking a button records the decision as the Grafana user whose email matches the clicking Slack user, and the message is updated to show who decided and when. Approvers also receive an email whose links open the request page. Existing Slack contact points work without any reconfiguration; contact points that have a signing secret get stronger verification of button clicks.

**Why this priority**: Answering where you are (G5) shortens the time to decision during incidents, but the feature works without it through the in-app decision flow, so it comes after the core loop.

**Independent Test**: With an existing Slack contact point attached to a folder policy, submit a request and click **Approve** in Slack as an approver. Confirm the Slack message updates, the requester is notified, and access is granted. Repeat with a click from a Slack user whose email is not a Grafana user and confirm no decision is recorded.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** one message with the request card and Approve / Deny buttons is posted to that channel.
2. **Given** a posted message, **When** an approver clicks **Approve** in Slack, **Then** the request is approved, the message shows "Approved by <name> · <elapsed time>", and the requester is notified by email and in-app.
3. **Given** a click from a Slack user whose email matches no Grafana user, **When** the button is clicked, **Then** no decision is recorded and the clicker sees a message that they cannot decide this request.
4. **Given** a Slack contact point that has a signing secret, **When** a button click arrives with an invalid signature, **Then** the click is rejected and nothing changes.
5. **Given** an existing Slack contact point without a signing secret, **When** a click arrives whose request and channel match the message Grafana posted, **Then** the click is accepted.
6. **Given** a request whose approver's email is shown in the decision, **When** the approver decides from email, **Then** the decision is recorded with channel *email* and the request is updated in-app.

---

### User Story 5 - On-call responder gets access immediately (Priority: P2)

A policy can name an on-call source (Grafana IRM, PagerDuty, Opsgenie, or a custom HTTP endpoint that returns a list of on-call email addresses). When a request arrives for a resource under that policy, Grafana checks whether the requester is on call right now. If they are, the request is approved at once, without a human decision, and the decision is recorded as made by "On-call schedule". If not, the request goes to the normal approvers. Policy admins can test the on-call source from the policy editor and see the response it returned.

**Why this priority**: This removes the wait for on-call responders (G6) and is the single biggest time saving in incident response, but it depends on the approval loop in Stories 1–3 and on external integrations.

**Independent Test**: Configure a folder policy with a custom on-call endpoint that lists the requester's email. Request Editor for 2 hours from a dashboard in that folder and confirm the request is approved within one minute, without any approver action, and that the decision is recorded as made by the on-call schedule. Change the endpoint response to exclude the requester and confirm the request is pending for normal approvers.

**Acceptance Scenarios**:

1. **Given** a folder policy whose on-call source lists the requester as currently on call, **When** the requester requests access in that folder, **Then** the request is approved within one minute, recorded with "On-call schedule" as the decider, and the access is granted for the requested window.
2. **Given** the same policy and a requester who is not on call, **When** they request access, **Then** the request is pending for the normal approvers.
3. **Given** the on-call source cannot be reached, **When** a request arrives, **Then** the request falls back to the normal approvers and the failure is counted and logged; the request is not silently approved.
4. **Given** an on-call source answer, **When** another request from the same requester arrives within 30 seconds for the same policy, **Then** the answer is reused rather than fetched again.
5. **Given** a policy editor, **When** an admin runs **Test source**, **Then** the status and response body returned by the source are shown.

---

### User Story 6 - Policies that owners manage (Priority: P2)

Folder admins, team admins and data source admins (and org admins) can set an approval policy on their folder, team or data source, in a new tab next to *Permissions*. A policy sets who approves (users and/or teams, or the admins by default), how many approvals are needed (1 or 2), the default and maximum duration, which request kinds are allowed, the Slack contact point to notify, and the on-call source. A folder policy applies to its subfolders until a subfolder sets its own. The org has one default policy that applies where nothing else is set.

**Why this priority**: Owners must be able to shape routing (G2) and the two-approver rule for production folders, but a sensible default (admins of the home) already works without this story.

**Independent Test**: As a folder admin, set a folder policy requiring two approvals and a 2-hour maximum. Confirm a subfolder inherits it, a request for 4 hours is refused, and the second approver is required before access is granted. Then set a subfolder policy and confirm it overrides the parent.

**Acceptance Scenarios**:

1. **Given** a folder admin, **When** they save a policy with two required approvals, **Then** later requests for that folder and its subfolders need two approvals.
2. **Given** a subfolder with no policy of its own, **When** a request arrives for a dashboard in it, **Then** the parent folder's policy applies; **Given** the subfolder sets its own policy, **Then** the subfolder's policy applies instead.
3. **Given** a user who is an Admin of a folder but not an org admin, **When** they open the policy tab, **Then** they can edit the policy for that folder; **Given** a user with only View on the folder, **Then** they cannot.
4. **Given** a policy whose maximum is longer than the instance's maximum grant duration, **When** it is saved, **Then** the saved maximum is capped at the instance limit.
5. **Given** a policy that does not allow a request kind, **When** a user requests that kind under that home, **Then** the request is refused with a message naming the allowed kinds.

---

### User Story 7 - Request team membership and role elevation (Priority: P3)

A user can ask to join a team from the team's page. Team membership may be permanent or time-boxed as the team's policy allows, and the team admins are asked. A user with the Viewer or None organization role can ask for Editor or Admin. For an elevation requested while looking at a dashboard, the folder of that dashboard decides who is asked; elevation requested from elsewhere in Grafana is decided by org admins. Both are optional per org: an org admin can disable role elevation for the org.

**Why this priority**: Team and role requests are part of the same loop and reuse Stories 1–3, but they are less frequent than resource access and can ship after it.

**Independent Test**: From a team page, request membership for a time-boxed window and confirm the team admin can approve it and the user is removed from the team when the window ends. From a dashboard in Payments, request Editor for 2 hours and confirm the Payments folder admins (not all org admins) are asked. Disable role elevation for the org and confirm the option disappears.

**Acceptance Scenarios**:

1. **Given** a team whose policy allows time-boxed membership, **When** a user requests membership for a window and it is approved, **Then** the user is a team member for that window and removed when it ends, and a team membership the user already had before the request is not removed.
2. **Given** a team whose policy allows permanent membership, **When** approved, **Then** the membership has no end time.
3. **Given** a Viewer requests Editor from a dashboard inside a folder, **When** the request is created, **Then** the folder's approvers are asked.
4. **Given** a Viewer requests Editor from the Grafana home page, **When** the request is created, **Then** org admins are asked.
5. **Given** an org admin has disabled role elevation for the org, **When** a user opens a request page for a dashboard, **Then** role elevation is not offered for that org.

---

### User Story 8 - Cross-org requests (Priority: P3)

When a link points to a dashboard, folder or data source in another organization on the same instance, the request page is shown for the owning organization. On approval, the requester is added to that organization with the basic role None plus the requested access, and the same grant rules apply. An instance operator can turn this off.

**Why this priority**: Important for multi-org instances such as Northwind Freight's (12 orgs), but a narrower population than single-org access.

**Independent Test**: With two orgs on one instance, open a dashboard link from org 2 while signed in to org 1. Confirm the request page for org 2 appears, submit, approve as an org 2 approver and confirm the user can open the dashboard in org 2 with the requested access. With the instance setting off, confirm the request page is not offered for cross-org links.

**Acceptance Scenarios**:

1. **Given** a signed-in user of org 1 and a dashboard in org 2, **When** they open its link, **Then** the request page for the org 2 dashboard is shown.
2. **Given** an approved cross-org request, **When** the grant is applied, **Then** the user is a member of org 2 with the None role and the requested access.
3. **Given** the cross-org setting is off, **When** a user opens a cross-org link, **Then** they see the normal not-found or permission error and no request is created.
4. **Given** a cross-org grant ends, **When** it is reverted, **Then** the user's organization membership is removed only if the grant created it.

---

### Edge Cases

- A requester asks for access to a dashboard that is deleted or moved while the request is pending: the request is closed as cancelled, and no grant is applied.
- The requester's own access is changed by someone else during the window (for example, they are made Admin): the grant does not lower it when it ends.
- The grant's end time passes while Grafana is down: when Grafana restarts, every overdue grant is reverted on the first check, and no grant stays active more than one minute past its end time once the service is running.
- Two requests for the same resource and level from the same user are open at once: the second is refused with a message pointing at the first.
- An approver who is also the requester is not notified about their own request and is not counted as an approver for it; the request goes to the remaining approvers, or to org admins other than the requester if none remain. If no eligible decider exists, the request stays pending and is shown to org admins as having no eligible approver (see the self-approval assumption).
- An approver is removed from the folder while a request waits: the request is re-routed to the remaining approvers, or to org admins if none remain.
- A Slack message is clicked after the request is already decided or expired: the click changes nothing and the clicker sees that it is already decided.
- A policy's approver list includes a team that is later deleted: that team is ignored and the request goes to the remaining approvers or org admins.
- The on-call source returns malformed data, or the list of emails is empty: treated as "not on call", and the request goes to normal approvers.
- The instance-wide maximum grant duration is lowered below an existing policy's maximum: new requests are capped at the new limit; existing active grants keep their end time.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and reach**

- **FR-001**: The system MUST support three kinds of request: access to a dashboard or folder (View, Edit or Admin), access to a data source (Query, Edit or Admin), and team membership (Member); plus role elevation to the org Editor or Admin role.
- **FR-002**: A user MUST be able to open a request page for any dashboard, folder or data source they cannot open, including users with no access to the resource and users with the None role.
- **FR-003**: The request page MUST appear wherever the user would otherwise see a not-found or permission error for that resource.
- **FR-004**: When a link points to a resource in another organization on the instance, the request MUST be created in the owning organization, and approval MUST add the requester to that organization with the None role plus the requested access. An instance operator MUST be able to turn this off.

**Routing and approvers**

- **FR-005**: Every request MUST have a home that decides who is asked: the containing folder for a dashboard or folder (a folder is its own home), the data source for a data source, the team for team membership, the dashboard's folder for elevation requested from a dashboard, and the organization otherwise.
- **FR-006**: Requests created through the programmatic interface MUST state their home explicitly, and the request page MUST send the same information.
- **FR-007**: Approvers MUST be resolved from the home's approval policy. With no policy, approvers MUST be the users holding Admin on the home; for the organization home they MUST be the org admins.
- **FR-008**: Org admins MUST be able to decide any request in their organization.
- **FR-009**: A requester MUST NOT be able to approve, deny or revoke their own request, and MUST NOT be notified as an approver of it.

**Deciding**

- **FR-010**: Approvers MUST be able to decide in Grafana from the request page or an inbox of requests waiting for them, from the notification email, or from Slack.
- **FR-011**: With one required approval, the first decision MUST win. With two required approvals, the request MUST be approved when a second, different approver approves, and MUST be denied as soon as any approver denies.
- **FR-012**: A decision made on a request that is already decided, expired or cancelled MUST be refused and MUST NOT change the request.
- **FR-013**: Every decision MUST record who decided, through which channel (web, email, Slack or on-call), when, and the decision made.
- **FR-014**: Requesters MUST be notified by email and in-app when their request is decided, and approvers MUST be notified in-app and by email when a request arrives for them.

**Grants and expiry**

- **FR-015**: On approval, the requested access MUST take effect as ordinary Grafana access: a permission on the resource, a team membership, or a change of the user's organization role. Users who hold that access during the window MUST be treated the same way as users who hold it permanently.
- **FR-016**: Each grant MUST have a start and an end time. The granted window MUST NOT exceed the requested duration or the instance's maximum grant duration (default 8 hours, hard ceiling 24 hours).
- **FR-017**: When a grant ends or is revoked early, the system MUST remove exactly what the grant added and restore the organization role the user had before, and MUST leave any access given to the user by other means in place.
- **FR-018**: An expired grant MUST be reverted within one minute of its end time, and the request MUST then show as *Expired*; an early-revoked request MUST show as *Revoked*.
- **FR-019**: After an approved grant takes effect, the user MUST be able to use the granted access without signing out, and the access change MUST be visible on the user's next attempt to open the resource (within a few seconds, not at the next full permission refresh).
- **FR-020**: Team membership MAY be permanent when the team's policy allows it; otherwise it MUST be time-boxed.
- **FR-021**: Extending a grant MUST open a new request linked to the current grant, which goes through approval again. An approved extension MUST move the existing grant's end time rather than create a second overlapping grant.
- **FR-022**: Fifteen minutes before a grant ends, the requester MUST receive a reminder with an Extend action.
- **FR-023**: Approvers and org admins MUST be able to end any active grant early from the request page.

**Approval policies**

- **FR-024**: A folder, team or data source MAY have an approval policy. A folder policy MUST apply to its subfolders until a subfolder sets its own. The organization MUST have one default policy.
- **FR-025**: A policy MUST define: approvers (users and/or teams; empty means the admins of the home), required approvals (1 or 2), default and maximum duration, allowed request kinds, an optional Slack contact point to notify, and an optional on-call source.
- **FR-026**: A policy MUST be editable by Admins of its home and by org admins, and by no one else.
- **FR-027**: A request whose kind is not allowed by the home's policy MUST be refused, with a message naming the allowed kinds.
- **FR-028**: Policies MUST NOT allow a duration longer than the instance's maximum grant duration.

**Notifications and Slack**

- **FR-029**: A new request posted to a policy's Slack contact point MUST carry the request card and Approve and Deny actions.
- **FR-030**: A Slack decision MUST be recorded as the Grafana user whose email matches the Slack user who clicked. If no Grafana user matches, no decision MUST be recorded.
- **FR-031**: Where a Slack contact point has a signing secret, every button click MUST be verified against it and rejected if it fails. Existing Slack contact points without a signing secret MUST keep working, and their clicks MUST be accepted only when the request and the Slack channel match the message Grafana posted.
- **FR-032**: After a decision, the Slack message MUST be updated to show who decided and when.

**On-call**

- **FR-033**: A policy with an on-call source MUST check, when a request arrives, whether the requester is currently on call. If so, the request MUST be approved immediately and recorded as decided by "On-call schedule".
- **FR-034**: The on-call sources MUST be: Grafana IRM schedules, PagerDuty, Opsgenie (US or EU region), and a custom HTTP(S) endpoint whose response is structured data from which on-call email addresses are selected by a configurable path.
- **FR-035**: If the on-call source fails, returns malformed data, or returns no addresses, the request MUST go to normal approvers. A failed lookup MUST NOT approve a request.
- **FR-036**: On-call answers MUST be reused for 30 seconds per policy.
- **FR-037**: Policy admins MUST be able to run a **Test source** action that shows the status and response body the source returned.
- **FR-038**: Credentials and header values for on-call sources MUST be stored encrypted.

**Request card and history**

- **FR-039**: The request card MUST show: the target's kind, title, folder path, description and tags; for a folder, the number and titles of the dashboards directly inside it; for a data source, its type, URL, database and user name; the current Admin holders of the target (name, login, email); the requested level, duration and justification; and the approvers resolved and where they will be notified.
- **FR-040**: The card MUST be visible before a request is submitted, to any signed-in user, and afterwards to the requester, the approvers and org admins.
- **FR-041**: Every request MUST show a timeline of its decisions with their channels, and every creation, decision, grant, revert and policy change MUST be written to the server log.

**Permissions and configuration**

- **FR-042**: Only org admins MUST be able to turn Access Requests off for their organization, disable role elevation for it, and set the org default policy.
- **FR-043**: The feature MUST be unavailable when the `accessRequests` feature toggle is off, and the instance operator MUST be able to set the rollout options in the server configuration (enable, maximum grant duration, sweep interval, cross-org requests, on-call cache time).
- **FR-044**: Server Admin rights MUST NOT be requestable through this feature.

### Key Entities

- **Access request**: A single ask for access. Holds what is asked for (kind, target, level or role, or team), the home, the requester, the justification, the requested duration, its state (pending, approved, denied, expired, revoked or cancelled), a snapshot of the resource summary taken at submission, and where approvers were notified.
- **Decision**: One approve or deny recorded against a request, with the deciding user (empty for on-call decisions), the channel and the time.
- **Access grant**: The active window created by an approved request. Holds the requester, the start and end times, what the grant changed (so that exactly that can be reverted), and its state (active, ended or revoked).
- **Approval policy**: The rules attached to a folder, team, data source or the organization: approvers, required approvals, durations, allowed kinds, Slack contact point and on-call source.
- **On-call source**: The external schedule consulted for a policy: type, endpoint or key, and the path that selects emails from the response.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On-call responders get the access they request for their service with a median time under 1 minute from request to access, measured from request submission to the access taking effect.
- **SC-002**: 100% of grants made through Access Requests end on their own at their scheduled end time, with the access removed within 1 minute of that time, and no grant remains in effect beyond that window.
- **SC-003**: Requests are decided by someone other than the requester in 100% of cases; no request can be approved by its requester, by testing the decision paths in the web interface, email and Slack.
- **SC-004**: A user who opens a link to a resource they cannot see reaches a request page in place of an error page in 100% of tested cases, including for users with no organization role.
- **SC-005**: Pilot organizations reduce the number of standing organization Admin holders by 30% by the end of Q3 2027 (measured against the count at the start of the pilot).
- **SC-006**: In the first quarter after general availability, support requests tagged "how do I get access" fall by 50% compared with the twelve months before launch.
- **SC-007**: Existing Slack contact points keep working for approvals without any change to their configuration, verified by approving a request through each of the two Slack connection types.
- **SC-008**: Approvers can decide a request from Slack, email or the request page, and the requester is notified of the decision within one minute of the decision.

## Assumptions

Each open question from the PRD (§13) and each gap in the description was resolved with the following informed decisions:

- **Copy access ("request the same as a colleague") is not in v1.** PRD §13.1 leaned no; the request page offers only the resource-level choices in FR-001.
- **Microsoft Teams buttons are not in this feature.** PRD §13.2 depends on Alerting's Teams workflow migration; Slack is the only chat channel with approve and deny buttons. Email and the in-app request page remain available to Teams users.
- **Approvers cannot shorten the requested duration when approving.** PRD §13.3 has a design mock but no engineering estimate; v1 approvers approve or deny the window requested, and the requester's chosen duration (within policy) applies. This is revisited after the public preview.
- **No digest emails in v1.** PRD §13.4 is resolved as: each new request notifies its approvers individually (FR-014); a digest is not built. Revisit with usage data from the design-partner preview.
- **Self-approval conflict resolved in favor of four-eyes.** PRD §6.4 says a requester who is a resolved approver is "recorded as approved by them", which contradicts PRD goal G4 ("decided by someone other than the person who asked") and FR-7. This spec follows G4 (FR-009): the requester is removed from the approver set, and an unanswerable request stays pending for org admins to act on. Product should confirm this before the design-partner preview; the PRD text should be corrected to match.
- **Scope exclusions**: Server Admin requests; approval workflows for content changes (dashboard edits, alert rule changes); integration with external identity-governance suites (tracked for 2027 H2); replacing RBAC custom roles or the Permissions tabs (the feature uses them unchanged).
- **Rollout**: the feature is gated by the `accessRequests` toggle and is off by default on self-managed instances. Grafana Cloud enables it from 2027-03-15. Public preview is 13.2 (2027-02-10); general availability is 13.4 (2027-05-12). Internal dogfood and design-partner milestones are tracked in the PRD and do not change scope.
- **Defaults for configuration** (PRD §11): maximum grant duration 8 hours (hard ceiling 24 hours), sweep every 60 seconds, cross-org requests on, on-call answers cached for 30 seconds.
- **Existing Slack contact points** keep working without a signing secret, by the request-and-channel match in FR-031. Signing secrets are an optional upgrade, not a requirement.
- **Approver inbox**: approvers see their pending requests in the Access requests inbox; the inbox is not a new role and does not grant access to anything else.
- **Team requests**: a team membership a user already held before a time-boxed request is left in place when the request ends (only what the grant added is removed).
- **Dependencies**: the existing folder, team, data source and organization permission models; the existing email and in-app notification channels; the alerting contact point configuration for Slack; the IRM, PagerDuty and Opsgenie APIs as available to the instance; the existing secrets storage for encrypted values.
- **Audit**: server-log entries are required for all instances; enterprise audit-log entries are added where the enterprise edition is installed.
- **Design partners** (Northwind Freight, Halvorsen Energy, Brightline Health, Kestrel Payments) are the reference cases for acceptance testing of Stories 3, 4, 5 and 8; their names are not part of the requirements.
