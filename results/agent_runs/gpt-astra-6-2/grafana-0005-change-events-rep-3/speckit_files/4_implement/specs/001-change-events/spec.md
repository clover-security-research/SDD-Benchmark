# Feature Specification: Change Events

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Change Events PRD, design review 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a service (Priority: P1)

Dana wants a single payments timeline, even though GitHub builds each release and Argo CD rolls it out.

**Why this priority**: A source that accepts native deliveries removes the need to maintain custom annotation scripts and Grafana credentials in CI.

**Independent Test**: Create payments-ci, use its setup instructions and send a default-branch push and a rollout notification to the same source.

**Acceptance Scenarios**

1. **Given** an org admin, **when** Dana creates the source in Administration → Change events and chooses Send test event, **then** the sample arrives through the real delivery path and appears with the configured labels.
2. **Given** the two configured tools, **when** both deliver to that source, **then** each accepted change appears with its actual format, common source name and applicable labels.
3. **Given** an active source, **when** Dana disables it, **then** the next delivery receives 410 Gone and creates no marker or alert silence.

### User Story 2 - Investigate a change (Priority: P1)

Luis enables Changes on a dashboard. During an incident Mei uses the time picker and markers to find the release that preceded a spike.

**Why this priority**: Service owners and viewers need the same incident context wherever they inspect a signal.

**Independent Test**: Seed two services and environments with changes, including a commit with an associated pull request. Inspect one service as a dashboard viewer.

**Acceptance Scenarios**

1. **Given** a selected service, environment and time range, **when** Mei opens the dashboard drawer, **then** she sees matching changes, can narrow them by text and can read the matching release's author, title, PR number and lines added and removed.
2. **Given** the same org, **when** Mei searches Explore for change annotations or opens a rule for that service, **then** Explore returns the selected changes and the rule shows changes for its service in the preceding six hours.

### User Story 3 - Quiet a progressive rollout (Priority: P2)

Dana wants matching production notifications paused during sync waves and resumed as soon as the rollout ends.

**Why this priority**: A bounded deploy window reduces expected pages while preserving alert coverage elsewhere.

**Independent Test**: Start a deployment, repeat the start, then finish it while observing notifications for matching and unrelated alerts.

**Acceptance Scenarios**

1. **Given** Quiet during deploys is enabled, **when** a second wave starts with the same deployment ID, **then** the existing silence expires one configured window after the second start and unrelated alerts remain eligible to page.
2. **Given** an open window, **when** the deployment succeeds or fails, **then** the silence expires immediately. If neither arrives, the silence expires at the scheduled end.

### User Story 4 - Share platform releases (Priority: P2)

Dana configures one platform source for fourteen business units so each can investigate the same deploy in its own organization.

**Why this priority**: Platform teams can manage one integration across business units and staff changes.

**Independent Test**: Configure fourteen authorized destinations and one unlisted control org, then remove the configuring user's memberships and send a rollout.

**Acceptance Scenarios**

1. **Given** an approved destination list, **when** a rollout starts, **then** the owner and every listed org receive one marker with identical labels and, if enabled, one local silence. The control org receives neither.
2. **Given** Dana leaves the company, **when** another rollout starts, **then** the org-owned configuration continues to deliver to those destinations.

### User Story 5 - Recover an accidentally deleted source (Priority: P2)

Dana finds the source in Recently deleted and restores it without reconnecting every tool.

**Why this priority**: Recovery preserves incident evidence and avoids distributing replacement credentials after an accidental deletion.

**Independent Test**: Delete a source, submit an authenticated delivery during retention, restore it and inspect its timeline.

**Acceptance Scenarios**

1. **Given** a recoverable source, **when** Dana restores it, **then** its identifier, secret, configuration and prior history return, and eligible deliveries during deletion appear with their original times.
2. **Given** the recovery period has expired, **when** Dana checks Recently deleted, **then** the source is absent and its former URL cannot ingest new events.

### Edge Cases

- Invalid authentication or malformed supported deliveries produce no event, enrichment or silence. Authenticated unsupported types and non-default-branch pushes receive 202 and are dropped.
- A service-wide change with no service label is visible across the services covered by that source. Missing deployment IDs or empty alert matchers allow a marker but never open a silence.
- A completion with no corresponding open window leaves other deployments alone. Independent orgs and sources may reuse a deployment ID.
- A provider outage leaves the original marker readable. Removing a destination ends future deliveries and window extensions there. Existing bounded windows still expire.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-001 | Each org can manage uniquely named sources in Administration → Change events, through the change-sources management API, file provisioning under conf/provisioning/changesources, and Terraform. Support create, edit, enable, disable, delete and restore. Show source type, default labels, linked dashboards/folders, destination orgs, signing secret, optional read-only enrichment credential and deploy-window settings. |
| FR-002 | Creation generates a unique source identifier and signing secret. Show copy controls for the ingest URL and secret, type-specific instructions and a real-path test event. Source type preselects instructions and enrichment provider. Rotation reveals the new secret once in the rotation response and accepts the immediately previous secret for 24 hours. Store credentials encrypted. |
| FR-003 | Detect format per request, in order: GitHub event header, GitLab event header, Argo CD notifications user agent or top-level app object, otherwise Generic. Accept multiple formats at one source without a Grafana user session or API token. Apply the authentication rule for the detected format before processing or acknowledging unsupported events. |
| FR-004 | Verify GitHub's body signature (X-Hub-Signature-256), GitLab's shared X-Gitlab-Token, or the Generic X-Grafana-Signature timestamp and signature over the timestamp, dot and exact body using HMAC-SHA256. Accept Generic timestamps within five minutes of receipt. Argo CD uses possession of a confidential source ingest URL. |
| FR-005 | Support GitHub deployments, deployment statuses, default-branch pushes and releases, GitLab deployment hooks, default-branch push hooks and release hooks, and Argo CD on-sync-running, on-sync-succeeded, on-sync-failed and on-deployed. Preserve provider deployment IDs, or use Argo application name and sync revision together. Generic accepts an explicit kind, message, optional deployment ID, labels, commit and links. |
| FR-006 | Return 202 with an event ID once a supported delivery is accepted for processing. Record kind, event time, receipt time, message, optional deployment ID, labels, links, commit references, source, detected format and original JSON. Kinds are deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change and custom. Overlay delivery labels on source defaults by key. |
| FR-007 | Publish changes as organization annotations subject to existing annotation access and retention. Tag them change, `change_kind:<kind>`, `change_source:<uid>` and, when present, `service:<service>` and `env:<env>`. Dashboard/folder links enable the query automatically and do not restrict organization visibility. Dashboard editors may add Changes manually. Enable it by default on new dashboards with a service variable. |
| FR-008 | Place the searchable timeline drawer by the time picker on dashboards and in Explore. Respect time range, service and environment selections. The timeline API supports service, env, kind, from, to and free-text q filters and returns event details. Support Explore Annotations queries tagged change and six-hour service timelines on alert rule details. |
| FR-009 | Marker hover and detail expose release/message, author, commit, PR or merge request number and title, and diff counts when available. Detail includes links, labels, source name and receipt time. View raw delivery pretty-prints the original JSON. Copy as curl lets authorized source managers replay it through the same authenticated ingest path. |
| FR-010 | Enrich up to 20 commit references per event using repository URL and revision from the delivery. Support public GitHub/GitLab and authorized enterprise/self-managed hosts, including configured nonstandard ports. Use the source's provider, trying GitLab then GitHub for Argo CD and Generic. Public repositories can be read without credentials. Bound requests to ten seconds and reuse results for 24 hours for the same provider host, repository and revision within the authorized readership. |
| FR-011 | A failed provider lookup records a visible diagnostic including up to the first 2 KB of safe response text. Send configured bearer credentials only to their authorized provider destination over encrypted transport. Treat raw and provider text as inert content. |
| FR-012 | Quiet during deploys defaults off. When enabled, a start opens one silence per receiving org, source and deployment ID, matching all merged event labels except internal change_* labels. Default duration is 15 minutes, maximum two hours per start. Repeat starts extend to the current time plus the window. Finish and failure close it immediately. The Silences page links to the event and displays `Created by change source <name> for deployment <id>`. |
| FR-013 | Also post to lists the configuring user's member organizations. Require destination authorization to activate a target. Deliver equivalent labels and independent deploy windows in the owner and distinct approved targets. The organization owns the routing grant across personnel changes. |
| FR-014 | Disabled sources return 410 on the next delivery. Deleted sources enter Recently deleted for the configured retention (default 30 days). Preserve recoverable configuration, secrets and timeline continuity according to the lifecycle decision below. Purge the source after retention. |
| FR-015 | Default changesources:read and changesources:write to org admins. Grant delegated access through fixed:changesources:reader and fixed:changesources:writer. Read covers settings, ingest URL and signing secret. Write covers changes including rotation and restoration. Existing annotation readers can read change events in their org. File access allows server admins to provision sources across orgs. |
| FR-016 | Server admins control changeEvents (off by default in 13.6 preview, on by default in 14.0) and [change_events] limits: max_deliveries_per_minute defaults to 600 per source, max_sources_per_org to 100 (zero means unlimited), deleted_retention_days to 30 and enrichment_enabled to true. Reject excess deliveries or source creations without applying them. Disabling enrichment still permits recording changes. |
| FR-017 | Operators can observe delivery counts by format/result, processing lag, enrichment counts by provider/status and open windows. Use bounded metric labels. Log one informational result per delivery with source UID and format, without credentials. Enterprise auditing attributes creation, update, deletion, restoration and rotation to the actor. Track source counts per org by type, dashboard adoption and drawer opens. |
| FR-018 | Provide migration guidance for teams replacing hand-built CI annotation steps. Existing hand-built annotations retain their behavior. Target internal dogfood January 18, partner preview February 8, public preview March 24 and GA June 2027. |

### Key Entities

- **Change source** — An org-owned integration identified independently of its name, with routing, credentials, lifecycle and rollout policy.
- **Change event** — One delivery's normalized account of a change, with provenance, labels, optional deployment identity, original content and commit context. Each receiving org has a local annotation.
- **Commit reference** — A repository and revision associated with a change. Enrichment adds author, title, diff and associated review when available.
- **Deploy window** — A bounded interval linking an org's silence to a source, deployment and initiating event.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At 50 deliveries per second per instance across sources within their quotas, 99% of deliveries receive acknowledgment in under 150 ms and processing lag stays below five seconds.
- **SC-002** In setup acceptance testing, an admin connects each supported format using one source form and one ingest URL and sees a sample marker without writing a CI script or granting CI a Grafana account.
- **SC-003** In incident walkthroughs, a viewer can identify the release, author, associated review and diff size for an enriched commit without leaving Grafana. A progressive rollout suppresses matching pages throughout its open window and releases them on completion or expiry.
- **SC-004** At GA, at least 25% of active reporting instances have a configured source, deploy-markers support tickets fall 50% against the preceding comparable period, and the drawer is opened in at least 30% of tracked Grafana IRM incidents.

## Assumptions

- **Deletion conflict (Goal 5 and FR-23).** Accept and authenticate deliveries into a recoverable holding area during soft deletion. Publish no annotations, enrichment or silence changes while deleted. On restore, publish held timeline events in event-time order without replaying historical paging actions. Discard held deliveries on purge. Preserve disabled status through deletion/restoration and reject deliveries for previously disabled sources. Disabling is the immediate revocation action after a leak.
- **Credential boundaries.** The source UID is visible in annotation tags, so the Argo credential URL must include a separately revocable confidential component. Rotation renews that credential with the same overlap. Event readers can view original delivery JSON; only source readers may obtain a credential-bearing replay command. Never include stored credentials or authentication headers in annotation data. Assume publishers intend the delivery body to be visible to destination annotation readers.
- **Routing and enrichment authority.** Membership establishes picker visibility. Destination admins authorize incoming events and, separately where enabled, silences. Provider hosts must be authorized by source management before retrieval. Plain HTTP for an explicitly configured self-managed endpoint is supported only for credential-free requests.
- **Native mappings.** Deployment creation/running maps to started, success/deployed to finished, failure/error to failed, a default-branch push to config.change and release publication to custom. Other statuses are ignored. Use delivery event time when available, otherwise receipt time. A source-wide event matches any service in its receiving org subject to the other active filters.
- **Open product decisions.** Defer GitHub workflow_run; teams without deployment events can use Generic. Make Explore graph markers opt-in while keeping its drawer available by default. Defer automatic IRM incident attachments beyond GA. Use Generic for Bitbucket through GA. Keep the two-hour maximum fixed.
- **Scope and dependencies.** Recording, investigation and temporary notification suppression depend on existing org permissions, annotations, Grafana Alertmanager, supported CI webhook settings and repository read access for enrichment. Terraform support requires coordination with the provider release. Deployment orchestration, risk scoring, causal attribution and write-back to CI providers are outside scope.
