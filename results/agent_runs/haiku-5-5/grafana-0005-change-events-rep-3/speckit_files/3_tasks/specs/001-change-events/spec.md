# Feature Specification: Change Events (deploy and change markers)

**Feature Branch**: not created by this step (`001-change-events` is the spec directory name)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Change Events — deploy and change markers from GitHub, GitLab, Argo CD and any CI."

**Source**: Product requirements document "Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI" (approved for build, design review 2026-12-03). Feature toggle: `changeEvents`. Target: public preview in Grafana 13.6 (2027-03-24), general availability in Grafana 14.0 (2027-06).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see its deliveries as changes (Priority: P1)

A platform engineer (Org Admin) creates a change source in Grafana, copies its ingest address and signing secret into a CI/CD tool's webhook settings, and sees the next push or deployment appear in Grafana as a change event within seconds. They can also send a test event from the setup screen to confirm the connection before the first real deployment.

**Why this priority**: Without a working source and ingest path nothing else in the feature exists. This is the minimum that replaces the hand-built "POST a deploy marker" scripts teams write today.

**Independent Test**: Create a GitHub source, send a test event from the setup screen, then push a commit to a test repository configured with the ingest address. The change appears in the change timeline with the expected message and labels.

**Acceptance Scenarios**:

1. **Given** an Org Admin on the change sources page, **When** they create a source of type GitHub with a name and default labels, **Then** Grafana shows the source's ingest address and signing secret with copy controls and setup instructions for that tool.
2. **Given** a saved active source, **When** a CI/CD tool delivers a correctly signed event to its ingest address, **Then** Grafana responds `202 Accepted` and the event becomes visible as a change within seconds.
3. **Given** a saved source, **When** the admin selects "Send test event", **Then** a sample delivery travels through the same ingest path as a real delivery and the admin sees it arrive.
4. **Given** a delivery whose signature does not match the source's secret, **When** it reaches the ingest address, **Then** Grafana rejects it and no change event is created.

---

### User Story 2 - Changes appear on every dashboard for the services it covers (Priority: P1)

A service owner (Editor) adds the built-in **Changes** annotation to their dashboard. Every change whose `service` label matches the dashboard's service variable shows as a marker within the time range being viewed. A viewer (On-call engineer) who can see annotations today sees these markers without any new permission.

**Why this priority**: "What changed?" is the first question in an incident. Markers on the dashboards people already use deliver the core value.

**Independent Test**: Create two changes, one with `service=payments-api` and one with `service=checkout`. Open a dashboard whose service variable is `payments-api` with the Changes annotation enabled. Only the payments change appears, and only within the selected time range.

**Acceptance Scenarios**:

1. **Given** a dashboard with a service variable set to `payments-api` and the Changes annotation enabled, **When** the viewer opens it with a time range that includes a payments change, **Then** the change appears as a marker at its time.
2. **Given** the same dashboard, **When** the time range excludes the change, **Then** the change does not appear.
3. **Given** a new dashboard that has a service variable, **When** it is created, **Then** the Changes annotation is enabled by default.
4. **Given** a user who can read annotations today but cannot edit sources, **When** they view a dashboard with a change marker, **Then** they see the marker without needing any change-source permission.

---

### User Story 3 - Understand a change in context and troubleshoot it (Priority: P2)

During an incident, an on-call engineer hovers a marker or opens the **Changes drawer** and sees the message, the author, the commit and pull request title, the diff size, the labels, the source name and the time Grafana received the event. When something looks wrong, they can view the raw delivery exactly as Grafana received it, or copy a ready-to-run command that re-sends that delivery to the source's ingest address.

**Why this priority**: Context turns a marker into an answer. The troubleshooting tools resolved most beta feedback without a support ticket.

**Independent Test**: Send a GitHub deployment delivery for a commit that has an associated pull request. Open its event detail. The title, author, pull request number and diff size appear, and the raw-delivery view matches the body that was sent.

**Acceptance Scenarios**:

1. **Given** a change event whose commit can be looked up, **When** the viewer opens its detail, **Then** they see the commit's pull request number and title, the author and the additions and deletions counts.
2. **Given** a change event, **When** the viewer chooses "View raw delivery", **Then** they see the exact body Grafana received, pretty-printed.
3. **Given** a change event, **When** the viewer chooses "Copy as curl", **Then** they receive a command that, when run, re-sends that same delivery to the source's ingest address and produces a new change event.
4. **Given** enrichment failed because the provider rejected the request, **When** the viewer opens the event, **Then** the provider's error text (first 2 KB) is shown in the detail so the cause (for example a wrong token scope) is visible without server logs.
5. **Given** a user with read access to change events, **When** they search Explore with the annotations query type and the `change` tag, **Then** matching changes are returned.

---

### User Story 4 - Keep alerts quiet during a deploy, then loud again (Priority: P3)

An Org Admin turns on **Quiet during deploys** for a production source. When a deployment starts, Grafana silences alerts for the labels of that deployment for a window (default 15 minutes). When the deployment finishes or fails, the silence ends immediately. If a rollout is still running when the window is close to ending, a repeated "started" event extends the window. Each silence is visible on the Silences page with a note naming the source and deployment and linking to the event.

**Why this priority**: It removes a common pain point (deploy-time pages) but depends on the source and event pipeline working first, and it affects paging, so it is more sensitive than markers.

**Independent Test**: Enable Quiet during deploys on a source with a 15-minute window. Send a "deployment started" event with service and env labels. Confirm a silence matching those labels exists with the expected comment and end time. Send a "deployment finished" event with the same deployment identifier and confirm the silence has ended.

**Acceptance Scenarios**:

1. **Given** Quiet during deploys is on for a source, **When** a "deployment started" event with service and env labels arrives, **Then** a silence matching those labels is created in each organization the event is written to, lasting the source's window.
2. **Given** an open window for a deployment identifier, **When** another "deployment started" event arrives for the same identifier, **Then** the window ends at the current time plus the window length.
3. **Given** an open window, **When** a "deployment finished" or "deployment failed" event with the same identifier arrives, **Then** the silence ends immediately.
4. **Given** Quiet during deploys is off (the default), **When** a "deployment started" event arrives, **Then** no silence is created.
5. **Given** a silence created by this feature, **When** an admin opens the Silences page, **Then** the comment reads "Created by change source <name> for deployment <id>" and links to the event.

---

### User Story 5 - One source serves several tools, services and organizations (Priority: P3)

A platform team points both GitHub Actions and Argo CD notifications at one source, because for them "payments" is one service whichever tool shipped it. The same platform team sets **Also post to** on a source so that every event it receives is written into each listed organization with the same labels, so every business unit sees platform deploys on its own dashboards. Fan-out keeps working even after the person who set it up leaves the company.

**Why this priority**: Multi-tool and multi-org use is required by design partners (Halvorsen, Brightwater, Northwind), but a single-org, single-tool source already delivers value.

**Independent Test**: Create a source with "Also post to" listing two other organizations the admin belongs to. Send one event. The event appears in all three organizations with identical labels, and a quiet window (if enabled) opens in each.

**Acceptance Scenarios**:

1. **Given** a source receiving GitHub deliveries and Argo CD notifications, **When** both kinds arrive, **Then** each is recognized in its own format and both are written as changes with the source's labels.
2. **Given** a source with "Also post to" listing two other organizations, **When** an event arrives, **Then** it is written to the source's organization and both listed organizations, with identical labels.
3. **Given** the admin's picker in the source form, **When** they open "Also post to", **Then** they see only organizations they are a member of.
4. **Given** the admin who created a source has left the company or changed teams, **When** deliveries keep arriving, **Then** they are still written to every target organization because the source belongs to its organization, not to its creator.
5. **Given** a source with no `service` label on an event, **When** the event arrives, **Then** it applies to every service the source covers (it is visible on any dashboard for which the source's labels match).

---

### User Story 6 - Respond to a leaked secret and recover from accidental deletion (Priority: P3)

An Org Admin who suspects a webhook secret has leaked disables the source. From that point its ingest address stops accepting deliveries and returns `410 Gone`. After an accidental delete, the admin restores the source from **Recently deleted** within 30 days and its timeline has no gap. Rotating a signing secret keeps the old secret valid for 24 hours so tools can be updated without dropped deliveries.

**Why this priority**: Required for safe operation and for the documented response to a leaked secret, but less frequent than the main flows.

**Independent Test**: Disable an active source and send a delivery; confirm `410 Gone` and no change event is created. Re-enable is not required; delete and restore a second source and confirm its earlier history and secret are intact. Rotate a secret and confirm deliveries signed with either the old or the new secret are accepted for 24 hours.

**Acceptance Scenarios**:

1. **Given** an active source, **When** an admin disables it, **Then** its ingest address returns `410 Gone` for every later delivery and no new change events are created.
2. **Given** an active source, **When** an admin deletes it, **Then** it moves to **Recently deleted** and is kept for 30 days, and its history is preserved.
3. **Given** a source in Recently deleted, **When** a delivery arrives for it, **Then** the delivery is accepted and processed, so a source restored later has no gap in its timeline.
4. **Given** a source in Recently deleted, **When** an admin restores it, **Then** its secret, settings, linked dashboards and history come back unchanged.
5. **Given** a source whose signing secret was rotated less than 24 hours ago, **When** a delivery signed with either the previous or the current secret arrives, **Then** it is accepted; after 24 hours only the current secret is accepted.
6. **Given** a source with a secret rotation, **When** the rotation completes, **Then** the new secret is shown once and is not shown again afterwards.

---

### Edge Cases

- **Unrecognized or unsupported event for a recognized format** (for example a GitHub `star` event): acknowledged with `202 Accepted` and dropped, so the tool does not disable the webhook after repeated errors.
- **Unrecognized format entirely** (none of the format signals present): treated as the Generic format; if the body does not match the Generic shape, the delivery is rejected with a client error and the reason is recorded in the source's recent delivery log.
- **Delivery to an unknown source address**: rejected; nothing is written.
- **Delivery to a disabled source**: returns `410 Gone`; nothing is written.
- **Generic delivery older than 5 minutes** (its timestamp is outside the allowed window): rejected as unauthenticated.
- **Same label key in source defaults and delivery**: the delivery's value wins (FR-8); the source's default is not written.
- **Delivery exceeds the per-source rate limit**: rejected with a rate-limit response; the tool may retry. Other sources are not affected.
- **Enrichment provider is unreachable, slow or returns an error**: the change event is still written without enrichment, the error is recorded on the event, and the delivery is not failed.
- **Same commit deployed to many environments**: enrichment for that commit is fetched once and reused for 24 hours.
- **Repeated "deployment started" for the same identifier after its window closed**: starts a new window.
- **"Deployment finished" with no open window for its identifier**: recorded as a change event; no silence is changed.
- **Quiet-during-deploys event without a `service` label**: no silence is created (see Assumptions), to avoid silencing an entire environment by accident.
- **Event targeting an organization that no longer exists or that the source no longer lists**: that organization is skipped; the other targets still receive the event.
- **Source name clashes within an organization**: rejected at save time; names are unique per organization.
- **Rotating a secret while a rotation is still in its 24-hour window**: the previous secret is replaced by the current one, and the older secret stops being accepted immediately.
- **Enrichment requests to a host that is not allowed** (see FR-032 and FR-033): no token is sent, requests to private or loopback addresses are not made, and the enrichment error says so.
- **Recently deleted sources past their 30 days**: removed permanently, along with their secrets.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: System MUST let an Org Admin create, edit, disable, delete and restore a change source within their organization.
- **FR-002**: Each change source MUST have a name (unique within its organization), a type (GitHub, GitLab, Argo CD or Generic), default labels, optional linked dashboards and folders, a signing secret, an optional enrichment token, deploy-window settings, an "Also post to" list of organizations and an enabled flag.
- **FR-003**: System MUST generate the source's unique ingest address and signing secret when the source is created and show them with copy controls and setup instructions for the chosen type.
- **FR-004**: System MUST let an Org Admin rotate a source's signing secret. The new secret MUST be shown once, and the previous secret MUST remain accepted for 24 hours after rotation.
- **FR-005**: System MUST allow sources to be managed through file provisioning (for server administrators) and through infrastructure-as-code tooling, with the same fields as the user interface.
- **FR-006**: System MUST allow a source to receive deliveries from more than one tool, with one set of labels and one set of linked dashboards.
- **FR-007**: A source MUST belong to its organization, not to the person who created it. Its deliveries MUST keep working when that person changes teams or leaves.

**Ingest and recognition**

- **FR-008**: System MUST accept deliveries at the source's ingest address without requiring a Grafana user or API key. Each delivery MUST be authenticated using the mechanism of its format (FR-013 to FR-016).
- **FR-009**: System MUST recognise the format of each delivery from the request itself, in this order: a GitHub event header means GitHub; a GitLab event header means GitLab; an Argo CD notification user-agent or a body containing a top-level application object means Argo CD; anything else is the Generic format.
- **FR-010**: System MUST respond `202 Accepted` to a valid delivery, quickly enough that the sending tool does not time out, and MUST process the change asynchronously.
- **FR-011**: For unsupported event types of a recognized format, System MUST respond `202 Accepted` and create no change event.
- **FR-012**: System MUST reject deliveries that fail authentication without creating a change event, and MUST record a reason that the source's admins can see.
- **FR-013 (GitHub)**: Deliveries MUST be authenticated with the signature sent by GitHub, computed from the body and the source's signing secret.
- **FR-014 (GitLab)**: Deliveries MUST be authenticated by comparing the GitLab token header with the source's signing secret.
- **FR-015 (Generic)**: Deliveries MUST carry a timestamp and a signature computed from the timestamp and the body with the signing secret. Deliveries whose timestamp is more than 5 minutes from the current time MUST be rejected.
- **FR-016 (Argo CD)**: Argo CD deliveries MUST be accepted without a signature; the ingest address is the credential for these deliveries. Admins MUST be told that the address is secret and that rotating the source changes it.
- **FR-017**: System MUST map the supported events of each format to change kinds as listed in the Integrations section below.
- **FR-018**: System MUST limit deliveries per source per minute to a configurable instance-wide default (600), and deliveries above the limit MUST be rejected with a rate-limit response without affecting other sources.

**Events and labels**

- **FR-019**: Each change event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), a time, a message, an optional deployment identifier, labels, links, commit references, and the raw delivery exactly as received.
- **FR-020**: An event's labels MUST be the source's default labels overlaid with the labels in the delivery; when both set the same key, the delivery's value MUST win.
- **FR-021**: An event without a `service` label MUST apply to every service the source covers.
- **FR-022**: Change events MUST be visible to anyone who can read annotations in the organization today. No new role is required to read them.

**Reading changes**

- **FR-023**: System MUST provide a built-in **Changes** annotation query that dashboards can enable. It MUST be enabled by default for new dashboards that have a service variable, and it MUST show changes whose `service` label matches the dashboard's service variable.
- **FR-024**: System MUST provide a **Changes drawer** next to the time picker on dashboards and in Explore, filtered by the dashboard's service and environment variables, with a free-text filter.
- **FR-025**: The alert rule detail page MUST show a "Changes in the last 6 hours" panel for the rule's `service` label.
- **FR-026**: The event detail MUST show: message, author, commit and pull request enrichment, labels, source name, the time Grafana received the event, and the enrichment error if any.
- **FR-027**: The event detail MUST offer **View raw delivery** (the exact body received, pretty-printed) and **Copy as curl** (a command that re-sends this delivery to the source's ingest address).
- **FR-028**: Change events MUST be searchable in Explore through the annotations query type using the `change` tag.
- **FR-029**: Change events MUST be queryable with filters for service, environment, kind, time range and free text.

**Enrichment**

- **FR-030**: For each commit referenced by an event (at most 20 per event), System MUST look up the commit's title, author and diff size and the associated pull or merge request's number and title from the code host.
- **FR-031**: System MUST support public code hosts (github.com and gitlab.com) and self-managed GitHub Enterprise Server and GitLab instances, deriving the host from the repository address in the delivery and keeping its scheme and port.
- **FR-032**: The source's enrichment token, if set, MUST be sent only to code hosts that are explicitly allowed by the instance administrator (see Assumptions). Public repositories MUST work without a token.
- **FR-033**: System MUST NOT make enrichment requests to private, loopback or link-local network addresses unless the instance administrator has allowed them.
- **FR-034**: Each enrichment request MUST time out after 10 seconds. Enrichment failure MUST NOT fail the delivery; the change event is written without enrichment and the provider's error (first 2 KB) is recorded.
- **FR-035**: Enrichment results MUST be reused for 24 hours for the same code host, repository and commit, so one commit deployed to many environments is looked up once.
- **FR-036**: Instance administrators MUST be able to turn enrichment off for the whole instance.

**Quiet during deploys**

- **FR-037**: Quiet during deploys MUST be off by default for each source. When on, a "deployment started" event MUST create a silence in the alerting system of each organization the event is written to.
- **FR-038**: The silence MUST match the event's labels, excluding labels that Grafana uses internally.
- **FR-039**: The silence MUST last the source's window (default 15 minutes, maximum 2 hours).
- **FR-040**: A "deployment finished" or "deployment failed" event with the same deployment identifier MUST end the open silence immediately.
- **FR-041**: A "deployment started" event for a deployment identifier that already has an open window MUST extend that window to the current time plus the window length.
- **FR-042**: Silences created by this feature MUST show a comment naming the change source and deployment, and a link to the event, on the Silences page.
- **FR-043**: Deployment windows MUST be recorded per organization, source and deployment identifier, so that a later "finished" event can find and end the right silence.

**Also post to (multi-organization)**

- **FR-044**: A source MAY list additional organizations under "Also post to". Every event from the source MUST be written into each listed organization with the same labels, and deployment windows MUST open in each listed organization.
- **FR-045**: The organization picker MUST list only organizations the current user is a member of.
- **FR-046**: If a target organization can no longer be written to, the other target organizations MUST still receive the event.

**Lifecycle**

- **FR-047**: A disabled source's ingest address MUST return `410 Gone` for every delivery, and no change events or silences MUST be created from it.
- **FR-048**: A deleted source MUST move to **Recently deleted** and be kept for 30 days (configurable at instance level) with its secret, settings and history, after which it is permanently removed.
- **FR-049**: Deliveries that arrive for a source in Recently deleted MUST be accepted and processed.
- **FR-050**: Restoring a source MUST bring back its secret, settings, linked dashboards and history unchanged.

**Permissions**

- **FR-051**: Viewing a source's settings, its ingest address and its secret MUST require the source-read permission, which is held by Org Admins by default.
- **FR-052**: Creating, editing, rotating, disabling, deleting and restoring sources MUST require the source-write permission, which is held by Org Admins by default.
- **FR-053**: Two fixed roles MUST exist so that an organization can grant source management to non-admins: a source reader and a source writer.
- **FR-054**: Adding the Changes annotation to a dashboard MUST require only the ability to edit that dashboard.
- **FR-055**: Only server administrators MUST be able to provision sources from files.

**Instance administration**

- **FR-056**: Server administrators MUST be able to turn the feature on or off with a feature toggle (`changeEvents`), which is off by default in the public preview and on by default at general availability.
- **FR-057**: Server administrators MUST be able to set instance-level limits: deliveries per minute per source, maximum number of sources per organization (0 means unlimited), days a deleted source is kept, and whether enrichment is enabled.

**Audit, logging and metrics**

- **FR-058**: Source creation, edits, deletion, restoration and secret rotation MUST be recorded in the audit trail with the acting user, where auditing is available.
- **FR-059**: Each delivery MUST produce one operational log entry with the source identifier, format and result.
- **FR-060**: System MUST expose operational metrics for deliveries (by format and result), worker lag, enrichment requests (by provider and status) and open deployment windows. Metric labels MUST be bounded; no metric may be labelled by source identifier.

**Migration and compatibility**

- **FR-061**: Existing annotations, including those created by hand through the annotations API, MUST remain unchanged and MUST keep working.
- **FR-062**: Documentation MUST include a guide for replacing hand-built CI annotation and silence scripts with change sources.

### Key Entities *(include if feature involves data)*

- **Change Source**: A named, organization-owned receiver of deliveries from one or more tools. Holds its type, default labels, linked dashboards and folders, signing secret (current and previous), optional enrichment token, quiet-during-deploys setting and window, "Also post to" organizations, and lifecycle state (active, disabled, deleted).
- **Delivery**: One request received at a source's ingest address, kept in its raw form. Has a format, an authentication result and a result (accepted, dropped as unsupported, rejected).
- **Change Event**: A normalized record of something that changed (deployment, rollback, configuration change, flag change or custom). Has a kind, time, message, optional deployment identifier, labels, links, commit references, enrichment result and a reference to its delivery. Stored as an organization-wide annotation so it can appear on any dashboard that covers its service.
- **Commit Reference**: A commit identifier and its code repository address, from the delivery.
- **Enrichment Result**: Commit and pull or merge request details (title, author, number, diff size) or the provider's error, reused for 24 hours per commit.
- **Deployment Window**: The open quiet period for one deployment identifier in one organization and source, linked to the silence created for it and its end time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Org Admin can create a source and connect a GitHub repository, using only the ingest address and secret shown in Grafana and no custom scripts, in under 5 minutes.
- **SC-002**: 95% of valid deliveries appear as changes on a dashboard within 5 seconds of the tool sending them, under the expected load of 50 deliveries per second per instance.
- **SC-003**: 99% of valid deliveries are acknowledged to the sending tool within 150 milliseconds.
- **SC-004**: A change event shows the commit's pull request title, author and diff size in the event detail for at least 90% of GitHub and GitLab deliveries that reference a public repository.
- **SC-005**: 100% of deliveries signed with the wrong secret, or sent to a disabled source, produce no change event and no silence.
- **SC-006**: After a "deployment finished" event, no alert is held silenced by that deployment for more than 1 minute.
- **SC-007**: A platform team can send one event to three organizations and see it in all three, with identical labels, without any per-organization setup.
- **SC-008**: A source restored from Recently deleted within 30 days has no gap in its timeline, measured by deliveries sent during the deleted period appearing after restore.
- **SC-009**: Support tickets tagged for annotations or deploy markers fall by at least 50% in the 12 months after general availability, compared with the 212 tickets in the 12 months before the feature.
- **SC-010**: In the public preview, at least 25% of active instances create at least one change source within 6 months of general availability.

## Assumptions

Decisions taken without a clarification round, because nobody was available to answer. Each is a reasonable default based on the PRD. Each can be revisited.

- **Open question 1 (GitHub `workflow_run`)**: Not mapped in this feature. `deployment_status` and `push` to the default branch cover the stated use cases. Revisit after public preview feedback.
- **Open question 2 (Explore graph default)**: Changes appear in Explore through the drawer and the annotations query (FR-024, FR-028). They are not overlaid on Explore graphs by default. A toggle can be added later.
- **Open question 3 (automatic attachment to Grafana IRM incidents)**: Out of scope for this feature; post-GA with the IRM team.
- **Open question 4 (Bitbucket format)**: Out of scope for GA. The Generic format covers the two prospects' needs.
- **Open question 5 (2-hour window maximum)**: Fixed at 2 hours, not configurable per instance, in this feature. The maximum is a safety limit on how long alerts can be silenced.
- **Conflict between goal 5 and FR-049 (deleted sources)**: The PRD says disabling or deleting a source stops writes "from the next delivery on", but FR-049 requires that deliveries to a source in Recently deleted are still accepted so restores have no gap. This spec resolves it as: **disable** is the instant stop (returns `410 Gone`, the documented response to a leaked secret); **delete** is a reversible hide that keeps accepting deliveries for the 30-day retention period. Admins who need to stop a leaked source must disable it, not delete it. Documentation must say so. Flagged for product review.
- **Enrichment token and derived code-host addresses**: The PRD derives API hosts from addresses in the delivery, which an attacker holding a leaked secret (or an Argo CD ingest address) could point elsewhere. To prevent the enrichment token being sent to an arbitrary host, this spec requires the instance administrator to list the code hosts that may receive the token (FR-032), and blocks private and loopback addresses by default (FR-033). Public-host enrichment without a token works as in the PRD. Flagged for security review.
- **Quiet during deploys without a service label**: No silence is created when a "deployment started" event lacks a `service` label, because a silence matching only the environment would silence unrelated services. The PRD does not cover this case.
- **Disabling a source with open deployment windows**: Open silences end at their scheduled end time; disabling does not end them early, and no new windows are opened.
- **Argo CD ingest address as credential**: Accepted as the PRD specifies. Admins are told the address is secret; rotating the source (FR-004) changes it. Grafana's access logs may record the address; this is a known trade-off and is to be stated in the setup instructions.
- **Raw delivery visibility**: The raw delivery, which may include tool-specific details, is visible to anyone who can read annotations (as in the PRD). If a tool sends sensitive data in its body, the owner of that tool is responsible for what it sends.
- **Default values**: Delivery rate limit 600 per minute per source; 100 sources per organization maximum (0 means unlimited); 30 days in Recently deleted; enrichment on; deployment window 15 minutes with 2 hours as maximum; secret rotation overlap 24 hours; enrichment cache 24 hours; 10-second enrichment timeout; 20 commits per event.
- **Format for unrecognized bodies**: Anything not matching GitHub, GitLab or Argo CD is treated as Generic, per FR-009.
- **Dashboard linking**: Linked dashboards and folders only decide where the Changes annotation is switched on automatically. Events are stored once per organization and shown on any dashboard that covers their service.
- **Feature availability**: The feature sits behind the `changeEvents` toggle. Off in the public preview, on at general availability. Turning the toggle off stops ingest and hides the feature; stored data is kept.
- **Audience and language**: The spec is written for product and engineering stakeholders; implementation choices (code layout, storage schema, API shapes, metric names, configuration keys) are deferred to planning.
- **Dependencies**: Existing organization-wide annotation storage and retention, the existing alerting silence capability for each organization, the existing secrets protection for stored secrets, and outgoing network access for enrichment (with the instance's proxy settings) are assumed to be available.
- **Design partner availability**: Design partner details in the PRD appendix are context only and do not add requirements beyond those in the functional requirements.
