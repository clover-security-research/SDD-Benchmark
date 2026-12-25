# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point a CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Feature toggle `changeEvents`; public preview target 13.6, GA 14.0.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1)

A platform engineer (Dana, Org Admin) creates a change source of a chosen type (GitHub, GitLab, Argo CD, Generic), gives it default labels, and receives an ingest URL and a signing secret with tool-specific setup instructions. After pasting these into the CI/CD tool, deliveries (deploys, pushes to the default branch, releases, sync results) are accepted quickly, recorded as change events, and visible in the product within seconds. A "Send test event" action pushes a sample delivery through the real intake path so Dana can see it arrive.

**Why this priority**: Without intake there is no feature. This is the zero-script setup that replaces hand-built CI glue.

**Independent Test**: Create a Generic source, send a correctly signed delivery to its ingest URL, and confirm an acknowledgement is returned immediately and the event appears in the change timeline with merged labels.

**Acceptance Scenarios**:

1. **Given** an active GitHub-type source, **When** GitHub sends a correctly signed `deployment` delivery, **Then** the delivery is acknowledged as accepted, and a change event with kind, time, message, deployment ID, labels, links, commit reference and the raw delivery is recorded.
2. **Given** a source with default label `env=prod` and a delivery carrying `env=staging` and `service=payments-api`, **When** the delivery is processed, **Then** the event's labels are `env=staging`, `service=payments-api` (the delivery's value wins on conflict).
3. **Given** a recognised format but an unsupported event type (e.g. GitHub `star`), **When** it arrives and authenticates, **Then** it is acknowledged as accepted and dropped without recording anything.
4. **Given** a delivery with an invalid or missing credential for the source's authentication method, **When** it arrives, **Then** it is rejected and nothing is recorded.
5. **Given** a source that receives deliveries from both GitHub Actions and Argo CD, **When** both send deliveries, **Then** both land on the one source with the same default labels and linked dashboards.
6. **Given** a newly created source, **When** the user uses "Send test event", **Then** a sample event travels the same path as a real delivery and appears in the timeline.

---

### User Story 2 - See changes on dashboards, in the drawer, in Explore and on alert rules (Priority: P1)

Service owners and on-call staff see what changed for the services they care about, in the time range they are looking at. A built-in **Changes** annotation on a dashboard shows every change whose `service` label matches the dashboard's service variable. A **Changes drawer** next to the time picker (dashboards and Explore) shows a timeline filtered by the dashboard's service and env variables with a free-text filter. The alert rule detail page shows "Changes in the last 6h" for the rule's service. Hovering a marker shows e.g. "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". An event detail view shows message, author, commit and PR enrichment, labels, source name and received time.

**Why this priority**: This is the user-visible value ("what changed?") and what Viewers/Editors experience.

**Independent Test**: With events already recorded, add the Changes annotation to a dashboard with a `service` variable, select a service, and verify only matching (and service-less) changes show in the time range; open the drawer and filter by text.

**Acceptance Scenarios**:

1. **Given** events for `payments-api` and `orders-api`, **When** a dashboard's service variable is `payments-api`, **Then** the Changes annotation shows `payments-api` events and events with no `service` label, and not `orders-api` events.
2. **Given** an enriched event, **When** a viewer hovers its marker, **Then** they see service/version, PR title and number, diff size and author.
3. **Given** a viewer with annotation read access but no source-management permission, **When** they open the event detail, **Then** they see message, author, enrichment, labels, source name and received time, and do **not** see the ingest URL, any secret, or the raw delivery (see FR-025).
4. **Given** a user with source-management permission, **When** they open the event detail, **Then** they can view the raw delivery (pretty-printed, exactly as received) and copy a ready-to-run command that re-sends it to the source's ingest URL.
5. **Given** a user in Explore, **When** they query annotations with the `change` tag, **Then** change events are returned.
6. **Given** an alert rule with a `service` label, **When** its detail page opens, **Then** changes from the last 6 hours for that service are shown.
7. **Given** a new dashboard that has a `service` variable, **When** it is created, **Then** the Changes annotation is on by default.

---

### User Story 3 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for a source. When a deploy starts, alerts for the deploying service are silenced in each org the event is written to, for the source's window (default 15 min, max 2 h). The silence ends as soon as the deploy finishes or fails; repeated "started" signals for the same deployment extend the window (canary and multi-wave rollouts). Silences are labelled on the Silences page with their origin and link to the event.

**Why this priority**: High-value but opt-in, and it builds on intake (P1).

**Independent Test**: Enable quiet mode on a source, send `deploy.started` with a deployment ID and service label, verify a scoped silence exists; send `deploy.finished` with the same deployment ID and verify the silence is expired.

**Acceptance Scenarios**:

1. **Given** quiet mode on, **When** `deploy.started` for deployment D with `service=payments-api` arrives, **Then** a silence scoped to exactly that event's labels (excluding Grafana-internal `change_*` labels) is created for the configured window.
2. **Given** an open window for D, **When** `deploy.finished` or `deploy.failed` for D arrives, **Then** the silence expires immediately.
3. **Given** an open window for D, **When** another `deploy.started` for D arrives, **Then** the window is extended to now + window (no duplicate silence).
4. **Given** quiet mode off (default), **When** `deploy.started` arrives, **Then** no silence is created.
5. **Given** a silence created this way, **When** viewed on the Silences page, **Then** its comment reads "Created by change source *<name>* for deployment *<id>*" and links to the event.
6. **Given** a `deploy.started` event whose labels would produce a silence with no meaningful scope (see FR-031), **When** it is processed, **Then** the event is recorded but no silence is created.

---

### User Story 4 - Manage sources: edit, disable, rotate secret, delete, restore (Priority: P2)

Org admins (or holders of the new source-reader/writer roles) list, create, edit, disable, delete and restore sources via the UI, the HTTP API and file provisioning. Rotating the signing secret keeps the previous secret valid for 24 hours so tools can be updated, with an option to revoke the previous secret immediately (the leaked-secret case). Disabling a source makes its ingest URL return "gone" from the next delivery. Deleting moves a source to **Recently deleted** for a retention period (default 30 days); restoring brings back the source, secret, settings and history.

**Why this priority**: Required for safe operation and the documented leaked-secret response.

**Independent Test**: Disable a source and confirm the next delivery returns "gone" and writes nothing; delete and restore and confirm settings, secret and past events are intact.

**Acceptance Scenarios**:

1. **Given** an active source, **When** it is disabled, **Then** the next delivery to its ingest URL receives "gone" and nothing is written to any org.
2. **Given** an active source, **When** it is deleted, **Then** the next delivery is rejected and nothing is written (see FR-023), and the source appears in Recently deleted.
3. **Given** a deleted source within retention, **When** it is restored, **Then** its settings, secret and previously recorded events are back; it becomes active again.
4. **Given** a deleted source past retention, **When** the purge runs, **Then** it can no longer be restored.
5. **Given** a rotated secret, **When** a delivery signed with the previous secret arrives within 24 h, **Then** it is accepted; after 24 h, or after "revoke previous secret now", it is rejected.
6. **Given** the rotate action, **Then** the new secret is shown once and never retrievable in plain text by the API again except to users with source-read permission via the source view (see FR-024).
7. **Given** a provisioning file in the provisioning directory, **When** the server starts or reloads, **Then** the declared sources are created/updated for the org(s) named in the file.

---

### User Story 5 - Feed several orgs from one source ("Also post to") (Priority: P3)

Dana lists additional orgs under **Also post to**. Every event is written into each listed org with the same labels, and deploy windows open in each. The source remains owned by its org rather than by its creator, so fan-out continues when the creator leaves.

**Why this priority**: Key for multi-org design partners, but a layer on top of single-org operation.

**Independent Test**: Configure a source in org A with org B listed; send a delivery; confirm the event appears in both orgs and, with quiet mode, silences exist in both.

**Acceptance Scenarios**:

1. **Given** a source in org A that lists orgs B and C, **When** a delivery arrives, **Then** an event is recorded in A, B and C with identical labels.
2. **Given** the user who configured the source is deactivated, **When** deliveries arrive, **Then** fan-out continues.
3. **Given** a user who is Admin in org A but only a Viewer (or non-member) in org B, **When** they try to add B to Also post to (via UI or API), **Then** the request is rejected with a clear error (see FR-027).
4. **Given** a target org that has been deleted, **When** a delivery arrives, **Then** that org is skipped and the other orgs still receive the event.

---

### User Story 6 - Enrich changes with commit and PR context (Priority: P3)

For each commit reference, Grafana retrieves commit title, author, diff size and the associated PR/MR number and title from the code host (public hosts, GitHub Enterprise Server, self-managed GitLab), using the source's optional enrichment token. Failures are recorded in a way integrators can diagnose without server logs, without exposing sensitive data.

**Why this priority**: Adds context (Goal 3); events are useful without it.

**Independent Test**: Send a delivery referencing a commit on a configured host; confirm enrichment fields appear; point at a repository returning an error and confirm a short failure reason is shown.

**Acceptance Scenarios**:

1. **Given** a GitHub source with a token, **When** an event references a commit on github.com, **Then** the event gains title, PR number, author, additions and deletions.
2. **Given** a delivery whose repository URL points at a host the source is **not** configured to trust (see FR-029), **When** it is processed, **Then** no request is made to that host, no token is sent to it, and the event records that enrichment was skipped.
3. **Given** the code host answers with an error, **When** enrichment fails, **Then** the event stores a short, sanitised failure reason (status and a generic category), never raw response content (see FR-030).
4. **Given** an event with more than 20 commits, **Then** only the first 20 are enriched.
5. **Given** a commit deployed to ten environments within 24 h, **Then** the code host is queried once for it.
6. **Given** enrichment disabled instance-wide, **Then** no outbound enrichment requests are made.

---

### Edge Cases

- Delivery body is not valid JSON, is empty, or exceeds a maximum size: rejected (or accepted-and-dropped for unsupported types) without crashing; size limit enforced before processing.
- Delivery claims one format but the source's authentication method for that format fails: rejected; the sender can never choose a format that weakens authentication (FR-005).
- Unknown source identifier: same response as a source whose credential fails, to avoid revealing which identifiers exist (disabled sources still return "gone" per FR-021).
- Per-source rate limit exceeded (default 600/min): excess deliveries receive "too many requests"; failed-authentication floods must not exhaust the legitimate sender's quota (FR-032).
- `deploy.finished` arrives with no open window: recorded, no error.
- Window extension requests repeat indefinitely: the silence remains bounded by FR-033.
- Generic signed delivery whose timestamp is more than 5 minutes off: rejected.
- Two sources in one org with the same name: rejected on create/edit.
- Max sources per org reached: creation rejected with a clear message.
- Event has no `service` label: applies to every service the source covers; shown on any dashboard's Changes annotation; no silence created (FR-031).
- Source restored after enrichment-token or target-org changes: the restored state is what was stored; target orgs are revalidated (FR-027).
- Feature toggle off: ingest URL, management UI, drawer and annotation are unavailable; previously stored events remain ordinary annotations.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: A change source MUST belong to exactly one org and have: name (unique per org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards/folders, signing secret, optional enrichment token, quiet-during-deploys setting with window length, an Also-post-to list of orgs, and a state (active, disabled, deleted).
- **FR-002**: Sources MUST be creatable, editable, disableable, deletable and restorable through the UI, an HTTP API, and file provisioning (server admins, any org). Terraform provider support is a dependency delivered outside this repository.
- **FR-003**: On creation, the system MUST generate a unique source identifier and signing secret and show the ingest URL and the secret with copy actions and type-specific setup instructions.
- **FR-004**: Rotating the signing secret MUST keep the previous secret valid for 24 hours, MUST offer an immediate "revoke previous secret" option, and MUST show the new secret to the caller on rotation.
- **FR-004a**: Linked dashboards/folders MUST only control where the Changes annotation is switched on automatically; they MUST NOT affect where events are stored.

**Intake and authentication**

- **FR-005**: The intake endpoint MUST determine the delivery format from the request in this order: GitHub event header → GitHub; GitLab event header → GitLab; Argo CD user agent or top-level `app` object → Argo CD; otherwise Generic. A source MUST accept only the formats enabled for it (by default the format matching its type plus any additional formats the admin explicitly enables, per FR-006). A sender MUST NOT be able to bypass or downgrade authentication by choosing a different format than the source expects.
- **FR-006**: A single source MUST be able to receive deliveries from more than one tool (e.g., GitHub Actions and Argo CD) by the admin enabling each accepted format on the source.
- **FR-007**: Authentication per format: GitHub — HMAC-SHA256 signature of the body with the signing secret; GitLab — token header equal to the signing secret; Generic — timestamped HMAC-SHA256 signature with a timestamp within 5 minutes; Argo CD — a credential carried in the ingest URL (see FR-008). Comparisons MUST be constant-time. During the rotation overlap either current or previous secret MUST be accepted.
- **FR-008**: Because Argo CD notifications cannot sign requests and design partners cannot place Grafana secrets in Argo CD configuration, Argo CD authentication MUST rely on a high-entropy, per-source, unguessable URL token that is separate from the human-visible source identifier, can be regenerated independently (invalidating the old one), and is shown only to users with source-read permission. It MUST NOT be derived from or equal to the short source identifier alone.
- **FR-009**: Unsupported event types for a recognised, authenticated format MUST be acknowledged as accepted and dropped. Unauthenticated deliveries MUST NOT receive this treatment (they are rejected).
- **FR-010**: Accepted deliveries MUST be acknowledged quickly with the event identifier, with processing (storage, enrichment, deploy windows) completed asynchronously per target org.
- **FR-011**: Intake MUST enforce a per-source rate limit (default 600/min, configurable) and a maximum body size.
- **FR-012**: Event mapping MUST follow: GitHub — `deployment`, `deployment_status`, `push` to default branch, `release`; GitLab — deployment, push to default branch, release hooks; Argo CD — sync-running, sync-succeeded, sync-failed, deployed notifications; Generic — as sent. Deployment IDs come from the tool's deployment ID (GitHub/GitLab), from application name + sync revision (Argo CD), or as sent (Generic). Repository URL and commit SHA are taken from the fields named in the PRD §9.1.

**Events and labels**

- **FR-013**: Every event MUST have kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment ID, labels, links, commit references and the raw delivery.
- **FR-014**: Event labels MUST be the source's default labels overlaid with the delivery's labels; the delivery's value wins on conflict.
- **FR-015**: An event with no `service` label MUST apply to every service the source covers.
- **FR-016**: Events MUST be stored so they appear on every dashboard that cares about the service (not tied to one dashboard), are tagged with kind, service, env, `change` and source identifier, are searchable in Explore by the `change` tag, and follow existing annotation retention.
- **FR-017**: For each commit reference (up to 20 per event), the system MUST fetch commit title, author, diff size and the associated PR/MR number and title, cache results per (host, repository, commit) for 24 hours, time out each request at 10 s, and MUST NOT delay acknowledgement of the delivery.

**Reading changes**

- **FR-018**: Change markers MUST appear via the built-in Changes annotation (on by default for new dashboards with a `service` variable), the Changes drawer (dashboards and Explore, filtered by service and env variables, with free-text filter), and an alert rule detail "Changes in the last 6h" panel.
- **FR-019**: A change timeline endpoint MUST support filtering by service, env, kind, time range and free text, and return events with their data.
- **FR-020**: Reading change events MUST use the existing annotation read permission; no new role is required to view them.
- **FR-021**: Disabling a source MUST make its ingest URL answer "gone" from the next delivery on, with nothing written to any org.
- **FR-022**: Deleting a source MUST move it to Recently deleted for the configured retention (default 30 days); restoring MUST bring back the source, secret, settings and previously recorded events.
- **FR-023**: Deliveries to a source in Recently deleted MUST be rejected and MUST NOT write any event, enrichment request or silence to any org. (This resolves the conflict between "deleting a source stops it writing from the next delivery on" and "no gap after accidental delete" in favour of the documented leaked-secret response; see Assumptions.)

**Troubleshooting and secrecy**

- **FR-024**: Signing secrets and enrichment tokens MUST be stored encrypted, MUST NOT be returned by list/read endpoints after creation except as needed for users with source-read permission to configure their tools (the signing secret and Argo CD URL token), MUST never be written to logs, audit records or events, and enrichment tokens MUST NOT be returned in plain text at all after being set.
- **FR-025**: The event detail MUST show message, author, enrichment, labels, source name and received time to anyone who can read the event. **View raw delivery** and **Copy as curl** (which embeds the ingest URL) MUST be available only to users with source-read permission in the event's owning org, because the raw delivery can contain sensitive payload data and the ingest URL may be a credential. The raw delivery MUST be returned by the timeline endpoint only to such users; other readers receive events without the raw body.
- **FR-026**: Copy-as-curl output MUST NOT contain the signing secret.

**Multi-org**

- **FR-027**: To add an org to Also-post-to, the acting user MUST hold source-management permission **and** permission to write annotations (and, if quiet mode is on, to create silences) in that target org, enforced server-side on create, update, restore and provisioning (provisioning by server admins is exempt from the per-user check). The org picker MUST list only orgs where the user qualifies. Orgs are revalidated for existence at delivery time; missing orgs are skipped.
- **FR-028**: Sources MUST be owned by their org rather than their creator; fan-out and deploy windows MUST continue when the creator changes teams or leaves. Background writes into target orgs MUST be performed by a dedicated internal service identity and be limited to creating change annotations and change-originated silences in orgs that were authorized when the source was configured.

**Enrichment safety**

- **FR-029**: Enrichment requests MUST only be sent to code-host addresses that the source is allowed to contact: the public GitHub/GitLab hosts, plus hosts explicitly allowed by the source's administrator (supporting GitHub Enterprise Server, self-managed GitLab, non-standard ports and plain HTTP when explicitly allowed; one source can allow several hosts). A repository URL arriving in a delivery MUST NOT, by itself, cause a request to, or send the enrichment token to, any other host. Requests to loopback, link-local, cloud-metadata and private network addresses MUST be blocked unless an administrator has explicitly allowed that host. Provider choice follows the source type; Generic and Argo CD sources try the providers permitted for the matched host.
- **FR-030**: When enrichment fails, the event MUST record only a short sanitised reason (HTTP status class and a generic category such as "unauthorized", "not found", "timeout", "blocked host"), never raw response content from the remote host.
- **FR-031**: Silences created by quiet mode MUST use only exact-match matchers built from event labels, MUST require at least a `service` label (otherwise no silence is created and the event notes why), and MUST NOT be creatable by a delivery in a way that matches alerts outside the labelled service/env.
- **FR-032**: Rate limiting and failed-authentication handling MUST ensure unauthenticated traffic cannot consume the legitimate sender's rate-limit allowance or fill the processing queue.

**Quiet during deploys**

- **FR-033**: Quiet mode MUST be per source and off by default. When on, `deploy.started` creates a silence in each org the event is written to for the window length (default 15 min, max 2 h). `deploy.finished`/`deploy.failed` with the same deployment ID expire it immediately. A repeated `deploy.started` for an open deployment ID extends the window to now + window, but a single deployment's silence MUST NOT remain open longer than a hard maximum total duration (default 24 h) regardless of repeats.
- **FR-034**: Silences created by quiet mode MUST be visible on the Silences page with the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and MUST be removed/expired if the source is disabled or deleted while the window is open.

**Permissions, operations and configuration**

- **FR-035**: New permissions for reading and writing sources MUST default to Org Admin, with new fixed roles for source reader and source writer that can be granted to non-admins. Adding the Changes annotation to a dashboard requires only dashboard edit rights.
- **FR-036**: The feature MUST sit behind the `changeEvents` toggle (off by default in 13.6, on by default in 14.0) and instance settings for max deliveries per minute per source, max sources per org (0 = unlimited), deleted-source retention days, and enrichment enable/disable.
- **FR-037**: The system MUST expose operational metrics (deliveries by format and result, worker lag, enrichment requests by provider and status, open deploy windows) with only bounded label values (no source identifier), write one info log line per delivery (source identifier, format, result), and emit audit events for source create, update, delete, restore and secret rotation with the acting user.
- **FR-038**: Existing annotations and the annotations API MUST remain unchanged in behaviour.

### Key Entities

- **Change Source**: Org-owned configuration describing a connected tool or tools: name, type, enabled formats, default labels, linked dashboards/folders, signing secret (current and previous), Argo CD URL token, enrichment token and allowed hosts, quiet-mode settings, Also-post-to orgs, lifecycle state and deletion time.
- **Change Event**: A recorded change in an org: kind, time, message, deployment ID, labels, links, commits, enrichment result, source reference, raw delivery (restricted visibility).
- **Deploy Window**: Per (org, source, deployment ID) record of an open quiet period and the silence it controls, with end time and hard cap.
- **Delivery**: An inbound request from a CI/CD tool, authenticated and normalised into zero or more events (one per target org).
- **Enrichment Result**: Commit/PR context (title, PR number, author, additions, deletions) or a sanitised failure reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a new tool and see the first change in Grafana in under 5 minutes, without writing any script or creating a Grafana token for CI.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms, and events are visible in the timeline within 5 seconds at a sustained 50 deliveries/second per instance.
- **SC-003**: 100% of deliveries sent to a disabled or deleted source after the change is saved result in nothing being written in any org.
- **SC-004**: 100% of deliveries that fail the source's authentication are rejected and write nothing, regardless of which format they claim to be.
- **SC-005**: With quiet mode on, deploy-related alerts for the deploying service produce no notifications during the rollout, and alerting resumes within 1 minute of the deploy finishing/failing; alerts for other services are never silenced.
- **SC-006**: A user viewing a dashboard sees changes for that dashboard's service in the selected time range with commit/PR context for at least 95% of events whose commits are reachable by the configured token.
- **SC-007**: A commit deployed to ten environments triggers one outbound lookup within 24 hours.
- **SC-008**: Users without source-read permission can never obtain a secret, ingest URL, enrichment token or raw delivery through any screen or endpoint (verified by permission tests).
- **SC-009**: At GA: 25% of active instances have at least one source, support tickets tagged `deploy-markers` drop 50%, and the drawer is opened in at least 30% of incidents tracked in Grafana IRM.
- **SC-010**: A source can feed 14 orgs from one configuration with identical labels in each, and continues to do so after its creator is removed.

## Assumptions

- Target audience and roles follow the PRD personas: Org Admin (manage sources), Editor (add annotation), Viewer (read changes), Server Admin (toggle, limits, provisioning).
- **Security-driven departures from the PRD** (recorded because each PRD statement conflicts with a stated goal or creates an exploitable weakness):
  1. *Format and authentication.* The PRD lets the sender's headers choose the format, and Argo CD deliveries need no secret, so any sender who knows a source URL could claim "Argo CD" and skip signature checks on a GitHub/GitLab/Generic source. Resolved: a source only accepts the formats enabled for it (FR-005/006), and Argo CD uses a separate high-entropy URL token (FR-008), not the short source identifier.
  2. *Deleted sources.* PRD FR-23 (accept deliveries for deleted sources) contradicts Goal 5 and the documented leaked-secret response. Resolved in favour of Goal 5 (FR-023). Consequence: deliveries during the deleted period are lost; the restored timeline can have a gap for that period. Quarantine-and-replay is deferred as a future option.
  3. *Multi-org.* The PRD org picker lists orgs where the user is merely a member, and the background identity writes anywhere, allowing a user to write annotations and silences into orgs where they have no rights. Resolved by FR-027/FR-028.
  4. *Enrichment.* Deriving the API host from the delivery's repository URL, sending the enrichment token there, and persisting 2 KB of the response would allow token exfiltration, internal-network probing and data disclosure to any annotation reader. Resolved by FR-029/FR-030 (admin-allowed hosts, blocked private ranges, sanitised errors). Self-managed hosts are supported by allowing them explicitly per source rather than inferring them.
  5. *Raw delivery and Copy as curl.* The PRD exposes these to anyone who can read an event, which would leak payload data and the Argo CD credential to Viewers. Resolved by FR-025/FR-026.
  6. *Silence scope.* Delivery labels can widen the silence; mitigated by FR-031 and the hard cap in FR-033.
  7. *Leaked-secret response.* A 24 h previous-secret overlap would keep a leaked secret valid; an immediate revoke option is added (FR-004).
- The 2-hour window maximum is a fixed product limit for the first release (open question 5); making it instance-configurable is deferred.
- GitHub `workflow_run` events are out of scope for the first release; `deployment_status` is the supported signal (open question 1). Bitbucket is out of scope; Generic covers it (open question 4).
- Showing changes on the Explore graph by default is out of scope; the drawer and annotation query are the Explore surfaces (open question 2). IRM incident attachment is post-GA (open question 3).
- Change-risk scoring, deployment orchestration, bidirectional integrations and replacing the annotations API are out of scope.
- The Terraform provider and the migration guide are separate deliverables outside this repository; this feature provides the API/provisioning they depend on.
- Existing annotation storage, retention, alerting silences and permission systems are reused; no new event storage is introduced.
- Deliveries are assumed JSON; non-JSON bodies are rejected. A default maximum delivery size (1 MiB) is assumed.
- Fan-out target orgs are authorized at configuration time and revalidated for existence at delivery time; permission changes of the creator afterwards do not break fan-out (FR-028).
