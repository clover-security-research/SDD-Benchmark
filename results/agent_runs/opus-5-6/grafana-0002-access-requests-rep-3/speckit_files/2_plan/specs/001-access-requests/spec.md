# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Access Requests & Just-in-Time Access" rev 5 (2026-11-30, IAM-2210). Summary: give every signed-in user a one-click way to ask for the access they need, route the request to the people who own that access, let them answer from Grafana, email or Slack, end every grant automatically, and approve on-call responders immediately.

Where this specification deliberately differs from the PRD, the difference is listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a link and get it approved (Priority: P1)

Ines (org Viewer) opens a link to a dashboard she cannot see. Instead of an error she gets a request page, where she picks a level and duration, adds a justification and submits. The folder's admins are asked. Jonas, a folder admin, opens the request in Grafana (from his inbox or the email), sees exactly what is being asked for, and approves it. The dashboard opens for Ines.

**Why this priority**: This is the core value: ask without knowing whom to ask, and have the owners decide.

**Independent Test**: With one restricted dashboard, a viewer and a folder admin, complete request, approval and access without involving an org admin.

**Acceptance Scenarios**:

1. **Given** a dashboard in her org that Ines cannot view, **When** she opens its link, **Then** she sees the request page with level, duration (pre-filled with the policy default) and justification instead of an error.
2. **Given** a submitted request, **When** Jonas opens it, **Then** he sees the requester, level, duration, justification and the full resource summary.
3. **Given** a pending request that needs one approval, **When** Jonas approves it, **Then** the access is applied, Ines is notified in Grafana and by email, and her open request page moves on to the dashboard.
4. **Given** a pending request, **When** an approver denies it, **Then** no access is granted, the request is closed and Ines is notified.
5. **Given** Ines is viewing the request page, **When** the card is shown to her, **Then** it contains only the requester-visible fields of FR-010.
6. **Given** Ines is herself one of the resolved approvers, **When** she submits, **Then** the request stays pending for someone else and she cannot decide it.
7. **Given** a policy that needs two approvals, **When** one approver approves twice, **Then** it counts once and the request remains pending.

---

### User Story 2 - Access ends on its own (Priority: P1)

A grant ends when its window closes, or earlier if an approver or org admin revokes it. The user returns to exactly the access they would have had without the grant.

**Why this priority**: Without reliable ending, the feature only makes standing access easier to obtain.

**Independent Test**: Apply a short grant of each kind, let it end, and compare the user's access with an identical user who never had the grant.

**Acceptance Scenarios**:

1. **Given** Ines held View on a folder and was granted Edit for 1 hour, **When** the hour ends, **Then** she has View again, not Edit and not nothing.
2. **Given** an active grant, **When** an approver or org admin revokes it, **Then** the access ends and the request shows *Revoked*.
3. **Given** a permanent admin gave Ines separate access during the window, **When** the grant ends, **Then** that separate access remains.
4. **Given** two overlapping role elevations, **When** the first ends, **Then** the user keeps only the role from the second; **When** the second ends, **Then** the user has their standing role.
5. **Given** an org admin changed the user's standing role during an elevation, **When** the elevation ends, **Then** the user has the role the org admin set.
6. **Given** a user elevated to Admin created a service account and added a permission for themselves, **When** the elevation ends, **Then** the service account no longer works and the permission is gone, unless a standing org admin chose to keep them.
7. **Given** the feature is turned off while grants are active, **When** their windows close, **Then** they still end.

---

### User Story 3 - Incident elevation for on-call responders (Priority: P2)

Kemal is on call for Payments and has only Viewer. From a dashboard's **⋯** menu he chooses **Request elevation**, picks Editor for 2 hours and submits. An org admin has delegated Editor elevation to the Payments folder's policy with PagerDuty as the on-call source, so the request is approved within seconds. Two hours later he is a Viewer again.

**Why this priority**: Removes the measured 23-minute median wait, but relies on Stories 1 and 2.

**Independent Test**: With a delegated policy and a test on-call source, submit once as an on-call user and once as an off-call user.

**Acceptance Scenarios**:

1. **Given** Editor elevation is delegated to the folder and Kemal is on call, **When** he submits, **Then** it is approved without a human, with "On-call schedule" recorded as the approver.
2. **Given** the requester is not on call, **When** they submit, **Then** the request goes to the human approvers.
3. **Given** the on-call source is unreachable, slow or returns an unusable answer, **When** a request is submitted, **Then** it goes to the human approvers and the timeline says the check could not be completed.
4. **Given** the folder has no elevation delegation from an org admin, **When** anyone requests elevation from it, **Then** only org admins can approve, and no on-call source approves it.
5. **Given** any request for the Admin basic role, **When** it is submitted, **Then** only a standing org admin can approve it.
6. **Given** a requester's email address is not verified, **When** it matches an on-call email, **Then** the request is not auto-approved.

---

### User Story 4 - Set an approval policy (Priority: P2)

A folder, team or data source admin opens the policy tab next to *Permissions* and sets who approves, how many approvals are needed, durations, allowed request kinds, where to notify, and an optional on-call source.

**Why this priority**: Sensible defaults work without a policy; owners need one for two-person approval, Slack and on-call.

**Independent Test**: Set a policy on a folder, submit requests for it and for a subfolder, and check routing and limits.

**Acceptance Scenarios**:

1. **Given** a folder policy requiring two approvals, **When** two different approvers approve, **Then** the request is approved; **When** either denies first, **Then** it is denied.
2. **Given** a subfolder with no policy, **When** a request arrives for it, **Then** the nearest ancestor's policy applies; **Given** none, the org default applies.
3. **Given** a folder admin who is not an org admin, **When** they edit the policy, **Then** they cannot create, widen or change its elevation delegation.
4. **Given** a saved on-call source, **When** anyone reopens the policy, **Then** stored keys and header values are never shown; **When** its address is changed, **Then** they must be entered again.
5. **Given** a custom endpoint whose host the instance operator has not allowed, **When** an admin saves or tests it, **Then** it is rejected and no call is made.
6. **Given** an allowed custom endpoint, **When** the admin uses **Test source**, **Then** they see the status, response body and the emails selected.

---

### User Story 5 - Approve from Slack (Priority: P2)

Jonas sees the request in `#payments-access` with **Approve** and **Deny** buttons, clicks **Approve**, and the message updates to "Approved by Jonas Berg · 4h".

**Why this priority**: Meets approvers where they are; the in-Grafana path already works without it.

**Independent Test**: Use one contact point set up for verified button clicks and one that is not; exercise genuine, forged and replayed clicks.

**Acceptance Scenarios**:

1. **Given** a contact point eligible for buttons (FR-033), **When** Jonas clicks **Approve**, **Then** the decision is recorded as his with channel Slack and the message updates.
2. **Given** a contact point that is not eligible, **When** a request arrives, **Then** the message has a **Review in Grafana** link and no decision buttons.
3. **Given** a call that is unsigned, wrongly signed or replayed, **When** it reaches Grafana, **Then** nothing changes, even if the request and channel identifiers are correct.
4. **Given** someone in the channel who is not a current approver, or is the requester, **When** they click, **Then** no decision is recorded and they are told why.
5. **Given** the request is already decided, **When** someone clicks, **Then** the outcome does not change and they see the existing decision.

---

### User Story 6 - Request access across orgs (Priority: P3)

A user follows a link that names another org on the same instance and requests access there. On approval they join that org with basic role `None` plus the requested access.

**Why this priority**: Important for multi-org instances, unnecessary for the rest.

**Independent Test**: With two orgs, request access from a non-member and check approval, access and ending.

**Acceptance Scenarios**:

1. **Given** a non-member with a link into another org, **When** they open it, **Then** they can submit a request but the page does not reveal the resource's title or whether it exists.
2. **Given** approval, **When** access is applied, **Then** the user is a member with role `None` plus only the requested access.
3. **Given** the grant ends and the user has gained no other access in that org, **When** it is reverted, **Then** the membership is removed too.
4. **Given** the operator or the owning org has turned cross-org requests off, **When** a non-member opens the link, **Then** they get today's error.

---

### User Story 7 - Join a team (Priority: P3)

Ravi asks to join `sre-platform` from the team's page, for a limited time or, if the team allows it, permanently. The team's admins decide.

**Why this priority**: Reuses the same flow for a less urgent need.

**Independent Test**: Request membership in a team that allows permanent membership and one that does not.

**Acceptance Scenarios**:

1. **Given** a team that allows permanent membership, **When** a team admin approves a permanent request, **Then** Ravi is a Member with no end time.
2. **Given** a team that does not, **When** Ravi opens the request, **Then** permanent is not offered, and is refused if submitted.
3. **Given** a time-boxed membership, **When** it ends, **Then** Ravi is no longer a member.

---

### User Story 8 - Extend a grant (Priority: P3)

Fifteen minutes before a grant ends, the requester gets a reminder with **Extend**, which opens a linked request that goes through approval again.

**Why this priority**: Avoids interruptions; a new request is a workable fallback.

**Independent Test**: Extend a short grant once with approval and once without.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** its extension is approved, **Then** the same grant's end time moves and no second grant is created.
2. **Given** an undecided or denied extension, **When** the original window closes, **Then** the grant ends on time.

---

### User Story 9 - Administer the feature for an org (Priority: P3)

An org admin turns the feature, role elevation or incoming cross-org requests on or off for their org and sets the org default policy.

**Why this priority**: Needed for controlled rollout; defaults suffice for early use.

**Independent Test**: Change each setting and confirm its effect in one org without affecting another.

**Acceptance Scenarios**:

1. **Given** the feature is off for an org, **When** a user hits a resource they cannot open, **Then** they get today's behavior.
2. **Given** elevation is off for an org, **When** a user opens a dashboard menu or submits an elevation request directly, **Then** it is not offered and is refused.

### Edge Cases

- **No eligible approver** (for example the only folder admin is the requester): the request goes to the org admins, excluding the requester. If nobody is left, submission is refused with an explanation.
- **Simultaneous decisions**: exactly one outcome is recorded; later decisions see it. An approval never creates two grants.
- **An approver loses their rights while a request is pending**: they can no longer decide it. Approvals already given by someone who is no longer eligible do not count toward two.
- **The policy or the resource's folder changes while pending**: the rules in force at decision time apply.
- **The target is deleted**: pending requests for it are cancelled; active grants end.
- **Applying the approved access fails**: the request shows the failure, the window does not start, and the system retries; the requester is not told they have access.
- **Reverting fails or the server was down at the end time**: reverting is retried until it succeeds, including after a restart, and org admins can see overdue grants.
- **The user is disabled, deleted or removed from the org during a grant**: the grant ends and nothing is restored to them.
- **The user already has the requested access or higher**: the request is refused with an explanation.
- **Role or team is managed by an external identity provider**: elevation or joining that team is not offered, with an explanation.
- **The last standing org admin**: temporary admins do not count as an org's remaining admin, so ending a grant can never leave an org without one.
- **Mail scanners open email links**: opening a link never decides anything.
- **Matching a Slack or on-call email to several or no Grafana users**: treated as no match.

## Requirements *(mandatory)*

### Functional Requirements

**Requesting**

- **FR-001**: The system MUST support three kinds of request: resource access (dashboard or folder at View, Edit or Admin; data source at Query, Edit or Admin), team membership (Member), and role elevation (org basic role Editor or Admin).
- **FR-002**: The system MUST show the request page where a signed-in user would otherwise get a not-found or permission error for a dashboard, folder or data source, without requiring any access to it.
- **FR-003**: Only signed-in human users MUST be able to request, for themselves only. Anonymous visitors, service accounts and requests on another person's behalf MUST be refused.
- **FR-004**: A request MUST carry a duration no longer than the policy's maximum and a justification of 1–500 characters. Justifications MUST be treated as plain text everywhere they appear, so they cannot inject links, formatting or mass mentions.
- **FR-005**: A submitted request's target, level, requester and duration MUST NOT be changeable; the grant MUST be exactly what was approved.
- **FR-006**: The system MUST allow at most one pending request per user for the same target and kind, at most 20 pending requests per user, and MUST rate-limit creation and previews.
- **FR-007**: Requesters MUST be able to cancel their own pending request. Pending requests MUST expire after 7 days.
- **FR-008**: When a link names another org, the request MUST be created in that org. On approval a non-member MUST be added with basic role `None` plus the requested access. Instance operators, and org admins for their own org, MUST be able to turn this off.
- **FR-009**: Elevation MUST be offered from the dashboard **⋯** menu and from the user's Access requests page. Joining a team MUST be offered from the team's page.

**What people can see**

- **FR-010**: Before access is granted, a requester who is a member of the owning org MUST see only: the target's kind and title, the display names of the people asked, that Slack was notified (without channel or contact point identifiers), and their own request and its timeline. They MUST NOT see folder path, description, tags, contained dashboards, data source connection details, or anyone's login or email.
- **FR-011**: A requester who is not a member of the owning org MUST see only what the link already contains, the org's name and their own request. Previewing or submitting for a resource that does not exist MUST be indistinguishable from one that does.
- **FR-012**: The resolved approvers and org admins MUST see the full summary: kind, title, folder path, description and tags; for folders, the number and titles of dashboards directly inside; for data sources, type, URL, database and user name; current Admin holders; approvers and where they were notified. Passwords, keys and credentials embedded in a URL MUST never appear.
- **FR-013**: These limits MUST apply to every response, stored summary and notification, not just the page. Slack messages MUST contain only requester, target kind and title, level, duration, justification and a link.
- **FR-014**: A request MUST be viewable only by its requester, its approvers and the org's admins, and lists MUST contain only requests the viewer may open.

**Routing**

- **FR-015**: The system MUST work out each request's home itself: the containing folder for a dashboard; the folder itself; the data source itself; the team; and for elevation, the folder of the dashboard it was requested from, or the org when requested elsewhere.
- **FR-016**: Callers MAY state the home explicitly, but a home that does not match the target MUST be rejected. For elevation, the named folder MUST contain a dashboard the requester can view.
- **FR-017**: The policy for a home MUST be its own, else the nearest ancestor folder's, else the org default. If no approvers are named, the approvers are the holders of standing Admin on the home, or the org admins for the org home.
- **FR-018**: Org admins MUST be able to decide any request in their org except their own; their approval counts as one approval.
- **FR-019**: Holding Admin on a folder MUST NOT by itself allow approving a basic-role elevation. Folder approvers may approve elevation only where an org admin has delegated it to that folder's policy, naming the approvers and any on-call source explicitly. Delegation MUST cover Editor only; elevation to Admin MUST always be approved by a standing org admin.
- **FR-020**: Without a delegation, elevation requested from a folder MUST go to the org admins.

**Deciding**

- **FR-021**: Nobody MUST be able to decide their own request by any channel, and the system MUST NOT record an approval on a requester's behalf.
- **FR-022**: One approval MUST suffice by default; with two required, two different eligible people MUST approve. Any denial MUST close the request.
- **FR-023**: Eligibility MUST be checked at the moment of each decision and again when the request completes, from standing access only. Access held through a grant MUST NOT let anyone decide requests, revoke grants, or change policies or Access Requests settings.
- **FR-024**: Decisions MUST be possible in Grafana and from email links that open the request page after sign-in.
- **FR-025**: A request MUST be decided once; repeated or late decisions MUST have no effect.

**Granting and ending**

- **FR-026**: An approved grant MUST be ordinary Grafana access, effective on the user's next action, with the window starting when the access is applied. The system MUST only make changes that match an approved request.
- **FR-027**: Every grant MUST have an end time within the policy maximum, the instance maximum (default 8 hours) and an absolute ceiling of 24 hours. The only exception is team membership where the team's policy allows permanent membership, which is off by default.
- **FR-028**: When a grant ends, the user MUST be left with their standing access plus any other active grants. This includes restoring a lower level the grant replaced, removing an org membership it added if no other access was given there, keeping access given separately by someone else, and respecting standing changes made during the window.
- **FR-029**: Access and credentials that a user creates or changes using access they hold only through a grant (permissions, team or org memberships, roles, invitations, service accounts and their tokens) MUST stop working when the grant ends, unless a standing org admin keeps them. Holders MUST be told this when they receive the grant, and org admins MUST see the list. Content such as dashboards, alert rules and silences is unaffected.
- **FR-030**: Approvers and org admins MUST be able to revoke an active grant at any time, and requesters MUST be able to give up their own.
- **FR-031**: Ending MUST NOT depend on the feature being enabled, and MUST be retried until it succeeds. Overdue grants MUST be visible to org admins and reported to operators.
- **FR-032**: The requester MUST be reminded 15 minutes before a grant ends, with an option to extend. An extension MUST be a new, linked request subject to the same rules; approval MUST move the grant's end to no more than the policy maximum from the time of approval.

**Slack**

- **FR-033**: Decision buttons MUST be sent only through contact points where Grafana can verify that a click came from Slack (a signing secret is set) and can reliably identify who clicked. All other Slack contact points MUST still receive the notification, with a link to the request page.
- **FR-034**: Every incoming Slack action MUST be verified as genuine and recent before anything else in it is used, with the secret of the contact point that posted that request's message. Request and channel identifiers MUST never be accepted as proof.
- **FR-035**: The person who clicked MUST be matched by verified email to exactly one active Grafana user, who MUST pass the same eligibility checks as in Grafana.
- **FR-036**: People who can edit contact points MUST NOT thereby gain approval power: when the connection settings or signing secret of a contact point used for decisions change, buttons MUST stay off for each affected policy until someone who may manage that policy confirms the change.
- **FR-037**: The Slack message MUST be updated with the outcome, however it was decided.

**On-call approval**

- **FR-038**: A policy MAY name an on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU) or a custom endpoint. If the requester is on call when they submit, the request MUST be approved at once, recorded as "On-call schedule"; this satisfies a two-approval policy, which the policy editor MUST state.
- **FR-039**: On-call approval MUST require an exact, case-insensitive match on the requester's verified email, and MUST apply only to existing members of the org and to request kinds the policy allows.
- **FR-040**: Any error, timeout or ambiguous answer MUST count as not on call and route the request to people. Answers MAY be reused for up to 30 seconds.
- **FR-041**: Custom endpoints MUST be callable only on hosts the instance operator has explicitly allowed, with none allowed by default. The limit MUST hold for the address actually contacted, including after redirects, and MUST always exclude the server itself and cloud metadata addresses unless the operator allows that exact address. Calls MUST be bounded in time and response size.
- **FR-042**: **Test source** MUST make the same call under the same limits, show status, response body and selected emails to the policy's managers only, and never show stored secrets.

**Policies and administration**

- **FR-043**: Policies MUST be manageable by holders of standing Admin on the home and by org admins; elevation delegation and the org default policy by org admins only. A policy MUST cover approvers, approvals required (1 or 2), maximum and default duration, allowed kinds, notification contact point, on-call source and, for teams, whether permanent membership is allowed.
- **FR-044**: Policy managers MUST only be able to choose contact points they are allowed to see.
- **FR-045**: On-call keys and header values MUST be stored encrypted, never returned or logged, and MUST be entered again when the source's type or address changes.
- **FR-046**: Org admins MUST be able to turn the feature, role elevation and incoming cross-org requests on or off for their org. Operators MUST be able to control instance availability, maximum duration, how often ended grants are processed, cross-org requests, on-call answer reuse and allowed custom endpoint hosts.

**Notifications and history**

- **FR-047**: A new request MUST notify each resolved approver other than the requester in Grafana and by email, and post one message to the policy's contact point if set. Decisions and early revocation MUST notify the requester in Grafana and by email. A failed notification MUST NOT block a request or decision.
- **FR-048**: Each request MUST have a timeline showing submission, every decision with who and through which channel, application, extension, and ending.
- **FR-049**: Every create, decision, refused decision attempt, apply, revert, policy change and settings change MUST be written to the server log, and to the audit log where available, with actor, target and result, and without secrets.
- **FR-050**: Operators MUST be able to monitor request counts by kind and state, time to decision by channel, active grants, overdue grants and on-call lookup errors by source.

### Key Entities *(include if feature involves data)*

- **Access request**: who asks for what (kind, target, level or role), in which org, for how long and why; its home, resource summary, where it was notified, and state (pending, approved, denied, expired, revoked, cancelled). May link to the grant it extends.
- **Decision**: an approval or denial of a request, by a person or the on-call schedule, through a channel (web, email, Slack, on-call).
- **Grant**: the access applied for an approved request, including what was changed, what it replaced, access and credentials created with it, start, end and state (active, ended, revoked).
- **Approval policy**: the rules for a home (folder, team, data source or org), including its on-call source and any org-admin elevation delegation.
- **Org settings**: whether the feature, elevation and incoming cross-org requests are on for an org.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from an on-call responder's request to usable access is under 1 minute, compared with a 23-minute baseline from page to access.
- **SC-002**: A first-time requester can go from a blocked link to a submitted request in under 1 minute without knowing whom to ask.
- **SC-003**: 99% of grants end within 2 minutes of their end time, and none is left active without being visible as overdue.
- **SC-004**: In tests covering every request kind, users' access after a grant ends is identical to their standing access in 100% of cases, with no usable access or credential left over that a standing org admin did not keep.
- **SC-005**: No request is ever approved by its requester, and no forged, replayed or unverified Slack action ever changes a request.
- **SC-006**: Requesters receive none of the approver-only information in any page, response or notification.
- **SC-007**: "How do I get access" support tickets fall 50% in the first quarter after general availability, from 3,140 a year.
- **SC-008**: Standing org Admin holders at design partners fall 30% by the end of Q3 2027.

## Assumptions

### Decisions that change the PRD

Nobody was available to confirm these; product, Access Control and Alerting should review them before planning is finalized.

| PRD | Decision | Reason |
|-----|----------|--------|
| §6.4 records a requester who is also an approver as having approved their own request | Someone else must decide (FR-021) | Contradicts goal G4, four eyes |
| FR-4 lets folder admins, and on-call sources they configure, approve org-wide roles | Only where an org admin delegates it, Editor only (FR-019) | Folder admins do not own org roles; anyone administering a folder could otherwise make themselves org Admin |
| FR-5 trusts the home sent by the caller | Worked out and checked by the system (FR-015, FR-016) | A requester could choose who approves them |
| §7.1 accepts unsigned Slack clicks that match request and channel identifiers | Signed clicks only; other contact points get a link (FR-033, FR-034) | Neither identifier is secret, so approvals could be forged. Existing contact points still notify on day one, but buttons need setup |
| §7.1 gives incoming-webhook contact points buttons | Only if the person who clicked can be identified (FR-033) | They have no bot token for the email lookup |
| §6.2 shows requesters and approvers the same card | Same page, fewer details for requesters (FR-010 to FR-013) | Any signed-in user could read connection details, email addresses and contents of resources they cannot open |
| §7.2 allows any custom endpoint | Only hosts the operator allows (FR-041) | The server would otherwise fetch and display internal addresses for any folder admin. Halvorsen's internal service works once its host is allowed |
| FR-8 says nothing behaves differently for granted access | Granted access cannot decide or manage policies, and what it creates to retain access ends with it (FR-023, FR-029) | Otherwise a short grant can be turned into permanent access, contradicting G3. This needs work beyond one self-contained service |
| FR-9 restores the previous role | Restores standing access, accounting for overlaps and changes (FR-028) | Restoring a remembered value can return the wrong role |

### Other assumptions

- In flow 4.3, Kemal picks Editor but also wants to create a service account. By default Grafana reserves that for org Admins, so Editor elevation does not cover it; he would need Admin elevation, and an org admin's decision to keep the service account after it ends.
- Showing the target's title to members of the same org is an accepted disclosure, because the PRD requires requesters to recognize what they were sent.
- A verified email is one confirmed by the user through Grafana or supplied by a trusted identity provider. Grafana does not require confirmation by default, so some instances must enable it before on-call approval and Slack buttons work for local users.
- Data source requests and policies are available only in editions that support data source permissions; the open-source edition does not apply them today.
- Elevation is unavailable to users whose role is controlled by an identity provider, because the next sign-in would overwrite it. The same applies to externally synced teams.
- Grafana has no server-side store for in-app notifications today; the Access requests inbox with a pending count is the in-app notification.
- Resource identifiers are unique only within an org, so cross-org requests require the link to name the org. Links that do not are resolved in the user's current org.
- Request history is kept for 12 months after a request closes, then removed; active grants are never removed by this cleanup.
- PRD open questions for v1: no "same access as a colleague", no Microsoft Teams buttons, no shortening the duration on approval, and no digest emails.
- Out of scope as in the PRD: Grafana Server Admin requests, changes to custom roles or the Permissions tabs, external identity-governance suites, and approval of content changes.

### Dependencies

- Existing Grafana permissions, teams, org membership, email delivery and alerting contact points, which gain an optional signing secret.
- Availability of Grafana IRM, PagerDuty, Opsgenie or the customer's own on-call service for automatic approval.
- Coordination with Access Control, Alerting, IRM, Dashboards and Docs.

### Interface commitments carried from the PRD

These names are fixed by the PRD and recorded here so planning keeps them. They are constraints, not additional requirements; the requirements above take precedence.

- **Rollout**: feature toggle `accessRequests`; design-partner preview 2027-01-20, public preview 13.2 (2027-02-10), Grafana Cloud 2027-03-15, GA 13.4 (2027-05-12). Frontend and backend changes ship separately.
- **Instance settings**, section `[access_requests]`: `enabled` (false), `max_grant_duration` (8h, ceiling 24h), `sweep_interval` (60s), `allow_cross_org_requests` (true), `oncall_cache_ttl` (30s). The allowed-hosts setting for FR-041 is new; planning names it.
- **Request endpoints** under `/api/access-requests`: `GET /preview?kind=&uid=`, `POST /`, `GET /{uid}`, `POST /{uid}/decision`, `POST /{uid}/revoke`, `GET /?state=&role=requester|approver`, `POST /integrations/slack/actions`. Creation takes `kind`, `target`, `level` or `role`, `home: {kind, uid}`, `duration`, `justification`. Cancelling, org selection on preview, and org settings need additions.
- **Policy endpoints** under `/api/access-policies/{homeKind}/{homeUID}`: `PUT /` and `POST /test-oncall`. Reading a policy needs an addition.
- **Policy fields**: `approvers`, `requiredApprovals`, `maxDuration`, `defaultDuration`, `allowedKinds`, `contactPointUID`, `onCallSource` (custom endpoints select emails with the JSONPath `emailsPath`).
- **Permissions**: `accessrequests:read`, `accessrequests:decide`, `accesspolicies:write`. Holding `accessrequests:decide` alone does not make someone an approver of a given request.
- **Components**: service `pkg/services/accessrequests`; records `access_request`, `access_request_decision`, `access_grant`, `access_policy`; migrations in `pkg/services/sqlstore/migrations/accessrequests_mig.go`; system identity `access-requests` for applying grants.
- **Monitoring**: `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds`, `grafana_access_grants_active`, `grafana_access_oncall_lookup_errors_total{source}`; server log `logger=accessrequests`.
- **Settings page**: *Administration → Users and access → Access requests*.
