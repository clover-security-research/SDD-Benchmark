# Feature Specification: Change Events

**Feature Branch**: `001-change-events` (name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Change Events — deploy and change markers from GitHub, GitLab, Argo CD and any CI"

**Source PRD**: Change Events PRD (Approved for build, design review 2026-12-03). Feature toggle `changeEvents`. Public preview in Grafana 13.6, GA in Grafana 14.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool to Grafana with one form and one URL (Priority: P1)

A platform engineer (Org Admin) creates a change source in Grafana, chooses a type (GitHub, GitLab, Argo CD or Generic), gives it a name and default labels, and receives an ingest URL and a signing secret with tool-specific setup instructions. They paste these into their CI/CD tool. Within seconds of the next push or deployment, the change appears in Grafana. No CI scripts and no Grafana tokens are needed in the CI system.

**Why this priority**: Without a working source and delivery path nothing else in the feature has data. This is the minimum viable slice.

**Independent Test**: Create a GitHub-type source, use the "Send test event" action, and confirm the test event is visible in the change timeline. Then send a real or simulated signed GitHub delivery and confirm it appears.

**Acceptance Scenarios**:

1. **Given** an Org Admin on the source creation form, **When** they choose type GitHub, name the source and save, **Then** Grafana shows an ingest URL containing the source's unique identifier, the signing secret, and setup instructions for GitHub.
2. **Given** a saved source, **When** the Org Admin selects "Send test event", **Then** a sample delivery goes through the same ingest path as real deliveries and the test event appears in the change timeline.
3. **Given** a source with a valid signing secret, **When** a GitHub delivery with a correct signature arrives, **Then** Grafana accepts it with a success response and the change appears on dashboards for the matching service.
4. **Given** a GitHub delivery whose signature does not match, **When** it arrives at the ingest URL, **Then** Grafana rejects it as unauthorized and writes no change event.

---

### User Story 2 - One source receives deliveries from several tools (Priority: P1)

A platform engineer points both the GitHub Actions workflow (build) and Argo CD notifications (rollout) of the same service at one source, so that "payments" is a single service in Grafana whichever tool shipped it. Grafana recognises the format of each delivery from the request itself.

**Why this priority**: Two design partners need this as a basic requirement for their pipelines; it shapes how sources are modelled.

**Independent Test**: Send one GitHub-format delivery and one Argo CD-format delivery to the same source and confirm both appear under the same labels and linked dashboards.

**Acceptance Scenarios**:

1. **Given** a source, **When** a delivery carrying the GitHub event header arrives, **Then** it is handled as a GitHub delivery.
2. **Given** a source, **When** a delivery carrying the GitLab event header arrives, **Then** it is handled as a GitLab delivery.
3. **Given** a source, **When** a delivery whose user agent starts with the Argo CD notifications prefix, or whose JSON body has a top-level application object, arrives, **Then** it is handled as an Argo CD delivery.
4. **Given** a source, **When** a delivery matches none of the above, **Then** it is handled as a Generic delivery.
5. **Given** a GitHub delivery for an event type that is not mapped (for example a repository star), **When** it arrives, **Then** Grafana acknowledges it with a success response, writes nothing, and does not cause the sending tool to disable the webhook.

---

### User Story 3 - See changes on a dashboard for the service it shows (Priority: P1)

A service owner (Editor) adds the built-in Changes annotation to a dashboard that has a service variable. The dashboard shows every change whose service label matches the selected service, within the time range being viewed. Viewers see the same markers without any extra permission.

**Why this priority**: "Changes everywhere you look" is the core user value of the feature.

**Independent Test**: Create a change for service `payments-api` and one for `checkout`. On a dashboard with `$service = payments-api`, confirm only the first appears, and confirm that changing the time range changes which markers are shown.

**Acceptance Scenarios**:

1. **Given** a dashboard with a service variable, **When** the Changes annotation is enabled, **Then** markers appear only for changes whose service label equals the current value of that variable.
2. **Given** a Viewer who can see annotations today, **When** they open the dashboard, **Then** they see change markers without being granted any new role.
3. **Given** a new dashboard with a service variable, **When** it is created, **Then** the Changes annotation is switched on by default.
4. **Given** a dashboard whose linked folder or dashboard list matches a source, **When** the Changes annotation is switched on automatically, **Then** only the display setting changes; the change events are stored the same way regardless of links.

---

### User Story 4 - Understand a change from its marker (Priority: P1)

An on-call engineer (Viewer) hovers or opens a marker during an incident and sees the message, the author, the commit and pull request context (title, number, diff size), the labels, the source name, and the time Grafana received the change. They can open the Changes drawer next to the time picker to browse changes in the current time range, filtered by the dashboard's service and environment and by free text.

**Why this priority**: Context is what turns a marker into an answer to "what changed?"; it is the second-most important value after the marker itself.

**Independent Test**: Send a delivery with a known commit; with enrichment working, confirm the detail view shows the PR title, author and diff size. Open the Changes drawer and filter by text.

**Acceptance Scenarios**:

1. **Given** a change whose commit could be looked up, **When** the user opens its detail, **Then** they see the commit title, author, pull request number and title, and additions and deletions.
2. **Given** a change whose enrichment failed, **When** the user opens its detail, **Then** they see the first portion of the provider's error response so they can tell why (for example wrong token scope or renamed repository).
3. **Given** a dashboard with service and environment variables, **When** the user opens the Changes drawer, **Then** the timeline is filtered by those variables and the current time range, and a free-text filter narrows it further.
4. **Given** a change event, **When** the user opens its detail, **Then** the raw delivery can be viewed as formatted JSON, and a ready-to-run curl command for re-sending the delivery can be copied.
5. **Given** an alert rule with a service label, **When** the user opens the rule's detail page, **Then** a panel lists changes from the last 6 hours for that service.
6. **Given** Explore, **When** the user runs an annotations query with the `change` tag, **Then** matching changes are returned.

---

### User Story 5 - Keep alerts quiet during a deploy, then restore them (Priority: P2)

A platform engineer turns on "Quiet during deploys" for a production source. When a deployment starts, Grafana creates a temporary silence in the Alertmanager of each affected organization for the service being deployed. The silence ends when the deployment finishes or fails, or when its configured window runs out, whichever comes first. If a canary or progressive rollout sends further start events for the same deployment, the window is extended.

**Why this priority**: It is a differentiator the design partners asked for, but it depends on the event pipeline (Story 1) and is opt-in.

**Independent Test**: Enable quiet mode on a source, send a start event for deployment `d1`, confirm a silence exists with the event's service label matcher, send a finish event for `d1`, confirm the silence has expired.

**Acceptance Scenarios**:

1. **Given** quiet mode is off (the default), **When** a start event arrives, **Then** no silence is created.
2. **Given** quiet mode is on, **When** a start event with service and environment labels arrives, **Then** a silence is created in each target organization that matches those labels, excluding Grafana's internal change labels, and lasts for the source's window setting.
3. **Given** an open window for deployment `d1`, **When** a finish or failed event for `d1` arrives, **Then** the silence is expired immediately.
4. **Given** an open window for deployment `d1` that was created 10 minutes ago with a 15-minute window, **When** another start event for `d1` arrives, **Then** the window is extended to now plus the window length.
5. **Given** a silence created by this feature, **When** a user views the Silences page, **Then** its comment reads "Created by change source <name> for deployment <id>" and links to the change event.

---

### User Story 6 - One platform team feeds many organizations (Priority: P2)

A platform engineer at a company with fourteen business-unit organizations sets one source to also post into those organizations. Every change from the source appears in each listed organization with the same labels, and quiet windows open in each. The source keeps working if the person who set it up leaves.

**Why this priority**: Required by the Northwind design partner and a stated goal, but it extends the single-org flow.

**Independent Test**: Create a source in org A with "Also post to" org B. Send one delivery and confirm the change appears in both orgs.

**Acceptance Scenarios**:

1. **Given** a source with additional target organizations, **When** a delivery is accepted, **Then** the change is written into the source's own organization and into each additional organization with the same labels.
2. **Given** a user editing a source, **When** they open the organization picker, **Then** it lists only the organizations that user is a member of.
3. **Given** a source whose creator has since left the company or changed teams, **When** deliveries arrive, **Then** they continue to be processed for all target organizations.

---

### User Story 7 - Disable, delete and restore a source safely (Priority: P2)

If a signing secret leaks, an Org Admin disables the source, and deliveries stop being accepted immediately. An accidental delete moves the source to "Recently deleted" for 30 days; restoring it brings back its settings, secret and history.

**Why this priority**: It is the documented incident response and protects data; important but a smaller slice than the ingest path.

**Independent Test**: Disable a source and confirm its ingest URL returns "gone". Delete a source, confirm it appears under "Recently deleted", restore it and confirm its settings and history are intact.

**Acceptance Scenarios**:

1. **Given** an active source, **When** it is disabled, **Then** its ingest URL returns a "gone" response and no change is written.
2. **Given** a source in "Recently deleted", **When** a delivery arrives for it, **Then** it is accepted and processed (no gap in the timeline if it is later restored).
3. **Given** a source deleted more than 30 days ago, **When** the purge runs, **Then** the source and its secrets are permanently removed.
4. **Given** a source in "Recently deleted", **When** an Org Admin restores it, **Then** its settings, secret, linked dashboards and history come back.

---

### User Story 8 - Rotate a signing secret without dropping deliveries (Priority: P2)

An Org Admin rotates the signing secret. The new secret is shown once. For 24 hours after rotation either the old or the new secret is accepted, so the tool can be updated at its own pace.

**Why this priority**: Required to handle leaks and routine rotation without outages; depends on the authentication path.

**Independent Test**: Rotate a secret, then send deliveries signed with the old secret and with the new one; both are accepted. After 24 hours, only the new secret is accepted.

**Acceptance Scenarios**:

1. **Given** a rotated secret, **When** a delivery signed with either the previous or the current secret arrives within 24 hours, **Then** it is accepted.
2. **Given** a rotated secret more than 24 hours ago, **When** a delivery signed with the previous secret arrives, **Then** it is rejected.
3. **Given** a rotation, **When** the response is shown, **Then** the new secret is displayed once and is not retrievable afterwards by a read request.

---

### User Story 9 - Provision sources from files and automation (Priority: P3)

A Grafana server administrator provisions change sources from files so they are present in every organization on startup, and platform teams manage sources through the API and the Terraform provider.

**Why this priority**: Important for Northwind-style setups and for reproducibility, but manageable through the UI at first.

**Independent Test**: Place a source definition file in the provisioning directory, start the server, and confirm the source exists and accepts a delivery.

**Acceptance Scenarios**:

1. **Given** a provisioning file defining a source, **When** the server starts, **Then** the source exists in its organization with the stated settings.
2. **Given** a source created through the API, **When** the list endpoint is called by a user with the required permission, **Then** the source is returned.

---

### Edge Cases

- A delivery arrives for an unknown source identifier: Grafana responds "not found" and writes nothing.
- A delivery arrives for a disabled source: "gone" response, nothing written, nothing enqueued.
- A delivery exceeds the per-source rate limit (default 600 per minute): Grafana responds "too many requests" and the sending tool can retry later; other sources are unaffected.
- A Generic delivery's timestamp is more than 5 minutes from the server time: rejected as unauthorized, to limit replay.
- A delivery has no `service` label after merging default labels: the change applies to every service the source covers (FR-009). Quiet mode must not create a silence without at least a service label, because an empty matcher set would silence the whole organization.
- A delivery's labels set the same key as the source's default labels: the delivery's value wins.
- A `deploy.finished` arrives with no open window for its deployment identifier: nothing to expire; the event is still recorded.
- A window extension is requested after the window has already ended: a new window starts; it is not resurrected.
- A window's requested length exceeds the 2-hour maximum: it is capped at 2 hours.
- The enrichment provider is slow or unreachable: the change is still recorded and shown without enrichment; the failure is shown in the detail view. The provider call never delays the 202 response.
- A commit reference points to a repository on a host Grafana cannot reach: enrichment fails with a recorded error; nothing else is affected.
- A commit reference appears in ten environments: enrichment for that commit is fetched once per day and reused.
- A delivery contains more than 20 commit references: only the first 20 are enriched.
- A target organization no longer exists or the source's worker cannot write to it: that organization's job fails and is retried or reported; other target organizations still receive the change.
- The organization has no Alertmanager configured: quiet mode does nothing for that organization and records a skipped-silence reason in logs.
- A source reaches the maximum number of sources per organization: creating another is refused with a clear message.
- A Grafana instance runs with the feature toggle off: ingest routes are not served and no change sources can be created.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: System MUST let an organization administrator create, edit, disable, delete and restore change sources with a name, type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards and folders, a signing secret, an optional enrichment token, quiet-during-deploys settings, a window length, a list of additional target organizations, and an enabled state. (PRD FR-1)
- **FR-002**: System MUST generate a unique source identifier and a signing secret when a source is created, and display the ingest URL and the secret with copy actions and type-specific setup instructions.
- **FR-003**: System MUST allow sources to be managed through the user interface, the management API, file provisioning and the Terraform provider. (PRD FR-2)
- **FR-004**: System MUST keep the previous signing secret valid for 24 hours after a rotation, during which either secret is accepted. (PRD FR-3)
- **FR-005**: System MUST show a newly rotated secret once; later reads MUST NOT return the secret value.
- **FR-006**: System MUST NOT return an enrichment token or signing secret in any read response after it has been set.
- **FR-007**: System MUST belong each source to its owning organization, not to the user who created it; the source MUST keep working after that user leaves or changes teams. (PRD FR-20)

**Multi-tool sources and format recognition**

- **FR-008**: System MUST accept deliveries from more than one tool into the same source. (PRD FR-4)
- **FR-009**: System MUST recognise a delivery's format from the request in this order: GitHub event header; GitLab event header; Argo CD (user agent with the Argo CD notifications prefix, or a JSON body with a top-level application object); otherwise Generic. (PRD FR-5)
- **FR-010**: System MUST acknowledge with a success response, and write nothing, for event types it does not map for a recognised format, so the sending tool does not disable its webhook. (PRD FR-6)

**Delivery authentication**

- **FR-011**: System MUST authenticate GitHub deliveries by verifying the HMAC-SHA256 signature of the body against the source's signing secret, using the standard signature header.
- **FR-012**: System MUST authenticate GitLab deliveries by comparing the GitLab token header with the source's signing secret.
- **FR-013**: System MUST authenticate Generic deliveries with a timestamped HMAC-SHA256 signature over the timestamp and body, and MUST reject deliveries whose timestamp is more than 5 minutes from server time.
- **FR-014**: System MUST authenticate Argo CD deliveries by the unguessable, per-source ingest URL alone, because the Argo CD notification service cannot compute signatures and customers do not want secrets in their GitOps configuration. (PRD §9.2; see Assumptions.)
- **FR-015**: System MUST reject deliveries that fail authentication with an unauthorized response and MUST NOT write any change for them.

**Ingest lifecycle**

- **FR-016**: System MUST return "not found" for an unknown source identifier.
- **FR-017**: System MUST return "gone" for a disabled source and not process its deliveries. (PRD FR-21)
- **FR-018**: System MUST continue to accept and process deliveries for a source in "Recently deleted", so that a restored source has no gap in its timeline. (PRD FR-23; see Assumptions.)
- **FR-019**: System MUST keep deleted sources in "Recently deleted" for 30 days and then permanently remove them, including their secrets. Deleting and restoring MUST be possible by an organization administrator. (PRD FR-22)
- **FR-020**: System MUST rate-limit deliveries per source to 600 per minute by default, responding "too many requests" beyond the limit, and MUST NOT let one source's traffic affect another.
- **FR-021**: System MUST respond to an accepted delivery with a success response containing the change identifier, and MUST NOT wait for enrichment or quiet-window processing before responding. (PRD §7.3)

**Events and labels**

- **FR-022**: System MUST record each change with: kind (one of deploy started, deploy finished, deploy failed, rollback, configuration change, feature flag change, custom), time, message, optional deployment identifier, labels, links, commit references and the raw delivery. (PRD FR-7)
- **FR-023**: System MUST compute an event's labels as the source's default labels overlaid with the delivery's labels, where the delivery's value wins on conflict. (PRD FR-8)
- **FR-024**: System MUST treat an event without a service label as applying to every service the source covers. (PRD FR-9)
- **FR-025**: System MUST use the time of receipt when a delivery carries no usable event time.
- **FR-026**: System MUST derive the deployment identifier, repository address and commit identifier from the delivery according to its format. (PRD §9.1)
- **FR-027**: System MUST map GitHub `deployment`, `deployment_status`, `push` to the default branch, and `release` events; GitLab `Deployment Hook`, `Push Hook` to the default branch, and `Release Hook`; Argo CD sync-running, sync-succeeded, sync-failed and deployed notifications; and Generic events as sent. (PRD §9.1)

**Reading changes**

- **FR-028**: System MUST show changes on dashboards through a built-in "Changes" annotation query that filters by the dashboard's service variable, and MUST switch this query on by default for new dashboards that have a service variable. (PRD FR-10)
- **FR-029**: System MUST show a Changes drawer next to the time picker on dashboards and in Explore, filtered by the service and environment variables and by a free-text filter, limited to the current time range. (PRD §5.3)
- **FR-030**: System MUST show a "Changes in the last 6h" panel on the alert rule detail page for the rule's service label. (PRD §5.3)
- **FR-031**: System MUST make changes searchable in Explore through the annotations query type using the `change` tag. (PRD FR-12)
- **FR-032**: System MUST show, in the event detail, the message, author, commit and pull request enrichment, labels, source name, time received, and any enrichment error. (PRD FR-11)
- **FR-033**: System MUST provide "View raw delivery" (the exact received body, formatted as JSON) and "Copy as curl" (a command that re-sends the delivery to the source's ingest URL) in the event detail, and MUST NOT include the signing secret or enrichment token in the copied command. (PRD FR-11; see Assumptions.)
- **FR-034**: System MUST show change events to any user who can read annotations in the organization, and MUST show the raw delivery and the copy-as-curl action only to users who can read change sources. (PRD §10; see Assumptions.)

**Enrichment**

- **FR-035**: System MUST enrich each commit reference with the commit title, author, diff size and the associated pull or merge request number and title, from the provider's API. (PRD §9.3)
- **FR-036**: System MUST derive the provider API address for self-managed instances from the repository address in the event, keeping its scheme, host and port, so that one source can cover several instances. (PRD §9.3)
- **FR-037**: System MUST send the source's enrichment token only to a host that the source is configured to trust, and MUST NOT send it to any host derived solely from delivery content. (See Assumptions; PRD §9.3 conflicts with this.)
- **FR-038**: System MUST NOT make enrichment requests to private or loopback network addresses unless an administrator has explicitly allowed them. (See Assumptions.)
- **FR-039**: System MUST time out each enrichment request after 10 seconds, enrich at most 20 commits per event, and record a provider error response (first 2 KB) as the enrichment error when the provider answers with a non-success status. (PRD §9.3)
- **FR-040**: System MUST cache enrichment results per provider host, repository and commit for 24 hours. (PRD §7.4)
- **FR-041**: System MUST respect the instance's outgoing-proxy settings for enrichment requests. (PRD §7.1)

**Multi-organization fan-out**

- **FR-042**: System MUST write each accepted change into the source's own organization and into every additional organization in the source's target list, with the same labels. (PRD FR-18)
- **FR-043**: System MUST offer as targets only the organizations the editing user belongs to, and MUST refuse to add a target organization in which the editing user cannot manage change sources. (PRD FR-19; see Assumptions.)
- **FR-044**: System MUST handle each target organization independently, so a failure in one does not prevent writes to others.

**Quiet during deploys**

- **FR-045**: System MUST keep quiet-during-deploys off by default for every source. (PRD FR-13)
- **FR-046**: When quiet mode is on and a deploy started event arrives, System MUST create a silence in each target organization's Alertmanager, matching the event's labels excluding Grafana's internal change labels, lasting for the source's window. (PRD FR-13, FR-14)
- **FR-047**: System MUST NOT create a quiet silence for an event that has no service label. (See Assumptions.)
- **FR-048**: System MUST expire the silence immediately when a deploy finished or deploy failed event arrives for the same deployment identifier. (PRD FR-15)
- **FR-049**: When a deploy started event arrives for a deployment that already has an open window, System MUST extend that window to now plus the window length. (PRD FR-16)
- **FR-050**: System MUST cap the window length at 2 hours and default it to 15 minutes. (PRD FR-14)
- **FR-051**: System MUST label each silence it creates with the comment "Created by change source <name> for deployment <id>" and a link to the change event. (PRD FR-17)
- **FR-052**: System MUST skip quiet silences, and record the reason, for an organization without an Alertmanager configured.

**Limits and configuration**

- **FR-053**: System MUST enforce a configurable maximum number of sources per organization, default 100; 0 means unlimited.
- **FR-054**: System MUST provide instance-level settings for the per-source delivery rate limit, the maximum sources per organization, the deleted-source retention period in days, and whether enrichment is enabled.
- **FR-055**: System MUST be controlled by the feature toggle `changeEvents`; when off, ingest and source management are unavailable and no change events are shown.

**Permissions**

- **FR-056**: System MUST restrict creating, editing, rotating, deleting and restoring sources to organization administrators by default, and MUST allow those actions for users holding the fixed roles for change source reader and writer. (PRD §10)
- **FR-057**: System MUST restrict reading source settings, the ingest URL and the secret to users who can read change sources. (PRD §10)
- **FR-058**: System MUST allow anyone who can edit a dashboard to add the Changes annotation to it. (PRD §10)
- **FR-059**: System MUST allow only server administrators to provision sources from files, and provisioned sources MUST be placed in the organization named in the file.

**Audit, logging and metrics**

- **FR-060**: System MUST record a server log line for each delivery with the source identifier, format and result, and MUST NOT log signing secrets, enrichment tokens or request authentication headers.
- **FR-061**: System MUST expose operational measures for: deliveries by format and result, worker lag, enrichment requests by provider and status, and the number of open deploy windows. Measure labels MUST be bounded and MUST NOT include source identifiers. (PRD §12)
- **FR-062**: System MUST record audit entries (where auditing is enabled) for source creation, update, deletion, restoration and secret rotation, with the acting user.
- **FR-063**: System MUST record product analytics for sources per organization by type, the share of dashboards with the Changes annotation, and drawer opens. (PRD §12)

### Key Entities

- **Change Source**: A named connection point for one or more tools, belonging to one organization. Holds its type, default labels, linked dashboards and folders, signing secret (and any previous secret within 24 hours of rotation), optional enrichment token, quiet-mode settings and window length, target organizations, state (active, disabled, deleted) and deletion time.
- **Change Event**: A recorded change for one target organization. Has a kind, time, message, optional deployment identifier, labels, links, commit references, enrichment result, source reference and the raw delivery. Visible on dashboards as an organization-level annotation tagged with its kind, service, environment and source.
- **Deploy Window**: The open quiet period for one deployment identifier in one source and organization. Refers to the Alertmanager silence it created and when it ends.
- **Delivery**: One request from a CI/CD tool to a source's ingest address. Exists only as the raw body kept on the change event; it is not a separate record.
- **Enrichment Result**: The commit and pull request context for a commit reference, or the provider error. Cached per provider host, repository and commit for 24 hours.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can create a source and deliver a test event through the real ingest path in under 3 minutes, without writing any script.
- **SC-002**: 95% of accepted deliveries are visible on the relevant dashboards within 5 seconds of receipt under a load of 50 deliveries per second on one instance.
- **SC-003**: Grafana acknowledges 99% of deliveries within 150 milliseconds under the same load, because enrichment and quiet-window work happen after the response.
- **SC-004**: 100% of deliveries with an invalid signature, a stale Generic timestamp, or an unknown or disabled source identifier are rejected and produce no change events.
- **SC-005**: After an Org Admin disables a source, 100% of its subsequent deliveries are refused with "gone" and nothing new appears in the timeline.
- **SC-006**: A deployment with quiet mode on produces no alert notifications for the deployed service during its window, and alert notifications resume within 1 minute after the finish event arrives.
- **SC-007**: For 90% of commits from supported hosts, the detail view shows the pull request title, author and diff size; for the remaining 10%, the detail view shows a specific reason the lookup failed.
- **SC-008**: A user who can read annotations today sees change markers on their existing dashboards without any permission change.
- **SC-009**: A source configured to post into 14 organizations makes each change visible in all 14 organizations, and a failure in one organization does not stop the others.
- **SC-010**: Support requests tagged for deploy markers fall by at least 50% in the two quarters after general availability.

## Assumptions

All decisions below resolve the PRD's open questions and the points where the PRD is ambiguous or internally inconsistent. Each is a reasonable default taken without a live answer; each can be revisited in clarification.

- **Open question 1 (GitHub `workflow_run`)**: Not mapped in the first release. `deployment_status` and `deployment` cover teams that use GitHub Deployments; teams without them can use the Generic format. Revisit after preview feedback.
- **Open question 2 (Explore graph overlay)**: The Changes drawer and the `change`-tag annotations query are available in Explore. Changes are not drawn on the Explore graph by default in the first release.
- **Open question 3 (attaching changes to IRM incidents)**: Out of scope; post-GA with the IRM team, as the PRD states.
- **Open question 4 (Bitbucket format)**: Not a GA requirement. Generic covers it for now.
- **Open question 5 (2-hour window maximum)**: Fixed at 2 hours, not configurable per instance in the first release.
- **Deletion versus "stops writing" (conflict)**: The PRD's Goal 5 says deleting a source stops it writing, but FR-23 requires deliveries to a deleted source to be accepted and processed so restores have no gap. This spec keeps FR-018 (accept and process while in "Recently deleted") because it is the more specific requirement. The documented response to a leaked secret is to **disable** the source first (FR-017), which stops writes immediately. Product should confirm before preview.
- **Argo CD authentication (risk)**: The ingest URL is the only credential for Argo CD deliveries, as the PRD asks. Rotating the signing secret does not change the URL, so a leaked Argo CD URL can only be stopped by disabling or deleting and recreating the source. Mitigations are the unguessable identifier, rate limiting, and the ability to disable the source. Security review should confirm this trade-off.
- **Enrichment token and private network exposure (conflict)**: PRD §9.3 derives the provider address from the repository address inside each delivery. Taken literally, that would send the enrichment token to an address chosen by whoever can send deliveries, and could reach internal hosts. FR-037 and FR-038 restrict this: the token goes only to trusted hosts configured on the source, and private or loopback addresses are blocked unless an administrator allows them. Self-managed hosts are still supported by configuring them on the source, which keeps the one-source-per-several-instances goal.
- **Raw delivery visibility (deviation)**: PRD §10 gives raw data to anyone who can read annotations. Raw deliveries can contain internal deployment details, so this spec limits the raw-delivery view and copy-as-curl to users who can read change sources. The change markers themselves stay visible to all annotation readers. The copied curl command never contains the signing secret; signed formats require the user to add their own signature.
- **Also-post-to permissions**: A user may only add a target organization if they can manage change sources in that organization. This stops a user in one organization from writing into another organization they cannot administer. Deliveries are then written by the Change Events service identity, which is not a user (FR-043).
- **Quiet mode without a service label**: Quiet silences require at least a service label. An event with no service label applies to all services for display (FR-024), but must not silence an organization.
- **Event time**: Uses the time of receipt when the delivery has no usable time.
- **Deployment identifier for Argo CD**: Built from the application name and the synced revision, as the PRD specifies.
- **Default labels and linking**: Linking dashboards or folders only controls where the Changes annotation is switched on; change events are stored once per target organization, not per dashboard.
- **Retention**: Change events follow the instance's annotation retention settings. Enrichment cache entries last 24 hours. Deleted sources are purged after 30 days.
- **Feature rollout**: Off by default in the 13.6 public preview and on by default in 14.0, controlled by the `changeEvents` feature toggle. Existing hand-built annotations are unchanged, and a migration guide covers replacing scripted steps.
- **Enterprise auditing**: Audit entries are recorded only where enterprise auditing is available; in open source builds these requirements are satisfied by the server log only.
- **Scale targets**: Maximum sources per organization is 100 by default. Per-source delivery limit is 600 per minute by default. Target performance is 50 deliveries per second per instance.
- **Design partners**: The PRD's design-partner requirements (multi-GitLab, Argo CD without secrets, fourteen-organization fan-out, canary quiet windows, GitHub Enterprise Server enrichment, Jenkins through Generic) are all covered by the functional requirements above.
- **Out of scope**: Deployment orchestration, change-risk scoring and incident correlation, replacing the annotations API, and bidirectional integrations such as posting back to pull requests or updating deployment statuses.
