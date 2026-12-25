# Feature Specification: Change Events

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Change Events PRD, design review 2026-12-03. Teams need to answer “what changed?” during incidents and optionally suppress rollout notifications for the affected service.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a service and control its source (Priority: P1)

Dana connects payments CI once and manages its credentials when staff or tools change.

**Why this priority**: A trustworthy timeline starts with a working connection that the platform team can revoke.

**Independent Test**: Create payments-ci, send a test event, then deliver a GitHub deployment and an Argo CD sync to its URL.

**Acceptance Scenarios**:

1. **Given** a new source with payments labels, **when** Dana follows the tool instructions and sends both deliveries, **then** both appear under payments-ci with their respective formats.
2. **Given** a rotated secret, **when** the tool uses its old secret just before and at the 24-hour deadline, **then** only the first delivery is accepted.
3. **Given** a disabled or deleted source, **when** the next delivery arrives, **then** Grafana returns 410 and creates no event or silence. Restoring within retention recovers the pre-delete history and settings.

### User Story 2 - Find the change behind a marker (Priority: P1)

Luis adds Changes to a dashboard. During an incident Mei reads the deployment message, commit author, PR title and diff size without leaving it.

**Why this priority**: Markers answer the incident question only if responders can find the relevant service and revision.

**Independent Test**: Seed changes for two services and environments, open a dashboard as a Viewer, then find the same change in Explore and on a matching alert rule.

**Acceptance Scenarios**:

1. **Given** a payments production dashboard, **when** Mei selects the incident period, **then** its drawer shows matching changes, including applicable service-wide markers, and excludes unrelated services, environments and times.
2. **Given** a marker with enrichment, **when** Mei inspects it, **then** she can identify the commit, PR and diff size. If the provider fails, the original marker remains readable with a diagnostic.
3. **Given** a source manager troubleshooting labels, **when** they inspect the original delivery and replay it with valid credentials, **then** the resulting event follows ordinary authentication, label and destination rules.

### User Story 3 - Keep pages quiet through a rollout (Priority: P2)

Dana enables Quiet during deploys for a production source so the on-call engineer receives pages again as soon as rollout ends.

**Why this priority**: Silencing depends on reliable deploy events and affects live notifications.

**Independent Test**: Start a canary, repeat the start on a later wave, then report failure while another deployment remains in progress.

**Acceptance Scenarios**:

1. **Given** quieting is enabled, **when** a wave starts, **then** only alerts matching all its eligible labels are silenced and an operator can trace the silence to the event.
2. **Given** two open deployments, **when** the first repeats its start and later fails, **then** its single window extends and closes immediately on failure. The second keeps its original deadline.
3. **Given** no completion arrives, **when** the deadline passes, **then** normal notifications resume for alerts with no other applicable silence.

### User Story 4 - Publish platform changes across organizations (Priority: P2)

Dana configures one platform source for fourteen business units. Each unit investigates platform deploys inside its own organization.

**Why this priority**: Shared delivery removes repeated setup for customers operating multiple organizations.

**Independent Test**: Configure fourteen approved destinations, remove Dana's membership, then deliver a start and finish.

**Acceptance Scenarios**:

1. **Given** an organization-owned source, **when** its creator leaves, **then** the owning organization and each approved destination still receive one marker and manage one corresponding window per deployment.
2. **Given** an organization outside the destination set, **when** its viewer searches for the deployment, **then** neither a marker nor a silence from that source appears there.

### Edge Cases

- Authenticated unsupported events are acknowledged and discarded. Invalid credentials, expired Generic timestamps and malformed supported deliveries create no side effects.
- A missing deployment ID still permits a marker. An empty matcher set or missing ID never opens a silence. A finish without an open window leaves other silences untouched.
- If one destination is temporarily unavailable, processing can retry that destination without duplicating markers or extending windows in successful destinations.
- A linked folder affects automatic dashboard setup. Moving a dashboard does not move an organization's event history.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Under Administration → Change events, a source manager can create an org-owned source with a unique name within that org, type, default labels, optional linked dashboards/folders, optional enrichment credential, enabled state, quiet settings and additional organizations. Creation generates a unique UID and signing secret. Provide copy controls for the ingest URL and secret, type-specific instructions and a test delivery through the real intake path.
- **FR-002** — Support create, edit, disable, delete and restore through the UI, source management API, YAML file provisioning and Terraform. Server administrators can provision for any org. Support signing-secret rotation with one-time return of the new secret and 24-hour overlap for the immediately preceding secret. Protect stored secrets and enrichment credentials.
- **FR-003** — Default source settings and credential access to Org Admins. Provide delegable fixed:changesources:reader and fixed:changesources:writer roles with changesources:read and changesources:write permissions respectively. Require write permission for mutations. Existing annotation read permissions govern event visibility in each org. Dashboard editors can add Changes.
- **FR-004** — One ingest URL accepts multiple tools without a Grafana account or API token. Source type selects setup guidance and preferred enrichment provider. Detect format in priority order by GitHub event header, GitLab event header, Argo CD notifications user-agent prefix or top-level app object, then Generic.
- **FR-005** — Verify GitHub's native body signature, GitLab's native secret token and Generic's timestamped signature over timestamp and exact body (maximum clock difference five minutes). Authenticate Argo CD by possession of a source-specific confidential ingest URL. Reject a failed authentication check without falling back to another format. A format hint alone never authorizes a delivery. Credential-bearing URLs must be revocable and hidden from event readers.
- **FR-006** — Map GitHub deployments, deployment statuses, default-branch pushes and releases, and GitLab Deployment Hooks, default-branch Push Hooks and Release Hooks. Use the provider deployment ID where available. For Argo CD map on-sync-running to started, on-sync-failed to failed, and on-sync-succeeded/on-deployed to finished. Identify that deployment by application name and sync revision. Generic accepts the supplied kind, optional deployment ID, message, labels, commit and links.
- **FR-007** — Accept supported authenticated deliveries for asynchronous processing with 202 and an event ID. Return 202 for authenticated unsupported types without publishing a marker. Record event time, receipt time, kind, message, optional deployment ID, labels, links, commit references, source identity, detected format and original delivery. Supported kinds are deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change and custom.
- **FR-008** — Delivery labels override source defaults with the same key. A change lacking service applies across services covered by that source, retaining environment and organization boundaries. Publish organization annotations with change, change_kind, change_source and applicable service and env tags using key:value for valued tags. Apply existing annotation retention and preserve hand-built annotations.
- **FR-009** — Enable Changes automatically on new dashboards with a service variable and on dashboards selected directly or through a linked folder. Links control automatic display only. Match the dashboard service selection and time range. Provide a timeline drawer beside the time picker on every dashboard and in Explore, supporting service, environment, kind, time bounds and text search. Use dashboard service and environment selections where present. Explore annotation searches must find the change tag. Alert rule detail shows changes in the last six hours for the rule's service.
- **FR-010** — Show marker context on hover and event detail with message, author, revision, commit and PR/MR title and number where applicable, additions/deletions, links, labels, source and receipt time. Provide authorized source managers with View raw delivery (original JSON, pretty-printed) and Copy as curl (a replay command for the original body and format). Apply the same raw-delivery access check on every event-reading surface, including annotation exports. Ordinary annotation access must not confer access to reusable source credentials.
- **FR-011** — For up to 20 referenced commits, obtain commit title, author, diff statistics and associated PR/MR from the public or configured enterprise provider. Use repository and revision from the delivery. Support multiple self-managed installations, including nonstandard ports, per source. GitHub and GitLab sources prefer their provider. Generic and Argo CD try GitLab then GitHub. Public repositories can enrich without a token. Reuse results for the same authorized provider, repository and revision for 24 hours. Allow ten seconds per provider request. Show a diagnostic of up to 2 KB for unsuccessful responses with sensitive content removed. Failure or disabled enrichment leaves the event available.
- **FR-012** — Quiet during deploys defaults off. When enabled, a start opens an ordinary Grafana Alertmanager silence in each receiving org using all merged labels except internal change_* labels. Scope each window to org, source and deployment ID. Its duration defaults to 15 minutes with a hard two-hour maximum. Repeat starts extend the same window to the repeat start's receipt time plus duration. Matching finish or failure expires it immediately. The Silences page links the event and displays “Created by change source <name> for deployment <id>”.
- **FR-013** — Also post to lists the configuring user's organizations. Require destination authorization for publishing events and, when enabled, creating silences. Publish identical labels to the owning org and each distinct approved destination. Delivery authority belongs to the organization and survives creator departure. Destination revocation stops future writes there.
- **FR-014** — Disable and delete take effect from the next delivery (410 Gone). Keep deleted sources in Recently deleted for the configured retention, then purge the recoverable source. Restore its identity, secret, settings, earlier state and retained history within that period. Retain evidence of deliveries accepted before deletion under normal annotation retention.
- **FR-015** — Server admins control changeEvents (off by default for 13.6 preview, on by default for 14.0 GA). Expose per-source deliveries/minute (600 default), sources/org (100 default, zero unlimited), deleted retention (30 days default) and enrichment (enabled default). Enforce configured limits and report rejected admissions to callers.
- **FR-016** — Operators can measure deliveries by format/result, processing lag, enrichment requests by provider/status and current open windows, with bounded metric labels. Log source UID, format and result once per delivery without credentials. Enterprise audit records identify the actor for create, update, delete, restore and rotation. Product analytics track source counts per org by type, dashboard Changes adoption and drawer opens.
- **FR-017** — Provide migration guidance for teams replacing custom annotation steps. Target internal dogfood January 18, design-partner preview February 8, public preview March 24 (13.6) and GA June (14.0), all in 2027.

### Key Entities

- **Change source** — The owning organization's connection for one or more tools, including credentials, defaults, destinations, lifecycle and optional quieting.
- **Change event** — A record of one delivery with its effective labels, original and enriched context. Copies in authorized organizations participate in each organization's annotation access and retention.
- **Deploy window** — One expiring silence associated with a deployment, source, event and receiving organization.
- **Destination authorization** — An organization's continuing grant to receive a source's events and optional deploy silences.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At 50 deliveries/second per instance, the 99th-percentile acknowledgement time is below 150 ms and processing lag is below five seconds.
- **SC-002** — In setup acceptance testing, a platform engineer connects each supported tool using one source form and one URL, verifies a real test marker and supplies no long-lived Grafana user token. A viewer can identify the revision, PR and diff size of an enriched deployment from the dashboard alone.
- **SC-003** — In a fourteen-destination rollout, every approved org sees the platform change and only matching alerts are quiet during its window. No new delivery writes after source disablement or deletion.
- **SC-004** — At GA, at least 25% of active instances have a source, deploy-markers support tickets fall by 50%, and responders open the drawer in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- The PRD's immediate revocation goal takes precedence over FR-23's request to process deleted-source traffic. Restoration preserves previously accepted history. Deliveries rejected during deletion require sender replay.
- The Argo URL is a bearer credential independent of the source UID exposed on event tags. Managers can replace a compromised URL. Original payload inspection and replay require owning-source access because raw bodies may contain sensitive data. Replay requires a current credential and fresh timestamp where applicable.
- Membership controls org picker visibility. Each destination must grant the requested publishing and quieting rights. Enterprise enrichment destinations are administrator-approved, and credentials are scoped to their approved HTTPS hosts. Explicitly configured plain HTTP installations may enrich without credentials.
- A source covers the services represented by its linked dashboards or its configured service label. With neither restriction, service-less events apply org-wide within approved destinations. Missing event time defaults to receipt time. Default-branch pushes are config.change and releases are custom unless a deployment lifecycle is explicitly reported.
- Through GA, workflow_run is acknowledged as unsupported, Bitbucket uses Generic, Explore graph markers are opt-in, and the two-hour window ceiling is fixed. Automatic attachment of prior changes to IRM incidents is deferred beyond GA.
- Existing annotation permissions, dashboard variables, Grafana Alertmanager, provider repository read access and Terraform provider support are delivery dependencies. Deployment orchestration, causal attribution, risk scoring and write-back to providers are outside scope.
- For GA measurement compare equal-length support reporting periods before rollout and at GA, and use reporting active instances for adoption.
