# Feature Specification: Change Events

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Approved Change Events PRD covering CI/CD integrations, change timelines, and deploy silences.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect delivery tools (Priority: P1)

As a platform engineer, I configure one source for a service and use its delivery URL to send changes from multiple tools.

**Why this priority** — Teams need a working source before they can see changes.

**Independent Test** — Create a source, send a test event, then submit valid deliveries from GitHub, GitLab, Argo CD, and Generic CI to the same source.

**Acceptance Scenarios**

1. Given a source manager, when they create a source, then Grafana provides copyable credentials and format-specific setup instructions, and a test event passes through normal ingestion.
2. Given a configured source, when supported authenticated deliveries arrive, then each produces a change with the delivery labels taking precedence over source defaults.
3. Given an authenticated delivery of an unsupported event type, when it arrives, then the sender receives a success acknowledgment and Grafana creates no change or silence.

### User Story 2 - Investigate a change (Priority: P1)

As an on-call engineer, I can see recent changes alongside telemetry and inspect their commit and review context.

**Why this priority** — On-call engineers need deployment context during incidents.

**Independent Test** — Seed events for multiple services and environments and inspect them as a viewer on a dashboard, in Explore, and on an alert rule.

**Acceptance Scenarios**

1. Given a dashboard with service and environment selections, when a viewer opens the timeline or inspects a marker, then the current time range and applicable selections determine the displayed changes.
2. Given a change with enrichment, when the viewer opens its details, then they see the commit, author, PR or merge request, and additions and deletions. A change is still visible if enrichment fails.
3. Given an alert rule with a service label, when a viewer opens its details, then matching changes from the preceding six hours appear. Given the Explore annotations query, the viewer can find changes using the `change` tag.

### User Story 3 - Quiet alerts during a deployment (Priority: P2)

As a platform engineer, I opt in to silence alerts that match a rollout and resume notifications when it ends.

**Why this priority** — Release teams need a bounded way to suppress expected rollout noise.

**Independent Test** — Start and finish a deployment while observing alerts that match and differ from the event labels.

**Acceptance Scenarios**

1. Given eligible labels and an opted-in source, when a deployment starts in two destination orgs, then matching alerts are silenced in both orgs and the Silences page identifies the source, deployment, and originating change.
2. Given an open window, when another start arrives for the same deployment, then the window extends from the new start's processing time. When a finish or failure arrives, then both orgs' windows expire immediately.
3. Given a missing completion, when the configured window elapses, then matching alerts resume.

### User Story 4 - Manage shared sources safely (Priority: P2)

As a platform engineer, I can route changes across orgs, rotate credentials, stop a source, or recover it after an accidental deletion.

**Why this priority** — Platform teams need shared delivery and predictable credential revocation.

**Independent Test** — Configure a second org, remove the creator's membership, rotate credentials, then disable, delete, and restore the source.

**Acceptance Scenarios**

1. Given authorized destinations, when the creator leaves, then each destination continues receiving identically labeled events.
2. Given a rotated secret, when a delivery uses the previous secret within 24 hours, then it succeeds. After that interval it fails.
3. Given a disabled source, when the next delivery arrives, then the endpoint returns Gone and produces no writes for that delivery.
4. Given deletion of an active source, when a delivery arrives during retention and a manager restores the source, then the original credentials, settings, and complete event history are available.

### Edge Cases

- Unauthenticated or malformed deliveries create no changes or windows. Rate-limited deliveries receive a rejection without side effects.
- Source limits count active, disabled, and recoverable sources. Destination lists exclude duplicates and the owning org.
- Changes with no service label match every service within their source's coverage. A dashboard without an applicable variable has no filter for that dimension.
- A disabled source remains unable to receive events during deletion and after restoration until explicitly enabled. A purged source can no longer receive deliveries or be restored.
- A terminal deployment event with no corresponding window leaves silences alone. Starts without a deployment ID or usable alert matchers still record a change.
- A destination that no longer exists receives no new writes. Other authorized destinations continue to receive events.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Source managers MUST be able to list, create, edit, enable, disable, delete, and restore sources through administration, source management interfaces, file provisioning, and Terraform. A source has an owning org, stable identifier, name unique within that org, type, labels, optional dashboard and folder links, credentials, window settings, destinations, and lifecycle state.
- **FR-002** A source's type MUST select its setup instructions and default enrichment provider. The setup form MUST provide its delivery URL, signing secret, copy controls, and a test event through the same validation and ingestion path used by external tools.
- **FR-003** Each source MUST recognize formats per delivery in this order: GitHub event header, GitLab event header, Argo CD format indicators (notification user agent or top-level application object), then Generic. Format recognition MUST be independent of the configured source type.
- **FR-004** Grafana MUST authenticate each delivery before accepting it. GitHub uses its native signed-body verification, GitLab its native shared-token verification, and Generic a signed body with a five-minute timestamp tolerance. Argo CD uses a revocable, confidential delivery credential. Signing secrets and enrichment tokens MUST be encrypted at rest. Rotation MUST preserve the previous signing secret for 24 hours.
- **FR-005** Supported deliveries MUST be acknowledged as accepted with an event ID after they are durably accepted for processing. Authenticated unsupported events MUST be acknowledged without creating a change. Support GitHub deployments, deployment statuses, default-branch pushes, and releases; GitLab deployment, default-branch push, and release hooks; Argo CD sync running, succeeded, failed, and deployed notifications; and Generic events as declared by the sender.
- **FR-006** A recorded event MUST include kind, event and receipt times, message, labels, links, commit references when provided, detected format, source identity, optional deployment ID, and the original delivery subject to access controls. Supported kinds are `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, and `custom`. Deployment IDs come from the provider deployment identifier, the Argo CD application name and sync revision, or the Generic delivery. Commit and repository references come from the delivery. Delivery labels override defaults.
- **FR-007** Events MUST be available as organization-wide annotations under existing annotation retention, discoverable by the change, kind, source, and present service and environment tags. New dashboards with a service variable and dashboards covered by source links automatically enable Changes. Dashboard and folder links control automatic enablement. Dashboard editors can enable or configure Changes. Existing annotations continue to behave as before.
- **FR-008** The dashboard and Explore Changes drawers MUST provide a timeline with time-range, service, environment, and free-text filtering where those selections apply. Programmatic readers MUST also be able to filter by kind. The alert rule detail MUST show changes matching its service in the last six hours. Explore MUST offer changes through the Annotations query type.
- **FR-009** Marker previews and change details MUST show recorded context as available, including the message, labels, source, receipt time, author, commit and PR or merge request details. Authorized source managers in the owning org MUST be able to inspect the exact stored delivery formatted for reading and copy a replay command that requires separately supplied credentials where applicable. Normal event reads and destination orgs MUST expose only the permitted change context.
- **FR-010** Enrichment MUST support public and administrator-approved self-managed GitHub and GitLab instances. It MUST fetch commit title, author, additions, deletions, and associated review number and title where available. Public repositories work without a token. Private enrichment uses credentials scoped to the approved provider and destination. Requests are limited to 10 seconds each and 20 commits per event. Repeated lookups within 24 hours reuse results within the same authorization scope. Failures leave the change readable and provide bounded, sanitized diagnostics to authorized source managers.
- **FR-011** Quiet during deploys MUST default off. When enabled, Grafana MUST create a silence per source, deployment ID, and target org using all eligible event labels, excluding internal `change_*` labels. The window defaults to 15 minutes and is capped at two hours. A repeated start extends an open window to the processing time plus the configured duration. A matching finish or failure expires it immediately. The Silences page MUST show the source name and deployment ID in the comment and link to the originating change.
- **FR-012** The Also post to picker MUST show only orgs the actor belongs to. Destination configuration MUST require permission in each target org or server-admin provisioning authority. Each configured org and the owning org MUST receive one event with the same labels and independent silence handling. Continued delivery MUST be independent of the creator's membership.
- **FR-013** Disabled sources MUST return Gone from the next delivery onward. Deletion MUST retain a source in Recently deleted for 30 days by default. A previously active source continues to accept and process deliveries during that period. Restore MUST recover the source's prior state, credentials, configuration, and retained history. A manager can disable a recoverable source to revoke delivery access immediately.
- **FR-014** Org Admins MUST have source read and write rights by default, with assignable fixed reader and writer roles. Source write controls lifecycle and credential rotation. Existing annotation read permissions govern change visibility. Dashboard edit permission governs Changes configuration. Server admins can provision across orgs.
- **FR-015** Server admins MUST be able to control the feature through `changeEvents` and configure the per-source rate limit (600 deliveries/minute), per-org source limit (100, with zero allowing unlimited), deleted retention (30 days), and enrichment (on by default). The toggle defaults off for 13.6 preview and on for 14.0 GA. A migration guide MUST cover replacing hand-built CI change markers.
- **FR-016** Operators MUST be able to monitor delivery counts by format and result, worker lag, enrichment request counts by provider and status, and open deploy windows. Metric dimensions MUST be bounded. Delivery logs MUST record source identity, format, and result without credentials. Enterprise audit records MUST identify the actor for source creation, update, deletion, restoration, and rotation. Product analytics MUST measure sources per org by type, dashboard adoption, and drawer opens.

### Key Entities *(include if feature involves data)*

- **Change source** owns settings, credentials, lifecycle state, and authorized destinations within one org.
- **Change event** represents a normalized delivery with context and an organization-specific timeline entry.
- **Commit enrichment** attaches provider review and diff information or a diagnostic to a commit reference.
- **Deploy window** associates one target org, source, and deployment ID with an alert silence and expiration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At 50 valid deliveries per second per instance within per-source limits, 99% of accepted deliveries are acknowledged in under 150 ms and become visible in each healthy target org within five seconds of acceptance, with enrichment allowed to complete separately.
- **SC-002** At least 90% of preview usability participants connect one supported source and see a test change on their first attempt without a custom Grafana script or Grafana user token.
- **SC-003** All acceptance scenarios for source disablement, deployment-window expiry, and delivery into authorized destinations pass before public preview.
- **SC-004** By GA, 25% of active instances have at least one source, deploy-marker support tickets fall 50% against the preceding comparable period, and a Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- Preview and GA include the listed formats. Generic covers Bitbucket and GitHub workflows without deployment events. Native Bitbucket and GitHub `workflow_run` mappings are deferred. Explore graph overlays are opt-in. Automatic IRM attachments are post-GA. The two-hour window cap is fixed.
- For normalization, default-branch pushes are configuration changes, releases and Argo CD deployed notifications are completed deploys, and provider deployment states map to start, success, or failure as applicable. Other provider states are ignored. Generic accepts all listed kinds. Receipt time is used when a delivery lacks an event time.
- The detailed lifecycle requirements take precedence over the goal summary. Disablement is the immediate revocation action. Deleting a disabled source preserves its disabled state, and deletion of an active source preserves delivery continuity.
- Argo CD setup uses a high-entropy, revocable URL capability distinct from the source's ordinary identifier and available only to authorized source managers. Other formats use their specified native verification. Secrets and URL capabilities are excluded from event data and logs.
- Delivery-supplied repository references identify repositories within approved enrichment destinations. Credential scope must hold across redirects. Raw delivery inspection and replay are owning-org management functions, and provider failures expose sanitized diagnostics rather than upstream bodies. Fan-out requires destination write authorization at configuration time.
- Alert silences rely on Grafana Alertmanager. Missing deployment IDs or usable matchers suppress silence creation. Labels and change visibility rely on existing annotations. The no-script setup goal applies to tools with compatible webhook support. Generic senders must be able to produce the required signature.
- Deployment orchestration, causal correlation, risk scoring, provider write-back, and replacement of existing annotations are out of scope.
