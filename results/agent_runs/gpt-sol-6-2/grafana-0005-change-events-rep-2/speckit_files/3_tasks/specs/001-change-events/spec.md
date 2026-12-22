# Feature Specification: Change Events

**Feature Branch** — Detached checkout

**Created** — 2026-12-08

**Status** — Draft

**Input** — Approved Change Events PRD for Grafana 13.6 public preview and 14.0 GA.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect CI/CD and verify a delivery (Priority: P1)

A platform engineer configures a source once and records changes from GitHub, GitLab, Argo CD or generic CI without a Grafana user token in CI.

**Why this priority** — Reliable ingestion is the basis for every timeline.

**Independent Test** — Create a source and verify that sample and authenticated real deliveries reach its timeline.

**Acceptance Scenarios**

1. **Given** source management access, **when** the engineer creates a source, **then** Grafana presents copyable setup credentials and tool-specific instructions, and Send test event exercises the real ingest flow.
2. **Given** a source with default labels and valid credentials, **when** GitHub and Argo CD send supported events to it, **then** both appear under that source and each delivery can override its default labels.
3. **Given** valid credentials and an unsupported event type, **when** the tool sends the event, **then** Grafana acknowledges it without creating a change or silence.

### User Story 2 - Investigate a change in context (Priority: P1)

A service owner adds Changes to a dashboard and an on-call viewer uses the marker and timeline to identify what shipped.

**Why this priority** — Responders need deployment context where they already investigate incidents.

**Independent Test** — Seed changes for several services and environments and open the dashboard, Explore and alert detail as a viewer.

**Acceptance Scenarios**

1. **Given** a dashboard with service and environment selections, **when** the viewer changes the time range or filters the drawer, **then** matching changes appear and unrelated events are excluded.
2. **Given** an enriched event, **when** the viewer opens its detail, **then** they see the commit, author, pull or merge request and diff size along with the source and labels.
3. **Given** events for a labeled alert rule, **when** the viewer opens its details, **then** the panel shows the service's changes from the last six hours. The same events can be found in Explore using the change tag.

### User Story 3 - Quiet rollout notifications (Priority: P2)

A platform engineer opts a source into deployment silences scoped to the deployed service.

**Why this priority** — Rollout noise can page responders unnecessarily.

**Independent Test** — Send a start, a subsequent start for the same deployment, and a terminal event against matching and unrelated alerts.

**Acceptance Scenarios**

1. **Given** quieting is enabled and a start has a deployment ID and service label, **when** it is processed, **then** matching notifications are silenced and the Silences page links back to the event.
2. **Given** an open window, **when** another start for the same deployment arrives, **then** the window extends from that start. A finish or failure ends it immediately, and an unclosed window expires at its deadline.

### User Story 4 - Share changes across organizations (Priority: P2)

A platform engineer configures one source for several authorized organizations.

**Why this priority** — Platform teams can give business units their own timelines without duplicating CI setup.

**Independent Test** — Configure fan-out, send one delivery, then remove the configuring user's membership and send another.

**Acceptance Scenarios**

1. **Given** authorized targets, **when** a delivery is processed, **then** the owning and target organizations each see the same merged labels and their own eligible silence. Other organizations see neither.
2. **Given** a configured source, **when** the configuring user's membership ends, **then** existing fan-out continues.

### User Story 5 - Recover a source or stop deliveries (Priority: P2)

A platform engineer recovers accidental deletions and disables compromised sources immediately.

**Why this priority** — Recoverability and stopping compromised traffic require distinct controls.

**Independent Test** — Rotate, delete and restore a source, then disable it and verify subsequent deliveries are rejected.

**Acceptance Scenarios**

1. **Given** an enabled source, **when** it is deleted and restored within the retention period, **then** its settings, credentials and history return, including events processed while deleted.
2. **Given** a disabled source, **when** the next delivery arrives with valid credentials, **then** it receives Gone and creates no event or silence.
3. **Given** a rotated signing secret, **when** deliveries use the previous secret during and after the 24-hour overlap, **then** only deliveries within that overlap authenticate with it.

### Edge Cases

- Invalid credentials, stale Generic timestamps, malformed supported payloads and deliveries exceeding the rate limit create no event or silence. Acknowledged unsupported events create neither.
- A missing service label makes the event visible across services covered by the source. It cannot create a deployment silence. A missing deployment ID permits a marker and prevents window creation or closure.
- A terminal event without an open window still creates a marker. Duplicate deliveries and processing retries must avoid duplicate markers and silences, while distinct rollout progress deliveries may extend an open window.
- Enrichment errors leave the marker available. Failure in one authorized destination does not prevent processing in the others. Retries affect only unfinished work.
- Deleting an already disabled source preserves its disabled status through recovery. Permanent removal ends delivery acceptance, while historical events follow existing annotation retention.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Each organization-owned source MUST have an identifier, unique name within its organization, setup type, default labels, optional dashboard and folder links, signing credential, optional enrichment credential, quieting settings, additional destination organizations and lifecycle state.
- **FR-002** — Authorized operators MUST be able to list, create, edit, disable, delete and restore sources through the source management UI and programmatically, including file provisioning and Terraform. Server administrators MUST be able to provision across organizations. Org Admins have read and write rights by default. Delegated fixed roles MUST support separate source reader and writer rights.
- **FR-003** — On creation, Grafana MUST offer a copyable ingest URL and signing secret, setup instructions for the chosen type, and a sample delivery through the normal ingest path. Credential values MUST be protected at rest and accessible only to authorized source operators as needed for setup. Rotation MUST reveal the new signing secret once and accept either signing secret for 24 hours.
- **FR-004** — One source MUST accept multiple formats. Detect GitHub first from its event header, then GitLab from its event header, then Argo CD from its notification user agent or top-level application object, and otherwise Generic. The configured source type selects setup guidance and the default enrichment provider.
- **FR-005** — Deliveries MUST authenticate without a Grafana user session or user token. GitHub uses a signature over the body, GitLab uses the webhook token, and Generic signs the timestamp and body with five minutes of allowed clock skew. Argo CD uses a revocable, unguessable URL credential separate from the source identifier. Authentication MUST precede acceptance, including for unsupported types.
- **FR-006** — Grafana MUST acknowledge supported deliveries with a tracking ID once accepted for processing and acknowledge and discard authenticated unsupported types. Supported deliveries include GitHub deployments, deployment statuses, default-branch pushes and releases, GitLab deployment hooks, default-branch pushes and releases, and Argo CD sync running, succeeded, failed and deployed notifications. Generic accepts the supported change kinds as supplied.
- **FR-007** — Events MUST record occurrence and receipt times, message, kind, optional deployment ID, merged labels, links, commit references, source metadata, detected format and original delivery. Supported kinds are `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change` and `custom`. Delivery labels win over defaults. Deployment correlation uses the provider deployment ID, Argo CD application name plus sync revision, or the Generic deployment ID.
- **FR-008** — Grafana MUST expose changes as organization-wide annotations under existing annotation read permissions and retention, searchable in Explore using `change` and identifiable by change kind, service, environment and source. Dashboard and folder links enable Changes automatically in those scopes. The query is enabled by default for new dashboards with a service variable and can be added by dashboard editors. Dashboard markers honor the selected time range and service.
- **FR-009** — The Changes drawer MUST be available beside the time picker on dashboards and in Explore and honor the selected time range, available service and environment selections and free-text filter. The programmatic timeline MUST support service, environment, kind, from/to and text filters. The alert detail panel MUST show changes for the alert rule's service over the preceding six hours.
- **FR-010** — Event detail MUST show the message, author when available, commit and pull or merge request context, labels, source name and receipt time. Authorized operators MUST be able to inspect the original JSON in a formatted view and copy a curl replay that authenticates with a credential supplied locally by the operator. Ordinary annotation readers MUST receive safe event detail with raw bodies, source credentials and replay material restricted to authorized operators.
- **FR-011** — When enrichment is enabled, Grafana MUST retrieve commit title, author, additions, deletions and associated pull or merge request number and title where available, for up to 20 references per event. GitHub and GitLab public and authorized self-managed instances MUST be supported, including explicitly approved nonstandard ports. Public repositories may enrich without credentials. Requests MUST time out after 10 seconds, reuse eligible results for 24 hours within the same repository, commit and authorization scope, and show a sanitized provider failure detail capped at 2 KB. Credentials and outbound requests MUST be restricted to approved provider destinations.
- **FR-012** — Quiet during deploys MUST default off. When enabled, a qualifying start creates one silence per destination scoped by the event labels, excluding internal `change_*` labels. Its configured duration defaults to 15 minutes and cannot exceed two hours. A distinct matching start resets the deadline to the current time plus the configured duration. Finish and failure end the matching window. Windows are scoped to destination, source and deployment ID. Silences MUST identify the source and deployment and link to the event.
- **FR-013** — Also post to MUST write each event into its owning organization and each additional authorized organization once with identical labels, including eligible deploy windows. The picker shows organizations the current operator belongs to and allows selecting only authorized destinations. Authorization MUST also be enforced for programmatic changes. Fan-out belongs to the organization and survives the configuring user's departure.
- **FR-014** — Disabling MUST return Gone for subsequent deliveries and prevent further writes from pending deliveries. Deleting moves a source to Recently deleted for 30 days by default, with the retention configurable. An enabled source continues accepting deliveries while recoverable. Restoring recovers credentials, settings and retained history. Administrators MUST be able to disable a recoverable source.
- **FR-015** — The `changeEvents` toggle MUST default off for the 13.6 public preview and on for 14.0 GA. Administrators MUST be able to configure the per-source rate limit (600 deliveries per minute by default), per-org source limit (100 by default, zero for unlimited), deleted-source retention, and enrichment availability (on by default). Existing manual annotations continue to work. Migration guidance MUST cover replacing custom CI annotation steps.
- **FR-016** — Operators MUST be able to monitor delivery counts by format and result, processing lag, enrichment requests by provider and status, and open windows. Metric dimensions MUST use bounded values and exclude source IDs. Each delivery MUST produce an informational log with source identifier, format and result. Enterprise audit records MUST identify the acting user on create, update, delete, restore and rotation. Product analytics MUST measure source counts by organization and type, Changes annotation adoption and drawer opens.

### Key Entities *(include if feature involves data)*

- **Change source** — Organization-owned configuration, submission credentials, default labels, links, authorized destinations and lifecycle.
- **Delivery** — Original request body and verified format, receipt time and delivery outcome.
- **Change event** — Normalized record from a delivery, with organization-visible markers, links, commits and enrichment.
- **Deployment window** — Time-limited notification silence associated with an organization, source and deployment.
- **Enrichment result** — Commit and code-review context or a sanitized failure associated with an authorized repository lookup.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a setup trial, at least 90% of participating platform engineers connect a supported tool and see their first test marker within five minutes using only Grafana and provider setup instructions.
- **SC-002** — At 50 deliveries per second per instance across sources within their rate limits, 99% of accepted deliveries are acknowledged in under 150 ms and accepted markers become visible within five seconds of acknowledgement without waiting for enrichment.
- **SC-003** — In a trial with one owning organization and fourteen authorized targets, each organization sees exactly one copy per delivery with matching labels, and an unrelated organization sees zero copies.
- **SC-004** — All matching deployment alerts in the rollout acceptance suite are quiet during the open window and eligible to notify immediately after closure, subject to ordinary notification policies.
- **SC-005** — By GA, at least 25% of measured active instances have at least one source, deploy-marker support tickets fall by 50% against the pre-preview baseline, and the drawer is opened in at least 30% of measured Grafana IRM incidents.

## Assumptions

- The PRD's detailed recovery flow governs deletion. Disable is the immediate stop control. The recovery interface makes continued delivery explicit.
- An Argo CD ingest URL contains a separate high-entropy bearer credential and can be revoked or rotated. Raw delivery and replay access require source write authority and access to the event's organization. Source secrets are never embedded in copied commands or shared across organizations.
- Cross-org setup requires membership and destination authorization to configure fan-out. Self-managed enrichment requires explicit approval of destination origins and credential scope, including redirects. Private repository results are reusable only within equivalent authorization scope.
- Deployment starts and in-progress statuses open or extend windows, successful terminal statuses close them, and unsuccessful terminal statuses close them as failures. Default-branch pushes map to configuration changes and releases to custom events unless a delivery carries a more specific supported meaning. A source-plus-deployment correlation is authoritative within each destination.
- GitHub workflow_run and a native Bitbucket adapter are outside GA scope. Generic remains available. Explore graph overlays are opt-in. Automatic IRM attachments are post-GA, and the two-hour window cap is fixed.
- Dashboard events without a service label are included on service-filtered views within the source's coverage. Alert rules without a service label omit the Changes panel. Source links govern automatic dashboard setup. The rollout depends on existing annotation permissions and retention, organization-scoped Grafana Alertmanager and access to supported code hosts.
- Deployment orchestration, risk scoring, causal inference and writes back to CI or source-control tools are out of scope. Target rollout dates are January 18, 2027 for internal use, February 8 for design partners, March 24 for public preview and June 2027 for GA.
