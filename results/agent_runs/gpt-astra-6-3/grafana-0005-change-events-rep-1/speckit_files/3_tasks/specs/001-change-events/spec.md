# Feature Specification: Change Events

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Change Events PRD, design review 2026-12-03

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and control a source (Priority: P1)

Dana connects payments CI once and controls which deliveries Grafana accepts.

**Why this priority**: Teams need a working connection and an immediate way to stop it.

**Independent Test**: Create a source, send a sample, then exercise rotation, disablement and recovery against its delivery history.

**Acceptance Scenarios**:

1. **Given** an org admin, **when** Dana creates payments-ci and selects Send test event, **then** the sample follows the real delivery path and appears with the configured labels.
2. **Given** one GitHub source, **when** GitHub sends a default-branch push and Argo CD reports a rollout, **then** both appear under payments-ci with their actual formats.
3. **Given** rotation at noon, **when** the old secret is used just before noon tomorrow and again at noon, **then** only the first succeeds.
4. **Given** a disabled or deleted source, **when** another delivery arrives, **then** Grafana returns 410 Gone and creates no event or silence in any org. Restoring within retention recovers prior history and settings.

### User Story 2 - Investigate a change (Priority: P1)

Luis enables Changes on a dashboard. Mei identifies the release and author while investigating an alert.

**Why this priority**: The primary incident question is what changed in the affected service.

**Independent Test**: Use events spanning two services, environments and time ranges with one known pull request.

**Acceptance Scenarios**:

1. **Given** two dashboards showing payments in production, **when** Mei selects the rollout interval, **then** both show the matching marker and omit unrelated services and environments.
2. **Given** a matching release, **when** Mei hovers and opens details, **then** she sees the version, author, commit, pull request title and number, and additions and deletions where available.
3. **Given** a payments alert, **when** Mei compares its six-hour panel with Explore for the same service and period, **then** the same changes are discoverable, including those without enrichment.

### User Story 3 - Keep rollout noise quiet (Priority: P2)

Dana opts into temporary notification suppression for a production rollout.

**Why this priority**: This reduces paging once teams trust their markers.

**Independent Test**: Send a start, another wave and a failure while matching and unrelated alerts fire.

**Acceptance Scenarios**:

1. **Given** a 15-minute window, **when** another start arrives after ten minutes for the same deployment, **then** one silence remains until minute 25 and unrelated alerts continue paging.
2. **Given** an open window, **when** the deployment succeeds or fails, **then** suppression ends immediately. Without a terminal event it ends at expiry.

### User Story 4 - Share platform changes (Priority: P2)

Dana distributes platform events to fourteen business units without duplicating pipeline configuration.

**Why this priority**: Multi-org teams need continuity through staffing changes.

**Independent Test**: Configure fourteen approved destinations and leave one org unselected, then remove the creator from the team.

**Acceptance Scenarios**:

1. **Given** an active shared source, **when** a rollout starts after Dana leaves, **then** the owner and each approved destination receive one matching event and, where authorized and enabled, one silence. The unselected org receives neither.
2. **Given** a destination that withdraws approval, **when** the next delivery arrives, **then** that org receives no new writes and remaining destinations continue normally.

### Edge Cases

- Invalid credentials, malformed supported messages and excess traffic produce distinct rejection reasons with no downstream writes. An authenticated unsupported event is acknowledged and ignored.
- A missing deployment ID or no usable matchers leaves a visible marker without starting a silence. An unmatched finish changes no other window.
- A slow provider or unavailable destination cannot delay healthy destinations. Retry pending writes without duplicating successful copies or reopening closed windows.
- A deleted source past retention cannot be restored. A disabled source restored after deletion stays disabled.

## Requirements *(mandatory)*

### Functional Requirements

#### Source management and access

- **FR-001** Org admins must be able to create, list, edit, disable, re-enable, rotate, delete and restore sources through Administration → Change events, programmatic management and Terraform. Server admins can manage any org through file provisioning. Apply the same lifecycle rules across channels.
- **FR-002** Each source must have one owning org, a unique name within it, a stable unique identifier, type, default labels, optional dashboard or folder links, signing secret, optional read-only enrichment credential, quiet settings, additional destinations and enabled state.
- **FR-003** New source must offer GitHub, GitLab, Argo CD and Generic setup instructions and provider defaults, copyable ingest URL and secret, and Send test event. Native setup requires one form and one URL without custom scripts or Grafana user credentials.
- **FR-004** Default source access to org admins. Allow delegated fixed reader and writer roles for changesources:read and changesources:write respectively. Readers can inspect settings, ingest URL and signing secret. Only writers can mutate sources or send tests. Protect stored credentials and never return saved enrichment tokens.
- **FR-005** Show the new secret once in the rotation response. Accept the immediately preceding secret for exactly 24 hours. Disablement overrides this grace period immediately.
- **FR-006** Disabling or deleting must stop new deliveries immediately across all destinations. Recently deleted must retain settings, credentials, links and prior history for restoration for 30 days by default. Purge the source after retention. Existing annotations follow normal annotation retention.

#### Delivery and event meaning

- **FR-007** Accept multiple tools per source. Recognize in descending priority the GitHub event header, GitLab event header, Argo CD notifications user-agent prefix or top-level app object, then Generic. Never fall back to another format after failed authentication.
- **FR-008** Verify GitHub body signatures and GitLab secret tokens. Verify Generic signatures over timestamp and original body with at most five minutes of clock difference in either direction. Argo CD requires a confidential source-specific delivery URL usable without a separate signing secret. Public source identifiers alone must never authorize writes.
- **FR-009** Return 202 Accepted with a tracking ID once a supported delivery is accepted for all destinations. Return 202 without creating changes for authenticated unsupported types. Process accepted work independently of the sender connection.
- **FR-010** Apply the following coverage. Capture repository and revision from each provider's supplied project, deployment, head commit or sync details.

| Tool | Supported activity | Deployment identity |
| --- | --- | --- |
| GitHub | deployment, deployment_status, default-branch push, release | Deployment ID |
| GitLab | Deployment Hook, default-branch Push Hook, Release Hook | Deployment ID |
| Argo CD | on-sync-running, on-sync-succeeded, on-sync-failed, on-deployed | Application name plus sync revision |
| Generic | Sender-specified supported kind and message with optional labels, links, commit and deployment ID | Supplied ID |

- **FR-011** Record kind, occurrence and receipt times, message, source name and identifier, detected format, labels, original delivery, available author, links, commit references, enrichment and optional deployment ID. Support deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change and custom.
- **FR-012** Overlay delivery labels on source defaults by key. Missing service after merging means all services covered by that source. Preserve identical merged labels in every target.

#### Discovery and troubleshooting

- **FR-013** Publish organization-wide annotations with change, change_kind, change_source and applicable service and env tags, using key:value for valued tags. Preserve existing annotation behavior and retention. Dashboard and folder links control automatic enablement only.
- **FR-014** Dashboard editors may add Changes. Enable it automatically for linked dashboards, dashboards in linked folders and new dashboards with a service variable. Respect selected time, service and environment values, including service-wide events under FR-012.
- **FR-015** Provide a Changes timeline beside the time picker on every dashboard and in Explore. Support service, environment, kind, time bounds and free-text searches over messages and available commit and review titles. Explore annotation searches for the change tag must find changes. Show the last six hours for an alert rule's service on its detail page.
- **FR-016** Use existing org annotation read permissions across all reading surfaces. Show marker summaries and details from FR-011 with commit and review links, titles, numbers, authors and diff counts where available. Render supplied content as data and allow only safe web links.
- **FR-017** Provide View raw delivery with the complete original JSON pretty-printed and Copy as curl for a runnable authenticated resend to authorized source managers. Require source read access for raw data and both read and write for replay. Keep delivery credentials and protected payloads out of ordinary annotation results, logs and analytics.
- **FR-018** When enabled, enrich up to 20 commits per event with commit and associated pull or merge request context. Support public GitHub and GitLab without credentials and approved self-managed hosts including custom ports. Use the configured provider for GitHub or GitLab sources and try GitLab then GitHub for other types.
- **FR-019** Limit each lookup to ten seconds. Reuse results for 24 hours for the same provider host, repository and revision within the same access scope. Restrict credentials to approved secure destinations. On failure retain the marker and show a sanitized diagnostic from the first 2 KB of the provider response.

#### Distribution and alerting

- **FR-020** Also post to must list the user's member orgs and require destination authorization for event publication and separately for silence creation. Reject unauthorized selections in every management channel. Preserve approved grants independently of the creator and allow destination admins to revoke them.
- **FR-021** Publish once per distinct owner or approved target per accepted event. Isolate history, permissions and windows by org. Report failed destinations independently.
- **FR-022** Quiet during deploys defaults off. When enabled, deploy.started must open an ordinary Grafana Alertmanager silence per authorized destination, matching all merged labels exactly except internal change_* labels. Require a deployment ID and at least one nonempty matcher.
- **FR-023** Accept positive durations up to two hours, default 15 minutes. Repeated starts for the same org, source and deployment reset expiry to now plus the window. Matching deploy.finished or deploy.failed expires it immediately. Other events must leave it unchanged.
- **FR-024** Show each silence on Silences with a link to its local event and the comment “Created by change source &lt;name&gt; for deployment &lt;id&gt;” populated with actual values.

#### Rollout and operations

- **FR-025** Default changeEvents off for 13.6 public preview (2027-03-24) and on for 14.0 GA (June 2027). When off, hide feature controls and prevent ingestion. Provide migration guidance for existing CI annotations without modifying them.
- **FR-026** Expose instance controls for deliveries per minute per source (600), sources per org (100, zero unlimited), deleted retention days (30) and enrichment (enabled). Reject over-limit operations without partial changes.
- **FR-027** Record one informational outcome per delivery with source identifier and format. Track delivery results by format, processing lag, enrichment outcomes by provider and open window count with bounded categories and no source identifiers as metric labels. Enterprise audits must attribute creation, updates, deletion, restoration and rotation to the actor.
- **FR-028** Measure sources per org by type, dashboard adoption and drawer opens under existing usage reporting preferences.

### Key Entities

- **Change source** — Org-owned connection governing delivery, defaults, credentials, lifecycle and distribution.
- **Change event** — One accepted change with a common identity across organization copies, original evidence and optional repository context.
- **Destination grant** — An org's continuing authorization for a source to publish changes and optionally silence alerts.
- **Deploy window** — One time-limited silence tied to an org, source, deployment and originating event.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In preview testing, at least four of five partner teams independently connect a tool and locate their first test event without support.
- **SC-002** At 50 deliveries per second per instance across sources within limits, acknowledgement takes under 150 milliseconds at the 99th percentile and accepted changes appear within five seconds without waiting for repository details.
- **SC-003** In a staged incident at least four of five on-call participants correctly identify the release, author and linked review from Grafana within two minutes when that context is available.
- **SC-004** In rollout trials, zero matching pages escape during active windows, zero unrelated pages are suppressed and the next eligible notification after closure is unsuppressed by that window.
- **SC-005** In the fourteen-destination trial, all fifteen intended orgs receive each accepted change exactly once and no delivery after disablement or deletion produces a write.
- **SC-006** At GA, at least 25% of active reporting instances have a source, deploy-markers tickets fall by at least 50% against the prior comparable period and users open the drawer in at least 30% of tracked Grafana IRM incidents.

## Assumptions

- The immediate stop goal takes precedence over PRD FR-23 and the no-gap story. Deliveries during deletion are rejected and require sender replay after restoration. The UI must explain this before deletion. Existing silences retain their bounded expiry.
- The Argo URL includes a private credential separate from the visible source identifier because annotation readers can see that identifier. Restricting raw and replay tools, requiring destination consent beyond membership and limiting repository destinations are deliberate safeguards. Explicitly approved plain HTTP hosts may serve anonymous lookups only.
- Deployment creation and running states mean started, success or deployed means finished, and failure or error means failed. Default-branch pushes and releases are custom markers. Use receipt time when occurrence time is unavailable. Rules without service show an explanation instead of unrelated changes.
- Defer workflow_run and native Bitbucket support. Generic covers other tools capable of signing deliveries. Explore graph overlays are opt-in. Automatic IRM attachment is deferred beyond GA. The two-hour cap is fixed.
- Grafana records changes without orchestrating deployments, scoring risk, attributing incident causes or writing back to providers. Dependencies include existing annotations, org permissions, Grafana Alertmanager, provider access and coordinated Terraform support.
- Partner and incident exercise thresholds are proposed acceptance targets. Compare equal 90-day ticket periods ending at public preview and GA, using reporting instances and tracked incidents for adoption measures.
