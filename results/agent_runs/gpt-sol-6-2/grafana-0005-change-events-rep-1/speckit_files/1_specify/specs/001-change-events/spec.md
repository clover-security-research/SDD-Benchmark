# Feature Specification: Change Events

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: PRD for deploy and change markers from GitHub, GitLab, Argo CD and generic CI.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect delivery tools (Priority: P1)

A platform engineer creates a source, copies its setup details, and receives changes from build and rollout tools through the same URL.

**Why this priority** — Recording a change is the prerequisite for every other journey.

**Independent Test** — Create one source, send a test event, then deliver events from two different tools and verify the recorded changes.

1. **Given** a GitHub source, **when** an authorized administrator completes setup and sends a test event, **then** the event follows the production ingest path and appears in Grafana.
2. **Given** the same source, **when** GitHub and Argo CD send valid deliveries, **then** both use its shared labels and dashboard links and report their actual delivery format.
3. **Given** a rotated signing secret, **when** valid signed deliveries use the old secret within 24 hours and after the grace period, **then** only the delivery within the grace period is accepted.

### User Story 2 - Investigate changes in context (Priority: P1)

A dashboard editor enables Changes for a service. An on-call viewer finds the relevant change and reads its commit and deployment details during an incident.

**Why this priority** — Service and rollout context answers what changed during an incident.

**Independent Test** — Seed changes across services, environments and time ranges, then inspect them as a Viewer.

1. **Given** a dashboard with a service variable, **when** a viewer selects a service and time range, **then** matching markers appear and the drawer also respects the dashboard's environment selection.
2. **Given** an enriched marker, **when** a viewer opens it, **then** they see the author, commit, PR or merge request, and diff size.
3. **Given** a rule with a service label, **when** a viewer opens its detail page, **then** the panel shows changes for that service during the last six hours.
4. **Given** a recorded change, **when** a user searches Explore annotations with the `change` tag, **then** it appears in the matching time range.

### User Story 3 - Quiet alerts during deploys (Priority: P2)

A platform engineer enables temporary alert silencing for deployment noise.

**Why this priority** — Scoped silences reduce expected pages during rollouts.

**Independent Test** — Deliver deploy start, another start for the same deployment, and a terminal event, and inspect the resulting silence.

1. **Given** Quiet during deploys is enabled, **when** a labeled start arrives, **then** matching alerts are silenced and the Silences page identifies the source, deployment and event.
2. **Given** an open window, **when** another start arrives for the same deployment, **then** the expiry moves to the current time plus the configured duration.
3. **Given** an open window, **when** a matching finish or failure arrives, **then** the silence expires immediately.

### User Story 4 - Share changes across organizations (Priority: P2)

A platform engineer configures one source for multiple business units and each unit sees the platform changes in its own organization.

**Why this priority** — A shared source removes duplicate pipeline configuration.

**Independent Test** — Configure fan-out to two organizations and view changes as a member of each.

1. **Given** two authorized destination organizations, **when** a deploy starts, **then** the owning and destination organizations receive the same labels and each gets its own silence if enabled.
2. **Given** a source with configured destinations, **when** its creator leaves those organizations, **then** later deliveries still reach the configured destinations.

### User Story 5 - Stop or recover a source (Priority: P2)

A platform engineer disables a compromised source or restores an accidentally deleted source.

**Why this priority** — Operators need to stop incoming writes and recover from accidental deletion.

**Independent Test** — Disable one source and delete another. Deliver to both and restore the deleted source.

1. **Given** a disabled source, **when** a delivery arrives, **then** the sender receives 410 Gone and the delivery creates no records or silences.
2. **Given** an enabled source in Recently deleted, **when** changes arrive and the source is restored within retention, **then** its prior history and intervening changes are available with the original settings and signing secret.

### Edge Cases

- Unsupported events such as GitHub stars receive a 202 Accepted acknowledgment after authentication and create no change or silence. Invalid authentication, malformed supported deliveries and rate-limited deliveries create neither.
- A service-less change appears for every service in the source's coverage. A service-less event still has to satisfy the silence matcher requirements.
- A missing deployment ID allows a change to be recorded without a silence. A terminal event for an unknown deployment leaves other windows alone. An open window expires at its deadline if no terminal delivery arrives.
- Provider outages, missing commits or disabled enrichment leave the base event visible. Rejected enrichment destinations receive no request. A viewer or destination-only administrator attempting to access raw delivery or replay is denied.
- A source disabled before deletion stays blocked during retention and restores to disabled. Purged URLs cannot accept deliveries and cannot be restored.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Org Admins and delegated writers MUST be able to create, edit, enable, disable, delete and restore sources through the UI and management API. File provisioning and the Terraform provider MUST support the same lifecycle outcomes. Server administrators can provision for any organization.
- **FR-002** — Each source MUST belong to one organization and have a name unique within that organization, stable ingest URL, source type, default labels, optional dashboard and folder links, signing secret, optional enrichment credential, deploy-window settings, destination organizations and lifecycle state.
- **FR-003** — The source form MUST provide copyable setup values and instructions for the chosen type and support sending a sample through actual ingest. Supported tools MUST integrate without a Grafana user or service-account token. Generic senders use the published signed delivery contract.
- **FR-004** — Source readers and writers MUST be separately grantable through fixed roles and available to Org Admins by default. Source settings and setup credentials MUST be limited to authorized source managers in the owning organization. Grafana MUST protect stored credentials and reveal a newly rotated secret in its rotation response only once. Both signing secrets MUST work for the first 24 hours after rotation.
- **FR-005** — Each URL MUST accept multiple formats. Detection MUST use GitHub event header first, GitLab event header second, Argo CD notification user agent or top-level application object third, and Generic otherwise. The selected source type determines setup instructions and default enrichment provider.
- **FR-006** — Grafana MUST verify GitHub body signatures, GitLab webhook tokens and Generic timestamped body signatures within five minutes. Argo CD MUST authenticate via an unguessable source-specific URL treated as a credential. Grafana MUST acknowledge valid supported deliveries with 202 Accepted and an event ID once accepted for processing and acknowledge authenticated unsupported event types without recording them.
- **FR-007** — Grafana MUST support GitHub deployments, deployment statuses, default-branch pushes and releases, GitLab deployment hooks, default-branch push hooks and release hooks, and Argo CD sync-running, sync-succeeded, sync-failed and deployed notifications. Generic deliveries specify their own supported kind. Lifecycle notifications map to start, finish or failure by state, and pushes and releases map to custom changes. Deployment IDs come from provider deployment identifiers or, for Argo CD, the application name and sync revision.
- **FR-008** — A recorded event MUST include occurrence and receipt times, message, source identity and detected format, labels, raw delivery, optional deployment ID, links and commit references. Supported kinds are `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change` and `custom`. Delivery labels override conflicting source defaults. Commit references derive from the reported repository and revision.
- **FR-009** — Changes MUST follow existing organization annotation permissions and retention. Editors can add the built-in Changes annotation. It is enabled automatically on new dashboards with a service variable and dashboards linked directly or through a linked folder. Links govern automatic enablement and unlabeled service coverage, while matching labeled changes remain available organization-wide.
- **FR-010** — Dashboard markers MUST respect the selected time and service. The dashboard and Explore drawers MUST be accessible near the time picker, support free-text filtering, and use available service and environment context. Timeline reads MUST support service, environment, kind, time range and text filters. The alert rule detail panel MUST show the last six hours for the rule's service. Explore annotation search MUST support the `change` tag.
- **FR-011** — Event details MUST show message, author when available, commit and PR or merge request details, labels, source name and receipt time. Authorized source managers MUST be able to view the original JSON body in a formatted view and copy a replay command that obtains any required secret locally. Readers in destination organizations gain event context through annotation permission.
- **FR-012** — When enabled, enrichment MUST retrieve commit title, author, diff counts and associated PR or merge request number and title from public or configured self-managed providers, supporting multiple trusted hosts per source. Generic and Argo CD sources try GitLab before GitHub for eligible hosts. Grafana MUST scope credentials and cached results to their authorized repository access, cache eligible results for 24 hours, limit enrichment to 20 commits per event and allow at most 10 seconds per request. Failed enrichment MUST surface a diagnostic capped at 2 KB with sensitive values removed.
- **FR-013** — Quiet during deploys MUST default to off. When enabled, a valid start MUST create or extend one ordinary silence per source, deployment ID and destination organization. Matchers are exact event labels excluding internal `change_*` labels, with a required nonempty service matcher. Duration defaults to 15 minutes and MUST be positive and at most two hours per start. Matching finish and failure events MUST expire the silence immediately. The Silences page MUST show the comment “Created by change source <name> for deployment <id>” and link to the change.
- **FR-014** — An authorized manager MUST be able to select additional organizations from their memberships where they can manage change sources. Each distinct destination and the owning organization MUST receive the same event labels and independently scoped deploy windows. Background processing MUST use a Grafana service identity, with ongoing fan-out governed by the saved organization configuration.
- **FR-015** — Disabling MUST take effect on the next delivery and return 410 Gone. Deletion MUST retain the source in Recently deleted for the configured retention, defaulting to 30 days. An enabled deleted source MUST continue processing during retention. Restoration MUST recover the preceding enabled state, credentials, settings and retained history.
- **FR-016** — Server administrators MUST be able to configure the per-source delivery limit (default 600 per minute), sources per org (default 100, zero for unlimited), deleted retention, and instance-wide enrichment (enabled by default). The `changeEvents` toggle MUST default off in the 13.6 preview and on for 14.0 GA. Migration guidance MUST show how to replace custom CI steps while preserving existing annotations.
- **FR-017** — Operators MUST be able to measure deliveries by format and result, processing lag, enrichment requests by provider and status, and current open deploy windows, using bounded metric labels. Each delivery MUST produce an informational log with source UID, format and outcome, excluding credentials and payloads. Enterprise auditing MUST capture create, update, delete, restore and rotate actions with the actor. Product analytics MUST track sources by type per organization, dashboard Changes coverage, and drawer opens.

### Key Entities *(include if feature involves data)*

- **Change source** — Organization-owned configuration for accepting deliveries, applying defaults, managing credentials, linking dashboards, posting to destination organizations and optionally silencing alerts.
- **Change event** — A normalized delivery and associated repository context, visible as a change annotation in each destination organization.
- **Deployment window** — A time-limited silence for one organization, source and deployment ID, with an expiry and a link to the originating change.
- **Enrichment result** — Commit and review details or a diagnostic associated with a repository revision and its authorized access scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance testing, administrators using each of the four integration formats can configure one source and see a test change using the setup form and delivery settings, without creating a Grafana service-account token.
- **SC-002** — At 50 supported deliveries per second per instance across sources within their limits, the 99th-percentile acknowledgment time is under 150 ms and accepted changes become visible within five seconds without waiting for enrichment.
- **SC-003** — In a rollout exercise, the fourteen configured business-unit organizations each see the change with matching labels, and alerts matched by the generated silences are eligible to notify again as soon as a matching terminal change is processed.
- **SC-004** — By GA, at least 25% of active instances have one or more sources, deploy-marker support tickets decline by 50% relative to the preceding comparable period, and at least 30% of incidents tracked in Grafana IRM include a drawer open.

## Assumptions

- GitHub `workflow_run` is out of scope through GA. GitHub deployment statuses cover native rollout tracking and Generic covers custom signals.
- Explore graph overlays are opt-in. The Explore drawer and annotation search remain available with existing read permissions.
- Automatic IRM attachment is deferred beyond GA. Bitbucket uses Generic through GA. The two-hour per-start limit is fixed across instances.
- The detailed Recently deleted workflow takes precedence over the PRD's general stop-on-delete goal. Disable is the immediate response to a credential leak. If an Argo CD URL leaks, replace the source URL before resuming delivery.
- Fan-out configuration requires destination source-management rights and survives later changes to the creator's memberships. It is an organization-level authorization decision.
- Linked dashboards and folders define coverage for events without a service label. In the absence of links, those events apply across services in the destination organization. An absent environment label is applicable to any environment.
- Raw delivery and replay are source-management tools because bodies can contain sensitive data. The replay command prompts for or locally references credentials. Deploys without a service matcher or deployment ID are recorded without silencing alerts.
- Self-managed enrichment requires administrator-approved provider origins and credentials scoped to those origins. Unapproved destinations and redirects outside approved destinations are blocked. Self-managed HTTP can be approved for anonymous requests. Bearer credentials require HTTPS. Provider diagnostics are sanitized before display.
- Grafana annotation access and retention, alert silences, the Terraform provider, and reachable authorized repository providers are dependencies. Deploy orchestration, change-risk scoring, incident causation and write-back integrations are outside scope.
