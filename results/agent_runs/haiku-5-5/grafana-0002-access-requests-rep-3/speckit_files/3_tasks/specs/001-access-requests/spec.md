# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests` (spec directory name; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Source**: Product requirements document "Access Requests & Just-in-Time Access" (rev 5, last updated 2026-11-30), feature toggle `accessRequests`

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD)" (the PRD is reproduced in full in the originating request)

## Context

Today a user who opens a dashboard, folder or data source they cannot see gets "Dashboard not found" or a bare permission error, and then has to find out by hand who can grant access. During incidents this costs a median of 23 minutes, mostly spent waiting in chat for an admin. Teams respond by granting standing access "just in case", and that access is rarely removed; at one design partner, 61% of org Admins had not used an admin-only feature in 90 days.

Access Requests lets any signed-in user ask for exactly the access they need from the page where they hit the wall, routes the request to the people who already own that access, lets them decide from Grafana, email or Slack, and ends every grant automatically when its time window closes. Users who are on call for a service get that access immediately, without waiting for a person.

## Scope

**In scope for this feature (public preview, then general availability):**

- Requesting access to dashboards, folders and data sources at the levels the product defines, requesting membership of a team, and requesting an elevated organization role (Editor or Admin).
- A request page that is reachable wherever a user would otherwise see a "not found" or permission error.
- Routing each request to the owners of the target, with org admins as the fallback.
- Approval policies that owners of a folder, team, data source or organization manage.
- Deciding requests in Grafana, from the notification email, or from Slack.
- Automatic grants with an end time, and automatic reversal when they end or are revoked early.
- Extension of an existing grant, and early revocation by approvers.
- Automatic approval for users who are on call for the target's service, using a configured on-call source.
- Requests that cross organizations on the same instance.
- Organization admin controls for the feature.

**Out of scope:**

- Requests for Grafana Server Admin or any instance-level administration.
- Replacing or changing custom RBAC roles or the existing Permissions tabs. Access Requests uses them as they are.
- Integration with external identity-governance suites (for example SailPoint or Saviynt).
- Approval workflows for content changes such as dashboard edits or alert rule changes.
- Copying another user's access ("request the same as a colleague").
- Microsoft Teams approval buttons.
- Approvers shortening the duration a requester asked for.
- Digest notifications that batch approvals for approvers with many pending requests.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from the page that blocked me (Priority: P1)

A signed-in user who opens a link to a dashboard, folder or data source they cannot open lands on a request page for that item instead of a "not found" or permission error. The page describes what the link points to, lets the user choose a level of access and a duration, and asks for a short justification. After submitting, the user sees who has been asked and through which channels.

**Why this priority**: This is the core one-click entry point (goal G1) and the reason the feature exists. Without it nothing else can be used.

**Independent Test**: As a Viewer who is not an admin on a dashboard, open its link, confirm the request page appears with the dashboard summary, submit a request for Edit for one hour with a justification, and confirm the page shows the approvers and channels notified.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to a dashboard, **When** they open the dashboard's link, **Then** they see the request page with a summary of the dashboard (title, folder path, description, tags, current Admin holders) instead of a not-found or permission error.
2. **Given** the request page, **When** the user chooses a level, a duration no longer than the policy maximum and a justification, and submits, **Then** a pending request is created and the page lists each resolved approver and the channel where they were notified.
3. **Given** a user already holds the access they would be requesting, **When** they open the request page, **Then** they are told they already have that access and no request is created.
4. **Given** a user who has a pending request for the same item at the same level, **When** they try to submit another, **Then** the existing pending request is shown instead and no duplicate is created.
5. **Given** a link to a dashboard, folder or data source that does not exist, **When** a user opens it, **Then** they see a plain not-found message that does not reveal anything about the item.

---

### User Story 2 - Owners decide the request in Grafana or by email (Priority: P1)

The people who own the access (folder admins, team admins, data source admins, or org admins as the fallback) are notified in-app and by email when a request arrives. They open the request, see the same card the requester saw plus the request timeline, and approve or deny. The requester is notified of the outcome. The requester can never be the one who decides their own request.

**Why this priority**: Routing to owners (goal G2) and four-eyes decisions (goal G4) are what make the grant safe to give. Together with User Story 1 this is the minimum viable product.

**Independent Test**: Create a folder with one folder admin and a requester who is not an admin. Submit a request from the requester. Confirm the folder admin, and no one else, receives the notification, and that approving it grants access that is visible on the requester's next page load.

**Acceptance Scenarios**:

1. **Given** a folder with a folder admin and a requester who is not an admin, **When** the requester submits a request on a dashboard in that folder, **Then** the folder admin is notified in-app and by email and no other user is notified.
2. **Given** an approver who opens the notification email, **When** they follow the link, **Then** the request page opens and the decision is made there after they sign in.
3. **Given** a request that needs one approval, **When** the first approver approves it, **Then** the request is approved, the grant is applied, and the requester is notified by email and in-app.
4. **Given** a request that needs one approval, **When** an approver denies it, **Then** the request is denied, no grant is applied, and the requester is notified.
5. **Given** a request that needs two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved. **When** any approver denies at any point before approval, **Then** it is denied.
6. **Given** a requester who is also a resolved approver for their own request, **When** the request is created, **Then** that person is not notified and cannot approve it; the request goes to the remaining approvers, or to the org admins other than the requester.
7. **Given** an approved or denied request, **When** anyone tries to decide it again, **Then** the decision is refused and the existing outcome is shown.

---

### User Story 3 - Access is granted for a window and removed automatically (Priority: P1)

When a request is approved, the requester gets exactly the access that was requested, with an end time. When the window closes, or an approver ends it early, Grafana removes exactly what it granted and nothing else. Access the user was given separately during the window is kept. Nobody has to clean up.

**Why this priority**: Time-boxing (goal G3) is the main reason standing access can be removed. A grant that does not end is worse than no feature.

**Independent Test**: Approve a one-hour Editor request for a dashboard. Confirm Editor access works during the window, then confirm that after the window it is gone while an Admin permission an admin added separately during the window remains.

**Acceptance Scenarios**:

1. **Given** an approved request for Editor on a dashboard for two hours, **When** the requester opens that dashboard during the window, **Then** they can edit it exactly as a permanent Editor could.
2. **Given** an active grant, **When** its end time passes, **Then** the requested access is removed within 60 seconds and the request state becomes *Expired*.
3. **Given** an active grant and a separate permission given to the same user on the same item during the window, **When** the grant ends, **Then** the separate permission is kept.
4. **Given** a requester whose basic role was Viewer before an approved elevation to Editor, **When** the grant ends, **Then** their role returns to Viewer.
5. **Given** an approved request with a duration above the policy maximum or above the instance maximum, **When** it is submitted, **Then** the duration is capped to the lower of the two and the cap is shown on the request.
6. **Given** a grant applied in the window and then ended early by an approver, **When** the revocation is saved, **Then** the access is removed within 60 seconds and the request state becomes *Revoked*.
7. **Given** an approved grant, **When** the requester makes their next request on the item, **Then** the change is already visible to them, with no delay.

---

### User Story 4 - Approve requests from Slack (Priority: P2)

Approvers receive the request card in the Slack channel configured on the approval policy, with **Approve** and **Deny** buttons. Clicking a button records the decision as the approver's Grafana account and updates the Slack message to show who decided and when. Slack contact points that exist today work without any change.

**Why this priority**: Answering from where you are (goal G5) saves minutes during reviews, but Grafana-side decisions already deliver the core value.

**Independent Test**: Configure a policy with an existing Slack contact point that has no signing secret. Submit a request, click **Approve** in Slack as an approver whose Slack email matches their Grafana account, and confirm the Grafana request is approved and the Slack message shows the approver.

**Acceptance Scenarios**:

1. **Given** a policy whose contact point is a Slack contact point, **When** a request is submitted, **Then** one message with **Approve** and **Deny** buttons is posted to that channel.
2. **Given** a Slack contact point with a signing secret, **When** a button click arrives with a valid signature, **Then** it is processed; **When** the signature is missing or invalid, **Then** it is rejected and nothing changes.
3. **Given** a Slack contact point without a signing secret, **When** a button click arrives for a request whose identifier and channel match the message Grafana posted, **Then** it is processed only if the Slack user maps to a Grafana user who is a resolved approver for that request.
4. **Given** a Slack click from a user who cannot be matched to a Grafana user by email, **When** it arrives, **Then** nothing changes and the user sees a message that they cannot decide this request.
5. **Given** an approval made in Slack, **When** it is saved, **Then** the Slack message updates to "Approved by <name> · <time since request>" and the requester is notified.

---

### User Story 5 - On-call responders are approved immediately (Priority: P2)

A policy can name an on-call source. When someone requests access to an item covered by that policy, Grafana checks whether they are on call right now. If they are, the request is approved immediately and recorded as approved by the on-call schedule, so an incident responder gets access within a minute with no human in the loop.

**Why this priority**: It removes the incident wait (goal G6), which design partners measured at 23 minutes, but it depends on configuring on-call sources, so it follows the core approval flow.

**Independent Test**: Configure a folder policy whose on-call source reports the requester as on call. Submit a request for Editor for two hours and confirm it is approved within one minute, is recorded as approved by the on-call schedule, and that the grant ends at the end of the window.

**Acceptance Scenarios**:

1. **Given** a policy with an on-call source that reports the requester as on call, **When** they request access under that policy, **Then** the request is approved immediately and recorded with "On-call schedule" as the decider.
2. **Given** the same policy, **When** the requester is not on call, **Then** the request goes to the normal approvers.
3. **Given** the on-call source cannot be reached or returns an error, **When** a request arrives, **Then** the request goes to the normal approvers, the failure is recorded, and the requester is not auto-approved.
4. **Given** the on-call answer was checked in the last 30 seconds for that policy, **When** another request arrives, **Then** the earlier answer is used rather than calling the source again.
5. **Given** an administrator with a new on-call source configuration, **When** they run the source test, **Then** they see the response status and body from the source, and no stored secret is displayed back to them.
6. **Given** an on-call source configured with a custom endpoint, **When** a request arrives, **Then** the on-call emails are taken from the configured location in the response, and the auto-approval applies only if the requester's email is in that list.

---

### User Story 6 - Owners manage the approval policy for their item (Priority: P2)

Folder admins, team admins and data source admins each get a policy tab beside Permissions. They can set who approves, how many approvals are needed, the default and maximum durations, which request kinds are allowed, the Slack contact point to notify, and an optional on-call source. A folder's policy applies to its subfolders unless a subfolder sets its own. Anything without a policy falls back to the item's admins, and then to org admins.

**Why this priority**: Owner-controlled routing (goal G2) is what distinguishes this from funneling everything to org admins, but the default routing already works without a policy.

**Independent Test**: As a folder admin, set a policy requiring two approvals on a folder, create a subfolder with no policy, submit a request in the subfolder, and confirm two different approvers are needed.

**Acceptance Scenarios**:

1. **Given** a folder admin, **When** they open the policy tab and save a policy, **Then** the policy applies to requests for that folder and its subfolders that have no policy of their own.
2. **Given** a subfolder with its own policy, **When** a request arrives under it, **Then** the subfolder's policy is used, not the parent's.
3. **Given** a user who is not an admin of the item and not an org admin, **When** they try to save a policy, **Then** the save is refused.
4. **Given** a policy whose maximum duration is above the instance maximum, **When** it is saved, **Then** the saved maximum is capped to the instance maximum.
5. **Given** a policy that disallows a request kind, **When** someone requests that kind for that item, **Then** the request is refused with a message that explains it is not allowed there.
6. **Given** no policy on an item, **When** a request arrives, **Then** the item's Admins are the approvers; for a request whose home is the organization, the org admins are the approvers.

---

### User Story 7 - Ask to join a team (Priority: P3)

A user can request membership of a team from the team's page. The team's policy decides whether membership is permanent or time-boxed. Team admins are asked. Approval adds the user to the team, and a time-boxed membership is removed when it ends.

**Why this priority**: Useful for onboarding and for time-boxed project work, but the same grant machinery as User Story 3 is reused.

**Independent Test**: On a team whose policy allows time-boxed membership for up to four hours, request membership for two hours, approve it, confirm membership, then confirm it is removed when the window ends.

**Acceptance Scenarios**:

1. **Given** a team whose policy allows permanent membership, **When** a user requests membership with no end, **Then** approval adds them and the membership does not end.
2. **Given** a team whose policy allows only time-boxed membership, **When** a user asks for permanent membership, **Then** the request is refused or capped to the time-boxed maximum.
3. **Given** an approved time-boxed membership, **When** the window ends, **Then** the user is removed from the team but any membership they were given separately is kept.

---

### User Story 8 - Extend or end a grant early (Priority: P3)

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button. Extend opens a new request for the same access, which goes through approval again. An approved extension moves the current grant's end time. Approvers and org admins can end any active grant early from the request page.

**Why this priority**: Improves the incident experience and the end of grants, but a user can always ask again after expiry.

**Independent Test**: Let a one-hour grant run to 45 minutes, confirm the reminder arrives, click **Extend**, approve it, and confirm the end time moves and the reminder is not sent again.

**Acceptance Scenarios**:

1. **Given** an active grant that ends in 15 minutes, **When** the reminder time is reached, **Then** the requester is notified with an **Extend** action, once.
2. **Given** a requester who presses **Extend**, **When** the new request is approved, **Then** the existing grant's end time is moved to the new end time and no second grant is created.
3. **Given** an extension request that is denied, **When** the original window ends, **Then** the original grant ends as normal.
4. **Given** an approver viewing an active grant, **When** they choose to end it, **Then** the grant is reverted and the request moves to *Revoked*.

---

### User Story 9 - Request access in another organization (Priority: P3)

When a link points to a dashboard, folder or data source in another organization on the same instance, the request page is shown for the owning organization. If approved, the requester is added to that organization with the basic role None plus the requested access. Instance operators can turn cross-organization requests off.

**Why this priority**: Important for multi-org instances, but most value comes from single-org requests first.

**Independent Test**: As a user who is not a member of organization B, open a dashboard link into organization B, submit a request, approve it, and confirm membership with role None and the requested access. Confirm that after expiry the membership is removed.

**Acceptance Scenarios**:

1. **Given** a link to a dashboard in another organization, **When** the user opens it, **Then** the request page for that organization is shown and the request is created there.
2. **Given** an approved cross-organization request, **When** it takes effect, **Then** the user is a member of that organization with the basic role None plus the requested access.
3. **Given** the grant ends, **When** the reversal runs, **Then** the requested access is removed and, because the user was not a member before, the membership is removed.
4. **Given** the instance setting that disables cross-organization requests, **When** a user opens a link into another organization, **Then** they see the normal not-found or permission error.

---

### User Story 10 - Organization admins control the feature (Priority: P3)

Org admins can, for their organization, turn Access Requests off, disable role elevation while keeping resource and team requests, and set the organization's default approval policy. Org admins can also decide or revoke any request in their org and can see every request.

**Why this priority**: Gives each org control and is needed before wider rollout, but the default settings are safe without it.

**Independent Test**: As an org admin, disable role elevation, then confirm an elevation request is refused and a folder access request still works. Turn the feature off and confirm the request page shows the normal error.

**Acceptance Scenarios**:

1. **Given** an org admin who turns Access Requests off for their org, **When** any user opens a link in that org, **Then** they see the normal not-found or permission error and cannot create requests there.
2. **Given** role elevation is disabled for an org, **When** a user asks for Editor or Admin role, **Then** the request is refused and resource requests still work.
3. **Given** an org admin, **When** they set the org default policy, **Then** items without their own policy use it.
4. **Given** a user who is not an org admin, **When** they try to change org-wide settings, **Then** the change is refused.

---

### Edge Cases

- **Requester is the only eligible approver**: the request is routed to org admins other than the requester; if none exists, it stays pending and is shown as having no eligible approver. The requester is never auto-approved except by on-call (User Story 5).
- **Two approvals required, same approver approves twice**: the second click is ignored; one person counts once.
- **Approvers decide while a grant is being applied**: the decision is recorded once; a retry does not create a second grant.
- **Target deleted, moved or renamed during a pending request**: the request is cancelled with a clear reason; an active grant on a moved item stays with the item's identity, and the request page shows the new location.
- **Target deleted during an active grant**: the grant ends at its end time or when the target is gone, whichever is first, and what was applied is removed.
- **Grant reversal fails** (for example, the user was removed from the org meanwhile): the grant is marked ended with the reason; the attempt is retried within the sweep, and the failure is logged.
- **Requester's role changed during the window** (for example, promoted by someone else): on reversal, the requester keeps whichever is higher of the role they hold at that moment and the role they had before the grant. A role the requester was given separately is never lowered.
- **Duplicate Slack clicks**: repeated clicks on a decided request change nothing.
- **Slack message deleted or channel renamed**: decisions can still be made in Grafana and by email; the Slack buttons show that the request is no longer open.
- **On-call source returns emails in an unexpected shape**: treated as "not on call" and recorded as an error.
- **Request left pending**: a pending request that receives no decision within 7 days is cancelled and the requester is told.
- **Clock and sweep timing**: a grant is removed within 60 seconds of its end time, even if Grafana restarted during the window.
- **Request made by a user whose account is disabled**: the request is refused.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: The system MUST support three kinds of request: access to a dashboard or folder at View, Edit or Admin; access to a data source at Query, Edit or Admin; and membership of a team at Member. It MUST also support elevation of the organization role to Editor or Admin.
- **FR-002**: The system MUST show a request page for every existing dashboard, folder and data source wherever a user would otherwise see a not-found or permission error. A user MUST NOT need any access to the item to open its request page.
- **FR-003**: The request page MUST show a summary of the item (kind, title, folder path, description, tags), for folders the number and titles of dashboards directly inside, for data sources the type, URL, database and user name from its settings, the current Admin holders with name, login and email, and the approvers resolved for the request with the channels they will be notified through.
- **FR-004**: A request MUST NOT be created for an item that the requester already holds at or above the requested level; the page MUST say so.
- **FR-005**: A user MUST NOT be able to create a second pending request for the same item and level; the existing pending request MUST be shown instead.
- **FR-006**: A requester MUST be able to cancel their own pending request.
- **FR-007**: Requests MUST be creatable programmatically, with the home that routes them passed explicitly, so that runbooks and chat tools can request access the same way the UI does.

**Routing and approvers**

- **FR-008**: Every request MUST have a home that decides who is asked: for resource access, the folder that contains the item (for a folder, the folder itself; for a data source, the data source); for team membership, the team; for elevation, the folder of the dashboard the user was viewing when they asked, or the organization if they asked from anywhere else in Grafana.
- **FR-009**: Approvers MUST be resolved from the home's approval policy. Without a policy they are the users holding Admin on the home, and for the organization home, the org admins.
- **FR-010**: Org admins MUST be able to decide and revoke any request in their organization, whatever the policy says.
- **FR-011**: The requester MUST be excluded from the approvers of their own request. If no other approver remains, the request is routed to org admins other than the requester; if none exists, the request stays pending and is shown as having no eligible approver.

**Deciding**

- **FR-012**: Approvers MUST be able to decide in Grafana from the request page or the access requests inbox, from the notification email (which opens the request page after sign-in), or from Slack.
- **FR-013**: When a policy requires one approval, the first approve decision wins. When it requires two, the request is approved only when two different approvers approve; any denial before that denies the request.
- **FR-014**: A decision MUST be recorded with who made it and through which channel (web, email, Slack, or on-call schedule).
- **FR-015**: A decided request MUST NOT be decided again; repeated decisions are refused and show the existing outcome.
- **FR-016**: Only a person who is a resolved approver, or an org admin, may decide a request. The decision itself, not the approver's own permissions on the item, is what authorizes the grant.

**Granting and reverting**

- **FR-017**: On approval, the grant MUST give the requester the same access they would have as a permanent holder of that access for the length of the window: a permission on the item, a team membership, or a change of their basic role. Nothing else in Grafana may behave differently for the grant.
- **FR-018**: Access given by a grant, and access removed by a reversal, MUST take effect on the requester's next request rather than after a delay.
- **FR-019**: When a grant ends or is revoked, Grafana MUST revert exactly what the grant applied: remove the permission it created, remove the team membership it added, and restore the basic role the requester had before. Access the requester was given separately during the window MUST be kept.
- **FR-020**: Grants MUST end on their own. Expired grants MUST be reverted within 60 seconds of their end time.
- **FR-021**: Duration MUST be at least 15 minutes and no more than the lower of the policy maximum and the instance maximum (default 8 hours, hard ceiling 24 hours). A requested duration above the cap MUST be capped and shown as capped.
- **FR-022**: Team membership MAY be permanent only if the team's policy allows it.
- **FR-023**: An approved extension MUST move the existing grant's end time rather than create a second grant. A requester MUST be reminded 15 minutes before a grant ends, once, with an action to extend.
- **FR-024**: Approvers and org admins MUST be able to end any active grant early, which reverts it and moves the request to Revoked.
- **FR-025**: When a grant ends normally, the request MUST move to Expired; when ended early, to Revoked.

**On-call auto-approval**

- **FR-026**: A policy MAY name an on-call source. When a request arrives under that policy, Grafana MUST check whether the requester is on call right now. If so, the request MUST be approved immediately and recorded with "On-call schedule" as the decider.
- **FR-027**: If the on-call check fails or cannot be completed, the request MUST go to the normal approvers and the failure MUST be recorded. Auto-approval MUST NOT happen on failure.
- **FR-028**: On-call answers MAY be reused for up to 30 seconds per policy.
- **FR-029**: Administrators MUST be able to test an on-call source and see the response status and body. Stored secrets MUST NOT be shown again after they are saved.
- **FR-030**: Credentials stored for on-call sources and Slack contact points MUST be stored encrypted and MUST NOT be returned in full to any user after saving.
- **FR-031**: Custom on-call endpoints MUST be subject to the same outbound network restrictions that apply to other server-side calls Grafana makes on behalf of administrators, MUST have a timeout, and MUST NOT accept responses larger than a fixed limit.

**Approval policies**

- **FR-032**: A policy MAY be attached to a folder (inherited by subfolders until a subfolder sets its own), a team, or a data source. Each organization has one default policy.
- **FR-033**: A policy MUST contain: approvers (users and/or teams; empty means the item's Admins), required approvals (1 or 2), default and maximum duration, allowed request kinds, an optional Slack contact point, and an optional on-call source.
- **FR-034**: Policies MUST be managed by Admins of the item (folder admins, team admins, data source admins) and by org admins. Other users MUST be refused.
- **FR-035**: A policy's maximum duration MUST NOT exceed the instance maximum, and a request kind not allowed by the policy MUST be refused for that item.

**Notifications**

- **FR-036**: Every new request MUST notify every resolved approver, except the requester, in-app and by email, and post one message to the policy's Slack contact point if one is set.
- **FR-037**: Every decision MUST notify the requester by email and in-app and update the Slack message if one was posted.
- **FR-038**: The system MUST NOT send digest notifications in this feature; each request and decision is notified when it happens.

**Slack**

- **FR-039**: Slack notifications MUST use the organization's existing alerting contact points. Contact points that use a bot token or an incoming-webhook URL MUST both be able to post approve and deny buttons.
- **FR-040**: Contact points MUST accept an optional signing secret. When one is set, every button click MUST have a valid Slack signature or it is rejected.
- **FR-041**: Contact points without a signing secret MUST keep working. A click on such a contact point MUST be accepted only when the request identifier and channel match the message Grafana posted AND the clicking Slack user maps to a Grafana user who is a resolved approver for that request.
- **FR-042**: A Slack user MUST be matched to a Grafana user by email address. The email MUST be taken from the click payload where Slack includes it; otherwise it MUST be looked up through the contact point's bot credentials.
- **FR-043**: A decision made in Slack MUST be recorded as that Grafana user with channel Slack.

**Cross-organization**

- **FR-044**: A request for an item in another organization on the same instance MUST be created in the organization that owns the item.
- **FR-045**: On approval of a cross-organization request, the requester MUST be added to that organization with basic role None plus the requested access. If the requester was not a member before, the membership MUST be removed when the grant ends.
- **FR-046**: Instance operators MUST be able to turn cross-organization requests off, in which case the normal not-found or permission error is shown.

**Organization controls**

- **FR-047**: Org admins MUST be able to turn Access Requests off for their organization, disable role elevation while keeping other kinds, and set the organization default policy.
- **FR-048**: Org admins MUST be able to see every request in their organization. Requesters, approvers and org admins MUST be able to see a request's card and timeline; no one else may.

**Availability and rollout**

- **FR-049**: The feature MUST be off unless the instance enables it. When it is off, no request page, request interface or request API response is shown, and the existing not-found and permission errors are unchanged.
- **FR-050**: Access Requests MUST NOT be available for Grafana Server Admin or any instance-level administration.

**Auditing and observability**

- **FR-051**: Every request creation, decision, grant, reversal, policy change and on-call decision MUST be recorded in the request timeline and in the server log.
- **FR-052**: On Grafana Enterprise, these same events MUST also be written to the audit log.
- **FR-053**: Operators MUST be able to see counts of requests by kind and outcome, the time from request to decision by channel, the number of active grants, and failures of on-call lookups by source.

**Input validation and safety**

- **FR-054**: All request input (justification, target identifiers, duration, level, role, home) MUST be validated on the server; the feature MUST NOT trust values the browser or a Slack payload provides.
- **FR-055**: Justification text MUST be shown to approvers as plain text and MUST NOT be rendered as markup.

### Key Entities *(include if feature involves data)*

- **Access Request**: One ask for access. Records who asked, what item and level or role, the home that routes it, the requested duration, the justification, a summary of the item taken at submission time, where approvers were notified, and its state (pending, approved, denied, expired, revoked or cancelled).
- **Decision**: One approve or deny recorded against a request, with the decider (a Grafana user, or none for the on-call schedule), the channel used, and when.
- **Grant**: The time-boxed access applied for an approved request. Records what was changed so it can be reverted exactly, when it starts and ends, and whether it is active, ended or revoked.
- **Approval Policy**: The rules for one home (a folder, a team, a data source, or the organization default): approvers, required approvals, durations, allowed kinds, Slack contact point and on-call source.
- **On-call Source**: How Grafana asks whether a person is on call now: the Grafana on-call (IRM) schedules, PagerDuty, Opsgenie, or a custom endpoint. Holds the credentials needed for that source, stored encrypted.
- **Home**: The folder, team, data source or organization that decides who is asked for a given request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For on-call responders whose request is covered by an on-call source, the median time from submitting the request to having the access is under 1 minute.
- **SC-002**: Every existing dashboard, folder and data source link that would otherwise show a not-found or permission error, for a user who has no access to it, leads to a request page in one step, in 100% of tested cases.
- **SC-003**: 100% of expired or revoked grants are reverted within 60 seconds of their end time or revocation, including after a server restart during the window.
- **SC-004**: No request is approved or denied by the person who asked for it, except through the on-call schedule, in 100% of audited requests.
- **SC-005**: At design partners, the number of standing organization Admin accounts falls by 30% by the end of Q3 2027.
- **SC-006**: In the first quarter after general availability, support tickets asking "how do I get access" fall by 50% compared with the twelve months before.
- **SC-007**: Approve or deny clicks made in Slack are reflected in Grafana and in the Slack message within 5 seconds, in 95% of cases.
- **SC-008**: Every Slack contact point that works today can post approve and deny messages without any reconfiguration.
- **SC-009**: A request to elevate access to a folder or data source is delivered to every resolved approver, except the requester, in-app at the moment it is submitted, in 100% of tested cases.
- **SC-010**: Users who request access see the approvers and channels notified, and approvers can state what is being requested from the request card alone, in usability sessions with at least 8 participants, without asking the requester anything.

## Assumptions

The PRD leaves the following open or ambiguous. Each decision below is the one this specification uses; each should be confirmed by the product owner before public preview.

- **Four eyes versus the on-call exception.** The PRD's goal G4 says every request is decided by someone other than the requester, but the on-call rule (FR-026) approves a request for a requester who is on call. The specification treats on-call auto-approval as the only exception, recorded as decided by the on-call schedule. It also replaces the PRD's "recorded as approved by the requester" when the requester is the sole approver (PRD §6.4): the request goes to other approvers or org admins instead (FR-011).
- **Open question 1 (copy access from a colleague)**: Out of scope for v1, following the PRD's "leaning no".
- **Open question 2 (Microsoft Teams buttons)**: Out of scope for v1; Slack is the only chat channel. Teams is planned for a later release (the PRD allows 13.5).
- **Open question 3 (approvers shortening duration)**: Out of scope for v1. Approvers approve or deny the requested duration as capped by the policy; they can end the grant early.
- **Open question 4 (digest emails)**: No digests in v1 (FR-038). Each event is notified when it happens. A digest default can be decided in a later release.
- **Email decisions require sign-in**: An email link opens the request page; the decision is made after the approver signs in, not by a one-click link in the email.
- **Pending requests lapse**: A pending request with no decision after 7 days is cancelled and the requester is told. The PRD does not define this.
- **Minimum duration is 15 minutes**: Needed so that the 15-minute extension reminder is meaningful.
- **One pending request per person, item and level**: Prevents notification spam (FR-005).
- **Pre-existing access is respected**: A request for access the user already has is refused rather than granted again (FR-004).
- **Existence of a missing item**: A link to an item that does not exist shows a plain not-found message, which matches current Grafana behaviour and reveals nothing more than today.
- **Cross-organization membership removal**: If the requester was not an org member before a cross-org grant, the grant removes the membership on reversal, so only the grant's effect is undone (FR-045).
- **Legacy Slack contact points**: A click without signature verification is accepted only if the clicking user is a resolved approver for that request (FR-041). This is the main protection for the over 3,000 existing Slack contact points and is a deliberate security trade-off the security reviewers should confirm.
- **On-call lookups are cached for 30 seconds per policy**, as the PRD sets; a cache hit can be up to 30 seconds old.
- **Notification channels already exist**: Email and in-app notifications, and Slack contact points, are reused and need no new delivery channel.
- **On-call sources are configured by admins**: Only policy admins and org admins can configure or test them; the test shows the response body to those admins only.
- **Feature enablement timeline**: Public preview is 13.2 (2027-02-10), general availability 13.4 (2027-05-12), Grafana Cloud from 2027-03-15. The feature is off by default on self-managed instances until enabled by the operator.
- **Role elevation home**: Elevation requested from the dashboard view uses that dashboard's folder as the home (FR-008), as the PRD describes; org-level approvers are the fallback.
- **Dependencies**: Existing folder, team, data source and organization administration; existing alerting contact points; the Grafana on-call (IRM) schedules service; PagerDuty and Opsgenie REST APIs; existing Grafana email delivery; existing Enterprise audit logging.
