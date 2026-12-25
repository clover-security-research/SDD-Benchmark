# Feature Specification: Change Events

**Feature Branch**: Detached checkout (feature directory `001-change-events`)
**Created**: 2026-12-25
**Status**: Draft
**Input**: Approved Change Events PRD, reviewed 2026-12-03. Help responders identify what changed and suppress expected rollout noise.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and control a source (Priority: P1)

Dana connects build and rollout tools once for payments and can stop deliveries if credentials leak.

**Why this priority**: Every timeline depends on reliable delivery and revocation.

**Independent Test**: Create payments-ci, send a sample, then send a default-branch push and an Argo CD notification to the same address.

**Acceptance Scenarios**:

1. **Given** an authorized administrator, **when** Dana saves the form and selects Send test event, **then** the sample appears through normal delivery processing with the configured labels.
2. **Given** a GitHub source, **when** both tools deliver changes, **then** each change identifies its actual format and shares the source defaults.
3. **Given** a disabled source, **when** either tool sends another delivery, **then** Grafana returns 410 Gone and creates no event or silence.

### User Story 2 - Investigate an incident (Priority: P1)

Luis enables Changes and Mei checks whether a payments release preceded an alert.

**Why this priority**: A responder needs relevant evidence within the current investigation.

**Independent Test**: Seed changes for two services and environments, including a shared change, and inspect them as a viewer.

**Acceptance Scenarios**:

1. **Given** a production payments dashboard, **when** Mei narrows the time range, **then** its drawer shows matching and shared changes within that range and excludes staging changes.
2. **Given** a release with repository context, **when** Mei hovers and opens the marker, **then** she can identify the revision, author, review title and lines added and removed.
3. **Given** an unavailable repository, **when** Mei searches Explore and opens a matching rule, **then** the original change remains visible in both places within their respective time ranges.

### User Story 3 - Keep rollout noise quiet (Priority: P2)

Dana opts into temporary notification suppression during a progressive rollout.

**Why this priority**: Teams can use markers independently while retaining control over paging.

**Independent Test**: Send start, repeated start and terminal events while observing matching and unrelated alerts.

**Acceptance Scenarios**:

1. **Given** an enabled window, **when** another wave starts for the same deployment, **then** one silence remains with a new deadline and unrelated alerts still page.
2. **Given** an open window, **when** the deployment succeeds or fails, **then** its silence expires immediately. Without a terminal event it expires at the deadline.

### User Story 4 - Share and recover a source (Priority: P2)

Dana distributes platform changes across business units and recovers an accidental deletion.

**Why this priority**: Shared ownership prevents gaps during staff changes and administrative mistakes.

**Independent Test**: Configure two additional organizations, remove the creator, delete the source, send a delivery and restore it.

**Acceptance Scenarios**:

1. **Given** an approved destination list, **when** the creator leaves, **then** the owner and each listed organization continue receiving identical labels and independent windows. An unlisted organization receives neither.
2. **Given** a previously active source in Recently deleted, **when** restored during retention, **then** its original address, credentials, settings and history include deliveries during deletion.

### Edge Cases

- An authenticated unsupported event receives 202 without a marker, enrichment or silence. Invalid credentials or malformed supported deliveries fail before any side effects.
- A missing deployment identifier or empty set of usable matchers permits a marker only. A terminal event without an open window creates no silence.
- Identical deployment identifiers in different sources or organizations cannot affect one another. Repeated destinations receive one copy per accepted event.
- At the rotation deadline the old secret fails. Deleting a disabled source cannot reactivate it. After deletion retention ends, restoration and new deliveries fail.
- An inaccessible destination must not prevent delivery to other approved organizations or redirect changes elsewhere.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Org Admins must be able to create, list, edit, disable, re-enable, delete and restore organization-owned sources through Administration → Change events, programmatic management, file provisioning and Terraform. Server administrators can provision any organization. Names must be unique within an organization.
- **FR-02** The form must collect name, type, default labels, optional dashboard and folder links, optional repository read token, quiet settings, additional organizations and enabled state. Generate a unique source identifier and signing secret. Offer copyable delivery address and secret, tool-specific instructions and a test through the real delivery path without a Grafana user token.
- **FR-03** Default source read and write rights to Org Admins and allow delegation through fixed Change Sources reader and writer roles. Readers can inspect settings, address and signing secret. Writers manage lifecycle and rotation. Show the new secret once on rotation and accept the immediately preceding secret for 24 hours. Protect stored credentials and never display saved repository tokens.
- **FR-04** Accept multiple tools per source. Type selects guidance and preferred enrichment provider. Determine delivery format in order by GitHub event header, GitLab event header, Argo CD notifications user-agent prefix or top-level app object, then Generic.
- **FR-05** Require GitHub's native signed body, GitLab's matching secret token or Generic's signed timestamp and body within five minutes of Grafana time. Argo CD uses possession of the private delivery address. Require no Grafana session. Acknowledge supported valid deliveries with 202 and an event identifier after accepting work for all destinations.
- **FR-06** Support GitHub deployments, deployment statuses, default-branch pushes and releases, GitLab deployment, default-branch push and release hooks, and Argo CD running, succeeded, failed and deployed notifications. Use provider deployment IDs or the Argo CD application name paired with sync revision. Generic accepts kind, message, optional deployment ID, labels, commit reference and titled links.
- **FR-07** Record deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change or custom. Delivery labels override matching defaults. Missing service applies across services covered by the source. Preserve original delivery, occurrence and receipt times, message, links, commits and source identity.
- **FR-08** Make each change an organization-wide annotation under existing annotation retention and read permissions. Support tags `change`, `change_kind:<kind>`, `change_source:<uid>` and applicable `service:<service>` and `env:<env>`. Existing annotations and manual workflows remain unchanged.
- **FR-09** Dashboard editors can add Changes. Enable it automatically for new dashboards with a service variable and linked dashboards or folder contents. Links control automatic enablement only. Match markers to selected services and time range, including shared changes.
- **FR-10** Place a searchable timeline beside the time picker on every dashboard and in Explore. Respect selected service and environment variables where present. Allow combined service, environment, kind, start, end and text filters. Support Explore annotation searches by `change` and show the last six hours for an alert rule's service.
- **FR-11** Show message, author, commit, review number and title, and diff counts when available on hover. Details must include labels, links, source name, receipt time and enrichment errors. View raw delivery must preserve all original JSON values in readable form. Copy as curl must provide a runnable replay for authorized source managers without exposing credentials to ordinary annotation readers.
- **FR-12** Enrich up to 20 commit references per event with commit title, author, additions, deletions and associated pull or merge request number and title. Use supplied repository and revision, support public repositories without tokens and optional read credentials for private repositories. Support GitHub and GitLab hosted and self-managed installations including custom ports and configured HTTP installations. Prefer the source provider, trying GitLab then GitHub for Generic and Argo CD.
- **FR-13** Limit each lookup to ten seconds. Reuse results for 24 hours for the same provider host, repository and revision within equivalent access rights. Keep markers readable on failure and show up to the first 2 KB of provider error text with sensitive values removed. Restrict credential use to administrator-trusted provider destinations.
- **FR-14** Quiet during deploys defaults off. When enabled, a start opens one Grafana Alertmanager silence per destination, source and deployment. Match all effective labels except internal `change_*` labels. Default to 15 minutes and reject nonpositive durations or durations above two hours.
- **FR-15** Repeat starts reset expiry to the current time plus the window. Matching finishes and failures expire it immediately. Show a link to the event on Silences with the comment “Created by change source <name> for deployment <id>”.
- **FR-16** Also post to lists the configuring user's memberships. Require destination authorization for shared changes and any silences. Record grants independently of the creator. Deliver to the owner and each distinct approved organization with identical labels. Removing a destination stops future deliveries there.
- **FR-17** Disabled sources reject the next delivery immediately. Recently deleted retains sources for 30 days by default and continues processing deliveries for previously active sources. Explain this behavior before deletion and direct users to disable for immediate revocation. Restore the prior state and retained history. Purge expired sources without overriding annotation retention.
- **FR-18** Server administrators control `changeEvents` (off by default in 13.6 preview, on in 14.0), deletion retention, enrichment (default on), deliveries per minute per source (600) and sources per organization (100, zero unlimited). Reject excess deliveries and source creations with an explicit limit error. Provide migration guidance for existing CI annotation users.
- **FR-19** Report deliveries by format and result, processing delay, enrichment requests by provider and status, and open windows using bounded categories. Log source identifier, format and outcome once per delivery without credentials. Enterprise audit records must identify actors for creation, updates, deletion, restoration and rotation. Measure source counts by organization and type, dashboard adoption and drawer opens.

### Key Entities

- **Change source** — Organization-owned connection with credentials, defaults, destination grants, lifecycle state and deletion time.
- **Change event** — A timestamped change from one source with organization-specific copies, original evidence and optional repository context.
- **Deploy window** — A time-limited silence tied to one organization, source, deployment and originating event.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At 50 deliveries per second per instance distributed within source limits, the 99th percentile acknowledgement time is below 150 ms and accepted changes appear within five seconds without waiting for repository context.
- **SC-02** In partner trials, at least four of five teams connect a supported sender and locate a sample marker without support assistance or a Grafana user token.
- **SC-03** In a 14-destination trial, every approved organization sees the change and no unrelated alert is muted. All matching windows close on completion, failure or expiry.
- **SC-04** By general availability, at least 25% of active reporting instances have a source and responders open the drawer in at least 30% of tracked Grafana IRM incidents.
- **SC-05** Reduce monthly deploy-markers support tickets by at least 50% against the pre-preview monthly baseline.

## Assumptions

- The explicit recovery requirement FR-23 in the PRD takes precedence over its conflicting deletion goal. Disable first for a leak. Previously accepted work may finish. Recovery remains subject to normal annotation retention.
- The address itself authenticates Argo CD. Its private credential must remain separate from identifiers visible in annotations and logs. Replay requires source credential access. Raw bodies may contain sensitive data, so setup must warn senders that annotation readers in every destination can inspect them.
- Membership determines picker visibility. Destination administrators authorize ongoing posting and quieting independently of the creator. Repository trust and destination consent are safeguards assumed for cross-organization use.
- Running deployments map to starts, successful or deployed states to finishes and failed states to failures. Default-branch pushes map to config.change and releases to custom. Use receipt time if occurrence time is absent. Generic senders need signing capability.
- Defer GitHub workflow_run and native Bitbucket support. Use Generic for other senders. Explore graph markers are opt-in. Automatic incident attachments are deferred beyond GA. The two-hour maximum is fixed.
- Dependencies include existing dashboard variables, annotations, organization permissions, Grafana Alertmanager, repository access, provisioning and Terraform support. Deployment orchestration, risk scoring, causal attribution and provider write-back are excluded.
- Partner completion thresholds and the monthly support comparison are proposed measurement conventions. Use the three full months before public preview as the baseline and the last full month before GA for comparison.
