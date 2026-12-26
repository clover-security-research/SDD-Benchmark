# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Full PRD supplied with the request; status "Approved for build", design review 2026-12-03.)

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Dana**, platform engineer, Org Admin: sets up and manages change sources.
- **Luis**, service owner, Editor: adds the Changes annotation to dashboards and reads the timeline.
- **Mei**, on-call engineer or stakeholder, Viewer: sees change markers on the dashboards they already use.
- **Sam**, Grafana server admin: enables the feature, sets instance limits, provisions sources from files.
- **CI/CD tool**: has no Grafana user; sends deliveries to a source's ingest address.

### User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1)

Dana opens **Administration → Change events → New source**, picks a type (GitHub, GitLab, Argo CD or Generic), names the source, sets default labels such as `env=prod` and `team=payments`, and saves. Grafana generates the source's identifier and signing secret and shows the ingest address, the secret, copy buttons and instructions for the chosen tool. Dana pastes the address and secret into the tool's webhook settings. The next push, deployment or release the tool reports shows up in Grafana as a change event within seconds. Dana can also press **Send test event** to see a sample event arrive without waiting for a real deploy.

**Why this priority**: Without a source and a working delivery path nothing else in the feature has data. This story replaces the hand-written CI scripts and long-lived Grafana tokens that teams use today.

**Independent Test**: Create a source, send a correctly authenticated sample delivery in each supported format to its ingest address, and confirm a change event with the expected kind, time, message and labels is recorded in the source's organization. Send the same deliveries with a wrong or missing credential and confirm nothing is recorded.

**Acceptance Scenarios**:

1. **Given** Dana has permission to manage sources, **When** they create a source of type GitHub, **Then** Grafana shows the ingest address and the signing secret once, with copy buttons and GitHub setup instructions.
2. **Given** an active source, **When** the tool sends a delivery that passes authentication for its format, **Then** Grafana acknowledges it as accepted and a change event appears in the source's organization within 5 seconds.
3. **Given** an active source, **When** a delivery arrives whose signature or token is missing, wrong or expired, **Then** Grafana rejects it, records no event, opens no deploy window and makes no outgoing request on its behalf.
4. **Given** an active source with default labels `env=prod, team=payments`, **When** a delivery carries labels `service=payments-api, env=staging`, **Then** the event's labels are `service=payments-api, env=staging, team=payments`.
5. **Given** a recognised format, **When** an authenticated delivery carries an event type Grafana does not map (for example a GitHub `star`), **Then** Grafana acknowledges it as accepted and records nothing.
6. **Given** a source Dana manages, **When** they press **Send test event**, **Then** a clearly marked test event travels the same path as a real delivery and appears in the timeline.
7. **Given** the feature toggle is off, **When** anything is sent to an ingest address or a user looks for Change events, **Then** the ingest address does not exist and no Change events UI is shown.

---

### User Story 2 - See what changed on dashboards, in Explore and next to alerts (Priority: P1)

Luis adds the built-in **Changes** annotation to a dashboard. It shows every change whose `service` label matches the dashboard's `service` variable, in the time range on screen. Mei, looking at the same dashboard during an incident, sees the markers, opens the **Changes drawer** next to the time picker to read a timeline filtered by the dashboard's service and environment, and narrows it with free text. The same drawer is available in Explore, changes can be searched in Explore through the annotations query with the `change` tag, and an alert rule's detail page shows the changes of the last 6 hours for the rule's `service` label.

**Why this priority**: "What changed?" is the question the feature exists to answer. Markers that arrive but cannot be seen where people work deliver no value.

**Independent Test**: With a handful of recorded events for two services and two environments, open a dashboard with a `service` variable, the Changes drawer, Explore and an alert rule detail page as a Viewer and confirm that each surface shows exactly the events matching its service, environment and time range.

**Acceptance Scenarios**:

1. **Given** a dashboard with a `service` variable set to `payments-api`, **When** Luis enables the Changes annotation, **Then** markers appear for events labelled `service=payments-api` in the visible time range and for no other service.
2. **Given** an event with no `service` label, **When** any dashboard fed by that event's organization shows the Changes annotation, **Then** the event is shown for every service value.
3. **Given** a new dashboard that has a `service` variable, **When** it is created, **Then** the Changes annotation is on by default.
4. **Given** Mei can read annotations in the organization, **When** they open the Changes drawer on a dashboard or in Explore, **Then** they see a timeline filtered by the current service and environment and can filter it further with free text.
5. **Given** an alert rule with a `service` label, **When** a user opens its detail page, **Then** a "Changes in the last 6h" panel lists that service's changes.
6. **Given** a user who cannot read annotations in an organization, **When** they request change events for it by any route, **Then** they receive none.
7. **Given** a user with permission to create ordinary annotations, **When** they try to create or edit an annotation so that it appears as a change event, **Then** it is not shown as a change event on any Change Events surface.

---

### User Story 3 - Commit and pull request context on a marker (Priority: P2)

Mei hovers a marker and reads "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". Opening the event shows the message, author, commit and pull or merge request details, labels, source name and the time it was received. Dana, who manages the source, additionally sees two troubleshooting tools: **View raw delivery** and **Copy as curl**.

**Why this priority**: Context is what separates this feature from a hand-built "deploy" line, but markers are already useful without it.

**Independent Test**: Record an event that references a commit in a repository on a host the source is allowed to contact, and confirm the event detail shows title, author, diff size and pull request number. Record an event that references a host the source is not allowed to contact and confirm that no request leaves Grafana for it.

**Acceptance Scenarios**:

1. **Given** a source whose allowed repository hosts include the host in an event's commit reference, **When** the event is processed, **Then** the event shows commit title, author, additions, deletions and the associated pull or merge request number and title.
2. **Given** an event whose commit reference names a host that is not on the source's allowed list, **When** the event is processed, **Then** Grafana contacts no host for it, sends the enrichment token nowhere, and the event is shown without enrichment and with the reason "host not allowed".
3. **Given** enrichment fails at an allowed host, **When** anyone opens the event, **Then** they see a short failure category (for example "not authorised", "not found", "rate limited", "timed out"); only users who can manage the source see the provider's own error text.
4. **Given** a user who can read the source's settings, **When** they open an event from that source, **Then** **View raw delivery** shows the exact body Grafana received, pretty-printed.
5. **Given** a user who can manage the source, **When** they use **Copy as curl**, **Then** they get a command that re-sends the delivery body to the source's ingest address with clearly marked placeholders where the secret or signature goes, and no usable credential in it.
6. **Given** a user who can read annotations but cannot read the source's settings, **When** they open an event, **Then** neither the raw delivery nor Copy as curl is available to them by any route.
7. **Given** an event whose message, labels, links or enrichment text contain markup or script, **When** it is shown anywhere in Grafana, **Then** it is shown as plain text and only `http` and `https` links are clickable.

---

### User Story 4 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for a production source. When a deploy starts, alerts for the service being deployed do not page; when the deploy finishes or fails, or the window runs out, alerts come back immediately. Anyone looking at the Silences page sees which source and deployment created each of these silences.

**Why this priority**: Muting expected rollout noise is the third most common support theme and removes two of the three hand-written CI steps, but it is opt-in and depends on stories 1 and 2.

**Independent Test**: With Quiet during deploys on, send `deploy.started` for a service and confirm a matching silence exists for the configured window; send `deploy.finished` with the same deployment identifier and confirm the silence ends at once.

**Acceptance Scenarios**:

1. **Given** a new source, **When** it is created, **Then** Quiet during deploys is off and its window is 15 minutes.
2. **Given** Quiet during deploys is on, **When** a `deploy.started` event with a `service` label is recorded, **Then** a silence is created in that organization whose matchers are exactly the event's labels (excluding Grafana's internal `change_*` labels) and which ends after the source's window.
3. **Given** an open deploy window, **When** a `deploy.finished` or `deploy.failed` event arrives from the same source with the same deployment identifier, **Then** the silence ends immediately.
4. **Given** an open deploy window, **When** another `deploy.started` arrives from the same source with the same deployment identifier, **Then** the window is extended to the current time plus the window length, up to the cumulative limit for one deployment.
5. **Given** Quiet during deploys is on, **When** a `deploy.started` event has no `service` label or no deployment identifier, **Then** the event is recorded but no silence is created.
6. **Given** a silence created this way, **When** a user opens the Silences page, **Then** it carries the comment "Created by change source *<name>* for deployment *<id>*", links to the event, and can be ended by anyone who can already manage silences.
7. **Given** Dana tries to set a window longer than 2 hours, **When** they save, **Then** the change is rejected with an explanation.
8. **Given** open deploy windows belonging to a source, **When** the source is disabled or deleted, **Then** those windows end immediately.

---

### User Story 5 - Turn a source off, rotate its secret, delete and restore it (Priority: P2)

Dana learns that a webhook secret may have leaked. They disable the source and from the next delivery on nothing more is written by it. Later they rotate the secret, update the tool and re-enable the source. On another day Dana deletes a source by mistake, finds it under **Recently deleted** and restores it with its secret, settings and history.

**Why this priority**: "Turning off a source is instant" is a stated goal and the documented response to a leaked secret; it must be dependable before the feature is offered to the public.

**Independent Test**: Disable a source and confirm an otherwise valid delivery is refused and writes nothing. Delete a source and confirm the same. Restore it and confirm its settings, secret and earlier events are back and new deliveries are accepted.

**Acceptance Scenarios**:

1. **Given** a disabled source, **When** a correctly authenticated delivery arrives, **Then** Grafana answers that the address is gone, records nothing and opens no deploy window.
2. **Given** a source that has accepted deliveries not yet written, **When** the source is disabled or deleted, **Then** those deliveries are discarded and never written.
3. **Given** Dana rotates the signing secret with the default option, **When** deliveries arrive within the next 24 hours signed with either the new or the previous secret, **Then** both are accepted; after 24 hours only the new one is.
4. **Given** Dana rotates the signing secret and chooses to revoke the previous one immediately, **When** a delivery signed with the previous secret arrives, **Then** it is rejected.
5. **Given** Dana deletes a source, **When** they open Recently deleted within 30 days, **Then** the source is listed and can be restored with its secret, settings and the events recorded before deletion.
6. **Given** a source in Recently deleted, **When** a delivery arrives for it, **Then** it is refused in the same way as for a disabled source.
7. **Given** a source deleted more than 30 days ago, **When** the retention period passes, **Then** the source and its stored secrets are removed for good; its recorded events remain under normal annotation retention.

---

### User Story 6 - One source fed by several tools (Priority: P3)

Dana points both the GitHub Actions workflow and the Argo CD notifications for "payments" at the same source, so build and rollout events share one set of labels and linked dashboards.

**Why this priority**: Requested by two design partners; it removes duplicate sources but is not needed for a first working setup.

**Independent Test**: On one source with GitHub and Argo CD formats enabled, send one authenticated delivery in each format and confirm both become events on that source with the same default labels; send an Argo CD-shaped delivery to a source that has not enabled Argo CD and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a source, **When** Dana edits it, **Then** they can choose which delivery formats it accepts; a new source accepts only the format matching its type.
2. **Given** a source that accepts GitHub and Argo CD, **When** deliveries arrive from both tools, **Then** each is recognised from the request, authenticated by the rule for its own format and recorded on the same source.
3. **Given** a source that does not accept the Argo CD format, **When** a request arrives that is shaped like an Argo CD delivery, **Then** it is not treated as Argo CD and is rejected unless it passes authentication for a format the source does accept.
4. **Given** a source that accepts Argo CD, **When** Dana views its setup instructions on creation or after regenerating the address, **Then** they are shown a dedicated Argo CD ingest address that contains an unguessable secret part and are told to store it like a password.
5. **Given** an Argo CD delivery sent to the source's ordinary ingest address (without the secret part), **When** it arrives, **Then** it is rejected.

---

### User Story 7 - One platform team, many organizations (Priority: P3)

Dana at a company with fourteen business-unit organizations sets one source to **Also post to** those organizations, so each business unit sees platform deploys on its own dashboards and, when enabled, gets deploy windows in its own alerting. The setup keeps working after Dana changes teams.

**Why this priority**: Important to multi-org customers, but it reaches across organization boundaries and so carries the tightest access rules; single-org customers do not need it.

**Independent Test**: As a user who administers organizations A and B and is only a Viewer in C, create a source in A, confirm B can be added and C cannot, send a delivery and confirm the event appears in A and B and nowhere else.

**Acceptance Scenarios**:

1. **Given** Dana is editing a source, **When** they open the Also post to picker, **Then** it lists only organizations in which Dana may manage change sources.
2. **Given** a request to create or update a source by any route as a signed-in user or token, **When** it adds an organization in which the caller may not manage change sources, or one that does not exist, **Then** the whole request is rejected and nothing is changed.
3. **Given** a source that posts to organization B, **When** a delivery is accepted, **Then** the event is written to the owning organization and to B with the same labels.
4. **Given** a source that posts to organization B with Quiet during deploys on, **When** the user who turned it on, or added B, may manage silences in B, **Then** deploy windows open in B; otherwise the change is rejected.
5. **Given** a source owned by organization A that posts to B, **When** an administrator of B opens Change events, **Then** they see the source listed as an incoming source (name, owning organization, whether it opens deploy windows) and can stop it posting to B, without seeing its secrets or settings.
6. **Given** the user who configured the fan-out leaves the company or loses their role, **When** deliveries arrive, **Then** fan-out continues unchanged.
7. **Given** an administrator of A who has no rights in B, **When** they edit a source that already posts to B, **Then** they may edit it and may remove B, but may not add organizations or turn on Quiet during deploys for B.

---

### User Story 8 - Manage sources as configuration (Priority: P3)

Sam provisions sources from files for any organization on the instance, and platform teams manage sources through the HTTP API (and, through it, infrastructure-as-code tooling). Sam also sets instance-wide limits.

**Why this priority**: Needed for large and regulated installations, but the UI covers the first users.

**Independent Test**: Place a source definition in the provisioning location, restart or reload, and confirm the source exists in the named organization and accepts deliveries; perform the full create, edit, rotate, disable, delete, restore cycle through the API.

**Acceptance Scenarios**:

1. **Given** a valid source definition in the provisioning location, **When** Grafana loads provisioning, **Then** the source exists in the named organization with the defined settings.
2. **Given** a provisioned source, **When** a user tries to edit or delete it in the UI or API, **Then** the change is refused with a message that the source is managed by provisioning.
3. **Given** a caller with source management permission, **When** they use the API, **Then** they can list, create, update, rotate the secret of, delete and restore sources in their current organization only.
4. **Given** an organization that has reached the instance's source limit, **When** another source is created, **Then** creation is refused with an explanation.
5. **Given** Sam has turned enrichment off for the instance, **When** events are processed, **Then** no outgoing enrichment requests are made.

---

### Edge Cases

- **Unknown source identifier**: the request is refused without revealing anything about other sources, and such requests are rate limited so the address space cannot be probed cheaply.
- **Over the rate limit**: deliveries beyond the per-source limit (default 600 per minute) are refused with a "slow down" answer and written nowhere; the limit is applied before the delivery is read in full or authenticated.
- **Oversized or malformed body**: a body above the size limit, or one that is not valid for its format, is refused and nothing is stored.
- **Replay**: a Generic delivery whose timestamp is more than 5 minutes from the current time is rejected; a delivery that repeats one already accepted (same tool delivery identifier, or same signature and timestamp) is acknowledged but creates no second event and does not extend a deploy window.
- **Mixed signals**: a request that carries markers of more than one format is handled as the first format in the recognition order that the source accepts, and must pass that format's authentication; it is never moved to a format with weaker authentication.
- **Reserved labels**: labels in a delivery whose names start with `change_` are ignored; over-long or excessive labels, messages, links and deployment identifiers cause the delivery to be refused rather than truncated silently.
- **Deploy never finishes**: the silence ends on its own when the window runs out; repeated `deploy.started` events cannot keep one deployment's window open beyond the cumulative limit.
- **Finish without start**: a `deploy.finished` or `deploy.failed` with no open window records the event and does nothing else; it can never end a silence that was not created by the same source for the same deployment in the same organization.
- **Target organization removed, or removed from Also post to, while deliveries are waiting**: nothing is written to that organization; other organizations are unaffected.
- **Alerting unavailable in a target organization**: the event is still recorded; the failure to open the window is visible to source managers.
- **More than 20 commits in one event**: the first 20 are enriched, the rest are listed without enrichment.
- **Enrichment host answers slowly, redirects elsewhere or returns a very large answer**: the request is abandoned after 10 seconds, redirects to a different host are not followed, and over-long answers are cut off; the event is shown without enrichment.
- **Restore when the name is taken**: restoring a deleted source whose name is now used by another source asks for a new name.
- **Rotation while the previous secret is still valid**: a second rotation ends the validity of the oldest secret; at most two secrets are valid at any time.
- **Linked dashboard the user cannot edit**: linking is refused for that dashboard or folder.
- **Publicly shared dashboards and anonymous viewers**: change events are not shown on publicly shared dashboards.

## Requirements *(mandatory)*

### Functional Requirements

#### Sources

- **FR-001**: A change source MUST belong to exactly one organization and have: a name unique in that organization, a type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards and folders, a signing secret, the delivery formats it accepts, an optional enrichment token with the repository hosts it may be used for, deploy-window settings, an Also post to list and an enabled flag.
- **FR-002**: Users with source management permission MUST be able to create, edit, disable, enable, delete and restore sources in the UI and through the HTTP API; server admins MUST be able to provision sources from files for any organization. The API MUST be complete enough for infrastructure-as-code tooling to manage sources.
- **FR-003**: On creation Grafana MUST generate the source identifier and signing secret and show the ingest address, the secret and tool-specific setup instructions with copy buttons.
- **FR-004**: The signing secret, the secret part of the Argo CD ingest address and the enrichment token MUST be stored encrypted, MUST be shown only at creation or rotation to a user with source management permission, and MUST NOT be returned afterwards by any listing, read, export, event, log line, audit record or error message.
- **FR-005**: Rotating the signing secret MUST keep the previous secret valid for 24 hours by default and MUST offer immediate revocation of the previous secret. The secret part of the Argo CD ingest address MUST be rotatable in the same way.
- **FR-006**: The number of sources per organization MUST be limited by an instance setting (default 100, 0 for unlimited).
- **FR-007**: Linking a dashboard or folder to a source MUST only switch on the Changes annotation there; it MUST require that the acting user can edit that dashboard or folder, and MUST NOT change where events are stored or who can read them.
- **FR-008**: **Send test event** MUST require source management permission, MUST travel the same ingest path as a real delivery and MUST produce an event marked as a test that never opens a deploy window.

#### Receiving deliveries

- **FR-009**: Each source MUST have an ingest address that needs no Grafana user, session or token; the delivery itself is authenticated per format (FR-012).
- **FR-010**: Grafana MUST recognise a delivery's format from the request in this order, considering only formats the source accepts: GitHub event header; GitLab event header; Argo CD (delivery to the source's Argo CD ingest address); otherwise Generic. The appearance of a request (sender name, body shape) MUST NOT by itself select a format with weaker authentication than the source's other formats.
- **FR-011**: A new source MUST accept only the format matching its type; managers MUST be able to enable additional formats so one source can receive deliveries from more than one tool.
- **FR-012**: Every delivery MUST be authenticated before anything is stored, queued, enriched or acted on:
  - GitHub: the tool's native body signature, computed with the source's signing secret.
  - GitLab: the tool's native secret token, equal to the source's signing secret.
  - Generic: a signature over a timestamp and the body, computed with the signing secret; the timestamp MUST be within 5 minutes of the current time.
  - Argo CD: because the tool cannot compute a signature, the credential is the source's dedicated Argo CD ingest address, which MUST contain an unguessable secret part that is distinct from the source identifier and is treated as a secret under FR-004.
  - Secrets MUST be compared in a way that does not reveal partial matches.
- **FR-013**: A delivery that fails authentication MUST be refused with an answer that does not say which part was wrong, and MUST leave no event, no deploy-window change and no outgoing request.
- **FR-014**: An authenticated delivery of a recognised format whose event type is not mapped MUST be acknowledged as accepted and dropped.
- **FR-015**: An accepted delivery MUST be acknowledged quickly with an event identifier and processed afterwards; processing MUST re-check, at the time of writing, that the source is still active and that each target organization is still on the source's list.
- **FR-016**: Deliveries MUST be rate limited per source (instance setting, default 600 per minute) and limited in body size (default 1 MB); requests for unknown sources MUST also be rate limited. Limits MUST apply before authentication work is done.
- **FR-017**: A repeated delivery (same tool delivery identifier, or same signature and timestamp, as one already accepted) MUST be acknowledged but MUST NOT create a second event or change a deploy window.
- **FR-018**: A disabled source and a source in Recently deleted MUST refuse all deliveries with a "gone" answer, and deliveries already accepted but not yet written MUST be discarded.
- **FR-019**: When the feature toggle is off, ingest addresses, the source API, the timeline API and all Change Events UI MUST be unavailable.

#### Events and labels

- **FR-020**: Every event MUST have: a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), a time, a message, an optional deployment identifier, labels, links, commit references, the source it came from and the raw delivery body.
- **FR-021**: The supported tool events MUST be mapped as follows: GitHub deployment, deployment status, push to the default branch and release; GitLab deployment, push to the default branch and release; Argo CD sync running, sync succeeded, sync failed and deployed; Generic as sent. The deployment identifier comes from the tool's deployment identifier (for Argo CD, application name plus synced revision; for Generic, as sent).
- **FR-022**: An event's labels MUST be the source's default labels overlaid with the delivery's labels, the delivery's value winning on a shared key. Delivery labels whose names begin with `change_` MUST be ignored. Label names and values, message, links, commit references and deployment identifier MUST be validated against documented size and character limits.
- **FR-023**: An event with no `service` label MUST be treated as applying to every service.
- **FR-024**: Events MUST be stored as organization-wide change markers (not tied to one dashboard) so one event can show on every dashboard for that service, and MUST follow the instance's existing annotation retention.
- **FR-025**: Change events MUST be created only by the ingest path. Users MUST NOT be able to create them or alter their content through ordinary annotation editing, and an ordinary annotation MUST NOT be presented as a change event on any Change Events surface. Users with source management permission MAY delete individual events from their own organization.
- **FR-026**: The raw delivery MUST contain the request body only (no headers or credentials) and MUST be readable only by users who can read the source's settings in the source's owning organization. It MUST NOT be returned to other readers by the timeline, the annotation listing, Explore or any other route.

#### Reading changes

- **FR-027**: Change markers MUST be available on dashboards through a built-in Changes annotation that filters by the dashboard's `service` variable and is on by default for new dashboards that have such a variable. Anyone who can edit a dashboard MUST be able to add or remove it.
- **FR-028**: A Changes drawer MUST be available next to the time picker on every dashboard and in Explore, showing a timeline filtered by the current service and environment, with a free-text filter.
- **FR-029**: The alert rule detail page MUST show a "Changes in the last 6h" panel for the rule's `service` label.
- **FR-030**: Changes MUST be searchable in Explore through the annotations query using the `change` tag.
- **FR-031**: A timeline API MUST return an organization's events filtered by service, environment, kind, time range and free text.
- **FR-032**: Reading change events by any route MUST require the existing permission to read annotations in that organization, and MUST return only that organization's events. Change events MUST NOT appear on publicly shared dashboards.
- **FR-033**: The event detail MUST show message, author, commit and pull or merge request details, labels, source name and time received. **View raw delivery** MUST be offered only to users who can read the source's settings; **Copy as curl** only to users who can manage the source. The copied command MUST contain the delivery body and the source's ordinary ingest address with placeholders for the credential, and MUST NOT contain a secret, a secret-bearing address or a valid signature.
- **FR-034**: All text that originates in a delivery or in enrichment MUST be displayed as plain text; links MUST be limited to `http` and `https` addresses.

#### Enrichment

- **FR-035**: For each commit reference in an event (at most 20), Grafana MUST try to fetch the commit title, author and diff size, and the number and title of the associated pull or merge request, from the repository provider.
- **FR-036**: Grafana MUST contact a repository host for enrichment only if that host is on the source's list of allowed repository hosts. `github.com` and `gitlab.com` are allowed by default for sources of the matching type; managers add their own GitHub Enterprise Server or self-managed GitLab hosts, each with its provider and, where needed, an explicit choice to allow unencrypted connections or a non-standard port. One source MAY list several hosts.
- **FR-037**: The host named in a delivery MUST never be contacted merely because the delivery names it, and the enrichment token MUST be sent only to hosts on the source's allowed list.
- **FR-038**: Enrichment MUST refuse to connect to loopback, link-local, cloud-metadata and private-network addresses unless the server admin has allowed that host in instance configuration; this check MUST apply to the address actually connected to. Redirects to a different host MUST NOT be followed.
- **FR-039**: Each enrichment request MUST time out after 10 seconds and MUST have a bounded response size.
- **FR-040**: When enrichment fails, the event MUST record a short failure category visible to all readers; the provider's own error text (at most 2 KB) MUST be visible only to users who can read the source's settings.
- **FR-041**: Enrichment results MAY be reused for 24 hours, but a result obtained with one source's token MUST NOT be served to another source.
- **FR-042**: The server admin MUST be able to turn enrichment off for the whole instance.

#### Quiet during deploys

- **FR-043**: Quiet during deploys MUST be a per-source setting, off by default, with a window length defaulting to 15 minutes and limited to 2 hours.
- **FR-044**: When it is on, a `deploy.started` event that has both a `service` label and a deployment identifier MUST create a silence in the alerting of each organization the event is written to (subject to FR-052), ending after the window. The matchers MUST be exact-match on the event's labels, excluding `change_*` labels. A silence with no matchers or without a `service` matcher MUST never be created.
- **FR-045**: A `deploy.finished` or `deploy.failed` event from the same source with the same deployment identifier MUST end the silence in that organization immediately. Events from one source MUST NOT affect windows opened by another source.
- **FR-046**: A further `deploy.started` for a deployment with an open window MUST extend it to the current time plus the window length, but no deployment's window may stay open longer than 8 hours in total.
- **FR-047**: Silences created this way MUST appear on the Silences page with the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and MUST be manageable by anyone who can already manage silences in that organization.
- **FR-048**: Disabling or deleting a source, turning Quiet during deploys off, or removing an organization from Also post to MUST end the affected open deploy windows.

#### Also post to (multi-organization)

- **FR-049**: A source MAY list additional organizations under Also post to. Every event from the source MUST be written into each listed organization with the same labels.
- **FR-050**: The organization picker MUST list only organizations in which the current user may manage change sources.
- **FR-051**: Adding an organization to Also post to, by any route used by a signed-in user or token, MUST be authorised on the server: the caller MUST hold source management permission in that organization. Membership alone is not enough. Unknown or unauthorised organizations MUST cause the request to be rejected as a whole.
- **FR-052**: Deploy windows MUST open in an additional organization only if the user who enabled Quiet during deploys for that organization (or added the organization while it was on) could manage silences there at that time.
- **FR-053**: Administrators of a target organization MUST be able to see every source that posts into their organization (name, owning organization, whether it opens deploy windows) and to stop it posting there, without gaining access to the source's settings or secrets.
- **FR-054**: Sources belong to their organization, not to the person who configured them. Fan-out MUST keep working when that person loses access or leaves. Later edits by users without rights in a target organization MAY keep or remove that organization but MUST NOT add organizations or newly enable deploy windows there.
- **FR-055**: The background identity that writes events and silences MUST act only in the organizations a source is authorised to post to, and only to write change events and manage that source's own deploy windows.

#### Lifecycle

- **FR-056**: Deleting a source MUST move it to Recently deleted for a period set by the instance (default 30 days), after which the source and its secrets are removed permanently.
- **FR-057**: Restoring a source MUST bring back its secret, settings and the events recorded before deletion, and MUST require source management permission.

#### Permissions

- **FR-058**: There MUST be two permissions, both granted to Org Admins by default: reading sources (list, settings, ingest address, incoming sources) and managing sources (create, edit, rotate, disable, delete, restore, send test event). Neither permits reading a stored secret (FR-004).
- **FR-059**: Two fixed roles, a reader and a writer, MUST exist so source management can be granted to non-admins.
- **FR-060**: Provisioned sources MUST be read-only in the UI and API.

#### Configuration and observability

- **FR-061**: The feature MUST sit behind the `changeEvents` feature toggle, off by default for public preview.
- **FR-062**: Instance settings MUST cover: deliveries per minute per source, maximum body size, sources per organization, days in Recently deleted, enrichment on/off and additional enrichment hosts allowed on private networks.
- **FR-063**: Operational metrics MUST report deliveries by format and result, processing lag, enrichment requests by provider and outcome, and open deploy windows, using only bounded label values (no source identifiers).
- **FR-064**: The server log MUST have one line per delivery with source identifier, format and result, and MUST NOT contain secrets, secret-bearing addresses or delivery bodies.
- **FR-065**: Where auditing is available, source creation, update (including changes to Also post to, accepted formats, allowed hosts and Quiet during deploys), disable, delete, restore and secret rotation MUST be recorded with the acting user.
- **FR-066**: Existing annotations and the existing annotations API MUST keep working unchanged.

### Key Entities

- **Change source**: a named connection between one or more CI/CD tools and one organization. Holds type, accepted formats, default labels, linked dashboards and folders, signing secret (current and, for up to 24 hours, previous), Argo CD address secret, enrichment token and allowed repository hosts, Quiet during deploys setting and window, Also post to list, state (active, disabled, deleted) and who created and last changed it.
- **Delivery**: one request sent by a tool to a source's ingest address; has a format, a credential and a body. Accepted, refused or dropped.
- **Change event**: the normalised record of one change: kind, time, message, deployment identifier, labels, links, commit references, enrichment result, originating source and format, and the raw delivery body. One copy exists per organization it was written to.
- **Enrichment result**: commit title, author, additions, deletions, pull or merge request number and title, or a failure category and provider message.
- **Deploy window**: the link between a source, an organization and a deployment identifier on one side and a silence on the other, with the time it was first opened and the time it ends.
- **Incoming source**: the view a target organization has of another organization's source that posts into it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a CI/CD tool and see its first change event in under 10 minutes, without writing a script and without placing a Grafana user token in the tool.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms and are visible on dashboards within 5 seconds, at 50 deliveries per second on one instance.
- **SC-003**: 100% of deliveries with a missing, wrong or expired credential, and 100% of deliveries to disabled or deleted sources, result in no event, no silence and no outgoing request.
- **SC-004**: After a source is disabled, zero events or silences are written by it from the next delivery on.
- **SC-005**: No outgoing enrichment request is ever made to a host that is not on a source's allowed list, and an enrichment token is never sent to such a host.
- **SC-006**: No event or silence is ever written into an organization unless someone with source management permission in that organization (or a server admin through provisioning) added it.
- **SC-007**: A user without permission to read a source's settings can obtain no secret, no secret-bearing address and no raw delivery through any Change Events surface.
- **SC-008**: With Quiet during deploys on, alerts matching a deploying service produce no notifications between deploy start and deploy end, and resume within 1 minute of the deploy finishing or failing.
- **SC-009**: A commit deployed to ten environments through one source is fetched from the repository provider once.
- **SC-010**: At general availability, 25% of active instances have at least one source, support tickets tagged deploy-markers fall by 50%, and the Changes drawer is opened in at least 30% of tracked incidents.

## Assumptions

### Decisions on the PRD's open questions

- GitHub `workflow_run` events are not mapped for public preview; deployment status, deployment, push and release are. Teams without GitHub Deployments use the Generic format.
- Changes on the Explore graph are behind a toggle that is off by default; the Changes drawer is always available in Explore.
- Attaching changes to Grafana IRM incidents is out of scope (post-GA).
- No Bitbucket format; Bitbucket users use the Generic format.
- The 2-hour maximum window is fixed and not configurable per instance.

### Places where this specification deliberately differs from the PRD

Nobody was available to confirm these, so each was decided in favour of the safer reading. They should be reviewed with the product manager, engineering lead and alerting liaison before planning is final.

1. **Deleted sources refuse deliveries (PRD FR-23 said they are still accepted).** FR-23 contradicts Goal 5 ("disabling or deleting a source stops it from writing anything … the documented response if a webhook secret leaks"). The goal wins: a deleted source refuses deliveries, and restoring it brings back everything recorded before deletion. Tools that support redelivery can fill the gap after a restore. User story 7's "no gap" is therefore not guaranteed.
2. **Argo CD keeps "the address is the credential", but the address carries its own secret (PRD §9.2 used the plain source identifier).** The source identifier appears in every event's tags and in log lines, so every Viewer would otherwise hold a working credential. The Argo CD address therefore includes a separate unguessable part that is handled as a secret. No signature and no extra header are needed, so the design partners' constraint is kept.
3. **Formats are enabled per source and recognition cannot downgrade authentication (PRD FR-5 chose the format from the request alone).** As written, any request claiming to be Argo CD (by sender name or by a top-level `app` object) would have skipped signature checks on every source, including GitHub and GitLab ones. Multi-tool sources (PRD FR-4) are still supported by enabling more than one format.
4. **Also post to requires source management permission in each target organization, checked on the server (PRD FR-19 said organizations the user is a member of).** Membership includes Viewers; the PRD rule would let a Viewer of an organization write events and silences into it. Target organization admins can also see and stop incoming sources. Fan-out still survives staff changes (PRD FR-20).
5. **Enrichment contacts only hosts listed on the source (PRD §9.3 derived the host from the delivery).** Deriving the host, scheme and port from delivery content would let anyone who can send a delivery make Grafana call arbitrary internal addresses and would send the source's enrichment token to a host of the sender's choosing. One source can still cover several self-managed instances, including plain-HTTP and non-standard-port ones, by listing them. Private-network hosts additionally need the server admin's allowance.
6. **The provider's error text is limited to source readers and failures are shown to everyone only as a category (PRD §9.3 showed the first 2 KB of the response to all readers).**
7. **Stored secrets are never shown again after creation or rotation (PRD §10 let the read permission see the secret).** This matches "returns the new secret once" in PRD §9.4.
8. **View raw delivery and Copy as curl are limited to people who can read or manage the source, and the copied command carries no working credential (PRD FR-11 offered both in the event detail for everyone and described the command as ready to run).** Raw tool payloads can contain personal data and private repository details, and for GitLab and Argo CD a ready-to-run command would contain the credential itself.
9. **Enrichment reuse is per source (PRD §7.4 cached per host, repository and commit).** A shared cache would show private commit details fetched with one source's token to another source or organization.
10. **Additional safeguards on Quiet during deploys**: a window needs a `service` label and a deployment identifier, one deployment's window cannot exceed 8 hours in total, and windows end when their source is disabled or deleted. Without these, one delivery could silence every alert in an organization, and repeated deliveries could keep a silence open indefinitely.
11. **Rotation offers immediate revocation of the previous secret** in addition to the 24-hour overlap, for use after a leak.
12. **Change events cannot be created or edited through ordinary annotation editing, and are not shown on publicly shared dashboards.**

### Other assumptions

- A holder of a source's signing secret can record events and, where Quiet during deploys is on, silence alerts for any service name in the organizations that source posts to. This is inherent in letting one source serve many services (PRD FR-8); source managers should enable Quiet during deploys only on sources whose secret holders they trust to that extent.
- Commit and pull request titles and authors obtained with a source's enrichment token are visible to everyone who can read annotations in each organization the source posts to. Providing a token is the manager's consent to that.
- The default maximum delivery body size is 1 MB.
- The infrastructure-as-code provider (Terraform) lives outside this repository; this feature delivers the API it needs, and the provider itself is delivered separately.
- Auditing applies to editions that include audit logging.
- Product analytics (sources per organization by type, share of dashboards with the Changes annotation, drawer opens) are collected through the existing usage-reporting mechanisms and contain no source identifiers, labels or delivery content.
- Events are stored using the existing annotation storage and follow its retention; alerting silences use the existing per-organization alerting.
- Out of scope: triggering or approving deployments, change-risk scoring and incident correlation, writing back to the CI/CD tools, and replacing the annotations API.
- Target releases: public preview in Grafana 13.6 with the toggle off by default; general availability in Grafana 14.0 with the toggle on by default.
- A migration guide for teams replacing hand-built CI annotation steps is written by Docs and is not part of this specification's deliverables.
