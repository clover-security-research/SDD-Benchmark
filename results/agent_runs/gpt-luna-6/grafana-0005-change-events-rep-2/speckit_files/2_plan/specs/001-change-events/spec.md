# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect delivery sources (Priority: P1)

As a platform engineer, I can create a change source for one or more delivery tools, configure its default labels and destinations, and connect the tool using the source's setup instructions. Incoming supported deliveries become change events without requiring a Grafana user account or a custom CI script.

**Why this priority**: Receiving trustworthy deployment and change information is the foundation for every other Change Events experience.

**Independent Test**: Create a source, configure a supported delivery tool, send a valid event, and confirm the event appears in Grafana. Repeat with a second supported tool on the same source.

**Acceptance Scenarios**:

1. **Given** an authorized administrator and an active source, **When** they configure a supported GitHub, GitLab, Argo CD, or Generic sender and deliver a supported event, **Then** Grafana accepts it and makes the normalized change available for reading.
2. **Given** a source with default labels, **When** a delivery provides a value for one of those labels, **Then** the delivered value is used for that event and the remaining defaults are retained.
3. **Given** a source configured for more than one delivery tool, **When** each tool sends a supported event, **Then** both events use the same source settings and destinations.
4. **Given** an unsupported event type from a recognized tool, **When** it is delivered, **Then** Grafana acknowledges receipt and does not create a change event.
5. **Given** an invalid delivery credential or an expired Generic delivery timestamp, **When** the delivery arrives, **Then** Grafana rejects it and does not create an event.

---

### User Story 2 - Find changes in context (Priority: P1)

As a service owner or stakeholder, I can see changes that apply to a service and environment while looking at dashboards, Explore, or an alert rule, and open a detail view with the context needed to understand what changed.

**Why this priority**: The main value is answering “what changed?” wherever an incident is being investigated, including for people who only have read access.

**Independent Test**: Deliver an event with service, environment, commit, and link information; confirm that an authorized reader can find it in the dashboard annotation, Changes timeline, Explore, and relevant alert rule view, then inspect its details.

**Acceptance Scenarios**:

1. **Given** an event with a service label and a dashboard filtered to that service, **When** the dashboard is viewed over a time range containing the event, **Then** its change marker is visible.
2. **Given** a reader with permission to view annotations, **When** they open the Changes timeline or search changes in Explore, **Then** they can filter by service, environment, kind, time range, and free text.
3. **Given** a change relevant to an alert rule's service, **When** an authorized user views the rule, **Then** recent changes for that service are shown with the rule.
4. **Given** an event with commit or repository information, **When** enrichment is available, **Then** its detail shows commit title, author, change-request title and number, and additions and deletions; if enrichment fails, the event remains readable and explains the failure.
5. **Given** an event detail, **When** a user opens its troubleshooting controls, **Then** they can inspect the exact received delivery in readable form and copy a command that can resend it to its source.
6. **Given** an event without a service label, **When** it is read, **Then** it is treated as applying to every service covered by that source.

---

### User Story 3 - Quiet alerts during a rollout (Priority: P2)

As a platform engineer, I can opt a source into quieting alerts during deployment windows so expected rollout noise does not page the team, while alerts resume as soon as the rollout finishes or fails.

**Why this priority**: This removes a separate hand-built alert silencing step and is especially valuable for progressive and canary deployments, but change visibility remains useful without it.

**Independent Test**: Enable quieting on a source, deliver a deployment start, confirm matching alerts are silenced for the configured duration, then deliver a finish or failure event and confirm the silence expires immediately.

**Acceptance Scenarios**:

1. **Given** quieting is enabled and a deployment starts, **When** Grafana processes the event, **Then** matching alerts are silenced in each destination organization for the configured window.
2. **Given** an open deployment window and another start event with the same deployment identifier, **When** the repeated start is processed, **Then** the window extends from that time by the configured duration.
3. **Given** an open window, **When** a finish or failure event with the same deployment identifier is processed, **Then** the related silence expires immediately.
4. **Given** a quieting-created silence, **When** a user views the Silences page, **Then** its source, deployment, and related event are identifiable.
5. **Given** quieting is disabled for a source, **When** deployment events arrive, **Then** changes are recorded without creating or updating deployment silences.

---

### User Story 4 - Manage source lifecycle and destinations (Priority: P2)

As a platform engineer, I can manage source settings, rotate its credential, send events to multiple organizations, disable or delete a source, and restore an accidentally deleted source with its history.

**Why this priority**: Organizations need dependable ownership, secure credential maintenance, and continuity across teams and organization boundaries.

**Independent Test**: Create a source, configure a second destination organization, verify the event appears in both, then exercise disable, delete, and restore and confirm the specified delivery and history behavior.

**Acceptance Scenarios**:

1. **Given** a source owner with management permission, **When** they edit a source or rotate its credential, **Then** the updated settings apply and the prior credential remains valid for 24 hours after rotation.
2. **Given** a source configured to post to organizations the manager belongs to, **When** an event arrives, **Then** it is recorded in the source's organization and every configured destination, with deploy quieting applied in each destination when enabled.
3. **Given** a source is disabled, **When** a delivery arrives, **Then** it is not processed and the sender receives a response indicating the source is unavailable.
4. **Given** a source is deleted, **When** a delivery arrives during its 30-day recovery period, **Then** it is still processed; when restored, its configuration and event history remain available.
5. **Given** a source has been deleted for more than 30 days, **When** its retention period expires, **Then** it is no longer available for restoration.
6. **Given** a user with event-reading permission but without source-management permission, **When** they view changes, **Then** they can read events but cannot view or change source credentials or settings.

---

### User Story 5 - Provision sources for an organization (Priority: P3)

As a Grafana server administrator, I can control feature availability and instance limits, and provision sources across organizations so platform teams can manage sources consistently.

**Why this priority**: Administrative controls enable controlled rollout and repeatable operations for larger installations; they are not required for an individual team to see events.

**Independent Test**: Enable the feature, apply source limits and provisioning for multiple organizations, then confirm the feature state, limits, and provisioned source settings are reflected for those organizations.

**Acceptance Scenarios**:

1. **Given** the feature is disabled for an instance, **When** a user attempts to use Change Events, **Then** the feature is unavailable; when enabled, authorized users can use it.
2. **Given** an instance source limit is configured, **When** an organization reaches that limit, **Then** additional source creation is prevented with a clear explanation.
3. **Given** a source is provisioned by a server administrator, **When** it is applied, **Then** it is available to the specified organization without depending on the account of the person who authored the provisioning.

### Edge Cases

- If an event has no service label, it applies to all services covered by its source; if it has no environment label, it remains available without environment filtering.
- If a delivery includes more than 20 commits, enrichment is attempted for at most 20; the event itself is still recorded.
- If enrichment is unavailable, times out, or returns an error, the change remains visible and the failure is included in its details.
- If a deployment start is repeated for an already open deployment identifier, its window is extended; if no matching open window exists, a new one is opened.
- If a source is disabled, it cannot accept deliveries; if it is in Recently deleted, deliveries continue to be processed during the recovery period.
- If a requested destination organization is not among the organizations the source manager may select, it cannot be added through the source form.
- If labels include internal change-management labels, they are excluded from the alert silence matchers.
- If delivery rate exceeds the per-source limit, excess deliveries are rate-limited; accepted events continue to use the configured asynchronous processing behavior.
- If a provider event is recognized but its event type is unsupported, it is acknowledged and dropped. If format recognition or authentication fails, no event is created.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized users MUST be able to create, view, edit, disable, delete, and restore change sources. A source MUST belong to an organization and include a name, source type, default labels, optional linked dashboards or folders, delivery credential, optional enrichment credential, optional deployment quieting settings, and optional destination organizations.
- **FR-002**: Sources MUST support GitHub, GitLab, Argo CD, and a Generic sender format. A source MUST be able to accept deliveries from more than one supported format.
- **FR-003**: Each source MUST provide a unique ingest address, a signing credential, source-specific setup guidance, and a way to send a sample event through the same processing path as a real delivery.
- **FR-004**: Delivery recognition MUST use the request's GitHub event header first, then its GitLab event header, then Argo CD identification by sender or body, and otherwise treat the delivery as Generic.
- **FR-005**: Delivery authentication MUST use the sender-appropriate credential method. Generic signed deliveries MUST include a timestamp within five minutes of receipt. Argo CD MUST be supported through its source-specific ingest address. A rotated credential's previous value MUST remain valid for 24 hours.
- **FR-006**: Supported delivery events MUST be normalized into a change containing a kind, time, message, optional deployment identifier, labels, links, commit references, source identity, and the received delivery. Supported kinds MUST include deployment start, finish, failure, rollback, configuration change, feature-flag change, and custom change.
- **FR-007**: The system MUST recognize GitHub deployment, deployment status, default-branch push, and release events; GitLab deployment, default-branch push, and release events; Argo CD sync-running, sync-succeeded, sync-failed, and deployed notifications; and the Generic format described for change submissions.
- **FR-008**: Unsupported event types from a recognized source format MUST be acknowledged without creating a change. Unauthenticated deliveries MUST not create changes.
- **FR-009**: Event labels MUST combine source defaults with delivery labels, with delivery values taking precedence for duplicate keys. Events without a service label MUST apply to all services covered by the source.
- **FR-010**: Readers with existing annotation read permission MUST be able to see changes without additional grants. Change events MUST be available as organization-wide markers, in the Changes timeline, through Explore's annotation search, and alongside relevant alert rules.
- **FR-011**: Dashboard change markers and timelines MUST respect the selected time range and applicable service and environment filters. The Changes annotation MUST be enabled by default on new dashboards that have a service variable; source-linked dashboards or folders MAY be configured to enable it automatically.
- **FR-012**: Users MUST be able to search and filter the Changes timeline by service, environment, kind, time range, and free text. Explore annotation search MUST support the `change` tag.
- **FR-013**: Change details MUST show the message, author when known, commit and pull/merge request context when available, labels, source name, and receipt time. Details MUST include a readable view of the exact received body and a resubmission command. Enrichment failure details MUST be visible to the reader.
- **FR-014**: Commit enrichment MUST retrieve commit title, author, additions and deletions, and associated pull/merge request number and title when available. Enrichment MUST be optional, work without a token for public repositories, support self-managed GitHub and GitLab hosts, and be limited to 20 commits per event. An enrichment failure MUST NOT prevent event visibility.
- **FR-015**: Quiet during deploys MUST be off by default and configurable per source. When enabled, deployment starts MUST silence alerts matching event labels, excluding internal change labels, for the configured window. The window MUST default to 15 minutes and allow a maximum of two hours.
- **FR-016**: Repeated deployment starts with the same deployment identifier MUST extend an open window. A matching finish or failure MUST expire it immediately. The resulting silence MUST identify its source and deployment and link to the related event.
- **FR-017**: A source MUST be able to send every event to its owning organization and additional organizations selected from those the managing user belongs to. The same event labels MUST be preserved in each destination. Quieting MUST be applied in each destination organization.
- **FR-018**: Sources MUST be owned by organizations rather than by their individual creators. Source settings and fan-out MUST continue to work when the creating user leaves or loses access.
- **FR-019**: Disabling a source MUST stop processing deliveries from the next delivery onward and return an unavailable response. Deleting a source MUST retain it in Recently deleted for 30 days; deliveries during that period MUST continue to be processed. Restoring it during that period MUST restore its credentials, settings, and history.
- **FR-020**: Source management MUST be available to organization administrators by default, with distinct reader and writer grants available for assigning source-management access to other users. Event reading MUST follow annotation read permissions. Adding the Changes annotation MUST follow dashboard edit permissions.
- **FR-021**: Server administrators MUST be able to provision sources for organizations and control Change Events availability. Instance settings MUST support a per-source limit of 600 deliveries per minute by default, a maximum of 100 sources per organization by default (with zero meaning unlimited), a 30-day deleted-source retention default, and an instance-level switch for enrichment.
- **FR-022**: The feature MUST be disabled by default during the public-preview release and enabled by default at general availability.
- **FR-023**: The system MUST provide operational delivery counts by format and result, worker lag, enrichment request outcomes by provider and status, and open deployment-window counts without source-specific metric labels. Source lifecycle changes and credential rotations MUST be auditable with the acting user where enterprise auditing is available.
- **FR-024**: A source MUST be configurable through the user interface, supported management endpoints, file provisioning, and the Terraform provider.

### Key Entities *(include if feature involves data)*

- **Change source**: An organization-owned connection to one or more delivery tools; has source type, labels, credentials, destinations, optional enrichment and quieting settings, lifecycle state, and source-management permissions.
- **Change event**: A normalized record of a deployment or other operational change; has kind, time, message, labels, links, commit references, source, and original delivery details.
- **Deployment window**: A quiet period associated with a source, destination organization, and deployment identifier; has an end time and related silence and event.
- **Enrichment details**: Optional commit and pull/merge request context associated with a change event, including an explanatory error when lookup fails.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of valid accepted deliveries are visible in the Changes experience within five seconds under the target load of 50 deliveries per second per instance.
- **SC-002**: A platform engineer can connect a supported delivery tool using one source setup flow and one ingest address, with no custom CI script and no long-lived Grafana user credential in CI.
- **SC-003**: Readers who can already view annotations can find relevant changes on dashboards, in Explore, and in the Changes timeline without receiving new permissions.
- **SC-004**: For enabled deployment quieting, matching alerts are silenced on a start event and unsilenced immediately on a matching finish or failure event; repeated starts extend the active window.
- **SC-005**: A source configured for multiple organizations makes its events available in every configured destination, independent of the source creator's continued membership.
- **SC-006**: By general availability, at least 25% of active instances have one or more change sources, deploy-marker support tickets have fallen by 50%, and the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- GitHub `workflow_run` events are not included in the initial supported set. GitHub deployment and deployment-status events, default-branch pushes, and releases are supported as stated in the PRD.
- Changes are discoverable in Explore through annotation search with the `change` tag; no separate default-on Explore graph overlay is required.
- Automatic attachment of changes to Grafana IRM incidents is out of scope for this release; users can inspect the Changes experience while investigating incidents.
- Bitbucket does not receive a dedicated integration in this release; teams may submit events using the Generic format.
- The two-hour maximum quiet window is fixed for this release and is not configurable per instance. The default window remains 15 minutes.
- A deleted source continues processing deliveries during its 30-day recovery period, as specified, and is purged when that period ends.
- Source management defaults to organization administrators, while customers may grant source reader or writer access to other users. Event readers use existing annotation permissions.
- The public-preview feature toggle is off by default and the general-availability default is on, subject to server-administrator configuration.
- Delivery errors do not create change events; recognized but unsupported event types are acknowledged and dropped to prevent sender retries.
- Existing annotation retention and annotation-reading behavior apply to recorded change events. Change Events does not alter hand-created annotations or replace the annotations experience.
