# Feature Specification: Change Events

**Feature Branch**: Detached checkout, feature directory `001-change-events`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Change Events PRD, design review 2026-12-03

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a service to Grafana (Priority: P1)

Dana opens Administration → Change events → New source, names payments-ci, adds production labels and follows the GitHub instructions. She connects Argo CD to the same source for rollout updates.

**Why this priority**: One connection per service replaces custom scripts and privileged Grafana credentials in CI.

**Independent Test**: Configure one source, send the built-in sample and deliver a default-branch push and an Argo rollout.

**Acceptance Scenarios**:

1. **Given** a new source, **When** Dana saves it, **Then** she can copy the URL and secret, follow tool-specific instructions and see the test event arrive through normal delivery.
2. **Given** both tools are connected, **When** Argo reports staging, **Then** its marker says staging while the push retains the production default and both show payments-ci.
3. **Given** an invalid credential, **When** a delivery arrives, **Then** no marker, provider lookup or silence results.

### User Story 2 - Investigate a change (Priority: P1)

Luis adds Changes to a dashboard. Mei checks what shipped before an alert and follows the associated review.

**Why this priority**: Responders need the relevant deployment and its author without searching several tools.

**Independent Test**: Supply events for two services and environments, including one reviewed commit, and inspect the dashboard, Explore and rule detail as a Viewer.

**Acceptance Scenarios**:

1. **Given** payments production is selected, **When** Mei hovers a matching marker, **Then** she sees the version, author, review title and number, and added and deleted line counts where available.
2. **Given** a matching change five hours ago and another seven hours ago, **When** Mei opens the rule, **Then** only the newer one appears and she can find both in Explore over eight hours.
3. **Given** a failed lookup, **When** Mei searches the drawer by message, **Then** the original event remains readable and the detail indicates missing context.

### User Story 3 - Stop and recover a source (Priority: P1)

Dana disables a compromised connection or restores one deleted by mistake.

**Why this priority**: Operators must stop unwanted writes immediately and recover accidental deletions safely.

**Independent Test**: Deliver events during disablement and deletion, then restore within retention.

**Acceptance Scenarios**:

1. **Given** a disabled source, **When** either valid signing secret is used, **Then** the sender receives Gone and no event is retained.
2. **Given** a recently deleted active source, **When** an authenticated deployment arrives, **Then** no live marker or silence appears and restoration recovers the marker at its original time without muting current alerts.

### User Story 4 - Quiet a progressive rollout (Priority: P2)

Dana opts into quiet periods for production while unrelated services continue paging.

**Why this priority**: Teams can reduce rollout noise once they trust the markers.

**Independent Test**: Start a deployment, repeat after ten minutes, then fail it while checking matching and unrelated notifications.

**Acceptance Scenarios**:

1. **Given** the default duration and quieting enabled, **When** the second start arrives, **Then** one linked silence lasts until minute 25 and unrelated alerts still page.
2. **Given** an open window, **When** the deployment fails or finishes, **Then** matching alerts immediately resume normal notification behavior.

### User Story 5 - Share platform changes (Priority: P2)

Dana connects fourteen business units to a platform source. Sam provisions equivalent settings across organizations.

**Why this priority**: Central ownership removes duplicate pipelines and survives staff changes.

**Independent Test**: Configure fourteen authorized destinations and one unselected control, remove the creator and deliver a change.

**Acceptance Scenarios**:

1. **Given** continuing destination approval, **When** the creator leaves, **Then** each selected organization and the owner see one identically labeled event and the control sees none.
2. **Given** revoked destination access, **When** another rollout begins, **Then** that destination receives neither an event nor a silence while the others continue normally.

### Edge Cases

- A recognized but unsupported event is acknowledged and discarded only after authentication. Malformed supported deliveries are rejected without side effects.
- A finish without a matching start leaves other windows untouched. Missing deployment IDs or no usable matchers produce markers only.
- Duplicate destinations including the owner count once. A failed destination must not duplicate successful copies on retry.
- At the retention deadline restoration fails and held deliveries are discarded. Historical annotations follow normal retention independently.
- A test delivery cannot mute real alerts. A provider timeout cannot delay the original marker or a window closing.

## Requirements *(mandatory)*

### Functional Requirements

#### Source management

- **FR-001** Each source MUST have one owning organization, a generated unique identifier, an organization-unique name, setup type, default labels, signing secret, state, quiet settings and destinations. Dashboard or folder links and a repository read token are optional.
- **FR-002** Administrators MUST be able to create, list, edit, disable, enable, delete and restore sources through Grafana, automation, file provisioning and Terraform. Server administrators may provision any organization. Show setup guidance and default provider by type, copy controls and a Send test event action.
- **FR-003** Organization admins MUST have source read and write rights by default. Delegable fixed reader and writer roles separate settings and credential access from mutations and rotation. Protect stored credentials with encryption. Reveal newly rotated secrets once in the rotation result. Accept the immediate predecessor for exactly 24 hours after rotation.
- **FR-004** Disabling MUST immediately reject subsequent deliveries as Gone (410), including during rotation. Deletion MUST stop live writes and quieting immediately and move the source into Recently deleted for 30 days by default. Hold authenticated deliveries from previously active sources privately for recovery only. Restore identity, settings, secrets, prior enabled state and retained history, including held events once. Purge expired sources and held data.

#### Delivery and context

- **FR-005** One URL MUST accept all four formats without a Grafana account. Determine format in order from the GitHub event header, GitLab event header, Argo CD notifications sender prefix or top-level app object, then Generic. Setup type never restricts incoming formats.
- **FR-006** Require GitHub’s signed body, GitLab’s matching token, a Generic signed timestamp and body within five minutes of receipt in either direction, or the confidential source-specific Argo URL. Format hints alone MUST confer no authority. Reject invalid proof without falling back to another format.
- **FR-007** Accept supported deliveries with 202 and an event identifier before enrichment completes. Acknowledge ignored types with 202. Apply the following mappings.

| Tool | Supported changes | Deployment identity and commit |
| --- | --- | --- |
| GitHub | Deployment creation and status, default-branch push, release | Deployment ID and deployment or head commit |
| GitLab | Deployment, default-branch push and release hooks | Deployment ID and checkout revision |
| Argo CD | Running, successful and failed syncs, deployed notification | Application name paired with sync revision |
| Generic | Supplied kind and message, optional labels, links, deployment ID and commit | Supplied ID, repository and revision |

- **FR-008** Record kind, occurrence and receipt times, message, source identity and detected format, labels, links, commit references, original body and optional deployment ID. Support `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change` and `custom`. Delivery labels override matching defaults and preserve other defaults.
- **FR-009** For up to 20 commits per event, retrieve title, author, line additions and deletions, associated pull or merge request number and title. Support public repositories without credentials and private ones with an optional read token. Support public and approved self-managed GitLab and GitHub hosts including custom ports. GitLab and GitHub sources prefer their own provider. Generic and Argo try GitLab then GitHub.
- **FR-010** Limit each lookup to ten seconds. Reuse results for 24 hours for the same provider host, repository and revision within equivalent access rights. Restrict credentials to approved destinations. On provider failure show a safe diagnostic drawn from at most the first 2 KB of the response to authorized troubleshooters. Preserve the event.

#### Visibility

- **FR-011** Store each change as an organization-wide annotation subject to existing annotation permissions and retention. Tag with `change`, kind, source identifier and available service and environment values using `change_kind:`, `change_source:`, `service:` and `env:` respectively. Preserve existing annotations and workflows.
- **FR-012** Dashboard editors MUST be able to add Changes. Enable it automatically on new dashboards with a service variable and on linked dashboards or folders. Links affect defaults only. Match selected services and time range, including service-less events across covered services.
- **FR-013** Provide a searchable Changes drawer beside the time picker on every dashboard and in Explore. Support service, environment, kind, time bounds and free text, using dashboard variables where available. Explore annotation search MUST find changes by the change tag. Show the last six hours for the alert rule’s service on rule detail.
- **FR-014** Hover MUST summarize the change and available review context. Detail MUST include message, author, times, source name, labels, links, commits and enrichment. Authorized source troubleshooters can inspect the original JSON pretty-printed and copy a runnable curl replay with appropriate fresh authentication. Ordinary annotation access MUST never disclose source credentials or privileged troubleshooting material.

#### Sharing and quiet periods

- **FR-015** Also post to MUST list the operator’s memberships and require destination authorization to publish and, separately, to silence alerts. Persist grants for the source organization independently of the creator. Check continuing grants before each action. Deliver identical labels once per authorized organization including the owner.
- **FR-016** Quiet during deploys MUST default off. When enabled, a start opens an ordinary silence in each authorized organization matching all merged labels exactly except internal `change_*` labels. Require a deployment ID and at least one nonempty matcher. Default to 15 minutes and reject nonpositive durations or durations above two hours.
- **FR-017** Scope windows by organization, source and deployment ID. Repeated starts reset the same window to receipt time plus configured duration. Matching success or failure expires it immediately. Otherwise expire automatically. Show a link to the originating event and the comment “Created by change source *name* for deployment *id*” with actual values on the Silences page.

#### Rollout and operation

- **FR-018** Server admins MUST control `changeEvents`, off by default for 13.6 preview (2027-03-24) and on for 14.0 GA (June 2027). Allow instance overrides for deliveries per minute per source (600), sources per organization (100, zero unlimited), deletion retention (30 days) and enrichment (enabled). Reject excess creations and rate-limit excess deliveries without processing. Provide migration guidance for existing CI annotations.
- **FR-019** Operators MUST see delivery counts by format and result, processing delay, enrichment counts by provider and status and open window count. Keep metric categories bounded. Log source identifier, format and outcome once per delivery without credentials. Enterprise audits MUST identify actors for creation, update, deletion, restoration and rotation. Measure sources by type per organization, dashboard coverage and drawer opens.

### Key Entities

- **Change source** owns configuration, credentials and lifecycle within one organization and authorizes deliveries from several tools.
- **Change event** represents one reported change with an organization-local timeline entry for each destination and optional commit and review context.
- **Destination grant** records which actions a source may perform in another organization.
- **Deploy window** connects one deployment to a time-limited silence and its originating event in one organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A platform engineer can connect each supported tool using one form and one URL per source and see a sample without writing a custom script or granting CI a Grafana account.
- **SC-002** At 50 deliveries per second per instance distributed within source limits, 99th-percentile acknowledgement takes under 150 milliseconds and accepted live events become visible in under five seconds.
- **SC-003** In an incident exercise, responders can identify the matching deployment, author, review and diff size from a fully enriched marker without leaving Grafana.
- **SC-004** In a fourteen-destination rollout test, every authorized organization receives exactly one marker, no unrelated alert is muted and no matching silence remains after completion.
- **SC-005** By GA, at least 25% of active reporting instances have a source, deploy-marker support tickets fall by 50% against the equivalent pre-preview period and the drawer is opened during at least 30% of tracked incidents.

## Assumptions

- The immediate stop goal takes precedence over continued live processing in PRD FR-23. Recovery requires temporary private retention. Recheck destination grants on restoration and never replay historical silences. Disabled sources remain blocked through deletion.
- The Argo URL is a confidential, independently revocable credential. A visible annotation source identifier cannot reconstruct it. Source readers may inspect raw data and connection settings, while replay requires write and credential access. These restrictions apply across all reading surfaces.
- Membership alone does not authorize cross-organization writes. Destination administrators grant ongoing rights. Self-managed hosts require administrator approval, and plain HTTP is limited to approved token-free lookups.
- Running and creation map to started, success and deployed to finished, failure to failed, and default-branch pushes and releases to custom. Use receipt time when occurrence time is absent. A missing service covers all services in the destination subject to other filters. Rules without a service show no suggested changes.
- Generic senders need built-in signing support for script-free setup. Provider access, existing annotation visibility, Grafana Alertmanager availability and Terraform provider support are external dependencies for their respective capabilities.
- Through GA, ignore GitHub workflow runs, use Generic for Bitbucket, make Explore graph markers opt-in and keep the two-hour cap fixed per extension. Automatic incident attachments are deferred beyond GA. Orchestration, approvals, risk scoring, causal attribution and writing back to providers are out of scope.
