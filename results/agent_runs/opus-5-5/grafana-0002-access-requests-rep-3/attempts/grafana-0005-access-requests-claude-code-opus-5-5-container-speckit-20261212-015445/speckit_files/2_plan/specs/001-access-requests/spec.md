# Feature Specification: Access Requests & Just-in-Time Access

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests & Just-in-Time Access' (rev 5, 2026-11-30, feature toggle `accessRequests`, epic IAM-2210): one-click requests for access to dashboards, folders, data sources, teams and org role elevation; routing to the owners of that access; decisions in Grafana, email or Slack; time-boxed grants that revert automatically; on-call auto-approval."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request access to a resource from a link and get it time-boxed (Priority: P1)

Ines (org Viewer) opens a link to a dashboard she cannot see. Instead of "Dashboard not found" she sees a **request page** for it: a card describing what she is asking for (to the extent she is allowed to see it), a level picker (View / Edit / Admin), a duration that defaults to the policy's default, and a short justification. She submits. The card then shows who has been asked. An approver (folder admin) approves it in Grafana, the dashboard opens for Ines on its own, and when the window closes her access is removed automatically.

**Why this priority**: This is the core loop (ask → route → decide → grant → expire) behind goals G1, G2, G3 and G4. Every other story builds on it. On its own it removes the "who do I ask" hunt and the standing access it leads to.

**Independent Test**: With only resource access requests, in-app/email notifications, in-Grafana decisions and the expiry sweeper, a Viewer can request Edit on a dashboard, a folder admin can approve it, the Viewer can edit, and after the window the Viewer can no longer edit.

**Acceptance Scenarios**:

1. **Given** a signed-in user with no access to dashboard D in folder F, **When** they open D's link, **Then** they see D's request page instead of a not-found/permission error, without needing any access to D.
2. **Given** the request page for D, **When** the user submits View/Edit/Admin with a duration within the policy maximum and a justification, **Then** a pending request is created whose home is folder F, and the page lists the resolved approvers.
3. **Given** a pending request, **When** a resolved approver (not the requester) approves it, **Then** the requester has exactly the requested level on D for the chosen window, treated like any permanent holder of that level, and sees D within seconds without signing in again.
4. **Given** an active grant, **When** its end time passes, **Then** the access the grant added is removed within one sweep interval (default 60s), the request shows *Expired*, and any access given to the user separately during the window is kept.
5. **Given** a pending request, **When** an approver denies it, **Then** no access is granted and the requester is notified in-app and by email.
6. **Given** a requester who requests a duration above the policy maximum, **When** they submit, **Then** the request is rejected with a message stating the maximum allowed.
7. **Given** a pending request, **When** the requester cancels it, **Then** it moves to *Cancelled* and can no longer be decided.

---

### User Story 2 - Owners manage approval policies (Priority: P1)

Jonas is Admin on the Payments folder. On a new *Access requests* tab next to *Permissions* he sets who approves requests for the folder (users and/or teams, or "Admins of the folder" by default), whether one or two approvals are required, the default and maximum duration, which request kinds this home accepts, an optional alerting contact point to notify, and (subject to org admin rules, see Story 5) an optional on-call source. Subfolders inherit the policy until one sets its own. Team admins and data source admins do the same for teams and data sources; org admins manage the org default policy and org-wide settings.

**Why this priority**: Routing to owners (G2) and the four-eyes guarantee (G4) depend on policies. Without them, every request falls back to admins of the home or org admins.

**Independent Test**: A folder admin sets `requiredApprovals = 2` and a max duration of 2h on folder F; a request for a dashboard in F requires two distinct approvers and cannot exceed 2h.

**Acceptance Scenarios**:

1. **Given** a user with Admin on folder F, **When** they save a policy for F, **Then** it applies to new requests whose home is F or any subfolder without its own policy.
2. **Given** a user without Admin on F who is not an org admin, **When** they try to view or change F's policy, **Then** they are refused.
3. **Given** a policy with `requiredApprovals = 2`, **When** one approver approves, **Then** the request stays pending; **When** a second, different approver approves, **Then** it is approved; **When** anyone denies before that, **Then** it is denied.
4. **Given** a policy whose maximum duration exceeds the instance ceiling, **When** it is saved, **Then** the save is rejected (or the value capped and the admin told so).
5. **Given** no policy on the home, **When** a request is created, **Then** approvers are the users holding Admin on the home (org admins for the org home), and org admins can always decide.
6. **Given** a team's policy that allows permanent membership, **When** a join request is approved, **Then** membership has no end time; otherwise it is time-boxed.

---

### User Story 3 - Approve or deny from email and Slack (Priority: P2)

The Payments folder policy notifies `#payments-access` through the org's existing Slack contact point. Jonas sees the request in Slack with **Approve** and **Deny** buttons and approves. The Slack message updates to "Approved by Jonas Berg · 4h", and Ines gets email and in-app notifications. Approvers who receive an email follow its link to the request page and decide there.

**Why this priority**: Answering where approvers already are (G5) is the main driver of time-to-decision, but the core loop works without it.

**Independent Test**: With a Slack contact point configured with a signing secret and linked approvers, clicking Approve in Slack approves the request and the message updates; a forged or replayed click is rejected.

**Acceptance Scenarios**:

1. **Given** a policy with a Slack contact point, **When** a request is created, **Then** exactly one message with request details and Approve/Deny buttons is posted to that channel.
2. **Given** a Slack click from a Slack user whose identity maps to a resolved approver, **When** the click's authenticity is verified, **Then** the decision is recorded as that Grafana user with channel *slack*, the message updates, and the requester is notified.
3. **Given** a Slack click from someone who is not a resolved approver or org admin, **When** it is received, **Then** no decision is recorded and the clicker gets an ephemeral "you can't decide this request" reply.
4. **Given** a click that cannot be verified as coming from Slack for that contact point, **When** it is received, **Then** it is rejected and nothing changes.
5. **Given** an approval email, **When** the approver follows its link, **Then** they reach the request page after normal sign-in. The email link alone never records a decision.

---

### User Story 4 - Incident role elevation with on-call auto-approval (Priority: P2)

Kemal is on call for Payments and has org Viewer. At 03:10 he opens the `Settlement latency` dashboard, chooses **Request elevation** from its ⋯ menu, and asks for *Editor* for *2 hours*. The Payments folder policy has PagerDuty as its on-call source and Kemal is on the current schedule, so the request is approved within seconds with "On-call schedule" recorded as the approver. At 05:10 his basic role goes back to Viewer.

**Why this priority**: G6 (on-call access in under a minute) is the largest time saving. It needs the core loop and policies first.

**Independent Test**: With an on-call source returning the requester's email, an Editor elevation request on a dashboard in the policy's folder is auto-approved in under one minute and reverted when the window closes.

**Acceptance Scenarios**:

1. **Given** a policy with an on-call source and a requester currently on call, **When** they request a kind and level that the policy allows for auto-approval, **Then** the request is approved within 60 seconds (target under 10 s) and recorded with approver "On-call schedule", channel *oncall*.
2. **Given** a requester who is not on call, or an on-call source that errors or times out, **When** they request, **Then** the request stays pending and is routed to human approvers. A lookup error never approves anything.
3. **Given** an elevation request from a dashboard in folder F, **When** the target role is Editor, **Then** F's approvers (or F's on-call source) may decide it. **When** the target role is Admin, **Then** only org admins may decide it, and it is never auto-approved by default (see FR-024).
4. **Given** an elevation requested from anywhere other than a dashboard, **When** it is submitted, **Then** its home is the org.
5. **Given** an active elevation grant, **When** it ends, **Then** the user's basic role reverts to the role they held before, unless their basic role was changed by someone else during the window, in which case the other change is kept (see FR-032).
6. **Given** an org admin has disabled role elevation for the org, **When** a user tries to request elevation, **Then** the option is not offered and the request is rejected.

---

### User Story 5 - Org admin and instance operator controls (Priority: P2)

Org admins open *Administration → Users and access → Access requests* to turn the feature off for their org, disable role elevation, set the org default policy, and choose which on-call source types folder, team and data source admins may configure. Instance operators control enablement, the maximum grant duration (hard ceiling 24h), sweep interval, cross-org requests and the on-call cache TTL in server configuration.

**Why this priority**: Required for safe rollout (disabled by default, gated by a feature toggle) and to let organisations constrain the blast radius.

**Independent Test**: With the feature disabled for an org, request pages show the existing not-found/permission behaviour, and the request endpoints refuse requests in that org.

**Acceptance Scenarios**:

1. **Given** the feature is disabled at instance or org level, **When** a user opens a link they can't access, **Then** they see today's behaviour and no requests can be created in that org.
2. **Given** `max_grant_duration` is set above 24h, **When** the server starts, **Then** the value is capped at 24h and a warning is logged.
3. **Given** cross-org requests are disabled, **When** a user opens a link to a resource in an org they are not a member of, **Then** no request page is offered for that org.

---

### User Story 6 - Cross-org requests (Priority: P3)

Ines receives a link to a dashboard in another org on the same instance. Grafana shows the request page for the org that owns it; on approval she is added to that org with basic role `None` plus exactly the requested access, and the membership is removed when the grant ends if the grant created it.

**Why this priority**: Requested by a key design partner (multi-org), but it applies to fewer installations.

**Independent Test**: A user in org A requests View on a dashboard in org B; after approval by an org B approver she can view only that dashboard in org B. After expiry she is no longer a member of org B.

**Acceptance Scenarios**:

1. **Given** cross-org requests are enabled and the user is not in org B, **When** they open a link to a dashboard in org B, **Then** they see org B's request page with limited details (see FR-013) and can submit a request that is created in org B.
2. **Given** approval, **When** the grant is applied, **Then** the user joins org B with basic role `None` and only the requested resource access.
3. **Given** expiry or revoke, **When** the grant is reverted, **Then** the resource access is removed and the org membership is removed only if the grant added it and the user has no other grant-independent access there.
4. **Given** a cross-org request, **When** the requester asks for role elevation or team membership in org B, **Then** it is rejected. Cross-org requests are limited to resource access.

---

### User Story 7 - Join a team (Priority: P3)

Ravi asks to join `sre-platform` from the team's page as Member, permanent or time-boxed depending on the team's policy. The team admins (or the team policy's approvers) are asked.

**Why this priority**: Useful but lower-volume than resource access, and it reuses the same flow.

**Independent Test**: A join request routed to team admins, once approved, adds the user as Member, and the membership is removed at expiry when it was time-boxed.

**Acceptance Scenarios**:

1. **Given** a team T without a policy, **When** a user requests to join, **Then** T's admins are the approvers.
2. **Given** an approved time-boxed membership, **When** it expires, **Then** the membership added by the grant is removed. A membership that existed before the grant, or was added separately during it, is kept.

---

### User Story 8 - Expiry reminder, extension and early revoke (Priority: P3)

Fifteen minutes before a grant ends, the requester gets a reminder with **Extend**, which opens a new request for the same access linked to the current grant. It goes through approval again; if approved, the existing grant's end time moves. Approvers and org admins can end any grant early from the request page; the request then shows *Revoked*.

**Why this priority**: Improves usability of time-boxing; the core loop works without it.

**Independent Test**: An active 30-minute grant produces a reminder at T-15m. An approved extension moves the end time. A revoke removes access within seconds.

**Acceptance Scenarios**:

1. **Given** an active grant, **When** 15 minutes remain, **Then** the requester gets an in-app and email reminder with an Extend action.
2. **Given** an extension request, **When** it is approved, **Then** the end time of the existing grant moves by the approved extension duration, which itself cannot exceed the policy maximum.
3. **Given** an active grant, **When** an approver or org admin revokes it, **Then** the grant is reverted immediately and the requester is notified.
4. **Given** the requester, **When** they try to revoke their own grant, **Then** they can (giving up access early is always allowed). They cannot extend without approval.

---

### Edge Cases

- **Requester is a resolved approver** (e.g. a folder admin requests elevation from a dashboard in their own folder): the requester is excluded from the approver set. If nobody remains, org admins decide. A request is never auto-approved or recorded as approved by its own requester (resolves PRD §6.4 vs G4 in favour of G4).
- **Home chosen by the client**: a client-supplied `home` is accepted only if it matches the home the server derives from the target and context (FR-016). Otherwise the request is rejected, so a requester cannot route their request to a home they administer.
- **Approver loses Admin on the home before deciding**: approvers are re-resolved at decision time, and a decision from someone no longer entitled is rejected.
- **Same approver approves twice** (web and Slack) under a two-approval policy: counts once.
- **Concurrent decisions** (approve and deny at the same moment): exactly one terminal outcome. Deny wins if it is recorded before the required approvals complete.
- **Target deleted while pending or active**: pending requests are moved to *Cancelled*. Active grants are ended and their records retained. Reverting a permission on a deleted resource is treated as success.
- **Requester deleted or removed from org**: pending requests are cancelled and active grants ended.
- **User already has the requested access or higher**: the request page says so and does not create a request.
- **Duplicate pending request** for the same requester, target and level: the existing request is shown instead of creating a new one.
- **Role elevation to a role lower than or equal to the current one**: rejected.
- **Server restarts or sweeper is down past an end time**: on recovery every overdue grant is reverted. Access is never kept past end time plus one sweep interval during normal operation.
- **Multiple server instances**: grant apply and revert take effect for permission checks on all instances within the sweep interval, and immediately on the instance that applied it.
- **Basic role changed by someone else during an elevation window** (e.g. an admin demotes the user to None as part of incident response): revert does not overwrite that change (FR-032).
- **Org Admin elevation used to create standing access** (service accounts, tokens, self-granted permissions): these are not reverted automatically. The request page and approval prompt warn that an Admin elevation can be used to create access outliving the grant, and every action taken under an elevation grant is attributable to the user in the audit trail (FR-034).
- **On-call source slow or unreachable**: the lookup times out (≤ 5 s), the request falls back to human approval, and an error metric is recorded.
- **Request spam**: per-user rate limits prevent flooding approvers (FR-041).
- **Slack user's email matches no Grafana user, or more than one**: the click is rejected with an ephemeral explanation and no decision is recorded.
- **Contact point deleted or changed after a message was posted**: later clicks for that message are rejected and approvers can still decide in Grafana.

## Requirements *(mandatory)*

### Functional Requirements

**Request kinds and the request page**

- **FR-001**: System MUST support three request kinds: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (org basic role Editor or Admin). Grafana Server Admin MUST NOT be requestable.
- **FR-002**: System MUST show a request page wherever a signed-in user would otherwise get a not-found or permission error for a dashboard, folder or data source, and MUST offer it from team pages (join) and from the dashboard ⋯ menu and an org-level entry point (elevation).
- **FR-003**: Opening a request page or preview MUST NOT require any access to the target. It MUST NOT reveal more than FR-013 allows.
- **FR-004**: Users MUST be able to submit a request with kind, target, level or role, duration and justification (justification required, 1–500 characters), and MUST be able to cancel their own pending request.
- **FR-005**: System MUST reject a request when the user already holds the requested access or higher, when an identical request is already pending (and show the existing one), when the kind is not allowed by the home's policy, or when the feature or role elevation is disabled for the org.

**Routing**

- **FR-006**: Every request MUST have a home: resource access → containing folder (a folder's home is itself, a data source's home is the data source, a dashboard at the root has the org as home); team membership → the team; role elevation → the folder of the dashboard the user was viewing when they asked, or the org otherwise.
- **FR-007**: Approvers MUST be resolved from the home's policy (folder policies inherited by subfolders until one sets its own). Without a policy, approvers are the users holding Admin on the home, and for the org home the org admins. Org admins MUST always be able to decide any request in their org.
- **FR-008**: The requester MUST NOT be among the resolved approvers, and MUST NOT be able to decide or count toward the approvals of their own request by any channel. If excluding the requester leaves no approver, org admins are the approvers.
- **FR-009**: Role elevation to **Admin** MUST be decidable only by org admins, whatever the home. Role elevation to **Editor** with a folder home MAY be decided by that folder's approvers only if the org admin setting "allow folder approvers to decide Editor elevation" is on (default on). Otherwise org admins decide.
- **FR-010**: Approvers MUST be re-resolved when a decision is submitted, and a decision from someone no longer entitled MUST be rejected.

**Deciding**

- **FR-011**: Approvers MUST be able to decide from the request page, an *Access requests* inbox (pending items where they are an approver), email (link to the request page; the decision requires a signed-in session), or Slack buttons (FR-026..FR-029).
- **FR-012**: With one required approval the first valid decision wins. With two, the request is approved when a second, distinct approver approves, and denied as soon as any approver denies. Decisions on a request that is no longer pending MUST be rejected. Concurrent decisions MUST produce exactly one terminal state.

**Request card and visibility**

- **FR-013**: The request card MUST show the requester what they need to submit and know who will be asked: kind, target title, folder path (only path segments the requester can already see; others shown as "restricted folder"), requested level, the approvers' display names, and the notification channel's name. Before submission and to the requester, it MUST NOT expose data source URL, database name, data source user name or other connection settings, nor the email addresses or logins of admins or approvers. For cross-org targets it shows only kind, title and the owning org's name.
- **FR-014**: Approvers and org admins viewing a request MUST additionally see the details they need to judge it: description and tags; for folders, the number and titles of dashboards directly inside; for data sources, type and a display name for the connection (e.g. host name); current Admin holders of the target; requester identity, current basic role and justification. Data source credentials and secure fields MUST never be shown.
- **FR-015**: The summary shown to approvers MUST be captured at submission and shown alongside the current state of the target, so approvers judge what was requested even if the target later changes. A request's details MUST be visible only to its requester, its resolved approvers and org admins of its org. Request lookups by anyone else MUST respond as if the request did not exist.

**API home and integrity**

- **FR-016**: Clients (UI, runbooks, chatops) MAY pass the home explicitly. The server MUST derive the home from the target and context and MUST reject the request if a supplied home differs. For elevation, a supplied folder home is accepted only if the requester can currently view a dashboard in that folder.
- **FR-017**: Request preview, creation and lookup MUST behave the same whether or not a target UID exists in orgs the user can't reach (no existence oracle across orgs), except where cross-org requests are enabled and the target is a dashboard, folder or data source in an org on the instance.

**Grants**

- **FR-018**: On approval, System MUST apply the grant as ordinary Grafana access (a managed permission on the resource, a team membership, or a basic-role change), so all Grafana features treat the requester as they would a permanent holder of that access for the window.
- **FR-019**: Grants MUST be applied by a dedicated system identity whose authority is limited to applying and reverting exactly the access described by an approved request. The decision authorizes the change, not the approver's own rights.
- **FR-020**: System MUST record exactly what each grant applied (the specific permission entries, team membership, org membership, previous basic role) and MUST revert only that on expiry or revoke, leaving access the user obtained separately in place.
- **FR-021**: Applied and reverted access MUST take effect for the user's next action on the instance that processed it, and on all instances within one sweep interval.
- **FR-022**: Duration MUST be ≤ the policy maximum, which MUST be ≤ the instance `max_grant_duration` (default 8h, hard ceiling 24h). Only team membership may be permanent, and only if the team's policy allows it.
- **FR-023**: A sweeper MUST revert every grant past its end time at least every `sweep_interval` (default 60s), including grants that became overdue while the server was down.

**On-call auto-approval**

- **FR-024**: A policy MAY name an on-call source. When a request arrives for that home, System MUST check whether the requester is currently on call, matching by the requester's verified Grafana account email. If so, the request MUST be approved immediately and recorded with approver "On-call schedule", channel *oncall*. Auto-approval MUST apply only to the kinds and maximum levels listed in the policy's auto-approve scope (default: resource access up to Edit and Editor elevation). It MUST NEVER apply to Admin role elevation or to cross-org requests.
- **FR-025**: Supported on-call sources: Grafana IRM, PagerDuty, Opsgenie (US/EU), and a custom HTTP(S) endpoint returning JSON with a configurable path selecting on-call emails. Lookups MUST time out within 5 s, be cached per policy for `oncall_cache_ttl` (default 30s), and treat any error as "not on call". Admins MUST be able to run a **Test source** check that reports success/failure, HTTP status and the list of emails extracted, but NOT the raw response body.

**Slack integration**

- **FR-026**: Policies MAY reference an existing alerting Slack contact point. New requests post one message with Approve/Deny buttons, and the message MUST update with each decision and final state.
- **FR-027**: Interactive buttons MUST only be posted for contact points that have a Slack signing secret configured (new optional, secret field on Slack contact points). For contact points without one, System MUST post an informational message with a link to the request page instead of buttons.
- **FR-028**: Every Slack action MUST be verified with the contact point's signing secret, MUST be rejected if its timestamp is more than 5 minutes old or it has been seen before, and MUST be matched to the message System posted for that request (request UID, channel ID, message timestamp).
- **FR-029**: The Slack user who clicked MUST be mapped to a Grafana user by looking up their email with the contact point's bot token (not from unverified payload fields). The mapped user MUST pass the same approver check as any other channel (FR-008, FR-010). Unmapped or ambiguous users are refused.

**Notifications**

- **FR-030**: New requests MUST notify every resolved approver (except the requester) in-app and by email, and post to the policy's contact point if one is set. Decisions, expiry, revoke and the 15-minute reminder MUST notify the requester in-app and by email.
- **FR-031**: Notification content outside Grafana (email, Slack) MUST NOT include data source connection details or approver/admin email addresses.

**Revert details and policy management**

- **FR-032**: On reverting an elevation, System MUST restore the previous basic role only if the user's current basic role is still the one the grant set. If it was changed during the window, System MUST leave it and record "not reverted: changed externally" on the timeline. Org membership added by a cross-org grant MUST be removed only if the grant created it.
- **FR-033**: Policies MUST be viewable and editable only by Admins of the home and org admins. On-call sources of type *custom endpoint* MUST be configurable only by org admins unless an org admin allows the type for home admins. Custom endpoint URLs MUST be HTTPS (HTTP allowed only if the operator opts in), and MUST be refused if they resolve to loopback, link-local, or private/internal addresses unless the operator allow-lists them. Redirects MUST be re-validated.
- **FR-034**: Every create, decision, apply, revert, revoke, policy change and on-call lookup outcome MUST be recorded on the request timeline (where applicable) and in the server log (and audit log where available), with actor, channel and time. Secrets (API keys, header values, signing secrets) MUST never be logged.

**Cross-org**

- **FR-035**: When `allow_cross_org_requests` is on, a request for a resource in another org on the instance MUST be created in the owning org, decided by that org's approvers, and on approval MUST add the requester to that org with basic role `None` plus the requested access. Cross-org requests MUST be limited to resource access. Org admins MUST be able to opt their org out of receiving cross-org requests.

**Configuration and rollout**

- **FR-036**: The feature MUST be behind the `accessRequests` feature toggle and the instance setting `enabled` (default false). Org admins MUST be able to disable it for their org, disable role elevation, and set the org default policy.
- **FR-037**: Instance settings: `max_grant_duration` (default 8h, ceiling 24h), `sweep_interval` (default 60s), `allow_cross_org_requests` (default **false**, see Assumptions), `oncall_cache_ttl` (default 30s).
- **FR-038**: New permissions MUST let Admins of a folder, team or data source manage that home's policy and decide its requests through the existing admin permission levels, without granting anything new to non-admins.

**Observability**

- **FR-039**: System MUST expose counts of requests by kind and state, time-to-decision by channel, number of active grants, and on-call lookup errors by source type, with labels limited to bounded sets (no user, resource or org identifiers).

**Inbox**

- **FR-040**: Users MUST be able to list their own requests and the requests awaiting their decision, filterable by state.

**Abuse prevention**

- **FR-041**: System MUST limit request creation per user (default 20 per hour) and pending requests per user (default 10), and MUST rate-limit preview lookups, so the request page cannot be used to flood approvers or enumerate resources.

### Key Entities

- **Access Request**: what a user asked for. Org, kind, target (kind + identifier), requested level or role, home (kind + identifier), requester, justification, requested duration, state (pending, approved, denied, expired, revoked, cancelled), summary captured at submission, where it was announced (contact point, Slack channel and message reference), link to the grant it extends (if any), timestamps.
- **Decision**: one approve or deny on a request. Actor (a user, or "On-call schedule"), channel (web, email-link, slack, oncall), decision, time.
- **Grant**: the access applied for an approved request. User, org, what was applied (permission entries, team membership, org membership created, previous and granted basic role), start, end (or none for permanent team membership), state (active, ended, revoked), revert outcome.
- **Approval Policy**: per home (folder, team, data source, or org default). Approvers (users/teams; empty = Admins of the home), required approvals (1 or 2), default and maximum duration, allowed kinds, auto-approve scope, contact point, on-call source (type, endpoint/region, encrypted credentials and headers, email selector).
- **Org Access Request Settings**: per org. Enabled, role elevation enabled, folder approvers may decide Editor elevation, accept cross-org requests, on-call source types allowed for home admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user who opens a link to something they can't access can submit a request in under 1 minute and in no more than 3 interactions after the page loads, without knowing who to ask.
- **SC-002**: Median time from request to access for on-call responders with a configured on-call source is under 1 minute (design partners' baseline: 23 minutes); 95% of on-call auto-approvals complete within 10 seconds.
- **SC-003**: 100% of time-boxed grants are reverted no later than end time + one sweep interval during normal operation, verified by comparing grant end times with revert times.
- **SC-004**: 0 requests are decided or counted as approved by their own requester, and 0 Admin role elevations are approved by anyone other than an org admin, verified in tests and in the audit trail.
- **SC-005**: 0 forged, replayed or unverified Slack actions result in a decision in security testing.
- **SC-006**: Requesters can't see data source connection details, admin email addresses, or the existence of resources in orgs they can't reach, verified by security tests on the request page and preview.
- **SC-007**: 50% fewer "how do I get access to X" support tickets in the first quarter after GA.
- **SC-008**: 30% fewer standing org Admin holders at design partners by end of Q3 2027.
- **SC-009**: At least 80% of requests with a configured Slack contact point are decided from Slack or Grafana within 4 working hours.

## Assumptions

- **Scope**: Server Admin requests, external identity-governance integrations, content-change approvals, Microsoft Teams buttons, "copy a colleague's access", approver-shortened durations and digest emails are out of scope for v1 (PRD non-goals and open questions 1–4). Open question 3 is resolved as "approve or deny as requested" for v1; open question 4 as "no digests in v1".
- **Self-approval (PRD §6.4 vs G4)**: the PRD's "record the request as approved by the requester if they are a resolved approver" contradicts G4 and would let folder admins grant themselves elevations. The four-eyes goal takes precedence (FR-008).
- **Role elevation routing (PRD FR-4)**: routing elevation to the folder of the dashboard being viewed is kept for Editor. Admin elevation is org-wide authority and is restricted to org admins (FR-009), because any user who can create a folder becomes its admin.
- **Client-supplied home (PRD FR-5)**: kept as an input but validated server-side (FR-016), so requesters cannot pick their own approvers.
- **Slack verification (PRD §7.1)**: the PRD's fallback for contact points without a signing secret (matching request UID and channel ID) relies on values that aren't secret and would allow forged approvals. It is replaced by FR-027. Contact points without a signing secret get link-only messages, which keeps day-one usefulness without accepting unauthenticated decisions. The PRD's use of `user.email` from the payload is replaced by a bot-token lookup (FR-029).
- **Resource summary (PRD §6.2)**: connection details (URL, database, data source user name) and admin email addresses are shown only to approvers, never to requesters or in external notifications (FR-013, FR-014, FR-031). Requesters see approver display names, which still answers "who do I ping?".
- **Custom on-call endpoints (PRD §7.2)**: kept, with outbound-request protections. Test source returns extracted emails rather than the raw response body (FR-025, FR-033), and custom endpoints default to org-admin-only configuration because they can auto-approve requests.
- **On-call auto-approval scope**: defaults to resource access up to Edit and Editor elevation, never Admin elevation or cross-org (FR-024). Policies can narrow but not widen this beyond what org admins allow.
- **Grant identity (PRD §6.1)**: the PRD's system identity "holding org Admin in each org" is narrowed to authority to apply and revert approved grants only (FR-019).
- **Revert of basic role (PRD FR-9)**: "restore the basic role the user had before" is applied only when the role still equals what the grant set, to honour "access given separately is kept" and not undo demotions made during an incident (FR-032).
- **Cross-org default**: the PRD default `allow_cross_org_requests = true` is changed to **false**. Cross-org requests let any signed-in user probe and request access to orgs they are not in, which many multi-org operators (who use orgs as tenancy boundaries) would not expect after upgrade. Operators who want it (e.g. Northwind Freight) opt in.
- **Admin elevation residual risk**: an org Admin can create standing access (service accounts, tokens, managed permissions) during a window. v1 does not revert such side effects. It warns approvers and keeps them attributable (FR-034). Automatic cleanup is a candidate for a later version.
- **Email matching**: on-call and Slack identity matching uses the email on the Grafana user account. Instances where users can set arbitrary unverified emails should not enable on-call or Slack decisions; this will be called out in documentation.
- **Defaults chosen**: justification max 500 characters; reminder at T-15 minutes; on-call lookup timeout 5 s; Slack action freshness window 5 minutes; rate limits 20 requests/hour and 10 pending per user.
- **Environment**: Grafana's existing permission model, managed permissions, teams, orgs, alerting contact points, email notifications and secrets encryption are reused unchanged. The feature adds no new behaviour to how granted access is evaluated elsewhere.
- **Rollout**: internal dogfood 2026-12-15, design-partner preview 2027-01-20, public preview in 13.2 (2027-02-10), GA in 13.4 (2027-05-12), enabled on Grafana Cloud from 2027-03-15.
