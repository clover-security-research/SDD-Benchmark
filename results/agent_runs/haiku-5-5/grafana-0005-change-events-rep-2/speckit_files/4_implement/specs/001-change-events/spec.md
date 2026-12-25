# Feature Specification: Change Events

**Feature Branch**: `001-change-events` (directory name only; no git branch was created, because no `before_specify` hook is configured)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI"

**Feature toggle**: `changeEvents` (off by default in the 13.6 public preview, on by default in 14.0 GA)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool to a change source with no scripts (Priority: P1)

A platform engineer (Org Admin) creates a change source in Grafana, chooses a type (GitHub, GitLab, Argo CD or Generic), and gets one ingest URL and one signing secret with copy buttons and tool-specific setup instructions. They paste these into the CI/CD tool's webhook settings. The next push or deployment from that tool appears in Grafana within seconds. No CI scripts and no long-lived Grafana token are needed in the pipeline.

**Why this priority**: Without a working source and delivery path, nothing else in the feature has data. This is the minimum viable product.

**Independent Test**: Create a GitHub-type source, send a test event from the setup screen, then send a real or simulated delivery with a valid signature. Confirm the event is stored and visible on a dashboard with the Changes annotation enabled, with no Grafana credential used by the sender.

**Acceptance Scenarios**:

1. **Given** an Org Admin on the source setup screen, **When** they choose type GitHub, name the source and save, **Then** Grafana shows the ingest URL and signing secret once, with copy buttons and GitHub-specific instructions.
2. **Given** a saved source, **When** the admin selects "Send test event", **Then** a sample delivery goes through the same ingest path as a real delivery and the admin sees it arrive.
3. **Given** a GitHub delivery with a valid signature, **When** it is posted to the ingest URL, **Then** Grafana responds `202 Accepted` and the event becomes visible to users who can read dashboards.
4. **Given** a delivery with a missing or invalid signature, **When** it is posted to the ingest URL, **Then** Grafana rejects it with an authentication error and stores no event.

---

### User Story 2 - See what changed on the dashboards I already use (Priority: P1)

A service owner (Editor) adds the built-in **Changes** annotation to a dashboard that has a `service` variable. Every change whose `service` label matches the dashboard's selected service appears as a marker in the time range being viewed. Viewers see the same markers without any extra permission.

**Why this priority**: Showing changes where people look is the core value of the feature. Together with Story 1 it is the MVP.

**Independent Test**: With events already stored for two services, open a dashboard with the Changes annotation for one service and confirm only that service's markers appear, within the selected time range.

**Acceptance Scenarios**:

1. **Given** a dashboard with a `service` variable set to `payments-api` and the Changes annotation enabled, **When** the time range covers an event labelled `service=payments-api`, **Then** the marker appears on the dashboard.
2. **Given** the same dashboard, **When** an event labelled `service=checkout` exists in the range, **Then** that event does not appear.
3. **Given** an event with no `service` label, **When** the dashboard is viewed, **Then** the event appears on every dashboard whose service filter the source covers (FR-009).
4. **Given** a user with only Viewer access, **When** they open the dashboard, **Then** they see the markers and can open the Changes drawer, with no additional grant.

---

### User Story 3 - Understand a change in context during an incident (Priority: P2)

An on-call engineer (Viewer) hovers a marker or opens the **Changes drawer** and sees the message, the commit, the pull request title and number, the diff size, the author, the labels, the source name and the time Grafana received the event. They can also open the workflow or repository links.

**Why this priority**: Context is what turns a marker into an answer to "what changed?". It depends on Stories 1 and 2 but is not needed to store events.

**Independent Test**: Deliver an event with a commit that the enrichment provider can resolve. Open its detail and confirm the title, author, PR number and diff size appear.

**Acceptance Scenarios**:

1. **Given** an event with a commit reference that enrichment can resolve, **When** the detail is opened, **Then** the PR title, PR number, author and additions/deletions are shown.
2. **Given** enrichment fails because the provider returns an error, **When** the detail is opened, **Then** the first 2 KB of the provider's error response is shown as the enrichment error, so the integrator can see the cause.
3. **Given** an event in the Changes drawer, **When** the user filters by free text or by the dashboard's service and environment variables, **Then** only matching events are listed.
4. **Given** an open event detail, **When** the user chooses **View raw delivery**, **Then** the exact body Grafana received is shown pretty-printed.

---

### User Story 4 - Troubleshoot an event that did not show up (Priority: P2)

A platform engineer whose event is missing or has the wrong labels opens the source's recent deliveries or the event detail, reads the raw delivery and labels, and uses **Copy as curl** to re-send the same delivery to the source's ingest URL. The copied command never contains the signing secret, and the user is asked to fill it in.

**Why this priority**: In the private beta, most "why didn't my event show up" tickets were resolved by these two tools. They reduce support load early.

**Independent Test**: Take an existing event, use **Copy as curl**, replace the secret placeholder, run the command, and confirm a second event is recorded with the same content.

**Acceptance Scenarios**:

1. **Given** an event detail for a GitHub source, **When** the user chooses **Copy as curl**, **Then** the command includes the ingest URL, the body and the signature header with a placeholder where the secret goes.
2. **Given** an Argo CD source, **When** the user chooses **Copy as curl**, **Then** the command uses the Argo CD delivery credential described in FR-015 and works without a signing secret.
3. **Given** a user who can read annotations but cannot manage sources, **When** they open an event detail, **Then** they can view the raw delivery but cannot see the signing secret or the Argo CD delivery credential.

---

### User Story 5 - Keep alerts quiet during a rollout (Priority: P2)

A platform engineer turns on **Quiet during deploys** for a production source. When a `deploy.started` event arrives, Grafana creates a silence for the event's labels in each org the event is written to, for a configurable window (default 15 minutes, maximum 2 hours). The silence expires when the matching `deploy.finished` or `deploy.failed` event arrives, or when the window ends. A repeated `deploy.started` for the same deployment extends the window. The silence is listed on the Silences page with an explanatory comment and a link back to the event.

**Why this priority**: This removes the most common manual step (muting alerts during deploys), but it is opt-in and depends on the source and event pipeline from Stories 1 and 2.

**Independent Test**: Enable Quiet during deploys on a source. Send `deploy.started` for a deployment ID, confirm a silence matching the event labels exists with the expected comment. Send `deploy.finished` for the same ID and confirm the silence expires immediately.

**Acceptance Scenarios**:

1. **Given** Quiet during deploys is on and the window is 15 minutes, **When** a `deploy.started` event arrives with labels `service=payments-api, env=prod`, **Then** a silence matching those labels is created in the event's org and ends 15 minutes later.
2. **Given** an open window for deployment D, **When** another `deploy.started` for D arrives 10 minutes later, **Then** the window ends at 15 minutes after the second event, not the first.
3. **Given** an open window for deployment D, **When** `deploy.finished` or `deploy.failed` for D arrives, **Then** the silence expires immediately.
4. **Given** Quiet during deploys is off (the default), **When** `deploy.started` arrives, **Then** no silence is created.
5. **Given** a silence created this way, **When** the Silences page is opened, **Then** the silence comment reads "Created by change source *<name>* for deployment *<id>*" and links to the event.

---

### User Story 6 - One source for several tools and several orgs (Priority: P2)

A single source receives deliveries from both the build tool (GitHub Actions) and the rollout tool (Argo CD) for the same service, and all of them share one set of default labels and linked dashboards. A platform team also sets **Also post to** for the business-unit orgs, so each organization sees the same changes on its own dashboards and gets its own deploy windows.

**Why this priority**: Multi-tool and multi-org fan-out are what design partners asked for and what distinguishes this from per-team scripts, but a single-tool, single-org source already delivers value.

**Independent Test**: Create a source with two additional target orgs. Send one event and confirm it is stored in all three orgs with the same labels. Confirm that a source with GitHub and Argo CD deliveries for the same service produces events under one source.

**Acceptance Scenarios**:

1. **Given** a source with "Also post to" listing two other orgs, **When** an event is accepted, **Then** the event is written to the source's org and to both listed orgs with identical labels.
2. **Given** a source with "Also post to" set, **When** Quiet during deploys is on and a `deploy.started` arrives, **Then** deploy windows open in each listed org.
3. **Given** a source that receives GitHub and Argo CD deliveries, **When** both arrive for the same service, **Then** both events are stored under that one source.
4. **Given** a user editing a source's **Also post to** list, **When** they open the org picker, **Then** it lists only organizations they belong to.
5. **Given** the person who created the source has left the company, **When** deliveries continue to arrive, **Then** fan-out still works, because the source belongs to its org and not to its creator.

---

### User Story 7 - Disable, delete and restore a source safely (Priority: P3)

When a webhook secret leaks, an Org Admin disables the source, and its ingest URL immediately stops accepting deliveries (`410 Gone`). If a source is deleted by mistake, it can be restored from **Recently deleted** within 30 days. Its secret, settings and history come back, and deliveries that arrived during the deletion are not lost.

**Why this priority**: These are safety and recovery paths. They matter a lot when needed, but the MVP works without them.

**Independent Test**: Disable a source and confirm a delivery returns `410 Gone` and no event is stored. Delete a source, send a delivery, restore the source, and confirm the delivery from the deleted period is in the timeline.

**Acceptance Scenarios**:

1. **Given** an active source, **When** it is disabled, **Then** its ingest URL returns `410 Gone` for any delivery and no event is stored from that point on.
2. **Given** a deleted source, **When** it is listed under **Recently deleted**, **Then** it can be restored by a user with source write access, with its secret, settings and history.
3. **Given** a source deleted 31 days ago, **When** the retention job runs, **Then** the source and its secret are permanently removed.
4. **Given** a source in **Recently deleted**, **When** a delivery arrives, **Then** it is accepted and processed and the resulting event is visible after the source is restored.

---

### User Story 8 - Rotate a signing secret without dropped deliveries (Priority: P3)

An Org Admin rotates the signing secret. The new secret is shown once. For 24 hours, deliveries signed with either the old or the new secret are accepted, so the CI/CD tool can be updated without losing events.

**Why this priority**: Important for security hygiene, but rotation is infrequent.

**Independent Test**: Rotate a secret. Confirm deliveries signed with the old and new secrets are both accepted during the 24 hours, and that only the new secret is accepted after that.

**Acceptance Scenarios**:

1. **Given** a rotated secret, **When** a delivery is signed with the previous secret within 24 hours, **Then** it is accepted.
2. **Given** a rotated secret older than 24 hours, **When** a delivery is signed with the previous secret, **Then** it is rejected.

---

### Edge Cases

- A delivery for an unknown source identifier returns a not-found response and stores nothing.
- A delivery for a format that is recognised but whose event type is not mapped (for example a GitHub `star` event) returns `202 Accepted` and stores nothing, so the tool does not disable the webhook.
- A delivery whose body is not valid for its detected format is rejected with a client error and stores nothing, and the rejection is logged.
- A delivery's labels that set the same key as the source's default labels: the delivery's value wins (FR-008).
- A Generic delivery whose timestamp is more than 5 minutes old or in the future is rejected as a replay.
- Two deliveries with the same `deployment_id` arrive at the same moment: only one deploy window exists per source, org and deployment ID.
- `deploy.started` arrives while Quiet during deploys is on but the target org has no Alertmanager configured: the event is still stored, and the silence failure is recorded with the event.
- The enrichment provider is slow or unreachable: the event is stored without enrichment, enrichment is retried or left with an error, and the event is never lost.
- A commit reference points to a repository on a host that is not allowed for enrichment (see Assumptions): enrichment is skipped with an explanatory error, and no token is sent to that host.
- Ingest traffic exceeds the per-source rate limit: further deliveries are rejected with a rate-limit response and the rejection is counted.
- A source name clashes with the name of a source in **Recently deleted** in the same org: creation is refused until the deleted source is purged or renamed.
- Restoring a source whose name is now taken by another source in the same org: restore is refused with a clear message asking for a rename.
- A `deploy.started` for a deployment ID whose window has already expired: a new window opens.
- Many events arrive for one commit deployed to ten environments: the commit is fetched from the provider once per 24 hours (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: Each change source MUST belong to exactly one organization and have a name, a type (GitHub, GitLab, Argo CD or Generic), default labels, optional linked dashboards and folders, a signing secret, an optional enrichment token, deploy-window settings, an "Also post to" list of organizations, and an enabled state.
- **FR-002**: Users with source write access MUST be able to create, edit, disable, delete and restore sources in the UI. The same operations MUST be available through the API and through file provisioning. A Terraform provider MUST be able to manage sources.
- **FR-003**: When a signing secret is rotated, the previous secret MUST remain valid for 24 hours after rotation, and deliveries signed with either secret MUST be accepted during that time.
- **FR-004**: A single source MUST accept deliveries from more than one tool, and all of them MUST share the source's labels and linked dashboards.
- **FR-005**: Grafana MUST determine a delivery's format from the request itself, in this order: a GitHub event header means GitHub; a GitLab event header means GitLab; a User-Agent beginning with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is Generic.
- **FR-006**: Deliveries for a recognised format whose event type is not in the supported list MUST be acknowledged with `202 Accepted` and dropped without storing an event.

**Events and labels**

- **FR-007**: Every stored event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change` or `custom`), a time, a message, an optional deployment ID, labels, links, commit references and the raw delivery.
- **FR-008**: An event's labels MUST be the source's default labels overlaid with the labels in the delivery. When both set the same key, the delivery's value MUST win.
- **FR-009**: An event with no `service` label MUST apply to every service covered by its source.

**Reading changes**

- **FR-010**: Change events MUST be shown on dashboards through a built-in Changes annotation query, in the Changes drawer on dashboards and in Explore, and on the alert rule detail page as a "Changes in the last 6h" panel for the rule's `service` label.
- **FR-011**: The event detail MUST show the message, author, commit and pull request enrichment, labels, source name, the time Grafana received the event, **View raw delivery** (the exact received body, pretty-printed) and **Copy as curl** (a command that re-sends the delivery to the source's ingest URL).
- **FR-012**: Changes MUST be searchable in Explore through the annotations query type, filtered by the `change` tag.
- **FR-013**: The Changes drawer MUST filter by free text and by the dashboard's service and environment variables.

**Authentication of deliveries**

- **FR-014**: Each format MUST be authenticated with its tool's native mechanism: GitHub's request signature; GitLab's secret token; for Generic, a signature that covers a timestamp and the body, made with the signing secret, where deliveries whose timestamp is more than 5 minutes old or in the future are rejected.
- **FR-015**: For Argo CD deliveries, the ingest URL MUST be the credential. Each source's Argo CD ingest credential MUST be unique per source and MUST NOT be readable by users who have only annotation read access. Argo CD deliveries MUST NOT require a secret to be placed in Argo CD's configuration.
- **FR-016**: Deliveries with an invalid or missing credential MUST be rejected and MUST NOT create an event.
- **FR-017**: Deliveries MUST be accepted without any Grafana user or API key; authentication MUST happen only through the per-format mechanism in FR-014 and FR-015.

**Quiet during deploys**

- **FR-018**: Quiet during deploys MUST be off by default for each source. When it is on, a `deploy.started` event MUST create a silence in the Alertmanager of each organization the event is written to. The silence matchers MUST be the event's labels, excluding Grafana's internal change labels.
- **FR-019**: The silence window length MUST be the source's window setting, defaulting to 15 minutes and capped at 2 hours.
- **FR-020**: A `deploy.finished` or `deploy.failed` event with the same deployment ID MUST expire the open silence immediately.
- **FR-021**: A `deploy.started` for a deployment ID that already has an open window MUST extend that window to the current time plus the window length.
- **FR-022**: Each silence created this way MUST show the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event on the Silences page.

**Multi-organization fan-out**

- **FR-023**: Every event from a source MUST be written to the source's organization and to each organization in its "Also post to" list, with identical labels. Deploy windows MUST open in each listed organization.
- **FR-024**: The "Also post to" picker MUST list only organizations the editing user belongs to.
- **FR-025**: A source MUST keep working after the person who created it leaves or changes teams. Ownership MUST belong to the organization.

**Lifecycle**

- **FR-026**: Disabling a source MUST make its ingest URL return `410 Gone` for every delivery, and no event MUST be stored from the moment of disabling.
- **FR-027**: Deleting a source MUST move it to **Recently deleted**, where it stays for 30 days before permanent removal. Restoring MUST bring back the source with its secret, settings and history.
- **FR-028**: Deliveries that arrive for a source in **Recently deleted** MUST be accepted and processed, so that a restored source has no gap in its timeline.

**Enrichment**

- **FR-029**: For each commit reference in an event, Grafana MUST fetch the commit's title, author and diff size and the associated pull or merge request's number and title from the provider's REST API.
- **FR-030**: For GitHub Enterprise Server and self-managed GitLab, the provider API location MUST be derived from the repository URL in the event, keeping its scheme, host and port.
- **FR-031**: If enrichment is configured with an enrichment token, that token MUST be sent only to hosts on the enrichment allowlist (see Assumptions), and never to any other host.
- **FR-032**: If the provider responds with a non-success status, the first 2 KB of the response body MUST be stored as the enrichment error and shown in the event detail.
- **FR-033**: Each enrichment request MUST time out after 10 seconds, and at most 20 commits per event MUST be enriched.
- **FR-034**: Enrichment results MUST be reused for 24 hours for the same provider host, repository and commit, so a commit deployed to many environments is fetched once.
- **FR-035**: Enrichment MUST be switchable per instance by a server admin. When disabled, events are stored without enrichment.

**Ingest reliability and limits**

- **FR-036**: Ingest MUST respond within 150 ms at the 99th percentile and MUST NOT wait for the event to be written, enriched or applied to deploy windows.
- **FR-037**: Accepted deliveries MUST be processed asynchronously. The 50-deliveries-per-second target per instance MUST be sustainable with a worker lag under 5 seconds.
- **FR-038**: Deliveries MUST be rate-limited per source, defaulting to 600 per minute. Deliveries above the limit MUST be rejected with a rate-limit response.
- **FR-039**: Each delivery MUST produce one informational log line with the source identifier, format and result.
- **FR-040**: Ingest and worker metrics MUST be exposed for deliveries by format and result, worker lag, enrichment requests by provider and status, and open deploy windows. Metric labels MUST be bounded and MUST NOT include the source identifier.

**Permissions**

- **FR-041**: Only users with source read access MAY see the source list, settings, ingest URL and signing secret. Only users with source write access MAY create, edit, rotate, delete and restore sources. By default, both are Org Admin permissions.
- **FR-042**: Two fixed roles MUST be available: a source reader and a source writer. They can be granted to non-admin users so that a platform team can manage sources without full Org Admin rights.
- **FR-043**: Reading change events MUST use the existing annotation read permission, with no new grant needed.
- **FR-044**: Adding the Changes annotation query to a dashboard MUST require permission to edit that dashboard.
- **FR-045**: Creating sources through file provisioning MUST be limited to server administrators.

**Configuration**

- **FR-046**: Server administrators MUST be able to set these instance-level options: maximum deliveries per minute per source (default 600), maximum sources per organization (default 100, 0 for unlimited), days a deleted source stays in **Recently deleted** (default 30), and whether enrichment is enabled (default on).

**Audit and analytics**

- **FR-047**: In enterprise audit logs, source create, update, delete, restore and secret rotation MUST be recorded with the acting user.
- **FR-048**: Product analytics MUST record sources per organization by type, the share of dashboards with the Changes annotation, and drawer opens.

### Key Entities

- **Change source**: A named connection between one CI/CD tool or set of tools and Grafana, owned by one organization. Holds the type, default labels, linked dashboards and folders, the signing secret (and the previous secret for 24 hours after rotation), the optional enrichment token, the Quiet during deploys setting and window length, the "Also post to" organizations, and its state (active, disabled or deleted).
- **Change event**: One change recorded from a delivery. Holds the kind, time, message, optional deployment ID, labels, links, commit references, enrichment result, the source that delivered it and the raw delivery. Stored in each target organization it applies to, and visible as an annotation.
- **Deploy window**: The open period during which alerts are silenced for one deployment in one organization, tied to a source and a deployment ID, with its end time and the silence it created.
- **Delivery**: The raw request a tool sends to the ingest URL. Kept as received for troubleshooting.
- **Commit reference**: A commit identifier and the repository it belongs to, used to fetch enrichment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a GitHub, GitLab, Argo CD or Generic tool to a new source in under 5 minutes, using only the setup screen and no pipeline scripts.
- **SC-002**: 95% of valid deliveries appear as events visible on dashboards within 5 seconds of being sent.
- **SC-003**: 99% of valid deliveries receive an acknowledgement within 150 ms.
- **SC-004**: With Quiet during deploys on, no alert notification for the deployed service is sent during the rollout, and alerts resume within 1 minute of the `deploy.finished` or `deploy.failed` event, or when the window ends, whichever comes first.
- **SC-005**: After a source is disabled, zero events are stored from its ingest URL, and every later delivery receives `410 Gone`.
- **SC-006**: A source deleted and restored within 30 days shows a complete timeline, with no missing deliveries from the deleted period.
- **SC-007**: A user with only Viewer access can see change markers on dashboards and open the Changes drawer, and cannot see any signing secret, enrichment token or Argo CD delivery credential.
- **SC-008**: 90% of "my event did not show up or has the wrong labels" support questions can be resolved by the user with **View raw delivery** or **Copy as curl**, without a support ticket.
- **SC-009**: A source with "Also post to" listing two additional organizations writes every event into all three organizations, with identical labels, in 100% of tested deliveries.
- **SC-010**: Enrichment for a commit deployed to ten environments makes one provider request in a 24-hour window, not ten.

## Assumptions

Each item below records a decision made where the PRD was open or contradictory. Items marked **Decision needed (review)** should be confirmed by the product and security owners before the public preview.

- **Deletion versus disabling (PRD conflict).** Goal 5 says disabling or deleting a source stops its writes. FR-028 says deliveries for a deleted source are still accepted, so that restoring a source leaves no gap. This spec follows FR-028 for deletion, and treats disabling as the documented emergency response to a leaked secret (immediate `410 Gone`, FR-026). Goal 5 should be read as applying to disabling. **Decision needed (review).**
- **Argo CD credential exposure (security).** The PRD uses the source identifier in the ingest path and also stores it in annotation tags and data that all annotation readers can see. For Argo CD, the URL is the only credential, so this would expose it to Viewers. The spec requires the Argo CD credential to be separate from any value that is readable by viewers (FR-015). How this is built is left to planning. **Decision needed (review, security).**
- **Enrichment token and host allowlist (security).** Deriving the provider API host from delivery content would let a caller who has an Argo CD URL, or a leaked secret, point enrichment at an arbitrary host and receive the enrichment token. The spec therefore sends enrichment tokens only to `github.com`, `gitlab.com`, and hosts that a server administrator adds to an allowlist in instance configuration (FR-031). Self-managed hosts therefore need one server-level setting; they do not need a source per host. Unauthenticated enrichment to other hosts is not sent. **Decision needed (review, security).**
- **Raw delivery storage.** The stored raw delivery contains only the received body, not request headers, so that signatures and the Argo CD credential are never stored. Viewers can read the body of raw deliveries, as the PRD allows; the body is assumed to contain no secrets. Tools that put secrets in a body are outside the guarantee.
- **Copy as curl.** The copied command includes a placeholder where the signing secret goes, so the secret is never displayed in the event detail to anyone who can only read annotations. For Argo CD, the command contains the Argo CD credential, which is shown only to source readers (see User Story 4 and FR-015).
- **Creating fan-out to other organizations.** A user setting "Also post to" must be an Org Admin in each target organization at the time of saving. This goes further than the PRD's "member of" in FR-019, and prevents a user from writing into an organization they can only view. The source stays with its owning org afterward (FR-025).
- **Workflow run events.** GitHub `workflow_run` events are not mapped in this release. `deployment_status` and `push` to the default branch are enough for teams that do not use GitHub Deployments (PRD open question 1).
- **Explore graph default.** Changes do not appear on the Explore graph by default. They are searchable through the annotations query with the `change` tag (FR-012), and a user can switch them on. This follows FR-012 and avoids cluttering Explore (PRD open question 2).
- **Bitbucket and other formats.** Bitbucket is not in scope for GA. The Generic format covers it (PRD open question 4).
- **Window maximum.** The maximum window is fixed at 2 hours and is not configurable per instance in this release (PRD open question 5).
- **Grafana IRM integration.** Attaching changes to IRM incidents is out of scope (PRD open question 3, post-GA).
- **Source name uniqueness.** Names are unique per organization across all states, including disabled and deleted sources. Creating a source with a name held by any source in the organization, including one in Recently deleted, is refused until that source is purged or renamed, and restore is refused if the name is taken.
- **Ingest identity.** Deliveries are written by a background Change Events identity, not by a user. Audit records for ingest-driven writes identify that identity, and the audit entry for source changes identifies the acting user.
- **Dependencies.** Grafana's existing annotation storage and read permissions, the Alertmanager silence capability in each organization, and the secrets encryption service are all assumed available and used as they are. Provisioning from files and the Terraform provider are included as delivery channels for source management, but their detailed design is left to planning.
- **Retention.** Events follow the existing annotation retention settings for the instance. Deleted sources are removed after 30 days.
- **Rollout.** The feature is off by default in the 13.6 public preview and on by default in 14.0 GA. The migration guide is documentation only. Existing annotations are not changed.
- **Ingest rate limit.** The default of 600 deliveries per minute per source is applied per source, not per organization.
- **Feature toggle.** When the toggle is off, ingest URLs return `404 Not Found`, source management screens and API paths are hidden, and no silences are created.
