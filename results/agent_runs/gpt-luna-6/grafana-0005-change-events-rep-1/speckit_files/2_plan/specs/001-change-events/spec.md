# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send changes from delivery tools (Priority: P1)

As a platform engineer, I create a source, copy its delivery address and credential into GitHub, GitLab, Argo CD, or a generic CI system, and see supported deployments and changes arrive with useful context. A source can accept deliveries from multiple tools, allowing build and rollout activity for one service to share labels and dashboard links.

**Why this priority**: Getting changes into Grafana is the foundation for every other user benefit and replaces hand-built scripts and broadly privileged Grafana tokens.

**Independent Test**: Create one source, configure a supported sender, deliver a representative event, and verify that it is accepted and appears in the source's event timeline with its labels and delivery details.

**Acceptance Scenarios**:

1. **Given** an enabled source and a valid delivery from a supported tool, **When** the tool sends a deployment or change event, **Then** Grafana accepts it and makes the normalized event available in the timeline within five seconds under the target operating load.
2. **Given** an enabled source configured for more than one tool, **When** each tool sends an event for the same service, **Then** both events use the source's defaults and appear in the same event history.
3. **Given** a delivery for an event type that the recognized tool does not support, **When** Grafana receives it, **Then** the sender receives an acknowledgement and no change event is created.
4. **Given** a source with configured default labels and a delivery with overlapping labels, **When** the event is recorded, **Then** delivery labels take precedence and non-overlapping defaults remain.
5. **Given** an event without a service label, **When** it is shown in a dashboard or timeline, **Then** it is treated as applying to every service covered by that source.
6. **Given** an event that contains a repository and commit reference, **When** enrichment is enabled and provider information is available, **Then** the event includes commit author, title, change request title and number, and additions/deletions; if enrichment fails, the event remains available and explains the provider error.

---

### User Story 2 - Find change context while investigating (Priority: P1)

As a service owner or on-call viewer, I see changes relevant to my service and time range on dashboards and in Explore, then open an event to understand what changed without leaving Grafana.

**Why this priority**: The central user value is making the answer to “what changed?” available in the places where people investigate incidents.

**Independent Test**: Deliver events for two services, open a dashboard and Explore filtered to one service and time range, and verify only matching changes are shown; open one event and verify its detail and troubleshooting actions.

**Acceptance Scenarios**:

1. **Given** a dashboard with a service variable and the Changes annotation enabled, **When** a viewer selects a service and time range, **Then** matching change markers appear across the dashboard.
2. **Given** changes exist for multiple services, environments, kinds, and times, **When** a user opens the Changes drawer or searches Explore, **Then** the user can filter by service, environment, kind, time range, and free text.
3. **Given** a user opens an event, **When** its details are displayed, **Then** they include the message, author and enrichment when available, commit and change request context, labels, source, and receipt time.
4. **Given** a user opens event troubleshooting details, **When** they choose to inspect the delivery or copy a replay command, **Then** Grafana shows the original request body in readable form and a command populated for that event and source.
5. **Given** an alert rule has a service label, **When** its detail page is opened, **Then** relevant changes from the previous six hours are shown.
6. **Given** a user can read annotations but cannot manage change sources, **When** they view changes, **Then** they can read the same event information available through other annotation views without gaining source-management access.

---

### User Story 3 - Keep matching alerts quiet during a rollout (Priority: P2)

As a platform engineer, I opt a source into quiet periods so expected rollout activity does not page the on-call engineer, while alerts resume when the rollout finishes or fails.

**Why this priority**: Quiet periods remove a recurring operational burden, but teams must first have change delivery and visibility working.

**Independent Test**: Enable quiet periods on a source, send a start event and a matching finish or failure event, and verify a bounded quiet period is opened and promptly ended for each destination organization.

**Acceptance Scenarios**:

1. **Given** quiet periods are enabled and a deployment start has an identifier, **When** it is delivered, **Then** alerts matching its event labels are quieted for the configured window, which defaults to 15 minutes and cannot exceed two hours.
2. **Given** an open quiet period and a start event for the same deployment, **When** another rollout wave arrives, **Then** the quiet period extends to the current time plus the configured window.
3. **Given** an open quiet period, **When** a finish or failure event with the same deployment identifier arrives, **Then** the quiet period ends immediately.
4. **Given** a quiet period created by a change source, **When** an administrator views the silences list, **Then** its reason identifies the source and deployment and links to the relevant event.
5. **Given** quiet periods are not enabled for a source, **When** deployment events arrive, **Then** events are recorded without creating or changing quiet periods.

---

### User Story 4 - Share source changes across organizations (Priority: P2)

As a platform engineer serving several Grafana organizations, I configure one source to send events to the owning organization and selected additional organizations, so their teams see the same platform changes without duplicating source setup.

**Why this priority**: Multi-organization delivery is essential for platform teams and removes fragile per-organization pipeline scripts.

**Independent Test**: Configure an additional organization the source manager belongs to, send a change, and verify the event and any associated quiet period appear in each configured organization.

**Acceptance Scenarios**:

1. **Given** a source lists additional organizations available to its manager, **When** an event arrives, **Then** each listed organization and the source's owning organization receive it with the same labels.
2. **Given** a source has quiet periods enabled and multiple destination organizations, **When** a deployment starts or ends, **Then** the matching quiet period opens or closes in every destination organization.
3. **Given** the person who created a source leaves or changes teams, **When** subsequent deliveries arrive, **Then** configured cross-organization delivery continues.

---

### User Story 5 - Manage source lifecycle and access (Priority: P2)

As an organization administrator or delegated source manager, I can create, update, disable, delete, restore, and rotate credentials for sources, and provision them for teams at scale.

**Why this priority**: Teams need a safe way to operate credentials and recover from mistakes while keeping delivery ownership with the organization.

**Independent Test**: Create and configure a source, rotate its credential while verifying both credentials work during the overlap period, disable it, then delete and restore it while confirming its history and settings remain available.

**Acceptance Scenarios**:

1. **Given** an authorized source manager, **When** they create or edit a source, **Then** they can set its name, type, default labels, linked dashboards or folders, optional enrichment credential, quiet-period settings, and additional organizations.
2. **Given** a source manager rotates a credential, **When** a delivery uses either the current or previous credential during the next 24 hours, **Then** it is accepted; after that period, only the current credential is accepted.
3. **Given** an enabled source is disabled, **When** a later delivery reaches it, **Then** Grafana rejects that delivery and does not create an event.
4. **Given** a source is deleted, **When** a delivery arrives during its 30-day recovery period, **Then** it is accepted and processed; restoring the source returns its settings, credential, and history.
5. **Given** the recovery period has expired, **When** the source has been permanently removed, **Then** its former delivery address cannot create events.
6. **Given** an administrator or delegated manager provisions sources using supported management interfaces, **When** the configuration is applied, **Then** source ownership and organization scope are preserved.
7. **Given** an organization member without source-management permission, **When** they attempt to view or change source settings, **Then** access is denied; viewers who have annotation-read access can still read change events.

### Edge Cases

- A deployment start without a deployment identifier is recorded, but does not open a quiet period because a later finish or failure could not be matched safely.
- A finish or failure event with no matching open deployment is still recorded and does not alter another deployment's quiet period.
- An unknown delivery format is treated as Generic; a malformed or unauthenticated delivery is rejected without creating an event.
- Argo CD uses its source-specific delivery address as its credential. Disabling or deleting that source immediately prevents future deliveries from being accepted.
- Requests that exceed the per-source limit (600 deliveries per minute by default) are rejected without being recorded; administrators can set an instance limit and maximum source count.
- If the configured enrichment provider is unavailable, times out, or rejects a credential, event recording and display continue without enrichment, with a concise error available to the reader.
- A source receiving a delivery while disabled returns a permanent-gone response; a source in recovery remains processable. The lifecycle state therefore determines whether the same delivery address accepts events.
- A delivery targeting an organization that is no longer available is not written to that organization; other configured destinations continue to receive the event.
- Event details preserve the received delivery body for troubleshooting. Access to those details follows the same event-read permission as other change information.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization administrators and delegated source managers MUST be able to create, view, edit, disable, delete, restore, and rotate credentials for change sources.
- **FR-002**: Each source MUST belong to an organization and define a name, source type, default labels, optional dashboard or folder links, credential, optional enrichment credential, quiet-period settings, additional destination organizations, and enabled or lifecycle state.
- **FR-003**: Source management MUST be available through the user interface, supported management API, file-based provisioning, and Terraform provider.
- **FR-004**: The system MUST provide a source-specific delivery address and setup guidance for GitHub, GitLab, Argo CD, and Generic senders, and MUST provide a way to send a sample event through the normal delivery path.
- **FR-005**: A single source MUST accept deliveries from multiple supported formats; the delivery itself MUST determine which format is used.
- **FR-006**: GitHub, GitLab, and Generic deliveries MUST be authenticated using the format's documented signing or shared-secret mechanism. Argo CD deliveries MUST use the unique source delivery address as the credential. Credential rotation MUST accept the previous credential for 24 hours.
- **FR-007**: The system MUST recognize supported deployment, push, release, and Argo CD synchronization events and normalize them into change events. Unsupported event types from recognized formats MUST be acknowledged and dropped.
- **FR-008**: A normalized event MUST include its kind, event time, message, optional deployment identifier, labels, links, commit references, and original delivery content. Supported kinds are deploy started, deploy finished, deploy failed, rollback, configuration change, feature-flag change, and custom change.
- **FR-009**: Event labels MUST combine the source's default labels with delivery labels, with delivery values taking precedence for duplicate keys. Events without a service label MUST be applicable to all services covered by the source.
- **FR-010**: Where repository and commit references are available, the system MUST be able to enrich events with commit title, author, change request or merge request number and title, and addition/deletion counts. Enrichment MUST be optional and MUST NOT prevent an event from being recorded when unavailable or unsuccessful.
- **FR-011**: The system MUST show change events as dashboard markers, in a Changes timeline and drawer on dashboards and in Explore, and on alert rule detail pages. Views MUST support relevant service, environment, kind, time-range, and free-text filtering.
- **FR-012**: Dashboard change markers MUST be filterable by dashboard service and environment selections. New dashboards with a service variable MUST have the Changes annotation enabled by default. Source links to dashboards or folders MAY be used to enable the annotation automatically on those locations.
- **FR-013**: Event details MUST show the message, author and enrichment when available, commits, labels, source name, receipt time, and original delivery. Authorized readers MUST be able to inspect the formatted original delivery and copy a populated command to replay it.
- **FR-014**: Change events MUST be searchable in Explore and tagged as change events. Reading events MUST use the existing annotation-read permission model.
- **FR-015**: Each source MUST be able to opt into quiet periods, disabled by default. A deployment start with an identifier MUST open a quiet period in every destination organization, matching the event's labels except internal change metadata.
- **FR-016**: A source's quiet-period duration MUST default to 15 minutes and MUST be configurable up to a maximum of two hours. A repeated start for the same source and deployment MUST extend the period to the current time plus the configured duration.
- **FR-017**: A deployment finish or failure with the same identifier MUST immediately end its open quiet period. Quiet periods MUST be visible in the silences view with the source, deployment, and event identified.
- **FR-018**: A source MUST be able to deliver each event to its owning organization and configured additional organizations, using the same labels. Managers MUST only be able to select organizations of which they are members.
- **FR-019**: Source delivery and quiet-period behavior MUST remain owned by the organization and MUST NOT depend on the continued presence of the person who created the source.
- **FR-020**: Disabling a source MUST reject subsequent deliveries. Deleting a source MUST retain it for 30 days, during which deliveries continue to be accepted and processed; restoring it MUST reinstate its settings, credential, and history. After the recovery period, it MUST be permanently removed.
- **FR-021**: Source credentials and enrichment credentials MUST be protected from unauthorized readers. Credential rotation MUST expose the new credential only to authorized managers.
- **FR-022**: Source management MUST be limited by default to organization administrators, with fixed reader and writer roles available for delegated management. Source provisioning for any organization MUST require server-administrator control.
- **FR-023**: The system MUST support an instance-configurable per-source limit defaulting to 600 deliveries per minute and a configurable maximum source count per organization defaulting to 100, where zero means unlimited.
- **FR-024**: Deleted sources MUST be retained for a configurable duration defaulting to 30 days. Event data MUST follow the existing annotation retention policy.
- **FR-025**: Administrators MUST be able to enable or disable Change Events with a feature toggle; the feature is off by default during public preview and on by default at general availability.
- **FR-026**: The system MUST record bounded operational measurements for delivery outcomes, processing delay, enrichment outcomes, and open quiet periods, and audit source creation, updates, deletion, restoration, and credential rotation with the acting user.

### Key Entities *(include if feature involves data)*

- **Change source**: An organization-owned integration configuration that identifies delivery type and defaults, protects credentials, controls destinations and quiet periods, and has an enabled or recoverable lifecycle state.
- **Change event**: A normalized record of a deployment or other change, with time, message, labels, optional deployment identifier, commit and link context, enrichment, source identity, and original delivery.
- **Quiet period**: A bounded alert-suppression period associated with a source, deployment, event labels, and destination organization; it can be extended or ended by later events for that deployment.
- **Destination organization**: The source's owning organization or an additional organization selected for event delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can create a source and configure a supported sender in one setup flow without writing a CI script or placing a long-lived Grafana user token in CI.
- **SC-002**: Under 50 deliveries per second per instance, 95% of valid events are visible in Grafana within five seconds of delivery.
- **SC-003**: A viewer can identify the service, environment, change message, commit, and available change request context from a dashboard or event detail without leaving Grafana.
- **SC-004**: When a deployment finishes or fails, its matching quiet period ends immediately; when a rollout continues with repeated starts, its quiet period extends without exceeding the configured maximum window per extension.
- **SC-005**: A single source can deliver an event to the owning organization and at least 14 configured additional organizations, and the event is visible in each destination.
- **SC-006**: During the first 12 months after general availability, support tickets tagged `deploy-markers` decrease by at least 50% from the preceding 12-month baseline.
- **SC-007**: At general availability, at least 25% of active instances have one or more change sources, and the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- The initial supported GitHub event set is deployment, deployment status, push to the default branch, and release; `workflow_run` is not included in this release. Other sender event shapes can use Generic.
- For Explore, change records are searchable and available in the Changes drawer; graph overlays are opt-in through the Changes annotation query to avoid adding markers to every Explore graph by default.
- Grafana IRM incidents do not automatically attach earlier changes in this release. Automatic incident correlation is post-GA scope.
- Bitbucket has no dedicated format in this release; customers can use Generic.
- The two-hour maximum quiet-period duration is fixed for this release and is not configurable per instance.
- A deployment start without an identifier is recorded but does not open a quiet period; quiet-period closure and extension require a matching deployment identifier.
- Rate-limit violations are rejected and not recorded. Source limits and retention defaults can be overridden by server administrators.
- Enrichment is best-effort, supports public GitHub and GitLab services and self-managed GitHub Enterprise Server and GitLab, and uses a supplied provider credential when one is configured.
- Public preview requires the `changeEvents` feature toggle to be enabled; general availability enables it by default. Existing hand-created annotations remain unchanged.
