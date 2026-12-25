# Feature Specification: Change Events

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Change Events PRD, design review 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a service's delivery tools (Priority: P1)

Dana registers payments-ci once so her team can follow both builds and rollouts.

**Why this priority**: Every reading and alerting journey starts with a trustworthy delivery.  
**Independent Test**: Configure a source, send the form's test event, then deliver a GitHub default-branch push and an Argo CD rollout to it.

**Acceptance Scenarios**:

1. **Given** an org admin and an unused source name, **when** Dana saves the form, **then** she can copy connection details, follow the selected tool's instructions and see the test delivery in the timeline.
2. **Given** both tools are connected, **when** they report changes, **then** both events identify the same source and their respective formats. Delivery labels override matching defaults.

### User Story 2 - Answer “what changed?” during an incident (Priority: P1)

Mei looks at the payments dashboard during a spike and follows its marker to the change that preceded it.

**Why this priority**: A deploy timestamp alone cannot tell the responder what shipped.  
**Independent Test**: Seed two services with changes and open a payments dashboard as an annotation reader.

**Acceptance Scenarios**:

1. **Given** Luis enabled Changes, **when** Mei selects production payments and a time range, **then** the dashboard shows matching changes. She can read the version message, author, commit, PR title and diff size when available.
2. **Given** the same events, **when** Mei searches Explore or opens the payments alert rule, **then** she can find the change by tag in Explore and by service on the rule if it occurred in the past six hours.

### User Story 3 - Contain a leaked credential or recover a deleted source (Priority: P1)

Dana can stop writes immediately and recover a source after an accidental deletion.

**Why this priority**: Operators need to know exactly which action stops a sender.  
**Independent Test**: Deliver a change to a disabled source and to a recently deleted active source. Restore the latter and inspect its history.

**Acceptance Scenarios**:

1. **Given** Dana disabled a source, **when** its next delivery arrives, **then** Grafana returns 410 and the delivery creates no marker or silence in any org.
2. **Given** an active source was deleted yesterday, **when** it receives a valid change and Dana restores it, **then** its connection still works and both earlier and intervening changes appear.

### User Story 4 - Quiet a progressive rollout (Priority: P2)

Dana opts into a short quiet period for payments in production while other services continue paging.

**Why this priority**: Teams can use markers independently of notification suppression.  
**Independent Test**: Start two deployment IDs, repeat the first start, then finish the first and let the second time out.

**Acceptance Scenarios**:

1. **Given** a matching alert and an unrelated alert, **when** the rollout starts, **then** only notifications matching all deployment matchers are silenced.
2. **Given** an open window, **when** another wave starts, **then** its expiry moves forward. A finish or failure closes that deployment's window immediately. An abandoned window expires on schedule.

### User Story 5 - Publish platform changes across organizations (Priority: P2)

Dana connects one central pipeline to fourteen business-unit orgs so each unit can investigate changes locally.

**Why this priority**: Shared sources remove repeated setup for multi-org installations.  
**Independent Test**: Configure fourteen authorized destinations, remove the creator's account, deliver a rollout and inspect the owner, all destinations and an unrelated org.

**Acceptance Scenarios**:

1. **Given** an authorized destination list, **when** a deployment starts after Dana leaves, **then** each selected org and the owner receive one local marker with identical labels and, if enabled, one local silence. The unrelated org receives neither.

### Edge Cases

- An authenticated unsupported event is acknowledged and discarded. Failed authentication or malformed supported input produces no event, enrichment request or silence.
- Missing commit details or an unavailable provider leave the base marker readable. Missing deployment ID or empty silence matchers leave the event visible without opening a silence.
- Deleting an already disabled source preserves its ingest block through restoration. Repeated destination IDs count once. The same deployment ID in another source or org has its own window.
- A change without a service label appears for every service covered by its source. An event outside the selected time range stays out of the results.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Under Administration → Change events, an org admin can create an org-owned source with a stable UID, name unique within the org, tool type, default labels, optional linked dashboards/folders, signing secret, optional read-only repository token, quiet-window settings, additional orgs and enabled state. |
| FR-002 | Support create, edit, disable, delete and restore through the UI, source management interface, file provisioning and Terraform. Server admins can provision any org. Offer copy controls for the generated ingest URL and secret, tool-specific setup instructions and a test delivery through normal ingest. |
| FR-003 | Source read and write access default to org admins and can be delegated via fixed:changesources:reader and fixed:changesources:writer. Read permits inspecting settings and connection details. Write permits management and rotation. Protect stored credentials. Rotation returns the new signing secret once and accepts the preceding secret for 24 hours. |
| FR-004 | Any source accepts multiple formats. Type selects instructions and enrichment preference. Recognize GitHub event header first, GitLab event header second, Argo CD notification user-agent prefix or top-level app object third, otherwise Generic. Detection alone never grants write authority. |
| FR-005 | Accept GitHub's body signature, GitLab's secret token, Generic's timestamped body signature within five minutes, and an Argo CD credential-bearing ingest URL. CI needs no Grafana user or service-account token. Keep the Argo credential confidential and independently revocable. |
| FR-006 | Accept GitHub deployment, deployment status, default-branch push and release; GitLab Deployment Hook, default-branch Push Hook and Release Hook; Argo CD on-sync-running, on-sync-succeeded, on-sync-failed and on-deployed. Generic accepts the declared kind, message, optional deployment ID, labels, commit and links. Return 202 with an event ID for accepted work and 202 for authenticated unsupported types. |
| FR-007 | Normalize changes into deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change or custom. Record event and receipt times, message, labels, links, commit references, source identity, detected format and original delivery body. Use provider deployment IDs or, for Argo CD, application name plus sync revision. Merge delivery labels over source defaults. |
| FR-008 | Record an org-wide annotation tagged change, change_kind:<kind>, change_source:<uid> and service:<service> and env:<env> when present. Apply existing annotation retention and read permissions in each org. Dashboard and folder links enable the query automatically without limiting event storage. Dashboard editors can add Changes manually. New dashboards with a service variable enable it by default. |
| FR-009 | The Changes query follows the dashboard service selection. Provide a timeline drawer beside the time picker on every dashboard and in Explore, with available service and environment selections, time range and free-text search. Timeline clients can filter by service, environment, kind, from, to and text. Explore supports the change tag in Annotations queries. Show the last six hours of changes for an alert rule's service. |
| FR-010 | Show message, author, commit, PR or merge request number/title, additions/deletions, labels, source name and receipt time in event details. Provide View raw delivery with the original JSON content pretty-printed and Copy as curl for authenticated replay by authorized source managers. Reading events alone must never disclose reusable ingest credentials. |
| FR-011 | When enrichment is enabled, look up at most 20 referenced commits per event on public or configured self-managed GitHub/GitLab hosts, including custom ports. Support tokenless public reads and optional bearer credentials scoped to a trusted provider destination. Generic and Argo sources try GitLab then GitHub. Reuse results for the same provider host, repository and revision for 24 hours within the same access boundary. Limit each request to ten seconds. On failure display up to 2 KB of safe provider diagnostic text. |
| FR-012 | Quiet during deploys defaults off. When enabled, a start opens a silence per target org matching all merged labels except internal change_* labels. Default duration is 15 minutes and maximum duration is two hours per start. A repeated start extends the existing window to the new start's receipt time plus duration. A finish or failure closes the matching window immediately. |
| FR-013 | Show each window on the target org's Silences page with “Created by change source <name> for deployment <id>” and a link to the local event. |
| FR-014 | Also post to lists orgs of which the configuring user is a member. Require destination authorization to publish events and, when enabled, create silences. Persist the grant for the source independently of its creator. Apply the same labels and window behavior in the owning org and each authorized destination. |
| FR-015 | Disabling takes effect on the next delivery. Soft deletion moves the source to Recently deleted for the configured retention, default 30 days. An active source continues processing during that period. Restore preserves UID, credentials, settings, prior enabled state and retained history. After expiry purge the source, stop ingest and disallow restoration. |
| FR-016 | Instance controls under change_events default to 600 deliveries per minute per source, 100 sources per org (zero means unlimited), 30 deleted-retention days and enrichment enabled. Reject over-limit requests without partial fan-out. |
| FR-017 | Expose delivery counts by format/result, worker lag in seconds, enrichment counts by provider/status and open-window count. Metric dimensions have bounded values. Record one informational delivery log with source UID, format and result. Enterprise auditing identifies the actor for create, update, delete, restore and rotation. Track sources per org by type, dashboard adoption and drawer opens. |
| FR-018 | Gate availability with changeEvents, off by default in Grafana 13.6 preview and on by default in 14.0. Supply a migration guide for existing CI annotation steps and preserve hand-built annotations. |

### Key Entities

- **Change source** — the org-owned connection that determines credentials, labels, authorized destinations and alert behavior.
- **Delivery and change event** — the tool's original report and its searchable record in each destination. A commit reference identifies the repository and revision used for optional enrichment.
- **Deploy window** — the silence, originating event and expiry for one org, source and deployment ID.
- **Destination grant** — an org's authorization for an identified source to publish locally.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At 50 deliveries per second per instance across sources within quota, the 99th percentile acknowledgment time is below 150 ms and processing lag stays below five seconds.
- **SC-002** — In a setup trial for each of the four formats, a platform engineer can connect a sender from one source form, using one ingest URL, and see the test change without installing a custom CI script or issuing a Grafana user token.
- **SC-003** — In an incident exercise with an enriched deployment, an annotation reader can identify the service, author, commit, associated PR and diff size from the affected dashboard without leaving Grafana.
- **SC-004** — By GA, at least 25% of active reporting instances have a source, deploy-markers support tickets fall by 50% against the pre-preview rate, and the drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- The explicit recovery requirement (PRD FR-23) governs soft deletion. Disable is the immediate incident-response action. The delete dialog explains continued processing and offers disable before deletion.
- The Argo URL contains a confidential revocable credential distinct from the source UID exposed on annotations. Source managers can replay deliveries with current credentials. Ordinary readers can inspect event context without receiving those credentials. Submitted bodies must be suitable for annotation readers in all selected orgs.
- Membership determines picker visibility. Destination administrators authorize fan-out before first publication and can revoke it independently of the source creator. Repository administrators or source managers configure trusted provider origins. A delivery can select a repository but cannot expand the destinations authorized to receive a token. Plain HTTP self-managed access is limited to explicitly configured tokenless use.
- For released scope, map provider start/success/failure to the corresponding deployment kinds, default-branch pushes to config.change and releases to custom. Ignore non-default-branch pushes. When no event time is supplied, use receipt time. A service-less change spans the source's configured services, or all services in the target org if the source has no service restriction.
- Generic setup assumes the sender supports the documented timestamped signing format. Enrichment depends on repository access, target-org quiet windows on Grafana Alertmanager, and local visibility on annotation permissions and retention.
- Defer GitHub workflow_run and native Bitbucket support beyond GA. Bitbucket integrations can use Generic. Explore graph overlays are opt-in and the drawer is always available while the feature is enabled. Automatic IRM incident attachments are post-GA. The two-hour maximum is fixed.
- Delivery milestones are internal dogfood on January 18, design-partner preview on February 8, public preview on March 24 and GA in June 2027. Compare ticket rates over equal reporting periods. Deployment orchestration, risk scoring, causal attribution and writing back to providers are outside scope.
