# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests-jit`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the 'Access Requests & Just-in-Time Access' PRD (rev 5, IAM-2210): a one-click way for any signed-in user to request time-boxed access to dashboards, folders, data sources, teams, or an elevated organisation role; routed to the people who own that access; decidable in Grafana, by email, or from Slack; with automatic approval for on-call responders; every grant ending on its own."

## Overview

Today, a user who opens a link to something they cannot see gets "not found" or a bare permission error and must find an owner by hand. During incidents this costs responders a median of 23 minutes, and teams respond by handing out broad standing access that is never cleaned up.

Access Requests lets a user ask, from the page they landed on, for exactly the access they need. The request goes to the people who own that access, who decide in Grafana, from an email, or from Slack. Approved access is applied as ordinary access for a limited window and then removed automatically. For on-call responders, approval is automatic.

Goals (from the PRD): ask in one click; owners decide; time-boxed by default; four eyes; answer where you are; on-call access in under a minute.

Out of scope: Grafana Server Admin requests; external identity-governance suites; approval workflows for content changes (dashboard edits, alert rule changes); replacing custom roles or the Permissions tabs.

## Clarifications

### Session 2026-12-24

No stakeholder was available. The following decisions were made by the specification author. Where a decision departs from or tightens the PRD, the reason is given so it can be reviewed. Items marked **[PRD deviation]** change PRD text.

- PRD open question 1 (copy a colleague's access): not in v1.
- PRD open question 2 (Microsoft Teams buttons): not in this feature. Slack is the only chat channel.
- PRD open question 3 (approver shortens duration): not in v1. Approvers approve or deny what was requested.
- PRD open question 4 (digest emails): not in v1. Approvers get one notification per request.
- **[PRD deviation] Self-approval.** The PRD says a requester who is also a resolved approver is "recorded as approved by them". That contradicts the four-eyes goal. The requester is never an approver of their own request, and nothing is recorded as approved by them. See FR-014.
- **[PRD deviation] Slack without a signing secret.** The PRD accepts button clicks from contact points with no signing secret when the request UID and channel ID match. Both values are non-secret, so anyone able to send a web request could approve any request. Slack decisions are accepted only when Slack's signature is verified. See FR-026.
- **[PRD deviation] Org-wide role elevation routing.** The PRD routes role elevation to the owners of whichever folder the user says they were viewing. That lets the admin of any folder, including one the requester controls, approve an organisation-wide Editor or Admin role. See FR-017 to FR-019.
- **[PRD deviation] Preview disclosure.** The PRD shows data source URL, database and user name, dashboard titles in a folder, owner emails, and notification destinations to any signed-in user before they have access. Detailed fields are limited to approvers. See FR-009 and FR-010.
- **[PRD deviation] Leaving an org.** For a cross-org grant, the end of the grant also removes the org membership the grant created. The PRD's revert list omits this, which would leave standing access behind.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link and get in when approved (Priority: P1)

Ines, an org Viewer, is sent a link to a dashboard she cannot open. Instead of "not found" she sees a request page. It shows what she was sent (kind, title, folder) and who owns it. She picks a level (View, Edit or Admin), a duration (defaulting to the policy's default) and a short justification, and submits. The page then shows who was asked. When the request is approved, the dashboard opens on its own. When the window closes, her access is removed.

**Why this priority**: This is the core loop. Without it nothing else has value. It covers dashboards, folders and data sources, and is a complete MVP with the default approvers (the Admins of the home, falling back to org admins).

**Independent Test**: With a user who lacks access to a dashboard and a folder admin who owns it, the user requests Edit for 2 hours, the folder admin approves in Grafana, the user can edit, and after 2 hours the user can no longer edit.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to a dashboard, **When** they open its link, **Then** they see the request page rather than a not-found or permission error.
2. **Given** the request page, **When** they submit a level, duration within the policy maximum, and justification, **Then** a pending request is created and the page shows the approvers who were asked.
3. **Given** a pending request, **When** an approver approves, **Then** the requester has the requested access, and the requester's open request page navigates to the resource.
4. **Given** an approved grant, **When** its end time passes, **Then** the access added by the grant is removed and the request shows *Expired*.
5. **Given** a user who already has the requested level or higher, **When** they try to request it, **Then** the request is refused with an explanation and the resource opens.
6. **Given** a resource UID that does not exist, **When** the link is opened, **Then** the user sees "not found" and no request can be created.
7. **Given** a request the approver denies, **When** the denial is recorded, **Then** the requester is notified and gains nothing.

---

### User Story 2 - Approvers decide where they are (Priority: P1)

Approvers are notified in-app and by email for every new request and can decide from the request page, the *Access requests* inbox, an email link that opens the request page, or buttons in a Slack message posted through the policy's existing contact point. The same card is shown to requester and approver. The timeline lists every decision with its channel.

**Why this priority**: Time-to-decision is the product's main benefit. A requester-only experience does not remove the wait.

**Independent Test**: Create a request on a folder with a Slack contact point configured with a signing secret. Approve from Slack as a folder admin and confirm the grant, the updated Slack message, and the requester's email and in-app notification.

**Acceptance Scenarios**:

1. **Given** a new request, **When** it is created, **Then** each resolved approver is notified in-app and by email, and one message is posted to the policy's contact point if one is set.
2. **Given** a Slack message with Approve and Deny buttons, **When** a verified approver clicks Approve, **Then** the decision is recorded as that Grafana user with channel Slack, the message updates to show who approved and for how long, and the requester is notified by email and in-app.
3. **Given** an email notification, **When** the approver follows the link, **Then** the request page opens and requires sign-in before any decision can be made.
4. **Given** a policy that requires one approval, **When** two approvers decide at nearly the same moment, **Then** the first decision wins and the second sees that the request is already decided.
5. **Given** a policy that requires two approvals, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved.
6. **Given** a policy that requires two approvals, **When** any approver denies, **Then** the request is denied immediately.
7. **Given** a Slack click whose signature cannot be verified, whose Slack user does not map to a resolved approver of that request, or that maps to the requester, **Then** no decision is recorded.

---

### User Story 3 - On-call responders are approved automatically (Priority: P1)

Kemal is on call for Payments and has only Viewer. From a dashboard's menu he chooses **Request elevation**, picks Editor for 2 hours, and submits. The Payments folder's policy names an on-call source, he is on the current schedule, and the request is approved in seconds. At the end of the window his role reverts.

**Why this priority**: This delivers the incident goal (on-call access in under a minute) and is the top ask of two design partners.

**Independent Test**: Configure a policy with a custom on-call source that returns Kemal's email. Kemal requests access for that home and is approved without human action. Remove him from the source, repeat, and the request goes to human approvers.

**Acceptance Scenarios**:

1. **Given** a policy with an on-call source and a requester who is currently on call, **When** they request an access kind and level the policy allows for auto-approval, **Then** the request is approved immediately and recorded with "On-call schedule" as the approver.
2. **Given** a requester who is not on call, **When** they request access, **Then** the request follows the normal approval path.
3. **Given** an on-call source that is unreachable, slow or returns an invalid response, **When** a request arrives, **Then** it falls back to human approval without delay beyond a bounded wait, and the failure is counted.
4. **Given** an admin editing a policy, **When** they press **Test source**, **Then** they see the status and a response body so they can write the path that selects on-call emails.
5. **Given** supported sources (Grafana IRM, PagerDuty, Opsgenie in US or EU regions, a custom HTTP(S) endpoint), **When** a requester is on call in any of them, **Then** the lookup recognises them.
6. **Given** a user removed from the on-call source, **When** up to the configured cache duration has passed, **Then** auto-approval stops.

---

### User Story 4 - Policy owners control how their home is approved (Priority: P2)

Folder admins, team admins and data source admins configure an approval policy from a new tab next to *Permissions*: approvers (users and/or teams), one or two required approvals, maximum and default duration, allowed request kinds, a contact point to notify, and an optional on-call source. Org admins can set the org default policy, turn the feature off for their org, and disable role elevation.

**Why this priority**: Defaults work without policies (User Stories 1 and 2), but design partners need two-approver production folders and Slack routing.

**Independent Test**: Set two required approvals and a custom approver list on a folder. Verify routing, subfolder inheritance, and that someone without Admin on the folder cannot edit it.

**Acceptance Scenarios**:

1. **Given** a folder without a policy, **When** a request arrives, **Then** approvers are the users holding Admin on the folder.
2. **Given** a subfolder without its own policy, **When** a request arrives, **Then** the nearest ancestor folder's policy applies until a subfolder sets its own.
3. **Given** no policy anywhere on the chain, **When** a request arrives, **Then** the org default policy applies, and if none, org admins decide.
4. **Given** a user without Admin on the home and who is not an org admin, **When** they try to change its policy, **Then** it is refused.
5. **Given** a policy with maximum duration longer than the instance ceiling, **When** it is saved, **Then** it is rejected or capped, and the editor shows the effective limit.
6. **Given** a saved policy, **When** it is read back, **Then** stored secrets (API keys, header values) are never shown.

---

### User Story 5 - Join a team (Priority: P2)

Ravi asks to join a team from the team's page, as a Member, permanently or for a time window as the team's policy allows. The team's admins are asked.

**Independent Test**: Request membership of a team with a policy allowing 4 hours maximum, approve it, confirm membership, and confirm it is removed at the end.

**Acceptance Scenarios**:

1. **Given** a team policy that allows membership requests, **When** Ravi requests Member, **Then** team admins are asked.
2. **Given** a team policy that allows permanent membership, **When** Ravi requests it and it is approved, **Then** the membership has no end time.
3. **Given** a team policy that does not allow permanent membership, **When** Ravi requests no end time, **Then** the request is refused.
4. **Given** a team policy that does not allow this request kind, **Then** no request can be created for that team.

---

### User Story 6 - Expiry, reminders, extension and early revoke (Priority: P2)

Fifteen minutes before a grant ends the requester is reminded and can choose **Extend**, which opens a new request linked to the current grant and goes through approval. If approved, the existing grant's end time moves. Approvers and org admins can end any grant early from the request page. When a grant ends it reverts exactly what it applied, and the request becomes *Expired* or *Revoked*.

**Independent Test**: Approve a 1-hour grant, request an extension, approve it, and confirm the end time moves. Revoke another grant early and confirm access is removed at once and other access the user holds is untouched.

**Acceptance Scenarios**:

1. **Given** an active grant 15 minutes from its end, **When** the time is reached, **Then** the requester receives a reminder with an Extend action.
2. **Given** an extension request, **When** it is approved before the grant ends, **Then** the grant's end time moves and no second grant is created.
3. **Given** an extension that is approved after the original grant has ended, **Then** a new grant begins from approval time; the ended grant is not revived.
4. **Given** an active grant, **When** an approver revokes it, **Then** the access is removed immediately and the request is *Revoked*.
5. **Given** a user who was separately given the same access by someone else during the window, **When** the grant ends, **Then** that separate access is kept.
6. **Given** a basic-role elevation, **When** it ends and the role was not changed by anyone else in the meantime, **Then** the user's role returns to what it was before the first elevation.
7. **Given** a role that an admin deliberately changed during the window, **When** the grant ends, **Then** the admin's change is kept and the system does not overwrite it.

---

### User Story 7 - Request access across orgs (Priority: P3)

When a link points to a resource in another org on the same instance, the user sees the request page for the org that owns the resource. On approval they are added to that org with basic role `None` plus the requested access, and removed from the org again when the grant ends (unless they were otherwise given access to that org in the meantime). Instance operators can turn this off.

**Independent Test**: With cross-org requests enabled, a user who is a member of org A requests a dashboard in org B. Approval makes them a member of org B with the requested access. Expiry removes both. With the setting off, creation is refused.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled and the link identifies the owning org, **When** a non-member opens it, **Then** they see the request page for that org.
2. **Given** approval, **Then** the requester is a member of that org with basic role `None` and the requested access.
3. **Given** the grant ends, **Then** the access and the membership the grant created are removed.
4. **Given** the operator setting is off, **Then** the user sees not-found and cannot request.

---

### Edge Cases

- **Requester is a resolved approver or the only approver**: they are excluded and never asked. Approvers fall back to the remaining Admins of the home, then org admins other than the requester. If nobody else can decide, the request stays pending, is visible in the org admins' inbox, and the requester is told.
- **Two approvals needed but fewer than two eligible approvers exist** after excluding the requester: fall back as above and warn policy editors on save. The same person never counts twice, even if they appear directly and via a team.
- **Duplicate and flood**: one pending request per requester, target and kind; per-user rate limit on creating requests and on previews.
- **Pending too long**: a request not decided within 24 hours is closed as *Expired*, so that approval does not start a grant long after the need passed. This is an assumption.
- **Requester cancels** a pending request: it becomes *Cancelled*.
- **Contact point deleted, not Slack, or message posting fails**: in-app and email notifications still go out, and the policy editor shows a warning.
- **Approver loses approver status while the request is pending**: authority is checked at decision time.
- **Overlapping grants** for the same user and target (including repeated role elevations): ending one never removes access still justified by another. A role elevation never records an already-elevated role as the "previous" role.
- **User deactivated, deleted, or removed from the org during a grant**: the grant ends and its remaining effects are cleaned up.
- **Admin removes the granted permission manually** during the window: the end of the grant completes without error.
- **Externally synchronised teams**: if the team's membership is controlled by an external sync, a request to join is refused with an explanation rather than being silently overwritten.
- **Resource moved to a different folder while pending**: approvers are re-resolved at decision time. The request card shows the current location.
- **Resource without a folder** (top level): the org is its home.
- **Feature off** for the instance or the org, or role elevation disabled: no request page appears; users see today's behaviour.
- **Request for access above the requester's reason** (e.g. Admin): allowed, subject to policy; the card shows the level prominently.
- **Server is down or sweeping is late at the end time**: access must still end; late revocations are retried until verified and failures are surfaced to operators.
- **Time spent waiting**: the grant window starts when approved, not when requested.
- **Special characters or mentions in justification** (such as @channel in Slack, markup in email): shown as plain text everywhere.

## Requirements *(mandatory)*

### Functional Requirements

**Requesting**

- **FR-001**: The system MUST support three request kinds: *resource access* (dashboard or folder at View, Edit or Admin; data source at Query, Edit or Admin), *team membership* (Member), and *role elevation* (organisation basic role Editor or Admin).
- **FR-002**: The system MUST show a request page, in place of a not-found or permission error, for any dashboard, folder or data source link the user cannot open, and the user MUST NOT need any access to the resource to open it.
- **FR-003**: A request MUST be created only by a signed-in user, for themselves. Requesting for someone else is not possible.
- **FR-004**: A request MUST include a level or role, a duration, and a justification. Justification length MUST be limited, and all user-supplied text MUST be displayed as plain text in the app, email and Slack.
- **FR-005**: The system MUST refuse a request if the user already has the level requested or higher, or if a pending request for the same target and kind already exists.
- **FR-006**: The system MUST limit how often a user can create requests and previews.
- **FR-007**: Requests MUST be creatable through a programmatic interface used by runbooks and chatops as well as through the UI, both using the same fields, including an explicit home.
- **FR-008**: A request MUST be refused if the feature is disabled for the instance or org, if the requested kind is not allowed by the home's policy, or if role elevation is disabled for the org.

**The request card**

- **FR-009**: Before submission, the request card shown to a requester without access MUST show only: the kind, title and folder path of the target, a plain-language description, and the names and logins of the people who own it and are asked. It MUST NOT show data source connection details, dashboards inside a folder, email addresses the viewer could not already see, or the names of channels or contact points.
- **FR-010**: Once a request exists, approvers and org admins MUST see the full resource summary captured at submission: kind, title, folder path, description and tags; for folders, the number and titles of dashboards directly inside; for data sources, type, URL, database and user name (never passwords or secrets); the current Admin holders; and who is being asked and where. This summary MUST be built by the server and never from client-supplied values.
- **FR-011**: Requester and approvers MUST see the same card plus a timeline listing each decision with its channel.
- **FR-012**: Only the requester, the resolved approvers, and org admins MUST be able to view a request.

**Routing**

- **FR-013**: Each request MUST have a home that decides who is asked. For resource access: the containing folder (for a folder, itself; for a data source, itself; for a top-level resource, the org). For team membership: the team.
- **FR-014**: The system MUST resolve approvers from the home's approval policy; when none, the users holding Admin on the home (for the org home, org admins). Org admins MUST be able to decide any request in their org. The requester MUST NOT be an approver of their own request and MUST NOT be recorded as having approved it; every grant MUST be approved by someone other than the requester or by an on-call rule.
- **FR-015**: When a request is created through the programmatic interface, the supplied home MUST be validated against the home the system derives from the target. A request whose home does not match MUST be refused, so that a requester cannot route their own request to approvers or an on-call source they chose.
- **FR-016**: Approval authority and policy-management rights MUST come from standing access only. Access held solely through an active access request grant MUST NOT let someone approve others' requests, revoke grants, or change policies. This is the one deliberate departure from "granted access behaves like any other access".
- **FR-017**: For role elevation, the request MUST record the dashboard the user was viewing (the home is that dashboard's folder) so that the owners of the affected service are asked; elevation requested from anywhere else has the org as its home. The dashboard MUST exist and the requester MUST be able to view it.
- **FR-018**: Because a role elevation is organisation-wide, elevation to Admin MUST always require approval from an org admin. Elevation to Editor MAY be decided by the home's approvers only if the org has delegated that to folder owners; otherwise an org admin decides.
- **FR-019**: Auto-approval by on-call rule MUST never grant org-wide Admin, and MAY grant org-wide Editor only if the org has delegated it.

**Deciding**

- **FR-020**: Approvers MUST be able to decide in the app (request page or *Access requests* inbox), from an email link that opens the request page after sign-in, or from Slack buttons. An email link MUST NOT carry a decision by itself.
- **FR-021**: The system MUST check at decision time that the decider is a resolved approver (or an org admin) of that request and is not the requester.
- **FR-022**: With one required approval the first decision wins. With two, the request is approved when a second, different approver approves, and denied as soon as anyone denies. Concurrent decisions MUST NOT produce duplicate grants or conflicting outcomes.
- **FR-023**: A decision on a request that is no longer pending MUST be refused with an explanation.
- **FR-024**: Requesters MUST be able to cancel their own pending requests.
- **FR-025**: A pending request MUST expire if undecided after 24 hours.

**Slack**

- **FR-026**: Slack decisions MUST be accepted only if Slack's signature on the click is verified against a signing secret, and the click is recent (replayed clicks are refused). Contact points that have no signing secret MUST NOT show Approve or Deny buttons. Their messages link to the request page instead. Contact points gain an optional signing secret field.
- **FR-027**: A Slack click MUST be matched to a Grafana user by email, using the email in the click where Slack supplies it and otherwise looking it up with the contact point's credentials. Only verified emails may be used. A click that does not map to exactly one Grafana user MUST be refused.
- **FR-028**: Messages MUST be updated to show the outcome and who decided.

**Applying and reverting**

- **FR-029**: On approval the system MUST apply the grant as ordinary Grafana access (a permission on the resource, a team membership, or an org basic role change), starting at approval. The new access MUST take effect on the requester's next action and not after a cache delay. For cross-org requests the requester is also added to the org with basic role `None`.
- **FR-030**: When a grant ends, by expiry or revoke, the system MUST revert exactly what it applied and nothing else: remove the permission it created, remove the team membership it added, restore the basic role the user had before the first active elevation, and remove an org membership it created. Access given separately during the window MUST be kept, including a basic role that someone else changed deliberately.
- **FR-031**: Overlapping grants for the same user MUST NOT cause one grant's end to remove another's access, nor cause an elevated role to be saved as the "previous" role.
- **FR-032**: Access MUST end at the grant's end time, within the configured sweep interval. Reverts that fail MUST be retried until they succeed and surfaced to operators, and a grant MUST NOT be marked ended until the revert is verified.
- **FR-033**: Duration MUST NOT exceed the policy maximum, which MUST NOT exceed the instance ceiling (default 8 hours, hard limit 24 hours). Only team membership may be permanent, and only if the team's policy allows it.
- **FR-034**: Extension MUST create a new request linked to the grant that goes through approval; if approved while the grant is active it moves the grant's end time, and the extended duration MUST also respect the policy maximum.
- **FR-035**: Requesters MUST be reminded 15 minutes before a grant ends, with an Extend action.
- **FR-036**: Approvers and org admins MUST be able to end any active grant early.
- **FR-037**: When the user is deactivated, deleted or removed from the org, their grants MUST end and be cleaned up.

**Policies**

- **FR-038**: A policy MAY be attached to a folder (inherited by subfolders until one sets its own), a team, or a data source. The org has one default policy. Policy fields: approvers (users and/or teams, empty means Admins of the home), required approvals (1 or 2), maximum and default duration, allowed request kinds, contact point, and optional on-call source.
- **FR-039**: Only holders of standing Admin on the home, and org admins, MUST be able to create or change its policy. The default duration MUST NOT exceed the maximum.
- **FR-040**: Policy editors MUST only be able to choose contact points they are permitted to use for notification routing. The editor MUST warn when a policy cannot be satisfied (for example, two approvals required but fewer than two eligible approvers).
- **FR-041**: Secrets stored on a policy (API keys, header values) MUST be stored encrypted and MUST NOT be returned on reads; they are replaced or cleared, not displayed.
- **FR-042**: Org admins MUST be able to turn the feature off for their org, disable role elevation, set the org default policy, and delegate Editor elevation approval to folder owners.

**On-call**

- **FR-043**: When the home's policy names an on-call source, the system MUST check whether the requester is currently on call and, if so and the request is eligible under FR-019, approve immediately, recording "On-call schedule" as the approver.
- **FR-044**: Supported sources MUST be Grafana IRM, PagerDuty, Opsgenie (US or EU), and a custom HTTP(S) endpoint with optional headers whose JSON response yields on-call emails through a configured path.
- **FR-045**: The requester MUST be matched by an email that the user cannot freely change themselves. A user who edits their profile email to match someone on call MUST NOT be auto-approved.
- **FR-046**: Results MUST be cached per policy for a short, configurable period (default 30 seconds). Lookups MUST time out quickly, and any failure MUST fall back to human approval, never to approval.
- **FR-047**: Outbound calls to custom endpoints MUST be restricted from reaching internal or non-public addresses, unless an operator allows it, and a **Test source** action MUST be available to policy managers. It MUST apply the same restrictions and MUST NOT reveal anything beyond what the endpoint returned.

**Notifications**

- **FR-048**: New requests MUST notify every resolved approver in-app and by email, and post one message to the policy's contact point if set. Decisions MUST notify the requester in-app and by email, and update the Slack message.

**Cross-org**

- **FR-049**: A cross-org request MUST be created in the org that owns the resource, only when the link identifies that org, and only if the instance setting allows it. Approvers are resolved in the owning org.

**Settings, observability and audit**

- **FR-050**: Instance operators MUST be able to enable the feature (off by default), set the maximum grant duration ceiling, the sweep interval, whether cross-org requests are allowed, and the on-call cache duration.
- **FR-051**: The system MUST expose metrics for request counts by kind and state, time to decision by channel, active grants, and on-call lookup errors by source.
- **FR-052**: Every request creation, decision, apply, revert, and policy change MUST be written to the server log and, where audit logging is available, to the audit log, naming the actor and channel.

**Permissions**

- **FR-053**: Requests and policies MUST be governed by dedicated permissions: reading requests, deciding requests, and writing policies, scoped per folder, team and data source, and held by the matching Admin levels.

### Key Entities

- **Access request**: one user's ask for one kind of access to one target, with level or role, duration, justification, home, state (pending, approved, denied, expired, revoked, cancelled), a summary of the target captured at submission, and where approvers were notified.
- **Decision**: one approve or deny on a request, by a user or the on-call rule, with the channel (web, email, Slack, on-call) and time.
- **Access grant**: the access in effect from an approved request. It records what was changed (permission, team membership, org membership, the previous basic role), the start and end time, and state (active, ended, revoked).
- **Approval policy**: the rules for a home (approvers, required approvals, durations, allowed kinds, contact point, on-call source).
- **Home**: the folder, team, data source or org whose owners decide a request.
- **On-call source**: the external schedule that says who is on call.
- **Resource summary**: the stored description of the target shown on the request card.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with no access can go from opening a link to a submitted request in under 1 minute, with no prior knowledge of who owns the resource.
- **SC-002**: The median time from request to access for on-call responders is under 1 minute, and at least 95% of eligible on-call requests are approved within 10 seconds.
- **SC-003**: 100% of grants end on their own. Access is gone within one sweep interval (default 60 seconds) of its end time, and no grant remains active more than 5 minutes after its end under normal operation.
- **SC-004**: In 100% of tested cases a request is decided by someone other than its requester, or by an on-call rule. No test or audit finds a self-approved request.
- **SC-005**: When a grant ends, 100% of access held for any other reason is unchanged.
- **SC-006**: An approver can decide a request from Slack in under 30 seconds after seeing the message, and the requester sees the outcome within 1 minute.
- **SC-007**: Support tickets of the type "how do I get access to X" drop by 50% in the first quarter after general availability.
- **SC-008**: Standing org Admin counts at design partners drop by 30% by the end of Q3 2027.
- **SC-009**: No user without approver status or org admin rights can read target details beyond those in FR-009, and no unauthenticated or unverified call can record a decision, in security testing.
- **SC-010**: At least 90% of approvers surveyed at design partners say the card told them what was being requested without asking the requester.

## Assumptions

- Requesters are interactive users. Service accounts and anonymous users cannot make requests in v1.
- A link to another org identifies the owning org. A UID that exists in several orgs is resolved only within the org identified by the link or the user's current org.
- Existence and title of a resource are intentionally revealed on the request page, because the user was given the link. Nothing more is revealed without approver status (FR-009).
- The grant window starts at approval. Pending requests expire after 24 hours. Both are author decisions, not in the PRD.
- Joining a team can bring all permissions the team holds. For v1 the card shows the team's name, description, member count and admins, but not an inventory of what the team can access.
- Folder owners approve Editor elevation only where the org has delegated it. By default, org-wide role elevation is decided by org admins. This is stricter than the PRD for safety and is a setting the org can relax for Editor only.
- Slack interactive buttons depend on the Grafana Slack app's interactivity URL being configured. Where it is not, or where no signing secret is set, notifications still arrive with a link.
- Email is the identity key for on-call and Slack matching and must be a verified email. Where an instance has no verified emails, on-call auto-approval and Slack decisions are unavailable.
- The feature is off by default and ships behind a feature toggle, in public preview and then general availability, and on Grafana Cloud from 2027-03-15.
- Enterprise audit logging is available where that edition is in use. Open-source editions rely on the server log.
- Instance settings (enable, ceiling, sweep interval, cross-org, cache duration) are as in the PRD's configuration table. The ceiling cannot exceed 24 hours.
- Existing roles, custom roles and Permissions tabs keep working unchanged.
