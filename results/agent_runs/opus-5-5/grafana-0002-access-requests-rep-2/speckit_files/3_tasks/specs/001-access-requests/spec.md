# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests & Just-in-Time Access' (feature toggle `accessRequests`, epic IAM-2210, rev 5, 2026-11-30): one-click requests for dashboard/folder/data source access, team membership and org role elevation; routing to the owners of the access; decisions in Grafana, by email or from Slack; time-boxed grants that revert automatically; on-call auto-approval."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource from a link and get a time-boxed grant (Priority: P1)

Ines, an org Viewer, opens a link to a dashboard she cannot see. Instead of "Dashboard not found" she sees a request page: a card naming what the link points to, a level picker (View / Edit / Admin), a duration that defaults to the policy's default, and a justification field. She submits. The card then shows who was asked. An owner of the folder approves the request in Grafana. Ines gets the access, and the dashboard opens without her doing anything. When the window closes, the access is removed on its own.

**Why this priority**: This is the core loop: request, route, decide, grant, revert. It covers G1, G2, G3 and G4. Every other story builds on it, and on its own it addresses the "how do I get access to X" support load.

**Independent Test**: Use one org with a folder admin and a Viewer. Send the Viewer a link to a dashboard they cannot read. Submit a request, approve it as the folder admin in Grafana, and check that the dashboard is readable right away. Move time past the end of the window and check that it is no longer readable.

**Acceptance Scenarios**:

1. **Given** a signed-in user who has no access to a dashboard, **When** they open the dashboard's link, **Then** they see the request page for that dashboard instead of a not-found or permission error.
2. **Given** the request page, **When** the user picks a level and a duration no longer than the policy maximum, enters a justification and submits, **Then** a pending request is created. The page lists the approvers who were asked and the channels used to reach them.
3. **Given** a pending request, **When** a resolved approver (not the requester) approves it in Grafana, **Then** the requester gets exactly the requested level on that resource. The access works on the requester's next page load, and the requester is notified in-app and by email.
4. **Given** a requester still on the request page, **When** the request is approved, **Then** the page navigates to the resource without a manual reload.
5. **Given** an active grant, **When** its end time passes, **Then** the access the grant added is removed within one sweep interval. The request shows *Expired*, and any access given to the user separately during the window is kept.
6. **Given** a pending request, **When** an approver denies it, **Then** no access is granted and the requester is notified of the denial.
7. **Given** a requester who also appears among the resolved approvers, **When** they submit a request, **Then** they are not counted as an approver. Their own approval cannot satisfy the request, and it goes to the other approvers (see FR-019).

---

### User Story 2 - Owners control routing with approval policies (Priority: P2)

Folder admins, team admins and data source admins attach an approval policy to what they own. The policy sets who approves, whether one or two approvals are needed, the maximum and default durations, which request kinds are allowed, and which Slack contact point to notify. Folder policies are inherited by subfolders until a subfolder sets its own. When no policy exists, the Admins of the home approve. Org admins set the org default policy, can always decide any request in their org, and can turn the feature or role elevation off for their org.

**Why this priority**: G2 depends on requests reaching the owners, not every org admin. Without policies, the only approvers are Admins of the home, which works but cannot be tuned.

**Independent Test**: Put a policy on a folder that names a team as approvers, requires two approvals and allows at most 4h. Request access to a dashboard in a subfolder. Check that the team members are notified, that durations over 4h are rejected, and that the request is approved only after two different team members approve.

**Acceptance Scenarios**:

1. **Given** a folder with a policy and a subfolder without one, **When** a user requests access to a dashboard in the subfolder, **Then** the parent folder's policy decides who approves it.
2. **Given** a home with no policy at any level, **When** a request is created, **Then** the approvers are the users who hold Admin on the home. For the org home, the approvers are the org admins.
3. **Given** a policy that requires two approvals, **When** one approver approves, **Then** the request stays pending. **When** a second, different approver approves, **Then** it is approved. **When** any approver denies at any point while it is pending, **Then** it is denied at once.
4. **Given** a user who holds Admin on a folder, **When** they open the folder's settings, **Then** an approval-policy tab appears next to *Permissions* and they can edit every policy field except those reserved for org admins (FR-028).
5. **Given** a user who does not hold Admin on the home and is not an org admin, **When** they try to view or change its policy, **Then** they are refused.
6. **Given** a policy whose allowed kinds exclude the requested kind, **When** a user tries to create that kind of request against that home, **Then** they are refused with a message that says why.

---

### User Story 3 - Temporary org role elevation during an incident (Priority: P3)

Kemal, an org Viewer, needs Editor for two hours to silence a rule and re-route a contact point. From the **⋯** menu of the dashboard he is looking at, he chooses **Request elevation**, picks *Editor* and *2 hours*, and submits. The folder that contains the dashboard is the request's home. When the window ends, his basic role goes back to Viewer.

**Why this priority**: Standing org Admin/Editor is the largest source of excess privilege that design partners reported. Time-boxed elevation is what lets them remove it.

**Independent Test**: As a Viewer, request Editor elevation from a dashboard. Approve it as an eligible approver. Check that the user can do Editor-only actions, then check that the basic role is back to Viewer after expiry.

**Acceptance Scenarios**:

1. **Given** a Viewer on a dashboard inside folder F, **When** they request Editor elevation from that dashboard, **Then** the request's home is folder F and F's policy decides who approves it.
2. **Given** a user requesting elevation from a page that is not a dashboard, **When** they submit, **Then** the request's home is the org.
3. **Given** an elevation request to org Admin, **When** an approver whose own basic role is lower than Admin tries to approve, **Then** their approval does not count, and they are not listed or notified as an approver of that request (FR-020).
4. **Given** an approved elevation from Viewer to Editor, **When** the grant ends, **Then** the user's basic role is set back to Viewer. If someone else changed the user's basic role during the window, that change is kept (FR-034).
5. **Given** an org admin has turned off role elevation for the org, **When** a user opens the elevation option, **Then** it is unavailable, and requests created another way are refused.

---

### User Story 4 - On-call auto-approval (Priority: P4)

A policy names an on-call source: Grafana IRM, PagerDuty, Opsgenie or a custom endpoint. When a request arrives for that home and the requester is on call right now, it is approved at once and recorded with "On-call schedule" as the approver.

**Why this priority**: This delivers G6, cutting on-call time-to-access from a median of 23 minutes to under one minute. It depends on Stories 1–3.

**Independent Test**: Set up a policy with a stub on-call source that lists the requester as on call. Submit a request and check that it is approved within seconds, with the decision attributed to the on-call schedule. Remove the requester from the stub's list, wait past the cache lifetime, submit again and check that the request waits for a human.

**Acceptance Scenarios**:

1. **Given** a home whose policy has an on-call source, and a requester who is currently on call according to that source, **When** the requester submits a request the policy allows for auto-approval, **Then** it is approved within 10 seconds and the timeline shows "On-call schedule" as the approver.
2. **Given** an on-call source that is unreachable, times out or returns something that cannot be parsed, **When** a request arrives, **Then** it is not auto-approved and goes to the human approvers as usual, and the lookup failure is counted and logged.
3. **Given** the policy editor, **When** an org admin uses **Test source**, **Then** they see the call's status, whether the configured path selected a list of emails, and the parsed response (subject to FR-047), so they can write the path against real data.
4. **Given** a requester whose email address they can change themselves, and which is not verified or managed by the identity provider, **When** they submit a request, **Then** on-call auto-approval is not applied (FR-045).

---

### User Story 5 - Decide from Slack and email (Priority: P5)

The Payments folder's policy points at an existing Slack contact point. Jonas sees the request in `#payments-access` with **Approve** / **Deny** buttons, clicks **Approve**, and the message updates to "Approved by Jonas Berg · 4h". Approvers also get an email whose link opens the request page.

**Why this priority**: This is G5. It shortens time-to-decision, but the core flow already works without it through in-app decisions.

**Independent Test**: Configure a Slack contact point with a signing secret on a policy. Submit a request and check that one message is posted. Simulate a signed button click from a Slack user whose email matches an approver, and check that the request is approved and attributed to that approver with channel "slack". Then send an unsigned or tampered click and check that it is rejected.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message is posted to that contact point, and each resolved approver also gets an in-app notification and an email.
2. **Given** a Slack message for a request, on a contact point that can verify Slack's signature, **When** a resolved approver clicks **Approve**, **Then** the decision is recorded as that Grafana user with channel "slack", and the Slack message is updated to show the outcome, who decided and the duration.
3. **Given** a button click that has no valid Slack signature, has an expired timestamp, or comes from a Slack user who maps to no Grafana approver or to more than one, **When** it arrives, **Then** no decision is recorded and the clicker is told to decide in Grafana.
4. **Given** a Slack contact point without a way to verify Slack's signature, **When** a request notification is posted, **Then** the message has an **Open in Grafana** link and no decision buttons (FR-040).
5. **Given** an approver who opens the link in a notification email, **When** they are not signed in, **Then** they must sign in before they see the request or can decide it. Email links never record a decision on their own.

---

### User Story 6 - Join a team (Priority: P6)

Ravi requests Member of the `sre-platform` team from the team's page. The team's admins, or the approvers named in the team's policy, are asked. Membership is time-boxed, or permanent if the team's policy allows it.

**Why this priority**: This is useful and comes up often, but it is less urgent than resource access and elevation.

**Independent Test**: Request membership of a team, approve as team admin, and check that the user is a member. With a time-boxed grant, check that membership is removed after expiry. With a permanent grant, check that it stays.

**Acceptance Scenarios**:

1. **Given** a team with no policy, **When** a user requests membership, **Then** the team's admins are the approvers.
2. **Given** a team policy that allows permanent membership, **When** the requester picks "permanent" and the request is approved, **Then** no end time is set and the membership is never reverted automatically.
3. **Given** a user who was already a team member before the grant, **When** a time-boxed membership grant for them ends, **Then** their membership is left in place.

---

### User Story 7 - Expiry reminder, extension and early revoke (Priority: P7)

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button. Extend opens a new request for the same access, linked to the grant, and it goes through approval again. If the extension is approved, the existing grant's end time moves. Approvers and org admins can end any grant early, and requesters can give up their own grant or cancel a pending request.

**Why this priority**: This rounds out the lifecycle. Without it, users re-request by hand and grants still end, so the core value is not lost.

**Independent Test**: Create a grant that ends in 20 minutes and check that the reminder arrives 15 minutes before the end. Extend it, approve, and check that the end time moved. Revoke it as an approver and check that access is removed at once and the request shows *Revoked*.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** 15 minutes remain, **Then** the requester gets one reminder in-app and by email, with an Extend action.
2. **Given** an extension request, **When** it is approved, **Then** the existing grant's end time is set to the approval time plus the approved duration, which cannot exceed the policy maximum. No second grant is created.
3. **Given** an active grant, **When** a resolved approver or an org admin revokes it, **Then** what the grant applied is reverted within seconds, the request shows *Revoked*, and the requester is notified.
4. **Given** a pending request, **When** its requester cancels it, **Then** it moves to *Cancelled* and approvers can no longer decide it.

---

### User Story 8 - Request access across orgs (Priority: P8)

Ines opens a link to a dashboard in another org on the same instance, where she is not a member. She sees the request page for the org that owns the dashboard. If the request is approved, she is added to that org with basic role `None` plus the requested access.

**Why this priority**: This is Northwind Freight's primary ask (12 orgs), but it applies only to multi-org instances.

**Independent Test**: Use a user who belongs only to org A. Open a link to a dashboard in org B, request access, and approve as an org B approver. Check that the user is in org B with role `None` and can read the dashboard. After expiry, check that the membership and the access are gone.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled on the instance, **When** a non-member opens a link to a resource in another org, **Then** the request page for the owning org is shown and the request is created in that org.
2. **Given** an approved cross-org grant, **When** it ends, **Then** the requester's membership of that org is removed if the grant created it and nothing else has been given to them in that org since. Otherwise the membership stays and only the grant's own access is removed.
3. **Given** the instance operator has turned cross-org requests off, **When** a non-member opens such a link, **Then** they get today's not-found behaviour and no request page.

---

### Edge Cases

- **Feature or org switched off while grants are active**: active grants are still reverted on schedule. Turning the feature off never leaves granted access in place for good (FR-036). Pending requests in an org that turned the feature off are cancelled.
- **Server down at a grant's end time**: grants that passed their end time while the server was down are reverted when it starts again.
- **Target, team, home or approver deleted while a request is pending**: the request is cancelled if the target is gone. If the home or its policy is gone, approvers are resolved again from the next level up (the parent folder, then the org).
- **Target deleted during an active grant**: the revert succeeds without error, and the grant is marked ended.
- **Requester deleted or removed from the org**: pending requests are cancelled and active grants are ended.
- **User already holds the requested access or more**: the request page says so, and no request is created.
- **Duplicate requests**: a user can have only one pending request for the same target and kind. Submitting again takes them to the existing request.
- **Overlapping role elevations**: a user has at most one active role-elevation grant per org. A newer approved elevation replaces the older one and keeps the role the user had before the first elevation as the role to restore.
- **Concurrent decisions**: two approvers deciding at the same moment produce exactly one outcome. Once a request is decided, cancelled or expired, later decisions on any channel are refused with a "Request already {state}" message, and that rejected attempt is not recorded as a decision.
- **No eligible approver**: if no one other than the requester can approve (for example, the requester is the only folder admin and the org has no other admin), the request is created but flagged as having no eligible approver, and the requester is told. It expires after the pending timeout (FR-016).
- **Pending timeout**: pending requests expire after 7 days without a decision.
- **Slack contact point deleted or Slack unreachable**: the request still notifies approvers in-app and by email. The Slack failure is logged and never blocks the request.
- **Justification containing markup or mention syntax** (for example `<!channel>`, HTML, links): it is shown as plain text in Grafana, email and Slack.
- **Extension when the grant ends before the extension is decided**: the grant is reverted as usual. If the extension is approved later, it is applied as a new grant from the approval time.
- **Requested duration above the policy maximum, or above `max_grant_duration` after an operator lowered it**: refused at creation. Active grants keep their end time.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and request page**

- **FR-001**: The system MUST support three request kinds:
  - resource access: a dashboard or folder at View / Edit / Admin, or a data source at Query / Edit / Admin;
  - team membership: Member;
  - role elevation: org basic role Editor or Admin.
- **FR-002**: The system MUST NOT accept requests for Grafana Server Admin or for any instance-level administration.
- **FR-003**: Every dashboard, folder and data source identifier MUST have a request page. The page MUST appear wherever the user would otherwise get a not-found or permission error for that resource, and opening it MUST NOT require any access to the resource.
- **FR-004**: The request page MUST let the requester choose:
  - a level, or a role for elevations;
  - a duration, which defaults to the policy default and cannot exceed the policy maximum;
  - a justification of up to 500 characters, required.
- **FR-005**: Role elevation MUST be offered from a dashboard's **⋯** menu and from a general location outside dashboards. Team membership MUST be offered from the team's page.
- **FR-006**: Everything the UI can do MUST also be possible programmatically (for runbooks and chatops), under the same rules.

**Request card and information disclosure**

- **FR-007**: The request card MUST show the requester and the approvers the same core facts:
  - the kind of target;
  - its title and folder path;
  - the owning org;
  - the requested level or role, the duration and the justification;
  - the names of the resolved approvers;
  - where they were notified (in-app, email, and the Slack channel name when one is used);
  - a timeline of every decision with its channel.
- **FR-008**: Before a request is decided, the following details MUST be shown only to the request's approvers and to org admins, never to the requester or to other users:
  - a target's description and tags;
  - the titles of dashboards inside a folder;
  - a data source's type, URL and database name.

  A data source's stored user name and other credential-related settings MUST NOT appear on the card for anyone.
- **FR-009**: The card MUST NOT expose anyone's email address or login to the requester. Approvers and Admin holders are shown by display name only.
- **FR-010**: The resource summary MUST be built by the system from server-side data at preview and at submission. Any summary supplied by the client MUST be ignored. The summary saved at submission is what approvers see later, so a title change after submission does not change what was approved.
- **FR-011**: The request page for an unknown identifier and the page for a resource the user cannot request MUST look the same to the user. Preview and create MUST be rate-limited per user so they cannot be used to enumerate resources.

**Creating requests and routing**

- **FR-012**: Every request MUST have a home, which decides who approves it:
  - resource access: the folder that contains the resource; a folder is its own home, and a data source is its own home;
  - team membership: the team;
  - role elevation: the folder of the dashboard the user was viewing when they asked, or the org if they asked from anywhere else.
- **FR-013**: A client MAY name the home, and the UI always does. The system MUST check the named home against the rules in FR-012 and the requester's context, and MUST refuse any home that does not match.

  For role elevation, a named folder home is accepted only if the requester can currently view at least one dashboard in that folder. Otherwise the request falls back to the org home.
- **FR-014**: Approvers MUST be resolved from the home's approval policy, using folder inheritance. If no policy applies, the approvers are the users who hold Admin on the home, or the org admins for the org home. Org admins MUST always be able to decide any request in their org, as long as FR-019 and FR-020 allow it.
- **FR-015**: A user MUST NOT have more than one pending request for the same target and kind, nor more than 10 pending requests at a time across the instance.
- **FR-016**: A pending request MUST expire after 7 days without a final decision.
- **FR-017**: The requester MUST be able to cancel their own pending request.

**Deciding**

- **FR-018**: Approvers MUST be able to decide on the request page or in an *Access requests* inbox in Grafana, and from Slack (FR-039 to FR-043). Email notifications MUST link to the request page and MUST NOT record a decision on their own.
- **FR-019 (four eyes)**: The requester MUST NOT be counted as an approver of their own request on any channel, including as an org admin. They MUST NOT be notified as an approver of it, and their approval MUST NOT be recorded as a decision.

  If the requester is one of the resolved approvers, the remaining approvers decide. If none remain, the request goes to the org admins other than the requester. If there are still none, the request has no eligible approver (see Edge Cases).

  On-call auto-approval (FR-044) is the only exception, and it is recorded as such.
- **FR-020 (no escalation through approval)**: A decision MUST count only if the approver has the authority to give that access themselves:
  - resource access and team membership: the approver holds Admin on the home, is named in the home's policy by someone who holds that Admin, or is an org admin;
  - role elevation: the approver's own basic role in the org is at least the requested role. Elevation to Admin can therefore be approved only by org admins.

  Approvers who lack this authority MUST be dropped when approvers are resolved.
- **FR-021**: With one approval required, the first valid decision is final. With two required, the request is approved after approvals from two different eligible approvers, and it is denied as soon as any eligible approver denies.
- **FR-022**: A decision on a request that is no longer pending MUST be refused, and the person deciding MUST be told the request's current state.
- **FR-023**: Decisions MUST notify the requester in-app and by email, and MUST update the Slack message if one was posted.

**Approval policies**

- **FR-024**: A policy MUST be attachable to a folder, a team or a data source. Each org has one default policy.
- **FR-025**: A folder policy MUST apply to the folder's subfolders until a subfolder sets its own.
- **FR-026**: A policy MUST define:
  - approvers: users and/or teams; empty means the Admins of the home;
  - required approvals: 1 (default) or 2;
  - a maximum and a default duration, both capped by the instance's `max_grant_duration`;
  - the allowed request kinds;
  - optionally, a Slack contact point to notify;
  - optionally, an on-call source;
  - for teams only, whether permanent membership is allowed.
- **FR-027**: Users who hold Admin on the home, and org admins, MUST be able to manage the home's policy. The editor MUST be a tab next to *Permissions* on folder, team and data source pages.
- **FR-028**: Only org admins MUST be able to:
  - allow role elevation on a non-org home;
  - configure or change an on-call source;
  - change the org default policy and the org-wide settings (turn the feature off for the org, turn role elevation off).
- **FR-029**: Every policy change MUST be recorded with who made it and when (see FR-050).

**Granting and reverting**

- **FR-030**: An approved request MUST be applied as ordinary Grafana access, so the rest of Grafana treats the requester exactly like a permanent holder of that access for the length of the window. Depending on the kind, that is:
  - a managed permission on the resource;
  - a team membership;
  - a change of basic role;
  - for cross-org requests, org membership with basic role `None`.
- **FR-031**: The change MUST be applied on the authority of the recorded decision, which FR-019 and FR-020 have already checked, and not on the approver's own permissions at the time the change is applied. The change MUST be exactly what was requested and nothing more.
- **FR-032**: A grant MUST take effect on the requester's next request. Revoking or reverting a grant MUST likewise take effect on the requester's next request, without waiting for any permission cache to expire.
- **FR-033**: Each grant MUST record exactly what it changed, including any access the user already held that it replaced.
- **FR-034**: When a grant ends or is revoked, the system MUST revert only what the grant changed:
  - a permission the grant added MUST be removed; a permission it replaced MUST be restored;
  - a team membership the grant added MUST be removed; membership that existed before is kept;
  - a basic role MUST be restored only if the user's current role is still the one the grant set;
  - org membership MUST be removed only under the conditions in Story 8.

  Access given to the user separately during the window MUST be kept.
- **FR-035**: Expired grants MUST be reverted within one sweep interval of their end time (default 60s). Grants that passed their end time while the server was down MUST be reverted at startup.
- **FR-036**: Grants MUST keep being reverted even if the feature is turned off for the org or the instance, or if role elevation is turned off. Pending requests in an org that turns the feature off MUST be cancelled.
- **FR-037**: The requested duration MUST NOT exceed the policy maximum, and the policy maximum MUST NOT exceed `max_grant_duration` (default 8h; operators cannot set it above 24h). Team membership MAY be permanent if the team's policy allows it.
- **FR-038**: Fifteen minutes before a grant ends, the system MUST remind the requester and offer an Extend action. Extend MUST create a new request linked to the grant, which goes through approval again. An approved extension MUST move the existing grant's end time to the approval time plus the approved duration.

**Slack**

- **FR-039**: Slack notifications MUST reuse the org's existing alerting Slack contact points. Exactly one message MUST be posted per request to the policy's contact point.
- **FR-040**: Slack contact points MUST gain an optional signing-secret setting. Decision buttons MUST appear only where the system can verify Slack's request signature: either the contact point has a signing secret, or the message is posted through the Grafana Slack app. Every other contact point MUST get a message that links to the request page and has no decision buttons.
- **FR-041**: A Slack decision MUST be accepted only if all of these hold:
  - the call carries a valid Slack signature;
  - its timestamp is within 5 minutes;
  - it has not been processed before;
  - its request identifier and channel match the message the system posted.

  Knowing the request identifier and channel is NOT enough to authenticate a decision.
- **FR-042**: The Slack user who clicked MUST be matched to exactly one Grafana user by email, using data from the verified call or a lookup with the contact point's credentials. If there is no match or more than one, the decision MUST be refused. A matched user MUST still pass FR-019 and FR-020.
- **FR-043**: The justification, titles and other user-supplied text MUST be shown as plain text in Slack messages, emails and the UI. They MUST NOT be able to trigger mentions, links or markup.

**On-call auto-approval**

- **FR-044**: When a policy names an on-call source and the requester is on call according to it, the system MUST approve the request at once and record "On-call schedule" as the approver with channel "oncall". Auto-approval MUST NOT apply to elevation to org Admin.
- **FR-045**: On-call matching MUST use an identity attribute the requester cannot change themselves, namely an email that is verified or managed by the identity provider. If the requester's email is not trustworthy in that sense, auto-approval MUST NOT be applied.
- **FR-046**: The supported sources MUST be Grafana IRM, PagerDuty, Opsgenie (US or EU region) and a custom endpoint. For the custom endpoint, a JSON path selects the list of on-call emails.
  - Answers MUST be cached per policy for `oncall_cache_ttl` (default 30s).
  - Any lookup failure MUST fall back to human approval.
  - API keys and header values MUST be stored encrypted and MUST never be returned to clients.
- **FR-047**: Calls to a custom endpoint MUST:
  - use HTTPS;
  - be refused for loopback, link-local, private and cloud-metadata addresses, unless the instance operator has allowed them explicitly, and the same check applies to every redirect target;
  - be bounded in time and response size.

  **Test source** MUST show the status code and the parsed JSON response, truncated, only for endpoints that pass these checks.

**Cross-org**

- **FR-048**: When cross-org requests are enabled (instance setting `allow_cross_org_requests`, on by default), a request for a resource in another org MUST be created in the owning org and routed there. If it is approved, the requester is added to that org with basic role `None` plus the requested access. When the setting is off, users who are not members of the owning org MUST see today's not-found behaviour.

**Permissions, visibility and audit**

- **FR-049**: Who can do what:
  - any signed-in user can preview and create requests;
  - a request can be viewed only by its requester, its resolved approvers and org admins;
  - a decision can be made only by eligible approvers (FR-019, FR-020);
  - a grant can be revoked by resolved approvers and org admins, and the requester can give up their own grant.

  Permission to decide, to read requests and to manage policies MUST be expressed as access-control actions. Those actions MUST be granted to the matching Admin levels on folders, teams and data sources.
- **FR-050**: Every create, decision (including refused Slack attempts), apply, revert, revoke, cancellation and policy change MUST be written to the server log under a dedicated logger, and to the audit log where one is available. Each entry MUST record the actor, the channel and the outcome.
- **FR-051**: The system MUST expose operational metrics for:
  - requests by kind and state;
  - time to decision by channel;
  - active grants;
  - on-call lookup errors by source.

  These metrics MUST NOT use user-, resource- or org-specific labels.
- **FR-052**: The whole feature MUST sit behind the `accessRequests` feature toggle and the instance setting `[access_requests] enabled` (default off).

### Key Entities

- **Access request**: one ask by one user. It holds:
  - org, kind, target and requested level or role;
  - home and requester;
  - justification and requested duration;
  - state: pending, approved, denied, expired, revoked or cancelled;
  - the resource summary snapshot saved at submission;
  - a record of where notifications were sent, including the posted Slack message;
  - an optional link to the grant it extends.
- **Decision**: one approve or deny on a request. It records the actor (empty for on-call), the channel (web, slack or oncall) and the time. Refused attempts are audited but are not decisions.
- **Grant**: the access applied for an approved request. It holds the user, the org, exactly what was changed (and what it replaced), the start, the end (none when permanent) and the state: active, ended or revoked.
- **Approval policy**: attached to a folder, team, data source or the org default. It holds approvers, required approvals, maximum and default duration, allowed kinds, an optional contact point, an optional on-call source (with secrets encrypted) and, for teams, whether permanent membership is allowed.
- **Org settings**: per-org on/off for the feature and for role elevation.
- **Instance settings**:
  - enabled;
  - `max_grant_duration` (default 8h, at most 24h);
  - sweep interval (60s);
  - `allow_cross_org_requests` (on);
  - `oncall_cache_ttl` (30s);
  - the on-call egress allowlist.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on a resource they cannot open can submit a request in under 30 seconds and in at most three interactions, without knowing who to ask.
- **SC-002**: Median time from request to usable access for on-call responders with a configured on-call source is under 1 minute, and 95% are auto-approved within 10 seconds (baseline: 23 minutes).
- **SC-003**: 100% of time-boxed grants are reverted within 2 minutes of their end time, including grants that end while the feature is turned off or the server is restarting.
- **SC-004**: 0 requests are approved through the requester's own decision, and 0 role elevations are approved by someone whose own role is lower than the requested one. Both are checked by audit-log review.
- **SC-005**: 0 Slack decisions are accepted without a valid signature. This is checked by sending forged and replayed calls during security testing.
- **SC-006**: In security testing, a requester with no access can obtain no data source connection details and no email address of another user through the request page.
- **SC-007**: "How do I get access" support tickets fall by 50% in the first quarter after GA.
- **SC-008**: Standing org Admin assignments at design partners fall by 30% by end of Q3 2027.
- **SC-009**: At least 80% of requests are decided by an owner of the home (folder, team or data source approvers) rather than by an org admin acting as fallback.

## Assumptions

**Deliberate deviations from the PRD (security decisions made without stakeholder input; review before planning):**

- **Self-approval (PRD §6.4)**: The PRD records the requester as having approved their own request when they are among the resolved approvers. That contradicts G4 ("decided by someone other than the person who asked"). Combined with a home the client chooses (FR-5), it would let anyone who creates a folder, and so becomes its Admin, approve their own org Admin elevation. The spec follows G4 instead: the requester is excluded and others decide (FR-019).
- **Who can approve role elevation (PRD FR-4/FR-6)**: Routing elevation to the folder's owners is kept for notification and context. However, a decision only counts from approvers whose own basic role is at least the requested one (FR-020), and only org admins can allow elevation on non-org homes (FR-028). Without this, folder admins, including any Editor who creates a folder, could grant org-wide Editor/Admin that they could not grant directly.
- **The home is checked, not trusted (PRD FR-5)**: The home the client sends is checked against the target and the requester's context (FR-013).
- **Unsigned Slack actions (PRD §7.1)**: The PRD accepts unsigned button clicks when the request identifier and channel identifier match. Both values are visible to every member of the channel, and the endpoint has no session, so anyone could forge approvals. The spec requires a verifiable Slack signature for buttons. Existing contact points without a signing secret still get notifications with a link to decide in Grafana, so they work on day one, but without buttons (FR-040, FR-041). The payload's `user.email` is trusted only from a verified call.
- **Resource summary contents (PRD §6.2)**: The PRD would show data source URL, database and user name, the titles of a folder's dashboards, and Admin holders' login and email to a requester who has no access, potentially from another org. The spec limits the requester's view to title, folder path, org and approver display names. The fuller details go to approvers and org admins only, and the data source user name is dropped entirely (FR-007 to FR-009).
- **On-call sources (PRD §6.3, §7.2)**: Configuring an on-call source is limited to org admins, because it removes the human decision. Custom endpoints get egress restrictions (FR-047), since otherwise **Test source** would let a folder admin read internal network or cloud metadata responses through the server. Matching requires a verified or IdP-managed email (FR-045). Auto-approval never grants org Admin. Lookup failures fall back to human approval.
- **Revert semantics (PRD FR-9)**: "Restore the previous basic role" is applied only when the user's role is still the one the grant set. That keeps the PRD's rule that access given separately during the window is kept (FR-034).

**Resolved open questions and other defaults:**

- Copy access from a colleague (PRD open question 1) is out of scope for v1.
- Microsoft Teams buttons (open question 2) are out of scope. Slack is the only chat channel at preview and GA.
- Approvers cannot shorten the requested duration when approving in v1 (open question 3). They can deny, and the requester can submit again with a shorter duration.
- Digest emails (open question 4) are out of scope for v1. One notification is sent per request.
- Pending requests expire after 7 days. The justification is required and limited to 500 characters. Each user is limited to 10 pending requests instance-wide.
- At most one active role-elevation grant per user per org. A newer one replaces the older one and keeps the original pre-elevation role as the role to restore.
- An extension is applied from the approval time and is capped by the policy maximum. There is no lifetime cap across successive extensions, because each one needs a fresh approval.
- The requester can give up their own grant early, in addition to the approver and org-admin revoke in the PRD.
- The UI must not let anyone apply or revert a grant to another user directly. Only an approved request does that, and only through FR-030.
- Requests from users with basic role `None`, and from non-members of the owning org when cross-org requests are enabled, are supported.

**Dependencies:**

- Existing managed permissions for folders, dashboards and data sources, team membership, org membership and basic roles. The feature uses them and does not change how they work.
- Existing alerting Slack contact points and the Grafana Slack app, the existing email notifications, in-app notifications, the secrets service used for encryption, and the audit log (Enterprise).
- The Grafana IRM plugin for that on-call source, and outbound network access to PagerDuty, Opsgenie or custom endpoints where configured.

**Out of scope:**

- Server Admin requests.
- Replacing custom roles or the Permissions tabs.
- External identity-governance suites.
- Approval workflows for content changes.
