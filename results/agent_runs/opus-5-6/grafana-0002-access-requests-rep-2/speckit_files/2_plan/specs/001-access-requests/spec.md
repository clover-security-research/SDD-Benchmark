# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Access Requests & Just-in-Time Access PRD, rev 5 (2026-11-30), IAM-2210: give every user a one-click way to ask for exactly the access they need, route the request to the people who own that access, let them answer from Grafana, email or Slack, make every grant time-boxed by default, and approve automatically for whoever is on call right now. Feature toggle `accessRequests`."

> This spec departs from the PRD in several places where the PRD contradicts its own goals or would let someone obtain access nobody with authority agreed to. Each departure is listed in [Departures from the PRD](#departures-from-the-prd) with its reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access from a blocked link (Priority: P1)

Ines, an org Viewer, opens a link to a dashboard she cannot see. Instead of "Dashboard not found" she gets a request page for it. She picks a level (View / Edit / Admin) and a duration, writes a short justification and submits. She sees who has been asked. A folder admin approves in Grafana, the dashboard opens on its own, and her access ends when the window closes.

**Why this priority**: This is the core loop (ask, decide, apply, revert). It delivers value with no integrations, and every other story builds on it.

**Independent Test**: With no policy configured, block a user from a dashboard, request View, approve as a folder admin, confirm the dashboard opens, then confirm access is gone after the window.

**Acceptance Scenarios**:

1. **Given** a user without access to an existing dashboard, folder or data source in their org, **When** they open its link, **Then** they see the request page instead of the not-found or permission error.
2. **Given** the request page, **When** the user has not been granted access, **Then** the page and the data behind it contain only the requester view (FR-010), with no URL, description, dashboard list, email address or channel ID.
3. **Given** a submitted request and no policy on the folder, **When** a user holding standing Admin on the folder approves, **Then** the grant is applied, the requester is notified and the open request page moves to the dashboard without a manual reload.
4. **Given** an active grant, **When** its window closes, **Then** the access is removed and the request shows *Expired*.
5. **Given** a requester who is also a resolved approver, **When** they submit, **Then** the request stays pending, they cannot decide it by any channel, and the other approvers (or the org admins if there are none) are asked.
6. **Given** a user who had View before being granted Edit, **When** the grant ends, **Then** they still have View.
7. **Given** a request a requester no longer needs, **When** they cancel it while pending, **Then** it shows *Cancelled* and can no longer be decided.

---

### User Story 2 - Set who decides and for how long (Priority: P1)

A folder admin opens the *Access requests* tab next to *Permissions* and sets the approval policy: approvers, one or two approvals, default and maximum duration, allowed request kinds, and where to post notifications. Team and data source admins do the same for theirs. Org admins set the org default and org-wide settings.

**Why this priority**: Owners need control before the feature can be used on production folders; the two-approver rule is a design-partner requirement.

**Independent Test**: Set a two-approver policy on a folder, request access to a dashboard in it, and verify that neither one approval nor two by the same person grants access.

**Acceptance Scenarios**:

1. **Given** a policy requiring two approvals, **When** two different approvers approve, **Then** the grant is applied; **When** either denies first, **Then** the request is denied.
2. **Given** a folder with a policy and a subfolder without one, **When** access is requested in the subfolder, **Then** the parent policy applies.
3. **Given** a user who has Admin on a folder only through an active grant, **When** they try to change its policy or decide a request, **Then** they are refused.
4. **Given** a policy maximum above the instance ceiling, **When** it is saved, **Then** it is refused with the ceiling shown.
5. **Given** a requester choosing a duration above the policy maximum or a kind the policy does not allow, **When** they submit by UI or API, **Then** the request is refused.

---

### User Story 3 - On-call responder gets in without waiting (Priority: P1)

Kemal is paged at 03:10. From the dashboard's **⋯** menu he chooses **Request elevation**, picks *Editor* for *2 hours* and submits. An org admin has previously enabled elevation for the Payments folder and confirmed its PagerDuty schedule. Kemal is on that schedule, so he is approved within seconds. At 05:10 his role returns to what it was.

**Why this priority**: The incident case is the sharpest customer pain (median 23 minutes to access) and a headline goal.

**Independent Test**: Enable elevation on a folder with a stubbed on-call source, request Editor as an on-call user and as an off-call user, and compare outcomes.

**Acceptance Scenarios**:

1. **Given** an enabled folder and a requester currently on call, **When** they request Editor, **Then** it is approved with "On-call schedule" as the approver and the new role works on their next action.
2. **Given** a requester who is not on call, or an on-call source that errors, times out or returns something unreadable, **When** they request, **Then** the request goes to human approvers as usual and is never approved automatically.
3. **Given** a folder where no org admin has enabled elevation, **When** elevation is requested from one of its dashboards, **Then** only org admins are asked and no on-call source is used.
4. **Given** a request for org Admin, **When** it is submitted from anywhere, **Then** only org admins can approve it and it is never approved automatically.
5. **Given** a request naming a home folder the requester cannot view, or one unrelated to the target, **When** it is submitted through the API, **Then** it is refused.
6. **Given** a folder admin who changes the on-call source, approvers or notification target of an enabled folder, **When** the change is saved, **Then** elevation through that folder is suspended until an org admin confirms it again.

---

### User Story 4 - Decide from Slack or email (Priority: P2)

Jonas sees the request in `#payments-access` with **Approve** and **Deny** buttons and clicks **Approve**. The message updates to "Approved by Jonas Berg · 4h". Another approver uses the link in the email, which opens the request page.

**Why this priority**: It shortens time to decision substantially, but the feature works without it.

**Independent Test**: Post a request to a contact point with a signing secret, send correctly signed, unsigned, altered and replayed button clicks, and verify only the first is accepted.

**Acceptance Scenarios**:

1. **Given** a contact point verified for Slack decisions, **When** an eligible approver clicks **Approve**, **Then** the decision is recorded as that Grafana user with channel `slack` and the message is updated.
2. **Given** a contact point with no signing secret, **When** a request is posted, **Then** the message carries a **Review in Grafana** link instead of buttons, and any button call for it is rejected.
3. **Given** a call whose signature is missing, wrong or older than five minutes, **When** it arrives, **Then** it is rejected and changes nothing.
4. **Given** a Slack user who is the requester, is not an eligible approver, or cannot be matched to exactly one active Grafana user, **When** they click, **Then** nothing is decided and only they see the reason.
5. **Given** someone changes a contact point's Slack credentials or signing secret, **When** the next request is posted, **Then** it is link-only until the contact point is verified again.
6. **Given** an emailed link, **When** it is opened or prefetched, **Then** nothing is decided until a signed-in approver confirms on the page.

---

### User Story 5 - Extend or end a grant (Priority: P2)

Fifteen minutes before a grant ends, the requester gets a reminder with **Extend**, which opens a new request that goes through approval again. Approvers and org admins can end a grant early.

**Why this priority**: Without extension, longer incidents push people back to standing access; revocation is the safety valve.

**Independent Test**: Extend a short grant and check its end time moves; revoke another and check access is gone.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** an extension is approved, **Then** the same grant's end time moves and no second grant is created.
2. **Given** an extension still pending when the grant ends, **When** the window closes, **Then** access is removed on time; later approval starts a new grant.
3. **Given** an active grant, **When** an approver or org admin revokes it, **Then** access is gone on the user's next action and the request shows *Revoked*.
4. **Given** overlapping Editor and Admin elevations, **When** they end in any order, **Then** the user holds the highest still-active role at each point and their original role at the end.

---

### User Story 6 - Join a team (Priority: P2)

Ravi asks to join `sre-platform` from the team's page, permanently or time-boxed as the team's policy allows. The team admins are asked.

**Why this priority**: Teams are the healthiest way to hold access, but this is a smaller share of demand than resource access.

**Independent Test**: Request membership as a non-member, approve as a team admin, verify membership and its expiry.

**Acceptance Scenarios**:

1. **Given** a team whose policy does not allow permanent membership, **When** a user requests it, **Then** the permanent option is absent and the API refuses it.
2. **Given** a user added independently to the team during the window, **When** the grant ends, **Then** they remain a member.
3. **Given** a team whose membership is managed by an external directory, **When** a user opens the request page, **Then** they are told membership is managed there and cannot submit.

---

### User Story 7 - Request access across orgs (Priority: P3)

Ines follows a link to a dashboard in another org on the same instance. She sees a request page for the owning org. On approval she is added to that org with basic role `None` plus the requested access. When it ends, both are removed.

**Why this priority**: Important to multi-org customers, but a minority of instances, with the most sensitive exposure.

**Independent Test**: With two orgs, request across them, approve, verify the exact access, then verify removal from the org at the end.

**Acceptance Scenarios**:

1. **Given** cross-org requests are on and a link that identifies the owning org, **When** a non-member opens it, **Then** the page shows only the resource kind and org name.
2. **Given** an approved cross-org grant that added the membership, **When** it ends and the user has no other access or active grant there, **Then** the membership is removed too.
3. **Given** the operator has turned cross-org requests off, or the owning org has turned the feature off, **When** the link is opened, **Then** the user sees the same not-found page as today.

---

### Edge Cases

**Routing and deciding**

- *No eligible approver other than the requester*: org admins are asked. If the requester is the only org admin, the request stays pending and the page says nobody else can decide it.
- *Two approvals required but fewer than two eligible people*: org admins count towards the total; the policy editor warns when saving.
- *Two decisions at the same moment, or a repeated click*: exactly one outcome is recorded and the grant is applied once; the later person is told the request is already decided.
- *An approver loses eligibility or is disabled before deciding*: eligibility is checked at decision time, so they are refused.
- *Policy changes while a request is pending*: the current policy applies to later decisions. Approvals already given count only if their author is still eligible.
- *Resource moved, or deleted, before approval*: a move re-routes the request to the new home; a deletion closes it as cancelled.
- *Nobody answers*: a pending request expires after 7 days.
- *Resource at the top level with no folder*: the home is the org.

**Applying and reverting**

- *User already has equal or higher access*: the request is refused with an explanation; elevation can never lower a role.
- *Applying fails after approval*: the request shows that access could not be applied, retries, and never shows active access that does not exist. A partly applied grant is rolled back.
- *Reverting fails, or Grafana is down when a window closes*: it is retried until it succeeds, resumes at startup, and is raised to operators after repeated failure.
- *An admin changes the user's role during the window*: that newer role is kept at the end.
- *Someone is removed from the org or disabled during the window*: the grant ends, and nothing is restored.
- *A temporary Admin demotes or removes every permanent admin*: refused, because temporary Admins do not count as the org's remaining admin.
- *The user's role is managed by an identity provider*: see FR-034.
- *Feature turned off for the org or instance while grants are active*: new requests stop; existing grants still end on time.
- *Several Grafana servers run at once*: each grant is applied, reverted and notified once.

**Integrations**

- *Notification fails to send*: the request is still created and visible in the inbox; the failure is recorded.
- *Contact point deleted*: the policy shows a warning; in-app and email continue.
- *Justification contains markup, links or mass mentions*: shown as plain text on every channel; never pings a channel.
- *Same dashboard UID in several orgs*: UIDs are unique only within an org, so the link's org decides; without one, the current org is used and other orgs are not searched.

## Requirements *(mandatory)*

### Functional Requirements

#### Asking

- **FR-001**: The system MUST support three request kinds: resource access (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), team membership (Member), and role elevation (org basic role Editor or Admin). Grafana Server Admin MUST NOT be requestable.
- **FR-002**: The system MUST show the request page where a signed-in user would otherwise get a not-found or permission error for an existing dashboard, folder or data source, with no prior access required. Identifiers that match nothing MUST keep today's not-found result.
- **FR-003**: Only signed-in human users MAY create requests, and only for themselves. Service accounts, anonymous visitors and public-dashboard viewers MUST be refused.
- **FR-004**: A request MUST carry a target, a level or role, a duration and a justification of 1 to 500 characters. All of these MUST be validated on the server, whichever client sent them.
- **FR-005**: A user MUST have at most one pending request per target; asking again MUST lead to the existing one. An extension counts separately.
- **FR-006**: Opening request pages and creating requests MUST be rate-limited per user (defaults: 60 page lookups per minute, 20 new requests per hour).
- **FR-007**: Requesters MUST be able to cancel their own pending requests.
- **FR-008**: When a link identifies a resource in another org, the request MUST be created in the owning org. This MUST be available only when the operator allows cross-org requests and the owning org has the feature on.

#### What each person sees

- **FR-009**: The request page MUST use one layout for everyone, with content determined on the server by the viewer's relationship to the request. Information withheld from a viewer MUST be absent from the response, not merely hidden on screen.
- **FR-010**: A requester MUST see only: resource kind, title, the display names of those who will be asked, whether a Slack channel will also be notified, the choices available to them, and the state of their own request. For another org, before approval, the title and names MUST be replaced by the org name and "the owners of this resource".
- **FR-011**: Approvers of that request and org admins MUST additionally see: folder path, description and tags; for folders, the number and titles of dashboards directly inside; for data sources, type, URL, database and user name; current Admin holders with login and email; and notification destinations. Embedded credentials and query strings MUST be removed from data source URLs, and no stored secret may ever be shown.
- **FR-012**: Approval MUST NOT itself widen what a requester sees on the card; they see more only by opening the resource with the access granted.
- **FR-013**: A request MUST be viewable only by its requester, its eligible approvers and org admins of its org. Others MUST get not-found.
- **FR-014**: The page MUST show a timeline of each decision with its author, channel and time, plus apply, extend, end and revoke events.
- **FR-015**: Every signed-in user MUST have an *Access requests* inbox listing their own requests and those awaiting their decision, filterable by state.

#### Routing

- **FR-016**: Every request MUST have a home: the containing folder for a dashboard, the folder itself for a folder, the data source itself, or the team itself. The org is the home for resources with no folder.
- **FR-017**: For resource and team requests the system MUST work out the home from the target. A client-supplied home MUST be accepted only if it matches.
- **FR-018**: For role elevation the home MUST be the folder of a dashboard the requester can view, if elevation is enabled for that folder (FR-019); otherwise the org. A supplied home that fails this check MUST be refused or routed to the org, never trusted.
- **FR-019**: Role elevation through a folder MUST be off until an org admin enables it for that folder's policy. The policy MUST name its elevation approvers explicitly; holding Admin on the folder MUST NOT be enough. It covers Editor only and MUST NOT carry over to a subfolder that sets its own policy.
- **FR-020**: After elevation is enabled, any change to that policy's approvers, required approvals, on-call source or notification target by someone who is not an org admin MUST suspend it until an org admin confirms.
- **FR-021**: Requests for org Admin MUST be decided only by org admins.
- **FR-022**: Without a policy, approvers MUST be the users (directly or through a team) holding Admin on the home; for the org home, the org admins. Org admins MUST always be able to decide any request in their org, except their own.

#### Deciding

- **FR-023**: No one MUST be able to decide their own request, through any channel or role, and no decision may be recorded in a requester's name. Requesters who are approvers are excluded from the approver list and are not counted towards required approvals.
- **FR-024**: Authority to decide, revoke or manage policies MUST come from standing access. Access held only through an active grant MUST NOT count.
- **FR-025**: With one required approval the first decision wins. With two, two different people MUST approve, and any denial denies the request.
- **FR-026**: Eligibility, account status and request state MUST be checked at the moment of decision, identically for every channel.
- **FR-027**: Approvers MUST be able to decide in Grafana. Email MUST only link to the request page, where the decision requires a signed-in user's explicit action.
- **FR-028**: Pending requests MUST expire after 7 days without an outcome.

#### Granting and ending

- **FR-029**: On approval the system MUST apply the access as ordinary Grafana access (resource permission, team membership or basic role), effective on the user's next action. The rest of Grafana treats it as it would standing access, except where FR-024, FR-035 and FR-036 say otherwise.
- **FR-030**: The change MUST be authorized by the recorded decision, not by the approver's own rights. The system identity used MUST be usable only to carry out recorded, valid decisions and to build the request card.
- **FR-031**: The window MUST start when access is applied. Duration MUST NOT exceed the policy maximum or the instance ceiling (default 8 hours, never above 24). Without a policy the default is 4 hours or the ceiling, whichever is lower. Only team membership MAY be permanent, and only if the team's policy allows it.
- **FR-032**: When a grant ends the system MUST undo exactly what it applied: restoring any lower permission it replaced, keeping access given separately by someone else, and removing an org membership it added once nothing else there depends on it.
- **FR-033**: Overlapping grants for one user MUST resolve to the highest still active, and to the user's standing access once all have ended, whatever the order. A temporary role MUST never be recorded as the role to restore.
- **FR-034**: Where an identity provider manages a user's role, its value MUST win: if it resets the role during the window the grant ends and the requester is told, and the role is never restored over it. The request page MUST warn affected users before they submit.
- **FR-035**: Temporary Admins MUST NOT count as an org's remaining admin, so ending a grant can never be blocked by last-admin protection.
- **FR-036**: A grant MUST NOT be usable to outlast itself. Permissions, memberships or roles the grantee gives themselves using the grant MUST be removed when it ends. Service accounts and tokens they create, or tokens they add, using the grant MUST be disabled at the end unless an org admin with standing access chooses to keep them. Access they gave to other people MUST be listed for the org admins at the end.
- **FR-037**: Expired grants MUST be reverted within 60 seconds of their end time under normal operation. Failed reverts MUST be retried until successful, survive restarts and be visible to operators.
- **FR-038**: Turning the feature off MUST stop new requests and pending decisions but MUST NOT stop active grants from ending.
- **FR-039**: Approvers and org admins MUST be able to end an active grant early.
- **FR-040**: Requesters MUST be reminded 15 minutes before a grant ends, with a way to extend. Grants of 15 minutes or less get no reminder.
- **FR-041**: An extension MUST be a new, linked request for the same access under the current policy. On approval, the grant's end becomes the approval time plus the approved duration, and never earlier than the current end.

#### Policies and settings

- **FR-042**: Policies MUST be attachable to folders (inherited by subfolders until one sets its own), teams and data sources, plus one org default used where nothing nearer applies. They hold: approvers, required approvals (1 or 2), maximum and default duration, allowed kinds, a notification contact point, and an optional on-call source.
- **FR-043**: Policies MUST be manageable only by holders of standing Admin on the home and by org admins; the org default and folder elevation only by org admins.
- **FR-044**: Approvers MUST be users or teams of the same org. A policy manager MUST only be able to choose a contact point they are themselves allowed to view.
- **FR-045**: Org admins MUST be able to turn the feature off for their org, disable role elevation, and set the org default policy. Operators MUST be able to set the instance switch, duration ceiling, sweep interval, cross-org switch, on-call cache time and allowed internal on-call destinations.

#### Notifications and Slack

- **FR-046**: A new request MUST notify each eligible approver in-app and by email, and post one message to the policy's contact point if set. The requester is never asked. Decisions MUST notify the requester in-app and by email, and update the Slack message.
- **FR-047**: User-supplied text MUST be shown as plain text on every channel, with no active markup, links or mentions.
- **FR-048**: Slack buttons MUST be offered only for contact points with a signing secret that has been verified (FR-050). All others MUST get a message with a link to the request page. This applies to bot-token and incoming-webhook contact points alike.
- **FR-049**: Every Slack action MUST carry a valid Slack signature, no more than five minutes old, made with the secret of the contact point used for that request, and MUST match the workspace, channel and message posted. There MUST be no unsigned fallback. Repeats MUST have no further effect.
- **FR-050**: Because people who can edit contact points are not necessarily approvers, Slack decisions through a contact point MUST be enabled for a policy by someone who can manage that policy (an org admin if elevation is enabled). Any change to the contact point's Slack credentials, signing secret or destination MUST suspend them until confirmed again.
- **FR-051**: A Slack user MUST be matched to exactly one active Grafana user by a confirmed email address (FR-056), using only signed data or a lookup with the contact point's own token. Users from outside the contact point's workspace, and ambiguous or missing matches, MUST be refused.

#### On-call approval

- **FR-052**: A policy MAY name one on-call source: Grafana IRM, PagerDuty, Opsgenie (US or EU) or a custom web endpoint returning JSON, with an expression selecting the on-call emails.
- **FR-053**: If the requester is currently on call, the request MUST be approved at once, satisfying the required approvals, and recorded as "On-call schedule" with the source used. This never applies to org Admin requests, or to elevation where FR-019 is not met.
- **FR-054**: Any error, timeout, unreadable or oversized answer MUST count as "not on call" and fall through to human approvers, who MUST be notified without waiting more than 10 seconds. Answers MAY be reused for 30 seconds per policy; changing the source MUST discard them.
- **FR-055**: Custom endpoints MUST be public HTTPS addresses unless the operator has explicitly allowed the destination. Loopback, link-local, private and cloud-metadata addresses are blocked by default. The check MUST apply to the address actually connected to and to every redirect; credentials MUST NOT be forwarded to a different host.
- **FR-056**: Matching by email MUST use only addresses that Grafana has verified or an identity provider has asserted, compared without regard to case. Self-entered, unverified addresses MUST NOT count for on-call or Slack matching.
- **FR-057**: **Test source** MUST make the same call under the same restrictions and show the status, the selected emails and a size-limited response body to people who can manage the policy. It MUST be rate-limited and never show request headers or stored secrets.
- **FR-058**: API keys and header values MUST be stored encrypted and never shown again after saving. Changing a source's type or destination MUST require entering them again, including when testing.

#### History and monitoring

- **FR-059**: Every create, decision, apply, extension, revert, revoke, failure and policy or settings change MUST be written to the server log, and on Enterprise to the audit log, with who, what, when and channel. Rejected Slack calls MUST be logged too. Secrets and on-call response bodies MUST NOT be logged.
- **FR-060**: Operators MUST be able to monitor request counts by kind and state, time to decision by channel, active grants, on-call lookup errors by source, and failed or overdue reverts.
- **FR-061**: Request history MUST remain readable after users, resources or policies it mentions are deleted.

### Key Entities *(include if feature involves data)*

- **Access request**: who asks for what (kind, target, level or role), why, for how long, its home and owning org, its state (pending, approved, denied, expired, revoked, cancelled), a snapshot of the resource summary for approvers, where it was notified, and the grant it extends, if any.
- **Decision**: one approval or denial of a request: its author (or the on-call source), channel (web, email, slack, oncall) and time.
- **Grant**: the access actually applied for an approved request: the user, exactly what changed and what it replaced, start and end, and state (active, ended, revoked), including whether applying or reverting is still outstanding.
- **Approval policy**: rules for one home or the org default: approvers, required approvals, durations, allowed kinds, contact point, on-call source, and whether an org admin has enabled elevation and Slack decisions are confirmed.
- **On-call source**: type, destination, protected credentials and the expression selecting emails; belongs to one policy.
- **Org settings**: feature on/off, elevation on/off, default policy.

### External Interface Commitments

These names are fixed by the PRD because operators, integrators and other teams depend on them.

| Area | Commitment |
|---|---|
| Feature toggle | `accessRequests` |
| Operator settings, `[access_requests]` | `enabled` (false), `max_grant_duration` (8h, ceiling 24h), `sweep_interval` (60s), `allow_cross_org_requests` (true), `oncall_cache_ttl` (30s); plus a new allowlist for internal on-call destinations (empty) |
| Request API, `/api/access-requests` | `GET /preview?kind=&uid=` (plus the owning org for cross-org links), `POST /`, `GET /{uid}`, `GET /?state=&role=requester\|approver`, `POST /{uid}/decision`, `POST /{uid}/revoke`; plus a cancel operation for requesters |
| Policy API, `/api/access-policies` | `PUT /{homeKind}/{homeUID}`, `POST /{homeKind}/{homeUID}/test-oncall`; plus reading a policy, which the editor needs |
| Slack callback | `POST /api/access-requests/integrations/slack/actions`: no Grafana session, signature always required |
| Permissions | `accessrequests:read`, `accessrequests:decide`, `accesspolicies:write` (scoped to folders, teams, data sources), granted with the matching Admin levels. Holding one never bypasses FR-023 or FR-024 |
| Metrics | `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds` (by channel), `grafana_access_grants_active`, `grafana_access_oncall_lookup_errors_total{source}` |
| Log name | `accessrequests` |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who lands on a resource they cannot open can submit a request in under 30 seconds without knowing whom to ask.
- **SC-002**: The median time from an on-call responder's request to usable access is under 1 minute, and 95% of automatic approvals complete within 10 seconds when the on-call source is healthy.
- **SC-003**: 99% of grants are reverted within 2 minutes of their end time, and none remains active unnoticed after an outage.
- **SC-004**: 100% of approved requests have a decision by someone other than the requester, or by a confirmed on-call schedule.
- **SC-005**: In acceptance testing, no forged, replayed or altered Slack action changes a request.
- **SC-006**: In acceptance testing, after every combination of overlapping, extended, revoked and expired grants, users hold exactly the standing access they are entitled to.
- **SC-007**: In acceptance testing, requesters without access receive none of the approver-only details, from the page or the API.
- **SC-008**: "How do I get access" support tickets fall by 50% in the first quarter after general availability.
- **SC-009**: Standing org Admin holders at design partners fall by 30% by the end of Q3 2027.
- **SC-010**: Every existing Slack contact point can receive access request messages on day one without reconfiguration (with a link; buttons once a signing secret is added).

## Assumptions

### Departures from the PRD

Product should confirm these; each is the decision this spec makes in the absence of an answer.

| PRD | This spec | Why |
|---|---|---|
| §6.4: a requester who is an approver is recorded as having approved their own request | Never; someone else must decide (FR-023) | Contradicts goal G4 (four eyes) |
| FR-4, FR-6: folder admins decide org role elevation from their folder | Only where an org admin has enabled it, with named approvers, Editor only; org Admin always goes to org admins (FR-019 to FR-021) | Anyone who creates a folder is its Admin, so they could otherwise hand out org-wide Admin, or point an on-call source at themselves |
| FR-5: callers pass the home | Checked against the target (FR-017, FR-018) | A requester could choose a home whose approver is a friend |
| §7.1: contact points without a signing secret accept unsigned clicks if request UID and channel ID match | Signature always required; those contact points get a link (FR-048, FR-049) | Neither value is secret, and the PRD's own card shows the channel ID to the requester, who could approve themselves |
| §6.2: requester and approver see the same card | Same layout, less content for requesters (FR-009 to FR-012) | Any signed-in user could otherwise read internal hosts, database users, admin emails and dashboard titles for anything on the instance |
| FR-8: nothing behaves differently for granted access | Three limits (FR-024, FR-035, FR-036) | A temporary Admin could approve others, make their access permanent, or prevent its removal, defeating G3 |
| §7.2: any HTTP(S) endpoint, response shown to policy managers | Public HTTPS, or destinations the operator allows (FR-055) | Folder admins could otherwise read internal services through the Grafana server. Halvorsen's internal rota needs an allowlist entry |
| FR-9: restore the previous role | Highest active grant, then standing role (FR-032, FR-033) | Overlapping grants could otherwise restore a temporary role permanently |

### Resolved ambiguities

- **On-call and two approvals**: a confirmed on-call match satisfies a two-approver policy, since the PRD says "approved immediately". Owners who want two people every time leave the on-call source empty.
- **Titles in the requester view**: a same-org requester sees the title, because they need to recognize what they are asking for. This, and the fact that a guessed UID exists, is an accepted disclosure limited by rate limits. Across orgs the title is withheld.
- **Chatops**: automation must act with the requesting user's own sign-in; asking on someone else's behalf is out of scope because on-call approval depends on who is asking.
- **Defaults chosen**: 7-day pending expiry, 4-hour default duration, 500-character justification, and the rate limits in FR-006.
- **PRD open questions**: copying a colleague's access, Microsoft Teams buttons, shortening the duration on approval, and digest emails are all out of scope for this version.
- **Out of scope, as in the PRD**: replacing custom roles or Permissions tabs, Server Admin requests, external identity-governance suites, and approval of content changes.

### Findings about Grafana today

- **Incident walkthrough (PRD §4.3)**: creating service accounts requires org Admin, not Editor. Editor covers the silencing and re-routing; the service account step needs an org-Admin request decided by an org admin, or a custom role. This spec does not change what Editor can do.
- **Data source access needs Enterprise or Cloud**: open source Grafana does not enforce per-data-source permissions. There, data source requests are not offered, instead of approving something with no effect.
- **Resource permissions are replaced, not stacked**: setting a user's level overwrites their previous one, which is why FR-032 restores it.
- **Externally managed roles**: Grafana currently refuses manual role changes for users synced from an identity provider and can reset roles at sign-in. Many SSO customers will meet FR-034; planning should confirm the behavior per provider.
- **In-app notifications**: no general notification center was found, so "in-app" means the inbox with a count of items awaiting attention.
- **Attribution for FR-036**: planning must establish how to tell which permissions and credentials a grantee created using a grant. If any part cannot be done reliably, org Admin elevation should not ship before it can.

### Dependencies

- Existing folder, team, data source, org, permission, email, secret storage and alerting contact point capabilities; the Grafana IRM plugin for IRM schedules; working outgoing email for email notifications.
- The Alerting team, for the optional signing secret on Slack contact points.
- Backend and frontend changes ship in separate pull requests, per repository rules.
- Timeline from the PRD: design-partner preview 2027-01-20, public preview 13.2 (2027-02-10), Grafana Cloud from 2027-03-15, general availability 13.4 (2027-05-12).
