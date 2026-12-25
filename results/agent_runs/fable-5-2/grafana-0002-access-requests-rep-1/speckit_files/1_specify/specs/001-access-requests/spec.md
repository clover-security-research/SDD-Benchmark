# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30, Identity & Access): a one-click way for any signed-in user to ask for the access they need, routed to the owners of that access, decided in Grafana, from email or from Slack, time-boxed by default, with automatic approval for on-call responders."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from the page that refused you (Priority: P1)

A signed-in user follows a link to a dashboard, folder or data source they cannot open. Instead of a dead-end "not found" or permission error, they land on a request page where they choose the level of access they need, how long they need it, and write a short justification. After submitting, the page confirms that the request was sent to the people who manage that item and shows its status. When the request is approved, the item opens without the user having to do anything else.

**Why this priority**: This is the core of the feature (goal G1). Without a way to ask, nothing else has anything to act on. It addresses the largest source of "how do I get access" support tickets.

**Independent Test**: Sign in as a user without access to a dashboard, open its link, submit a request, and confirm a pending request exists, is visible to the requester in "my requests", and that the requester learned nothing about the dashboard they could not already see.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to a dashboard in their org, **When** they open the dashboard's link, **Then** they see the request page with a level picker (View / Edit / Admin), a duration pre-filled with the applicable default, and a justification field, in place of the error they would see today.
2. **Given** the request page for an item the user cannot see, **When** the page is shown, **Then** it displays only the kind of item and the reference the user arrived with; it does not display the item's title, location, description, tags, contents, connection details, owners, approvers or notification channels.
3. **Given** a filled-in request page, **When** the user submits, **Then** a pending request is created, the page confirms it was sent to the people who manage the item, and the request appears in the user's list of requests.
4. **Given** a pending request, **When** it is approved while the requester still has the request page open, **Then** the requested item opens automatically within a few seconds.
5. **Given** a user who already has View on a dashboard, **When** they ask for Edit from the dashboard, **Then** the request page shows the item details they are already allowed to see and the display names of the people who will be asked.
6. **Given** a user who already holds the requested level or higher, **When** they open the request page, **Then** they are told they already have that access and no request is created.
7. **Given** a reference that does not correspond to any existing item, **When** a user who is not allowed to know that opens it or submits a request for it, **Then** what they see is indistinguishable from the request page and confirmation for an existing item they cannot access, and nobody is notified.
8. **Given** a user who already has a pending request for the same item and level, **When** they try to submit another, **Then** they are shown the existing request instead of creating a duplicate.

---

### User Story 2 - Owners decide requests in Grafana (Priority: P1)

The people who already own the access in question — admins of the folder, data source or team, with org admins as the fallback — are notified in Grafana and by email when a request arrives. They open the request, see who is asking, for what, for how long and why, and approve or deny it. The requester is told the outcome. Nobody ever decides their own request.

**Why this priority**: A request is worthless without a decision. Routing to owners instead of org admins (G2) and enforcing a second person on every decision (G4) are the heart of the trust model.

**Independent Test**: Create a request for a dashboard in a folder with a known admin; sign in as that admin, find the request in the inbox, approve it, and verify the requester gains exactly the requested access and is notified. Repeat with the requester being the folder's only admin-equivalent approver and confirm they cannot approve it themselves.

**Acceptance Scenarios**:

1. **Given** a new request for a dashboard in a folder with no approval policy, **When** it is submitted, **Then** every user holding Admin on that folder (other than the requester) receives an in-app notification and an email, each linking to the request page.
2. **Given** an approver who follows the email link, **When** they are not signed in, **Then** they must sign in before seeing or deciding the request; opening the link alone never changes the request.
3. **Given** a pending request and a policy requiring one approval, **When** an eligible approver approves, **Then** the request becomes approved, the access is granted for the requested duration starting at that moment, and the requester is notified in-app and by email.
4. **Given** a pending request, **When** any eligible approver denies it, **Then** the request becomes denied, no access is granted, and the requester is notified.
5. **Given** a policy requiring two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it becomes approved.
6. **Given** a requester who is also one of the approvers named for the request, **When** the request is created, **Then** the requester is not notified as an approver, is not counted as an approver, and cannot approve or deny the request by any channel; the request waits for someone else.
7. **Given** a user who is neither an eligible approver nor an org admin of the owning org, **When** they attempt to view or decide someone else's request, **Then** they are refused and learn nothing about the request.
8. **Given** a request that has already been approved, denied or cancelled, **When** someone tries to decide it again, **Then** the attempt is rejected and the recorded outcome is unchanged.
9. **Given** an approver who lost their approver standing after the request was created (for example, their Admin on the folder was removed), **When** they try to decide, **Then** they are refused.
10. **Given** an approved request, **When** anyone entitled to view it opens the request page, **Then** a timeline lists every decision with who made it, when, and through which channel.

---

### User Story 3 - Access ends on its own; extension and early revoke (Priority: P1)

Everything granted through a request is time-boxed. When the window closes, the access is taken away automatically and exactly — whatever the grant added is undone, and anything the user obtained separately is left alone. Shortly before the end the requester is reminded and can ask for an extension, which is a new request that needs approval again. Approvers and org admins can end a grant early.

**Why this priority**: Time-boxing (G3) is what makes it safe to say yes quickly. Without reliable, precise removal the feature simply creates more standing access.

**Independent Test**: Approve a short request, verify the access works, wait for the window to close and verify that the access is gone within about a minute, while a permission given to the same user by an admin during the window is still present.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** its end time passes, **Then** within roughly one minute the granted access is removed, the request is marked expired, and the requester is notified.
2. **Given** an active grant on a dashboard for a user who had no prior access, **When** the grant ends, **Then** the user has no access to that dashboard.
3. **Given** a user who held Edit permanently and was granted Admin for two hours, **When** the grant ends, **Then** the user holds Edit again.
4. **Given** an active grant, **When** an admin separately changes the same user's access to that item, team or role during the window, **Then** at the end of the window that separate change is kept as it stands and the grant only undoes what is still its own.
5. **Given** a role elevation from Viewer to Editor, **When** an org admin changes the user's role to something else during the window, **Then** at the end of the window the user's role is left as the admin set it and is not reset to Viewer.
6. **Given** an active grant with fifteen minutes left, **When** that moment is reached, **Then** the requester receives a reminder offering to extend.
7. **Given** a requester who chooses to extend, **When** they submit, **Then** a new request for the same access is created, linked to the current grant, and goes through approval under the current rules; if approved before the grant ends, the grant's end time moves; if not, the grant ends as scheduled.
8. **Given** an active grant, **When** an eligible approver or an org admin revokes it from the request page, **Then** the access is removed immediately, the request is marked revoked, and the requester is notified.
9. **Given** two active grants that both give the same user access to the same item, **When** one ends, **Then** the user keeps the access provided by the other until it ends too.
10. **Given** the service was unavailable when a grant's end time passed, **When** it becomes available again, **Then** the overdue grant is reverted promptly without anyone intervening.

---

### User Story 4 - Owners set the rules for their own area (Priority: P2)

Folder admins, team admins and data source admins configure an approval policy for what they own: who approves, whether one or two approvals are needed, default and maximum duration, which kinds of request are accepted, and where the approvers are notified. Subfolders follow the nearest policy above them until they set their own. Org admins set an org-wide default policy and org-wide settings.

**Why this priority**: The feature works without policies (admins of the item are asked), so this is not required for a first slice, but design partners need it for two-approver production folders and for sensible routing.

**Independent Test**: As a folder admin, set a policy with two named approvers, two required approvals and a 4-hour maximum; create a request in a subfolder and verify the named approvers are asked, two approvals are needed, and durations above 4 hours are refused.

**Acceptance Scenarios**:

1. **Given** a user holding Admin on a folder, **When** they open the folder's access-request policy tab, **Then** they can view and change that folder's policy; a user without Admin on the folder (and who is not an org admin) cannot view or change it.
2. **Given** a folder policy and a subfolder with no policy of its own, **When** a request is made for a dashboard in the subfolder, **Then** the parent folder's policy applies; once the subfolder sets its own policy, that one applies instead.
3. **Given** a policy listing users and teams as approvers, **When** a request arrives, **Then** those users and the members of those teams are the approvers; with an empty list, the Admins of the home are the approvers.
4. **Given** a policy whose maximum duration is 4 hours, **When** a requester asks for 6 hours, **Then** the request is refused with a message stating the maximum.
5. **Given** a policy manager entering a maximum duration above the instance-wide ceiling, **When** they save, **Then** the save is refused.
6. **Given** a policy that does not allow a request kind, **When** a request of that kind is made for that home, **Then** it is refused with a clear explanation.
7. **Given** a policy manager choosing where approvers are notified, **When** they pick a notification destination, **Then** they can only choose from destinations they are already permitted to use.
8. **Given** an org admin, **When** they open the org's Access Requests settings, **Then** they can turn the feature off for the org, disable role elevation for the org, and edit the org default policy.
9. **Given** any policy change, **When** it is saved, **Then** a record of who changed what and when is kept.

---

### User Story 5 - Incident elevation with on-call auto-approval (Priority: P2)

An on-call responder paged in the middle of the night needs more than Viewer to handle the incident. From the dashboard they are looking at they request a temporary org role (Editor or Admin). Because the org's rules name an on-call schedule for that service and the responder is on it right now, the request is approved automatically in seconds and recorded as approved by the on-call schedule. When the window closes their role returns to what it was.

**Why this priority**: This removes the measured 23-minute median wait during incidents (G6) and is the main lever for reducing standing admin access. It depends on Stories 1–3.

**Independent Test**: Configure an on-call source for elevation requests coming from a folder, put a test user on call, request Editor for 2 hours from a dashboard in that folder, and verify approval within seconds, the "On-call schedule" entry in the timeline, and the role returning afterwards. Repeat with a user who is not on call and verify the request waits for a human.

**Acceptance Scenarios**:

1. **Given** a Viewer looking at a dashboard, **When** they choose "Request elevation" from the dashboard menu, pick Editor for 2 hours and submit, **Then** a role-elevation request is created that records the dashboard and folder they came from.
2. **Given** an elevation request and no elevation rule for the originating folder, **When** it is submitted, **Then** it is routed to the org admins under the org default policy.
3. **Given** org admins have set an elevation rule for a folder that names an on-call source, **When** a user who is on call right now requests a role within the rule's auto-approval limit from a dashboard in that folder, **Then** the request is approved within ten seconds, with "On-call schedule" recorded as the approver, and the user's org role changes immediately.
4. **Given** the same rule, **When** the requester is not currently on call, **Then** the request follows the normal human approval path.
5. **Given** the on-call source cannot be reached, times out or returns something unusable, **When** a request arrives, **Then** it is not auto-approved; it follows the normal human approval path and the failure is recorded.
6. **Given** a resource-access or team request whose home policy names an on-call source, **When** the requester is currently on call, **Then** it is auto-approved in the same way.
7. **Given** a requester whose email address on their Grafana account is one they could have set themselves without verification, **When** the on-call check runs, **Then** they are not matched to the on-call list and the request follows the human approval path.
8. **Given** a folder admin who is not an org admin, **When** they edit their folder's policy, **Then** they cannot change who approves role elevation or the on-call source used for role elevation.
9. **Given** an org that has disabled role elevation, **When** a user looks for "Request elevation", **Then** it is not offered and elevation requests are refused.
10. **Given** an active elevation, **When** the window closes, **Then** the user's org role returns to what it was before, subject to the rules in Story 3.

---

### User Story 6 - Approve or deny from Slack (Priority: P3)

A policy can point at one of the org's existing alerting contact points for Slack. New requests post a message to that channel. Where the contact point is set up so that Grafana can verify that button clicks really come from Slack, the message carries Approve and Deny buttons; approvers click, the decision is recorded under their Grafana identity, and the message updates to show the outcome. Otherwise the message carries a link to the request page.

**Why this priority**: Deciding where you already are (G5) shortens time-to-decision, but email and in-app already provide a complete flow.

**Independent Test**: With a verifiable Slack contact point, create a request, click Approve in Slack as a user who is an eligible approver, and verify the request is approved, attributed to that user with channel "Slack", and the message updates. Then replay a fabricated button click that does not carry valid proof of origin and verify nothing changes.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message is posted to that channel showing the requester, what is requested, the duration and the justification.
2. **Given** a contact point for which Grafana can verify that interactions come from Slack, **When** the message is posted, **Then** it includes Approve and Deny buttons.
3. **Given** a contact point without that verification set up, **When** the message is posted, **Then** it includes a link to the request page and no buttons.
4. **Given** a verified button click by a Slack user whose verified Slack email matches exactly one Grafana user who is an eligible approver for the request, **When** they click Approve, **Then** the decision is recorded as that Grafana user via Slack and the message updates to "Approved by <name> · <duration>".
5. **Given** an incoming button click that fails verification, is older than the allowed freshness window, or is a repeat of one already processed, **When** it arrives, **Then** it is rejected and the request is unchanged.
6. **Given** a verified click by a Slack user who cannot be matched to exactly one Grafana user, who is not an eligible approver, or who is the requester, **When** they click, **Then** no decision is recorded and they are told privately why.
7. **Given** a request decided through any channel, **When** the decision is recorded, **Then** the Slack message is updated to show the outcome and its buttons no longer work.

---

### User Story 7 - Ask to join a team (Priority: P3)

A user asks to join a team from the team's page. The team's admins are asked. Membership is time-boxed or, if the team's policy allows, permanent.

**Why this priority**: A valuable but smaller use case that reuses the whole request/decision/expiry machinery.

**Independent Test**: Request membership of a team as a non-member, approve as a team admin, verify membership; let a time-boxed membership expire and verify removal.

**Acceptance Scenarios**:

1. **Given** a user who can see a team but is not a member, **When** they request to join, **Then** a team-membership request (as Member) is created and the team's admins are notified.
2. **Given** a team whose policy allows permanent membership, **When** the requester selects "permanent" and the request is approved, **Then** the membership has no end time.
3. **Given** a team whose policy does not allow permanent membership, **When** a request is made, **Then** only time-boxed durations are offered and accepted.
4. **Given** a time-boxed membership that ends, **When** the user was in the meantime also added to the team by a team admin directly, **Then** the membership is kept.
5. **Given** a team whose membership is controlled by an external directory, **When** a user tries to request membership, **Then** the option is not offered.

---

### User Story 8 - Request access across orgs (Priority: P3)

A user is sent a link to a dashboard that belongs to another org on the same instance. They get the same request page; the request is created in the org that owns the dashboard and is decided by that org's approvers. On approval the user is added to that org with no basic role, plus the access they asked for.

**Why this priority**: Important for large multi-org customers, but a minority case with additional privacy considerations.

**Independent Test**: As a member of org A only, open a link to a dashboard in org B, submit a request, approve it as a folder admin in org B, and verify the user is a member of org B with no basic role and with exactly the requested access; after expiry verify the access and the membership are gone.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled on the instance and in the owning org, **When** a user who is not a member of the owning org opens a link to one of its dashboards, **Then** they see the same minimal request page as in Story 1 and learn nothing about the owning org or the dashboard.
2. **Given** such a request is approved, **When** the grant is applied, **Then** the user becomes a member of the owning org with basic role `None` and receives the requested access only.
3. **Given** the grant ends, **When** the user has received no other access or role in that org in the meantime, **Then** their membership of that org is removed as well.
4. **Given** the instance operator has turned cross-org requests off, **When** a user opens a link into an org they do not belong to, **Then** they see what they see today and no request can be created.
5. **Given** approvers in the owning org, **When** they look at a cross-org request, **Then** it is clearly marked as coming from someone outside the org.

---

### User Story 9 - Operators and admins control and observe the feature (Priority: P3)

Instance operators enable the feature, cap how long any grant can last, and control cross-org requests and which external on-call services the server may contact. Org admins can see every request in their org. Activity is counted and logged so that time-to-access and active grants can be monitored and every change can be traced.

**Why this priority**: Required for a safe rollout and for measuring success, but not for demonstrating the core flow.

**Independent Test**: Disable the feature and verify today's behavior everywhere; enable it, lower the instance maximum duration and verify longer requests are refused; run one request through its lifecycle and verify that counts, timings and log entries exist for each step.

**Acceptance Scenarios**:

1. **Given** the feature is disabled for the instance or for an org, **When** users hit items they cannot access, **Then** they see exactly what they see today and no request-related entry points appear.
2. **Given** an instance maximum grant duration, **When** any policy or request exceeds it, **Then** it is refused.
3. **Given** any request lifecycle event (create, decision, grant applied, grant reverted, policy change), **When** it happens, **Then** it is recorded in the server log and, where audit logging is available, in the audit log, without recording secrets.
4. **Given** an operator monitoring the instance, **When** they look at the published metrics, **Then** they can see requests by kind and outcome, time to decision by channel, the number of active grants, and on-call lookup failures by source.

---

### Edge Cases

- **Target disappears**: the dashboard, folder, data source or team is deleted while a request is pending or a grant is active → pending requests are cancelled and the grant is closed; nothing is left dangling.
- **Target moves**: a dashboard is moved to another folder while a request is pending → the approvers are those of the new home at decision time.
- **Requester disabled or removed** from the instance or org while a request is pending or a grant is active → pending requests are cancelled and active grants are reverted.
- **No eligible approver other than the requester** (for example the requester is the only admin of the home) → the request goes to the org admins; if the requester is also the only org admin, the request cannot be approved and the requester is told why.
- **Second approval never arrives / nobody answers** → a pending request is cancelled automatically after 7 days and the requester is notified.
- **Policy changes while a request is pending** → eligibility of approvers, required approvals and maximum duration are evaluated against the rules in force when each decision is made; a request whose duration now exceeds the maximum cannot be approved.
- **Deny after approve race** → the first decision that completes the outcome wins; later decisions are rejected.
- **Revert fails** (for example a dependency is temporarily unavailable) → the grant stays marked active, the revert is retried until it succeeds, and the failure is logged and counted.
- **Role managed externally**: the user's org role or team membership is controlled by an external identity provider or directory → role elevation and team requests for that user are not offered, because the external source would overwrite them unpredictably.
- **Things created during an elevated window** (service accounts, tokens, permissions the user gave to others or to themselves) are ordinary Grafana objects and are **not** undone when the grant ends. The request page for role elevation tells approvers this.
- **A user elevated to org Admin** is an org admin for the length of the window in every respect, except that they can never decide, extend-approve or otherwise act as approver on their own requests.
- **Extension requested after the grant has ended** → treated as a new, ordinary request.
- **Repeated requests after a denial** → a requester cannot re-submit an identical request for a cool-down period after it was denied.
- **Very long or hostile justification text** (markup, links, mentions) → shown as plain text everywhere it appears; length is limited.
- **Notification destination removed or failing** → the request is still created and approvers are still notified in-app and by email; the failure is logged.
- **On-call source returns a very large or malformed answer, redirects elsewhere, or is slow** → treated as "not on call"; the request follows the human path.
- **User holds higher access already** than what is requested → no request is created.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and creation**

- **FR-001**: The system MUST support three kinds of request: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (org basic role Editor or Admin). Requests for server-wide administration MUST NOT be possible.
- **FR-002**: Any signed-in human user of the instance MUST be able to open a request page and create a request, including users with the `None` basic role and — when cross-org requests are enabled — users who are not members of the org that owns the target. Anonymous visitors MUST NOT be able to.
- **FR-003**: The request page MUST be shown in the places where the user would otherwise get a not-found or permission error for a dashboard, folder or data source, and MUST be reachable from a team's page (join) and from a dashboard's menu (elevation).
- **FR-004**: A request MUST always be for the signed-in user who creates it; it MUST NOT be possible to create a request on behalf of another user.
- **FR-005**: A request MUST capture: kind, target, requested level or role, duration (or "permanent" where allowed), and a justification. The justification MUST be required, limited in length, and treated as plain text wherever it is displayed or sent.
- **FR-006**: The system MUST refuse a request when the requester already holds the requested access or more, when an identical request from the same requester is already pending, when the requested kind is not allowed for the home, or when the duration exceeds the applicable maximum.
- **FR-007**: The system MUST limit how many pending requests one user can have and how quickly they can create requests, and MUST apply a cool-down before an identical request can be re-submitted after a denial, so that approvers cannot be flooded.
- **FR-008**: A requester MUST be able to cancel their own pending request.

**What requesters and approvers can see**

- **FR-009**: Opening a request page or creating a request MUST NOT reveal to the requester anything about the target, its surroundings or its owners that the requester is not already permitted to see. For a target the requester cannot see, the page shows only the kind of item and the reference the requester arrived with.
- **FR-010**: For a requester who is not permitted to know whether a target exists, the request page and the result of submitting MUST be indistinguishable between an existing target and a non-existent one. Requests for non-existent targets MUST NOT notify anyone.
- **FR-011**: The requester MUST see, after submitting, that the request was sent and its current state. The display names of the approvers MUST be shown to the requester only when the requester is already permitted to see the home; approvers' logins, email addresses and notification destinations MUST NOT be shown to the requester.
- **FR-012**: Approvers and org admins MUST see on the request page: the requester's name, login and email, whether the requester is from outside the org, what is requested (kind, target title and location, level or role), duration, justification, the other approvers, where the request was announced, and the timeline. Additional details of the target (for example a data source's connection details or a folder's contents) MUST be shown to an approver only if that approver is already permitted to see them. Stored secrets MUST never be shown.
- **FR-013**: A request MUST be viewable only by its requester, its currently eligible approvers, and org admins of the owning org. Lists ("my requests", "inbox") MUST contain only requests the viewer is entitled to view.
- **FR-014**: The request page MUST show a timeline of every decision with actor, time and channel (in Grafana, Slack, or on-call schedule), and of grant start, extension, end and revoke.

**Routing and approvers**

- **FR-015**: Every request MUST have a home that determines its policy and approvers, and the system itself MUST determine the home from the target: the containing folder for a dashboard; the folder itself for a folder; the data source for a data source; the team for team membership; the org for role elevation. A home supplied by the client (including through the API) MUST be accepted only if it equals the home the system determines, and MUST otherwise cause the request to be refused.
- **FR-016**: For role elevation the system MUST record the dashboard and folder the user was looking at when they asked. That origin MAY select an org-admin-managed elevation rule for that folder (FR-034) but MUST NOT by itself make that folder's admins approvers of the elevation.
- **FR-017**: Approvers MUST be resolved from the home's effective policy. Without a policy, or with an empty approver list, the approvers are the users holding Admin on the home; for the org home, the org admins. Org admins of the owning org MUST always be able to decide any request in their org.
- **FR-018**: The requester MUST never be an approver of their own request: they are not notified as one, are not counted towards required approvals, and cannot approve, deny or auto-approve it through any channel or by virtue of any access they hold or obtain later. If nobody else is eligible, the request is routed to org admins; if still nobody else is eligible it cannot be approved.
- **FR-019**: Nobody MUST be able to approve, or configure automatic approval of, access that they would not be entitled to grant directly. In particular, approval of a change to a user's org role requires org-admin authority or an explicit rule set by org admins.
- **FR-020**: Approver eligibility MUST be checked at the moment of each decision, not only when the request is created.

**Deciding**

- **FR-021**: Eligible approvers MUST be able to approve or deny from the request page and from an *Access requests* inbox in Grafana. Links in emails MUST only open the request page, which requires sign-in; following a link MUST NOT itself record a decision.
- **FR-022**: With one required approval, the first decision settles the request. With two required, the request is approved when two different eligible approvers have approved, and denied as soon as any eligible approver denies.
- **FR-023**: A request that is not pending MUST NOT accept decisions. Concurrent decisions MUST resolve to a single consistent outcome.
- **FR-024**: A pending request MUST be cancelled automatically after 7 days without a final decision, and the requester notified.
- **FR-025**: At approval time the system MUST re-validate the request against current rules (target still exists, kind still allowed, duration within current maximums, requester still active, feature still enabled) and refuse to grant if it no longer conforms.

**Granting and reverting**

- **FR-026**: On approval, the access MUST be granted as ordinary Grafana access — a permission on the resource, a team membership, or a change of org basic role — so that the rest of Grafana treats the user like any other holder of that access. The window starts at approval. The change MUST take effect for the user immediately, without waiting for any cached permissions to refresh.
- **FR-027**: The authority to apply a grant comes from a valid recorded approval, not from the approver's own ability to change permissions; the system MUST therefore apply a grant only for a request it has itself validated (FR-015, FR-018 to FR-025), and only exactly what that request states.
- **FR-028**: Each grant MUST record precisely what it changed and what was there before (prior permission level, whether the user was already a team member, prior org role, whether org membership was added).
- **FR-029**: When the window closes or the grant is revoked, the system MUST undo exactly what the grant changed and nothing else: restore the prior permission level (or remove the permission if there was none), remove a team membership it added, restore the prior org role, and remove an org membership it added.
- **FR-030**: If, at revert time, the thing the grant changed is no longer in the state the grant left it in (someone changed the user's permission, membership or role separately during the window), the system MUST leave that separately-made state as it is and MUST NOT overwrite it with the pre-grant value. Access provided by another still-active grant MUST also be kept.
- **FR-031**: Grants past their end time MUST be reverted within about one minute under normal operation, and promptly after any outage. A failed revert MUST be retried until it succeeds, leave the grant visibly active in the meantime, and be logged and counted.
- **FR-032**: Eligible approvers of the request and org admins MUST be able to revoke an active grant at any time; revocation takes effect immediately.
- **FR-033**: Duration: requesters choose up to the effective policy maximum, which can never exceed the instance maximum (default 8 hours, hard ceiling 24 hours). Only team membership may be permanent, and only when the team's policy allows it. Resource access and role elevation are always time-boxed.

**Role elevation rules**

- **FR-034**: Role elevation MUST be governed by rules that only org admins can manage: the org default policy and, optionally, per-folder elevation rules that state, for elevation requests originating from that folder, who approves, an optional on-call source, and the highest role that may be auto-approved (default Editor). Folder, team and data source admins who are not org admins MUST NOT be able to create or change these rules.
- **FR-035**: Org admins MUST be able to disable role elevation for their org.
- **FR-036**: Role elevation and team-membership requests MUST NOT be offered for users whose org role or team membership is controlled by an external identity source.

**Extension and reminders**

- **FR-037**: Fifteen minutes before a grant ends (or immediately, for grants shorter than that), the requester MUST receive a reminder offering extension.
- **FR-038**: Extension MUST create a new request by the same requester for the same access, linked to the current grant, subject to the same routing, approval and duration rules as any request. When approved while the grant is active, the grant's new end time is the approval time plus the approved duration (never earlier than the current end time, and never more than the instance maximum after the approval).

**Approval policies**

- **FR-039**: A policy can be attached to a folder (applying to its subfolders until one sets its own), a team or a data source; each org has one default policy. A policy defines: approvers (users and/or teams of the same org; empty means the Admins of the home), required approvals (1 by default, or 2), default and maximum duration, allowed request kinds, an optional notification destination, and an optional on-call source.
- **FR-040**: A policy MUST be manageable only by users holding Admin on its home and by org admins; the org default policy and org-wide settings only by org admins. Policies MUST be viewable only by those who can manage them.
- **FR-041**: The system MUST validate policies on save: durations within the instance maximum and default not above maximum; approvers exist in the org; required approvals 1 or 2; the notification destination is one the person saving is permitted to use.
- **FR-042**: The policy editor MUST be available as a tab alongside Permissions on folder, team and data source pages.
- **FR-043**: Secrets stored on a policy (API keys, header values) MUST be stored encrypted, MUST be write-only (never returned or displayed after saving), and MUST have to be re-entered whenever the address they are sent to is changed.

**Notifications**

- **FR-044**: A new request MUST notify every eligible approver other than the requester in-app and by email, and post one message to the policy's notification destination if set. Decisions, expiry, revocation and automatic cancellation MUST notify the requester in-app and by email.
- **FR-045**: Notification content MUST go only to people entitled to view the request, and content posted to a shared channel MUST be limited to what approvers may see under FR-012 without the conditional extra details.
- **FR-046**: Failure to deliver a notification MUST NOT block creating or deciding a request.

**Slack approve / deny**

- **FR-047**: Slack notifications MUST reuse the org's existing alerting contact points for Slack; no separate Slack setup for posting is required.
- **FR-048**: The system MUST act on a Slack button click only after verifying, with a secret shared between Slack and Grafana for that contact point, that the click genuinely originates from Slack, is recent, and has not been processed before. Knowledge of a request identifier, a channel identifier or any other value that is displayed or guessable MUST NOT be sufficient to record a decision. Unverifiable clicks MUST be rejected with no effect.
- **FR-049**: Messages MUST carry Approve / Deny buttons only for contact points where such verification is configured; for all others the message MUST carry a link to the request page instead.
- **FR-050**: The identity of the person who clicked MUST be established from Slack-verified information (a verified click plus the email Slack holds for that Slack user in the workspace tied to the contact point) and matched to exactly one Grafana user in the owning org. That user is then subject to exactly the same eligibility rules as in Grafana (FR-017 to FR-023). If no unique match exists or the user is not eligible, no decision is recorded.
- **FR-051**: Decisions made from Slack MUST be recorded as the matched Grafana user with channel "Slack". After any final decision the Slack message MUST be updated with the outcome and its buttons disabled.

**On-call auto-approval**

- **FR-052**: A policy (or, for role elevation, an elevation rule under FR-034) MAY name an on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU), or a custom endpoint that returns a list of on-call email addresses selected by an admin-supplied path expression.
- **FR-053**: When a request arrives for a home with an on-call source, the system MUST check whether the requester is currently on call; if so the request is approved immediately, regardless of the number of approvals the policy requires, and recorded with "On-call schedule" as the approver. Otherwise, and on any lookup failure, timeout or unusable answer, the request follows the human approval path.
- **FR-054**: The on-call match MUST use an email address for the requester that the requester could not have set or changed by themselves without verification. If no such trustworthy address exists for the requester, the requester MUST NOT be auto-approved.
- **FR-055**: On-call answers MAY be reused for up to 30 seconds per policy (configurable by the operator).
- **FR-056**: Server-made calls to custom on-call endpoints MUST be confined to destinations the instance operator permits. By default the server MUST refuse to call loopback, link-local, private-network and cloud-metadata addresses (including when reached through redirects or name resolution), and operators MUST be able to explicitly allow named internal destinations and to disable custom endpoints entirely. Calls MUST have short time and response-size limits.
- **FR-057**: The policy editor MUST offer "Test source", available only to those who can manage that policy, which runs the same check under the same restrictions as FR-056 and shows the response status and a size-limited response body. It MUST NOT show request headers or stored secrets, and MUST be rate-limited.

**Cross-org requests**

- **FR-058**: When a link points to a resource in another org on the instance, the request MUST be created in the owning org and decided under that org's rules. On approval the requester is added to that org with basic role `None` plus the requested access. Role elevation and team-membership requests MUST NOT be available to non-members of an org.
- **FR-059**: Instance operators MUST be able to turn cross-org requests off; when off, links into another org behave as they do today.

**Administration, rollout and observability**

- **FR-060**: The whole feature MUST be behind a feature toggle and an instance-level enable setting (off by default), with operator settings for maximum grant duration, how often overdue grants are checked, cross-org requests, on-call answer reuse time, and permitted custom on-call destinations. When disabled, Grafana behaves exactly as it does today; already-active grants continue to be reverted at their end time.
- **FR-061**: Org admins MUST have an Access Requests settings page under Administration → Users and access to turn the feature off for their org, disable role elevation, set the org default policy and manage elevation rules.
- **FR-062**: The ability to view requests, decide requests and manage policies MUST be expressed as permissions in Grafana's existing access-control model and given by default to holders of Admin on the corresponding folder, team or data source and to org admins.
- **FR-063**: Every create, decision, grant, revert, revoke and policy change MUST be written to the server log under a dedicated logger name and, where available, to the audit log, identifying actor, request and outcome, and never including secrets.
- **FR-064**: The system MUST publish operational metrics: requests by kind and state, time from creation to decision by channel, number of active grants, on-call lookup errors by source, and failed reverts. Metric labels MUST have a small fixed set of values.
- **FR-065**: All user-facing text MUST be translatable, consistent with the rest of Grafana.

### Key Entities

- **Access request**: one user's ask for one piece of access. Has an owning org, a kind, a target, a requested level or role, a home, a requester, a justification, a requested duration (or permanent), a state (pending, approved, denied, expired, revoked, cancelled), the origin context for elevation, a link to the grant it extends (if any), where it was announced, and timestamps.
- **Decision**: one approve or deny on a request. Has the actor (a user, or the on-call schedule), the channel (in Grafana, Slack, on-call), and the time. A request has zero or more decisions.
- **Grant**: the access actually applied for an approved request. Has the user, org, start and end time (no end for permanent team membership), a state (active, ended, revoked), and an exact record of what was changed and what was there before, used to revert precisely.
- **Approval policy**: the rules for one home (a folder, team, data source, or the org default). Has approvers, required approvals, default and maximum duration, allowed request kinds, an optional notification destination, and an optional on-call source with its (write-only, encrypted) credentials.
- **Elevation rule**: an org-admin-managed rule for role-elevation requests originating from a given folder: approvers, optional on-call source, highest auto-approvable role.
- **Home**: the folder, data source, team or org that owns the access being requested and therefore determines policy and approvers.
- **Org settings for Access Requests**: per-org on/off, role elevation on/off.
- **Instance settings**: operator-level on/off, maximum grant duration, cross-org on/off, overdue-grant check interval, on-call answer reuse time, permitted custom on-call destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on something they cannot open can submit a request in under 30 seconds and at most three interactions beyond typing the justification, without needing to know who owns it.
- **SC-002**: Median time from request to access for on-call responders with a configured on-call source is under 1 minute (design-partner baseline: 23 minutes); auto-approved requests are granted within 10 seconds in 95% of cases.
- **SC-003**: 100% of approved requests are approved either by a person other than the requester or by an on-call schedule named in rules the requester's request did not set; zero requests are approved by their own requester.
- **SC-004**: 99.9% of time-boxed grants are fully reverted within 2 minutes of their end time; 100% are eventually reverted without manual clean-up.
- **SC-005**: In testing, 0 cases where reverting a grant removes or lowers access that was given to the user outside that grant, and 0 cases where it re-instates access an admin removed during the window.
- **SC-006**: In testing, a user without access to an item learns nothing about it (title, location, contents, owners, connection details, existence where not already knowable) from any request page, response, notification or timing difference observable in normal use.
- **SC-007**: In testing, 0 decisions can be recorded through Slack, email links or direct calls without either a signed-in eligible approver or a verified Slack interaction attributable to one.
- **SC-008**: At least 80% of human-decided requests are decided within 1 hour during the approvers' working day in the public preview.
- **SC-009**: Support tickets tagged "how do I get access to X" fall by 50% in the first full quarter after general availability (baseline 3,140 per twelve months).
- **SC-010**: The number of users holding standing org Admin at design partners falls by 30% by the end of Q3 2027.
- **SC-011**: With the feature disabled, no user-visible behavior differs from the release before it.

## Assumptions

### Scope and context

- Source of truth for product intent is the PRD "Access Requests & Just-in-Time Access" rev 5 (2026-11-30), epic IAM-2210. Targets: public preview 13.2, GA 13.4. The feature toggle is named `accessRequests`; the PRD's proposed operator settings (`enabled`, `max_grant_duration` default 8h / ceiling 24h, `sweep_interval` 60s, `allow_cross_org_requests`, `oncall_cache_ttl` 30s), metric names, permission names, interface paths, data layout and component breakdown are inputs for the planning step, not requirements of this specification, and are to be reconciled there with the decisions listed below.
- Out of scope (PRD non-goals): replacing custom roles or the Permissions tabs, Server Admin requests, external identity-governance suites, approval workflows for content changes.
- PRD open questions are resolved for v1 as: no "request the same as a colleague"; no Microsoft Teams buttons; approvers cannot shorten the requested duration (they deny and the requester re-requests); no digest emails.
- Frontend and backend changes ship as separate change sets, per repository rules.
- No project constitution has been ratified (`.specify/memory/constitution.md` is still the blank template), so no constitutional constraints were applied.
- No git branch was created by this step (no `before_specify` hook is configured); `001-access-requests` is the feature directory name.

### Defaults chosen where the PRD was silent

- Requesters and deciders are human users. Automation (runbooks, chatops) may create requests through the programmatic interface, but always for the identity it authenticates as and under the same rules; service accounts cannot decide requests.
- The grant window starts at approval, not at submission.
- Pending requests are cancelled automatically after 7 days.
- On-call auto-approval satisfies a two-approval policy on its own: naming an on-call source is the policy owner's explicit pre-authorisation, and the PRD's incident flow requires no human wait.
- The highest role that an elevation rule auto-approves defaults to Editor; org admins can raise it to Admin.
- When a cross-org grant ends, the org membership the grant added is removed unless the user received other access or a role in that org in the meantime (this follows from "reverts exactly what the grant applied").
- Targets deleted, or requesters disabled, during a request or grant cause cancellation / revert.
- Specific numeric limits for justification length, pending-request caps, creation rate, denial cool-down, Slack click freshness, and on-call call timeout / response size are set during planning using conventional values.
- Things a user creates or grants to others while holding granted access are ordinary Grafana objects and persist after the window (direct consequence of the PRD's "ordinary access" principle). This is a known limitation, surfaced to approvers on elevation requests, and should be covered in documentation.

### Decisions where this specification deliberately departs from the PRD

Each of the following PRD statements, implemented as written, would let a user obtain access or information they are not entitled to. Nobody was available to consult, so the safer behavior is specified and the difference is recorded here for the PRD owners (Identity & Access, Access Control reviewers) to confirm or overrule before planning.

1. **Requester-visible resource summary (PRD §6.2, FR-2)** — The PRD shows any signed-in user, for any UID in any org, the target's title, folder path, description, tags, the titles of dashboards in a folder, a data source's URL, database and user name, the names, logins and emails of its Admins, and the Slack channel name and ID. That turns the request page into a way to read metadata about anything on the instance and to enumerate admins. **Specified instead**: the requester sees only what they are already permitted to see (FR-009 to FR-011); approvers get the descriptive card, with sensitive target details limited to what each approver may already see (FR-012). The "who do I ping?" need is met by confirming the request was routed, and by showing approver display names when the requester can already see the home.
2. **Client-supplied home (PRD FR-5)** — Letting the caller state the home lets a requester choose a home they control, or one with a lenient policy, to decide who approves. **Specified instead**: the system derives the home; a supplied home must match (FR-015).
3. **Role elevation routed to folder admins (PRD FR-4, §4.3)** — Making a folder's admins and folder-level policy the approvers of an org-wide role would let anyone who administers any folder (typically anyone who has created one) approve, or configure automatic approval of, org Editor or Admin. **Specified instead**: elevation is governed by org admins; a per-folder elevation rule, managed only by org admins, keeps the PRD's incident flow (on-call auto-approval for the service's folder) (FR-016, FR-019, FR-034).
4. **Requester recorded as their own approver (PRD §6.4)** — "If the requester is one of the resolved approvers … the request is recorded as approved by them" is an automatic self-approval and contradicts goal G4; with teams as approvers, every member of an approver team would be auto-approved for anything in that home, including Admin. **Specified instead**: the requester is never an approver of their own request (FR-018).
5. **Unsigned Slack actions (PRD §7.1)** — Accepting a button click because it carries the request UID and channel ID means anyone who knows those two values (the requester does; the PRD displays both) can approve a request, and trusting an email address inside such a call lets them name any approver as the actor. **Specified instead**: buttons only where the click can be verified with a shared secret; all other contact points get a link to the request page, so every existing Slack contact point still delivers notifications on day one, but one-click approval requires adding the signing secret (FR-048 to FR-050).
6. **Custom on-call endpoints and "Test source" (PRD §7.2)** — Letting any home admin make the server call an arbitrary URL with arbitrary headers and return the response body gives them a way to read internal services and cloud metadata through the Grafana server. **Specified instead**: destinations are confined to what the operator permits, internal ranges blocked by default with explicit operator allow-listing for in-house rota services, limits on time and size, write-only secrets that must be re-entered if the address changes (FR-043, FR-056, FR-057).
7. **On-call and Slack identity matched on a self-editable email (PRD §7.1, §7.2, FR-12)** — If a user can change their own Grafana email to that of the person on call, they would be auto-approved. **Specified instead**: matching uses only an email the user could not set unverified (FR-054); Slack matching requires a unique match to an eligible approver (FR-050).
8. **"Restores the basic role the user had before" / "removes the managed permission it created" (PRD FR-9)** — Taken literally this would re-grant a role an admin removed during the window, or strip a permanent lower-level permission the user held before a temporary higher one. **Specified instead**: revert only what is still the grant's own change, restore the prior level, and keep separately-made changes and other active grants (FR-028 to FR-030).
9. **Notification destination chosen by home admins (PRD §6.3)** — Any home admin could otherwise post into any Slack channel configured in the org's alerting. **Specified instead**: only destinations the policy manager may already use (FR-041).

### Dependencies

- Grafana's existing access control (resource permissions, teams, org roles), folders, data sources, alerting contact points for Slack, email and in-app notification delivery, secrets encryption, and (on Enterprise) audit logging.
- Slack interactivity for one-click decisions requires the customer's Slack app to be configured to send interactions to Grafana and to share its signing secret with the contact point.
- Grafana IRM, PagerDuty and Opsgenie schedule lookups depend on those services' availability and on credentials supplied by the policy owner.
- Reliable on-call and Slack matching depends on users having verified or identity-provider-managed email addresses.
