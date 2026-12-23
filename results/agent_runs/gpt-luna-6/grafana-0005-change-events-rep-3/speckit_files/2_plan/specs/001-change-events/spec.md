# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a feature specification for Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI, based on the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a change source (Priority: P1)

A platform engineer creates a source for a delivery tool, configures its default labels and optional dashboard or folder links, and receives the source-specific delivery address and credential with setup guidance. They send a sample delivery and confirm it is accepted. A source may receive events from multiple supported tools, letting one service use a shared source configuration.

**Why this priority**: Reliable source setup is the entry point for every other capability and replaces custom delivery scripts and long-lived Grafana credentials.

**Independent Test**: Create and test one source for each supported format, then deliver a valid event and confirm it appears in Grafana with source defaults and delivery-specific labels.

**Acceptance Scenarios**:

1. **Given** an authorized organization administrator, **When** they create a source and complete its tool setup, **Then** Grafana shows a unique delivery address, a newly generated credential, and instructions appropriate to the selected source type.
2. **Given** an enabled source, **When** a valid supported delivery is sent, **Then** Grafana accepts it and makes the normalized event available for reading within five seconds under normal operating conditions.
3. **Given** a source configured for one tool, **When** it receives valid deliveries from another supported tool, **Then** each delivery is recognized and processed using the same source labels and destinations.
4. **Given** a recognized delivery type with an event Grafana does not support, **When** the delivery arrives, **Then** Grafana acknowledges it and does not create a change event.
5. **Given** an organization at its configured source limit or a source at its delivery limit, **When** an administrator attempts to exceed the limit, **Then** Grafana prevents the excess source or delivery from being accepted and gives the administrator an actionable result.
6. **Given** a server administrator, **When** they manage sources through the supported programmatic management interface, configuration-file provisioning, or Terraform provider, **Then** the resulting source has the same supported settings and lifecycle controls as a source managed in the UI.
7. **Given** valid GitHub, GitLab, Argo CD, and generic deliveries for every supported event type, **When** they are sent to an enabled source, **Then** each supported delivery is normalized and recorded with its available deployment, repository, and commit references.

---

### User Story 2 - See change context while investigating (Priority: P1)

A service owner adds the Changes annotation to a dashboard, and on-call engineers see matching changes in the dashboard and Changes drawer while investigating. They can inspect the message, service and environment labels, author, commit and pull-request context, source, receipt time, and delivery details. They can also find change events in Explore and on an alert rule's detail page.

**Why this priority**: The central customer value is answering what changed in the same places where people already investigate service health.

**Independent Test**: Deliver events with distinct service and environment labels, then verify the dashboard, drawer, Explore, and alert-rule views show only relevant events and expose their available context.

**Acceptance Scenarios**:

1. **Given** a dashboard with a service variable and the Changes annotation enabled, **When** the time range and service value change, **Then** matching events appear across that time range and service.
2. **Given** an event with commit and pull-request information, **When** a viewer opens its details, **Then** they can see the message, labels, author, commit and pull-request context, source name, and time received.
3. **Given** an event detail view, **When** a viewer chooses to inspect the raw delivery or copy a replay command, **Then** Grafana presents the original delivery body in readable form or a usable command to resend it.
4. **Given** a user looking in Explore or at an alert rule, **When** matching events exist in the selected time period, **Then** they can find the changes through the change annotation search or the rule's recent-changes panel.
5. **Given** an event without a service label, **When** it is displayed, **Then** it applies to every service covered by that source.
6. **Given** a user who can read annotations but cannot manage sources, **When** they open changes on a dashboard, **Then** they can read matching events without being able to view or change source credentials and settings.
7. **Given** an editor who can edit a dashboard, **When** they add the Changes annotation, **Then** the annotation is saved with that dashboard.
8. **Given** a new dashboard with a service variable or a source linked to a dashboard or folder, **When** the dashboard is created or linked, **Then** the Changes annotation is enabled by default where applicable.
9. **Given** an event whose commit provider is unavailable or rejects the optional enrichment credential, **When** the event is processed, **Then** the base event remains visible and its details explain the enrichment failure.

---

### User Story 3 - Keep alerts quiet during a rollout (Priority: P2)

A platform engineer opts a source into quiet-during-deploy behavior. Starting a deployment quiets alerts matching the event's labels in every destination organization; a successful or failed completion ends the quiet period, while ongoing rollout activity extends it within the configured limit.

**Why this priority**: This reduces expected rollout noise for teams that opt in, while change visibility remains valuable without alert suppression.

**Independent Test**: Enable quiet behavior for a source and verify that a start event opens a matching quiet period, repeated starts extend it, and completion or failure closes it in each destination organization.

**Acceptance Scenarios**:

1. **Given** quiet behavior is enabled and a deployment starts, **When** the event is processed, **Then** alerts matching its user-defined labels are quieted for the configured window, up to two hours.
2. **Given** an open quiet period for a deployment, **When** another start event with the same deployment identifier arrives, **Then** the quiet period is extended from the new event time.
3. **Given** an open quiet period, **When** a matching deployment finishes or fails, **Then** the quiet period ends immediately.
4. **Given** a quiet period created by a change source, **When** an administrator views it, **Then** its description identifies the source and deployment and links to the corresponding event.

---

### User Story 4 - Share changes across organizations (Priority: P2)

A platform engineer configures one or more additional organizations for a source. Each delivery is visible in the source's organization and the selected additional organizations, and the source remains managed by its organization rather than tied to its creator's continued membership.

**Why this priority**: Central platform teams need to publish common changes to business-unit organizations without maintaining duplicate integrations.

**Independent Test**: Configure a source with two additional organizations, deliver an event, and verify visibility and any opted-in quiet period in each destination; confirm the destination list only contains organizations available to the configuring user.

**Acceptance Scenarios**:

1. **Given** an authorized source manager who belongs to multiple organizations, **When** they select additional destinations, **Then** the choices are limited to organizations they belong to.
2. **Given** a source with additional destinations, **When** an event arrives, **Then** the event and any applicable quiet period are available in every configured organization.
3. **Given** the person who created a source leaves or changes teams, **When** later deliveries arrive, **Then** the configured destinations continue to receive events.
4. **Given** a source manager without membership in an organization, **When** they configure destinations, **Then** that organization is unavailable for selection.

---

### User Story 5 - Manage source lifecycle safely (Priority: P2)

An organization administrator can edit, disable, delete, restore, or rotate a source credential. Disabling immediately prevents new deliveries from being accepted; deleted sources remain recoverable for 30 days and continue processing deliveries during that period so a restored source has no timeline gap.

**Why this priority**: Clear lifecycle controls let teams respond to credential exposure and recover from accidental deletion without losing change history.

**Independent Test**: Rotate a secret and verify both credentials work only during the overlap period; disable a source and verify new delivery attempts are rejected; delete, deliver, restore, and verify the event history remains continuous.

**Acceptance Scenarios**:

1. **Given** an active source whose credential is rotated, **When** a delivery is signed with either the current or previous credential within 24 hours, **Then** it is accepted; after the overlap period only the current credential is accepted.
2. **Given** a disabled source, **When** any delivery arrives, **Then** Grafana rejects it as unavailable and writes no event.
3. **Given** a source is deleted, **When** a delivery arrives during its 30-day recovery period, **Then** it is processed and remains available if the source is restored.
4. **Given** a deleted source inside its recovery period, **When** an authorized administrator restores it, **Then** its configuration, credential, destinations, settings, and event history are available again.
5. **Given** a source exceeds the recovery period, **When** retention cleanup occurs, **Then** the deleted source is permanently removed.
6. **Given** a user with the delegated source reader role, **When** they view sources, **Then** they can read source settings but cannot change them; a user with the delegated writer role can manage sources within the granted scope.
7. **Given** a source lifecycle change or credential rotation, **When** an auditor reviews the record, **Then** the action and acting user are available in the audit history.

### Edge Cases

- Deliveries with invalid credentials, stale signed timestamps, malformed bodies, or unknown source identifiers are rejected without creating an event.
- Missing optional commit, pull-request, author, or diff information does not prevent a valid event from appearing; unavailable enrichment is explained in event details.
- A delivery with labels that duplicate source defaults uses the delivery's value for those keys; other default labels remain.
- A recognized but unsupported event is acknowledged and ignored, while an invalidly authenticated delivery is rejected.
- A deployment event without an identifier cannot be correlated with a later finish or failure event; it receives only the configured maximum quiet window if quiet behavior is active.
- Sources are bounded by the configured per-source delivery rate and per-organization source limit; attempts over configured limits do not create duplicate events.
- A source cannot be configured to publish to an organization the source manager is not permitted to select.
- Enrichment failures, provider timeouts, and unavailable external repository hosts do not block the base change event from being recorded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization administrators MUST be able to create, view, edit, disable, delete, restore, and rotate credentials for change sources. Source management MUST also be available through a programmatic management interface, configuration-file provisioning, and the Terraform provider.
- **FR-002**: Each source MUST have a name, source type, default labels, optional dashboard or folder links, a signing credential, optional enrichment credential, quiet-during-deploy setting, quiet-window duration, additional destination organizations, and enabled or lifecycle state.
- **FR-003**: A source MUST support GitHub, GitLab, Argo CD, and a generic CI event format, and MUST be able to receive more than one supported format through the same source configuration.
- **FR-004**: Grafana MUST identify a delivery's format from its headers or body and authenticate GitHub deliveries with the configured webhook signature, GitLab deliveries with the configured token, and generic deliveries with a timestamped signed body that is no more than five minutes old. For Argo CD, possession of the source-specific delivery address is the credential. During the 24 hours after credential rotation, the current and previous credentials MUST both be accepted. Authenticated supported deliveries MUST be normalized into a consistent change event.
- **FR-005**: GitHub events MUST include deployment, deployment status, default-branch push, and release changes; GitLab events MUST include deployment, default-branch push, and release changes; Argo CD events MUST include sync running, succeeded, failed, and deployed changes. GitHub workflow-run events are included to support workflows that do not use native deployment records.
- **FR-006**: Unsupported event types from a recognized format MUST be acknowledged without creating an event. Invalid authentication MUST be rejected.
- **FR-007**: A change event MUST record its kind, event time, message, optional deployment identifier, labels, links, commit references, source identity and format, receipt time, and original delivery body. Supported kinds MUST include deploy started, deploy finished, deploy failed, rollback, configuration change, feature-flag change, and custom change.
- **FR-008**: Event labels MUST be formed from source defaults with delivery labels overriding matching keys. Events without a service label MUST be applicable to all services covered by the source.
- **FR-009**: Grafana MUST enrich available commit references with commit title, author, diff size, and associated pull-request or merge-request information when provider access permits. Enrichment MUST support public and self-managed GitHub and GitLab repositories, use an optional read-only provider credential, and report enrichment failures without losing the event.
- **FR-010**: Authorized source managers MUST receive tool-specific setup guidance and a source-specific delivery address and credential when creating or rotating a source. Grafana MUST support sending a sample event through the normal delivery and processing path.
- **FR-011**: Change events MUST appear as organization-wide changes on dashboards, in a Changes timeline, in Explore's annotation search, and in a recent-changes view on alert-rule details. The timeline MUST filter by service, environment, kind, time range, and free text.
- **FR-012**: New dashboards that have a service variable MUST have the Changes annotation enabled by default. A source's optional dashboard or folder links MUST control where this annotation is enabled automatically, not which dashboards can receive the organization's events.
- **FR-013**: Event details MUST display the message, author and commit or pull-request enrichment when available, labels, source name, and receipt time. They MUST allow readers to inspect the original delivery body and copy a command that can resend the delivery.
- **FR-014**: Quiet-during-deploy behavior MUST be disabled by default and configurable per source. When enabled, a deployment-start event MUST create a quiet period in the source and all destination organizations, matching the event's user-defined labels.
- **FR-015**: The default quiet window MUST be 15 minutes and the maximum MUST be two hours. Repeated deployment-start events with the same deployment identifier MUST extend an open window; a matching finish or failure MUST end it immediately.
- **FR-016**: Quiet periods created from changes MUST be identifiable on the alert quiet-period management view by source, deployment, and a link to the originating event.
- **FR-017**: A source MUST be able to publish every event to its owning organization and a configured list of additional organizations. Source managers MUST only be able to select organizations of which they are members; publishing MUST continue independently of the creator's membership.
- **FR-018**: Rotating a source credential MUST leave the previous credential valid for 24 hours. The replacement credential MUST be displayed only at creation or rotation time.
- **FR-019**: Disabling a source MUST cause subsequent deliveries to be rejected as unavailable. Deleting a source MUST retain it and its event history for 30 days, permit restoration, and continue processing its deliveries during that recovery period.
- **FR-020**: Reading changes MUST use existing annotation-reading access. Adding the Changes annotation MUST require dashboard-editing access. Source management MUST be restricted to organization administrators by default, with fixed reader and writer roles available for delegated management; provisioning for any organization MUST require server-administrator authority.
- **FR-021**: Administrators MUST be able to configure a per-source delivery rate limit (default 600 per minute), a per-organization source limit (default 100, with zero meaning unlimited), deleted-source retention (default 30 days), and whether enrichment is enabled.
- **FR-022**: Change source creation, update, deletion, restoration, and credential rotation MUST be auditable with the acting user. Delivery, processing delay, enrichment, and open quiet-period activity MUST be measurable with bounded metric dimensions, and delivery outcomes MUST be recorded in server logs without logging source credentials.
- **FR-023**: Existing hand-created annotations MUST remain unchanged and continue to work. Change Events MUST not trigger deployments, approve changes, post comments to source-control pull requests, or update deployment statuses.

### Key Entities *(include if feature involves data)*

- **Change source**: An organization-owned integration configuration with a source type, default labels, credentials, optional links, destinations, quiet behavior, and lifecycle state.
- **Change event**: A normalized record of a deployment or other operational change, with time, message, labels, links, commit references, source identity, enrichment, and original delivery context.
- **Deployment quiet period**: A bounded period associated with a deployment identifier and source, during which alerts matching the event labels are quieted in one destination organization.
- **Destination organization**: An organization that receives a source's events and any quiet periods in addition to the source's owning organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of valid deliveries at up to 50 deliveries per second per instance are visible in the appropriate Grafana views within five seconds of receipt.
- **SC-002**: A platform engineer can create and verify a source using its setup guidance and sample event in ten minutes or less, without writing a CI delivery script or storing a long-lived Grafana user credential in the delivery system.
- **SC-003**: For events with provider-accessible commit and pull-request data, at least 90% show the available commit title, author, diff size, and associated pull-request or merge-request context.
- **SC-004**: Every event for a source configured with additional organizations appears in all configured destination organizations, and every opted-in deployment quiet period opens or closes consistently in those organizations.
- **SC-005**: Quiet periods close within one minute after a matching deployment finish or failure is processed, and repeated starts extend the associated period without creating duplicate active periods.
- **SC-006**: Within the GA measurement period, at least 25% of active instances have one or more change sources and support tickets tagged for deploy markers decrease by 50% from the baseline.
- **SC-007**: At least 30% of incidents tracked in Grafana IRM have the Changes drawer opened during investigation.

## Assumptions

- The initial provider set is GitHub, GitLab, Argo CD, and generic CI. GitHub workflow-run events are included for teams that do not use GitHub deployment records; Bitbucket is deferred, with the generic format as its interim path.
- The Changes drawer is available in dashboard and Explore workflows. Changes are discoverable through Explore annotation search by default; a separate Explore graph overlay is not required for the initial release.
- Changes are not automatically attached to Grafana IRM incidents in this release. The existing alert-rule recent-changes view is included; automatic incident correlation is post-GA.
- The two-hour maximum quiet window is fixed for this release and is not configurable per instance.
- Source management is organization-owned and defaults to organization administrators, with delegated reader and writer roles. Source credentials are shown only when first created or rotated; the Argo CD source-specific delivery address is treated as a bearer credential.
- The deleted-source recovery period is 30 days by default. Deliveries received while a source is deleted but retained are processed, as specified in the PRD, so restoration preserves a continuous history.
- Existing annotation retention and annotation-reading permissions govern change event retention and visibility. Existing annotations are not migrated or altered.
- Source-specific rate and organization source limits use the configured defaults in the PRD; administrators can adjust the settings where the feature supports configuration.
- The feature is initially controlled by the `changeEvents` feature toggle, off by default for public preview and on by default at general availability.
- This specification captures the customer-visible scope and outcomes; implementation architecture, storage choices, route shapes, and release planning belong to later Spec Kit steps.
