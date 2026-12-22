# Feature Specification: Change Events — Deploy and Change Markers from CI/CD Tools

**Feature Branch**: `001-change-events`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Change Events — point your CI/CD tool (GitHub, GitLab, Argo CD or any CI) at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from; Grafana can also keep alerts quiet while a deploy is in progress. Feature toggle `changeEvents`; public preview in Grafana 13.6, GA in 14.0."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see its changes arrive (Priority: P1)

Dana, a platform engineer and Org Admin, opens **Administration → Change events → New source**, picks a type (GitHub, GitLab, Argo CD or Generic), names the source, sets default labels such as `env=prod` and `team=payments`, and saves. Grafana shows a unique ingest URL and the signing credential, with copy buttons and setup instructions for that tool. Dana pastes them into the tool's webhook settings. The next deployment, push to the default branch, release or sync from that tool is recorded in Grafana as a change event within seconds. **Send test event** lets Dana confirm the connection without waiting for a real deploy.

**Why this priority**: Nothing else in the feature works without events arriving. On its own this replaces the hand-written CI scripts and long-lived Grafana tokens teams use today.

**Independent Test**: Create a source of each type, configure a tool (or replay a recorded delivery) to send to the ingest URL with the right credential, and check that one change event per supported delivery is recorded with the right kind, message, labels, commit reference and links.

**Acceptance Scenarios**:

1. **Given** the `changeEvents` feature is enabled and Dana has permission to manage change sources, **When** Dana creates a GitHub source named "payments-ci" with default labels `env=prod, team=payments`, **Then** Grafana shows the ingest URL and the signing secret with copy buttons and GitHub-specific setup instructions.
2. **Given** the "payments-ci" source exists, **When** GitHub sends a correctly signed `deployment` delivery, **Then** the delivery is acknowledged as accepted and a `deploy.started` change event with the source's default labels, the commit SHA and the repository URL is visible within 5 seconds.
3. **Given** a source exists, **When** Dana clicks **Send test event**, **Then** a sample delivery goes through the same acceptance path as a real delivery and the resulting event appears in the source's recent events.
4. **Given** a GitHub source, **When** GitHub sends an event type Grafana does not map (for example `star`) with a valid signature, **Then** the delivery is acknowledged as accepted and no change event is recorded.
5. **Given** a GitHub source, **When** a delivery arrives with a missing or wrong signature, **Then** it is rejected as unauthorized and nothing is recorded.
6. **Given** a Generic source, **When** a delivery is signed with a timestamp more than 5 minutes old, **Then** it is rejected as unauthorized.
7. **Given** a delivery sets `service=payments-api` and the source's default labels set `env=prod, team=payments`, **When** the event is recorded, **Then** its labels are `service=payments-api, env=prod, team=payments`.

---

### User Story 2 - See changes on dashboards, in the Changes drawer and in Explore (Priority: P1)

Luis, a service owner and Editor, adds the built-in **Changes** annotation to the payments dashboard. Every change whose `service` label matches the dashboard's `$service` variable shows up as a marker in the visible time range. Mei, an on-call Viewer, hovers a marker during an incident and sees "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". She opens the **Changes drawer** next to the time picker for a filterable timeline of what changed, and opens an event for its full detail.

**Why this priority**: Showing changes where people already look is the reason the feature exists. Together with Story 1 it is the minimum valuable product.

**Independent Test**: With change events already recorded (by Story 1 or seeded), open a dashboard with a `service` variable as a Viewer and check that markers, the drawer timeline, the event detail and the Explore annotation search show the expected events and nothing from other services.

**Acceptance Scenarios**:

1. **Given** change events exist for `service=payments-api` and `service=checkout`, **When** Luis adds the Changes annotation to a dashboard whose `$service` is `payments-api`, **Then** only the `payments-api` events, plus events with no `service` label from sources that cover the dashboard's org, appear as markers.
2. **Given** a new dashboard is created with a `service` variable, **When** it is first opened, **Then** the Changes annotation is already enabled.
3. **Given** a dashboard is in a folder linked to a source, **When** the dashboard is opened, **Then** the Changes annotation is enabled for it automatically, and events are still stored once per org rather than per dashboard.
4. **Given** Mei is a Viewer who can read annotations in the org, **When** she opens the Changes drawer on a dashboard, **Then** she sees a timeline of changes for the dashboard's service and env variables in the selected time range, with a free-text filter.
5. **Given** an enriched event, **When** Mei hovers its marker, **Then** she sees the release or message, the PR title and number, the diff size and the author.
6. **Given** an event, **When** Mei opens its detail, **Then** she sees the message, author, commit and PR enrichment, labels, source name and received time. She does **not** see the raw delivery, the ingest URL or the **Copy as curl** action, because she cannot manage change sources.
7. **Given** a user in Explore, **When** they run an Annotations query filtered by the `change` tag, **Then** change events are returned and can be filtered further by kind, service and env tags.
8. **Given** an alert rule with a `service` label, **When** a user opens the rule's detail page, **Then** a "Changes in the last 6h" panel lists change events for that service.

---

### User Story 3 - Commit and PR context on every marker (Priority: P2)

Kestrel Games runs GitHub Enterprise Server; Halvorsen Shipping runs three self-managed GitLab instances. When an event refers to a commit, Grafana looks up the commit title, author, diff size and the associated PR or merge request on the provider, and shows them on the event. Dana can give the source a read-only enrichment token for private repositories and lists the provider hosts the source may contact, so one source can cover several instances of the same provider.

**Why this priority**: This is what turns a line on a graph into an answer, but events still have value without it.

**Independent Test**: Record an event with a commit reference on an allowed provider host (public, and private with a token) and check that title, author, PR number and title and diff size are attached. Record events pointing at hosts that are not allowed, and at failing hosts, and check that no request is made to disallowed hosts and that failures are reported on the event.

**Acceptance Scenarios**:

1. **Given** a GitHub source with no token, **When** an event refers to a commit in a public `github.com` repository, **Then** the event shows the commit title, author, diff stat and associated PR number and title.
2. **Given** a GitLab source whose allowed enrichment hosts are three self-managed GitLab instances (one on plain HTTP on a non-standard port), **When** events refer to commits on each instance, **Then** each is enriched from the instance named in the event's repository URL, keeping its scheme, host and port.
3. **Given** a source with an enrichment token, **When** an event refers to a repository on a host that is not in the source's allowed enrichment hosts, **Then** Grafana makes no request to that host, does not send the token anywhere, and the event shows that enrichment was skipped because the host is not allowed.
4. **Given** an allowed provider answers with an error (for example, the token lacks scope), **When** enrichment runs, **Then** the event detail shows the provider's status and up to the first 2 KB of its error message, and the event itself is still recorded.
5. **Given** the same commit is deployed by the same source to ten environments, **When** the ten events are enriched, **Then** the provider is asked about that commit once within 24 hours.
6. **Given** two sources in different orgs refer to the same commit of a private repository, and only one source has a token that can read it, **When** both events are enriched, **Then** the source without access does not get the private commit details.
7. **Given** an event with more than 20 commit references, **When** it is enriched, **Then** only the first 20 are looked up and the event shows that the rest were skipped.

---

### User Story 4 - Quiet during deploys (Priority: P2)

Brightwater Health runs canary rollouts with Argo CD. Dana turns on **Quiet during deploys** for the production source. When a deploy starts, Grafana silences the alerts for the service being deployed, for the source's window (default 15 minutes). The silence ends as soon as the deploy finishes or fails. Repeated "deploy started" signals for the same deployment, which Argo CD sends on every sync wave, extend the window instead of stacking silences.

**Why this priority**: High value for teams who opt in, but off by default and not needed for markers to be useful.

**Independent Test**: With the option on, send a `deploy.started` event with a deployment ID and a `service` label, then a `deploy.finished` with the same ID, and check that a correctly scoped silence is created, extended and expired, visible on the Silences page with the right comment.

**Acceptance Scenarios**:

1. **Given** a source with Quiet during deploys on and a 15-minute window, **When** a `deploy.started` event with `deployment_id=payments-api-2.14.3-prod` and labels `service=payments-api, env=prod` is recorded, **Then** a silence matching exactly `service=payments-api` and `env=prod` (and any other non-internal labels on the event) is created in the org's Grafana Alertmanager, ending 15 minutes later.
2. **Given** that open window, **When** another `deploy.started` with the same deployment ID arrives, **Then** the existing silence is extended to now + 15 minutes and no second silence is created.
3. **Given** that open window, **When** a `deploy.finished` or `deploy.failed` with the same deployment ID arrives, **Then** the silence expires immediately.
4. **Given** a window that has been extended repeatedly, **When** extending it again would make it last longer than 6 hours from when it opened, **Then** it is not extended beyond the 6-hour limit and expires then.
5. **Given** Quiet during deploys is on, **When** a `deploy.started` event has no `service` label, **Then** no silence is created and the event detail says why. A deploy marker is still recorded.
6. **Given** a silence created this way, **When** a user opens the Silences page, **Then** it shows the comment "Created by change source *payments-ci* for deployment *payments-api-2.14.3-prod*" and a link to the event.
7. **Given** Quiet during deploys is off (the default), **When** any deploy event arrives, **Then** no silence is created.
8. **Given** a user tries to set a window longer than 2 hours or shorter than 1 minute, **When** they save, **Then** the form rejects the value with an explanation.

---

### User Story 5 - Turn a source off instantly, delete and restore it (Priority: P2)

If a webhook secret leaks, the documented response is to disable or delete the source. From the next delivery on, nothing from that source is written into Grafana. Dana can also rotate the signing secret without dropping deliveries, and restore a source deleted by mistake from **Recently deleted** for 30 days.

**Why this priority**: This is the security control for the feature and the main operational lifecycle.

**Independent Test**: Disable, delete, restore and rotate a source while sending deliveries, and check which ones are accepted and which secrets are honoured.

**Acceptance Scenarios**:

1. **Given** an active source, **When** Dana disables it, **Then** every later delivery to its ingest URL is answered as "gone" and nothing is recorded, no silence is created and no enrichment request is made.
2. **Given** an active source, **When** Dana deletes it, **Then** it moves to Recently deleted, every later delivery to its ingest URL is answered as "gone" and nothing is recorded.
3. **Given** a source in Recently deleted, **When** Dana restores it within 30 days, **Then** the source, its secret, its settings and its existing events come back, and deliveries are accepted again.
4. **Given** a source deleted more than 30 days ago, **When** the retention period ends, **Then** the source and its secrets are purged permanently. Events already recorded stay subject to normal annotation retention.
5. **Given** Dana rotates the signing secret, **When** deliveries signed with either the previous or the new secret arrive within 24 hours, **Then** both are accepted. After 24 hours, deliveries signed with the previous secret are rejected.
6. **Given** a secret has leaked, **When** Dana rotates it and chooses **Revoke previous secret immediately**, **Then** deliveries signed with the previous secret are rejected straight away.
7. **Given** a source has open deploy windows, **When** it is disabled or deleted, **Then** its open silences are expired.

---

### User Story 6 - One source, several tools (Priority: P3)

Halvorsen and Brightwater use GitHub Actions to build and Argo CD to roll out the same service. Dana points both tools at the same source so the service has one set of labels and one set of linked dashboards, whichever tool shipped it.

**Why this priority**: Important for design partners, but each tool can be connected through its own source until it ships.

**Independent Test**: Allow two formats on one source, send correctly authenticated deliveries in each format, and check that both are recorded under that source. Send a delivery in a format the source does not allow and check that it is rejected.

**Acceptance Scenarios**:

1. **Given** a source that allows the GitHub and Argo CD formats, **When** a signed GitHub delivery and an authenticated Argo CD notification arrive, **Then** both are recorded with the source's default labels and attributed to the source, each with its own format.
2. **Given** a source that allows only the GitHub format, **When** a delivery arrives that looks like Argo CD or Generic, **Then** it is rejected and nothing is recorded, even if it carries no signature.
3. **Given** a delivery, **When** Grafana works out its format, **Then** it checks in this order: GitHub event header, GitLab event header, Argo CD notification user agent or a top-level `app` object, and Generic otherwise. The format only selects how the delivery is parsed and which of the source's allowed credentials must be present. It never lowers the authentication the source requires.
4. **Given** an Argo CD source, **When** Dana follows the setup instructions, **Then** they show how to send the source's token as a header referenced from the Argo CD notifications secret store, so no Grafana secret is committed to Git.

---

### User Story 7 - Feed several orgs from one source (Priority: P3)

Northwind's platform team ships to fourteen business units, each in its own Grafana org. Dana configures one source to **Also post to** the fourteen BU orgs, so each BU sees platform deploys on its own dashboards. Each BU org's admins decide whether to accept the feed and can stop it at any time.

**Why this priority**: Specific to multi-org deployments; single-org customers get full value without it.

**Independent Test**: Configure a source in org A to also post to orgs B and C, accept the link in B only, send a delivery, and check that events (and deploy windows, if enabled) appear in A and B but not C. Revoke the link in B and check that later deliveries no longer reach B.

**Acceptance Scenarios**:

1. **Given** Dana manages sources in org A and also has permission to manage change sources in orgs B and C, **When** she adds B and C under Also post to, **Then** the org picker offers only orgs where she has that permission, and B and C each get a pending inbound request.
2. **Given** an API request adds an org under Also post to where the requesting user cannot manage change sources, **When** it is submitted, **Then** it is refused and nothing changes.
3. **Given** an Org Admin of B accepts the inbound request, **When** a delivery arrives for the source, **Then** the event is recorded in A and B with the same labels. If Quiet during deploys is on and B has allowed inbound silences, a deploy window opens in B as well.
4. **Given** C has not accepted, **When** a delivery arrives, **Then** nothing is written into C.
5. **Given** B accepted earlier, **When** an Org Admin of B revokes the link, **Then** later deliveries write nothing into B and the source's open silences in B are expired.
6. **Given** the person who set up the fan-out leaves the company or loses access to org A, **When** deliveries keep arriving, **Then** fan-out to accepted orgs keeps working, because sources and links belong to orgs, not people.
7. **Given** an event fanned out to org B, **When** a user in B opens its detail, **Then** they see the normalised event and enrichment but not the raw delivery or the source's ingest URL.

---

### User Story 8 - Troubleshoot a delivery (Priority: P3)

When an event does not show up as expected, Dana opens it and uses **View raw delivery** to see the exact body Grafana received, pretty-printed, and **Copy as curl** to get a command that re-sends it to the ingest URL.

**Why this priority**: In the private beta this resolved most "why didn't my event show up / show the wrong labels" questions, but it is a support aid, not core flow.

**Independent Test**: As a user who can read change sources in the source's org, open an event, view its raw delivery, copy the curl command, add the credential and run it, and check that an equivalent event is recorded. As a Viewer, check that neither action is offered.

**Acceptance Scenarios**:

1. **Given** Dana can read change sources in the source's org, **When** she clicks **View raw delivery**, **Then** she sees the exact JSON body received, pretty-printed and shown as inert text.
2. **Given** Dana clicks **Copy as curl**, **Then** the copied command targets the source's ingest URL, includes the delivery body and the format headers, and puts a placeholder where the signature or token goes. It never contains the signing secret or a valid signature.
3. **Given** a user without permission to read change sources in the source's org, **When** they open an event, **Then** neither action is shown, and requesting the raw delivery directly is refused.

---

### User Story 9 - Manage sources as code (Priority: P3)

Sam, a server admin, provisions change sources for every org from files. Teams that use Terraform manage sources with the Grafana Terraform provider through the change sources API.

**Why this priority**: Needed for GA and for large instances, but the UI covers preview users.

**Independent Test**: Put a provisioning file declaring sources in two orgs, start Grafana and check that the sources exist with the declared settings and cannot be changed from the UI. Repeat create, update, rotate, delete and restore through the API.

**Acceptance Scenarios**:

1. **Given** a provisioning file declares a source for org 3, **When** Grafana starts, **Then** the source exists in org 3 with the declared settings and is marked as provisioned and read-only in the UI.
2. **Given** a provisioning file sets Also post to, **When** it is loaded, **Then** the target orgs are treated as already accepted, because file access implies server-admin authority.
3. **Given** a user with permission to manage sources, **When** they create, update, rotate, delete or restore a source through the API, **Then** the result is the same as in the UI and the action is audited with the acting user.

---

### Edge Cases

- **Format spoofing**: A delivery that claims to be Argo CD or Generic for a GitHub-only source is rejected. Format detection never skips authentication.
- **Leaked ingest URL**: Every allowed format requires a credential (signature, token or header), so a leaked URL alone cannot write events. This also covers URLs that show up in proxy or tool logs.
- **Replays**: A Generic delivery with the same signature as one already accepted in the last 5 minutes is acknowledged but not recorded again. GitHub and GitLab redeliveries with the same delivery ID are recorded once.
- **Label overrides**: A delivery may override default labels unless the source marks a label as locked. A delivery that tries to change a locked label (for example `team=payments`) keeps the source's value, and the event detail notes the ignored override.
- **Broad silences**: A deploy event without a `service` label never creates a silence. Silence matchers never include Grafana's internal `change_*` labels.
- **Never-ending deploy**: Extensions cannot keep a deploy window open for more than 6 hours from when it was first opened.
- **Finish before start**: A `deploy.finished` or `deploy.failed` with no open window is recorded as a marker and does nothing else.
- **Same deployment in several orgs**: Deploy windows are tracked separately per (org, source, deployment ID). Finishing the deployment closes the window in every org it was opened in.
- **Silence removed by hand**: If a user expires a change-source silence, a later `deploy.started` for the same deployment opens a new silence instead of failing.
- **Malicious content**: Messages, labels, link titles and raw bodies are shown as text. Links whose address is not `http` or `https` are dropped from the event.
- **Oversized deliveries**: Deliveries larger than 1 MB are rejected as too large. Events keep at most 20 commit references and 20 links.
- **Rate limit**: Deliveries above the source's per-minute limit (default 600) are rejected with a retry-later answer. Other sources are not affected.
- **Source limit**: Creating a source past the org's limit (default 100) is refused with a clear message.
- **Enrichment host safety**: Requests to an allowed enrichment host that resolves to a loopback, link-local or cloud-metadata address are blocked unless the server admin allows internal hosts. Redirects to another host are not followed, and the token is never sent to a host that is not on the source's list.
- **Enrichment disabled**: When the server disables enrichment, events are recorded without enrichment and the detail says enrichment is turned off.
- **Unknown Generic kind**: A Generic delivery with a kind outside the supported list is recorded as `custom`. One with no message gets a message generated from its kind and labels.
- **Feature disabled**: When the `changeEvents` feature is off, the ingest URL and the change sources management pages are not available. Existing events remain as ordinary annotations.
- **Target org deleted**: If an org in Also post to is deleted, it is dropped from the list and fan-out to the other orgs continues.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: A change source MUST belong to exactly one org and have: a name unique within the org, a type (GitHub, GitLab, Argo CD, Generic), the delivery formats it accepts (by default, only the format of its type), default labels with optional per-label lock, optional linked dashboards and folders, a signing secret, an optional enrichment token, allowed enrichment hosts, Quiet during deploys settings, an Also post to list and a state (active, disabled, deleted).
- **FR-002**: Users with permission MUST be able to create, edit, disable, enable, delete, restore and rotate the secret of sources in the UI and through the change sources API. Server admins MUST be able to provision sources for any org from files, and the Terraform provider MUST be able to manage sources through the API.
- **FR-003**: Grafana MUST generate each source's identifier and signing secret. The identifier MUST be unguessable and MUST NOT be the only credential for any delivery format.
- **FR-004**: Rotating the signing secret MUST keep the previous secret valid for 24 hours, unless the user chooses to revoke it immediately. The new secret MUST be shown only once, at rotation.
- **FR-005**: Signing secrets and enrichment tokens MUST be stored encrypted and MUST never be returned in list or read responses after they are first shown. Users with permission to manage sources see the ingest URL and a masked secret.
- **FR-006**: The number of sources per org MUST be limited by a server setting (default 100, 0 = unlimited).

**Ingest and authentication**

- **FR-007**: Each source MUST have one ingest URL that accepts deliveries without a Grafana login, session or API key.
- **FR-008**: Grafana MUST recognise the delivery format in this order: a GitHub event header means GitHub; a GitLab event header means GitLab; an Argo CD notifications user agent or a top-level `app` object means Argo CD; anything else is Generic. A delivery whose recognised format is not in the source's accepted formats MUST be rejected.
- **FR-009**: Every accepted format MUST be authenticated with the source's signing secret: GitHub by an HMAC-SHA256 body signature, GitLab by a token header equal to the secret, Generic by a timestamped HMAC-SHA256 signature whose timestamp is within 5 minutes, and Argo CD by a token header equal to the secret (Argo CD can send static headers taken from its notifications secret store, so the secret never goes into Git). Credential comparisons MUST take constant time.
- **FR-010**: During the 24 hours after a rotation, the current and the previous secret MUST both be accepted.
- **FR-011**: Accepted deliveries MUST be acknowledged quickly as accepted, with the event ID, before enrichment and deploy-window processing finish.
- **FR-012**: Deliveries of an unsupported event type in a recognised format MUST be authenticated and then acknowledged as accepted without recording anything, so tools do not disable the webhook.
- **FR-013**: Deliveries to a disabled or deleted source MUST be answered as "gone" and MUST NOT record events, create or extend silences, or trigger enrichment.
- **FR-014**: Deliveries MUST be limited per source by a server setting (default 600 per minute). Deliveries over 1 MB MUST be rejected.
- **FR-015**: Grafana MUST NOT record a Generic delivery twice when its signature repeats within the 5-minute window, or a GitHub or GitLab delivery twice when its delivery ID repeats.

**Events and labels**

- **FR-016**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment ID, labels, links, commit references, the source and format it came from, and the raw delivery.
- **FR-017**: Grafana MUST map the following to events: GitHub `deployment`, `deployment_status`, `push` to the default branch and `release`; GitLab deployment, push to the default branch and release hooks; Argo CD notifications `on-sync-running`, `on-sync-succeeded`, `on-sync-failed` and `on-deployed`; Generic deliveries as sent. Deployment IDs come from the provider's deployment ID, or for Argo CD from the application name plus sync revision. Repository URLs and commit SHAs come from the matching fields of each format.
- **FR-018**: An event's labels MUST be the source's default labels overlaid with the delivery's labels, with the delivery's value winning, except for labels the source has locked. Delivery labels MUST NOT use the reserved `change_` prefix.
- **FR-019**: An event with no `service` label MUST apply to every service the source covers: it shows on any dashboard whose Changes annotation is enabled in the orgs the event was written to.
- **FR-020**: Events MUST be stored as org-wide annotations (not tied to one dashboard), tagged so they can be found by `change`, kind, service, env and source. Existing annotation retention, read permissions and APIs MUST apply to them.
- **FR-021**: Links in an event MUST be limited to `http` and `https` addresses, and all event text MUST be shown as text, never interpreted as markup.

**Reading changes**

- **FR-022**: The built-in **Changes** annotation MUST show change events whose `service` matches the dashboard's `$service` variable, plus events with no `service` label. It MUST be enabled by default for new dashboards that have a `service` variable and for dashboards in linked dashboards or folders.
- **FR-023**: The **Changes drawer** MUST be available next to the time picker on every dashboard and in Explore, listing changes for the current time range filtered by the dashboard's service and env variables, with a free-text filter.
- **FR-024**: The alert rule detail page MUST show a "Changes in the last 6h" panel for the rule's `service` label.
- **FR-025**: Change events MUST be searchable in Explore through the Annotations query type using the `change` tag.
- **FR-026**: The event detail MUST show message, author, commit and PR enrichment (or the enrichment error), labels, source name, format and received time.
- **FR-027**: **View raw delivery** and **Copy as curl** MUST be available only to users who can read change sources in the source's owning org. The curl command MUST NOT contain the signing secret or a valid signature. Raw deliveries MUST NOT be copied into Also post to orgs.
- **FR-028**: A change events timeline MUST be available through the API with filters for service, env, kind, time range and free text, using the existing annotation read permission.

**Enrichment**

- **FR-029**: For each commit reference (up to 20 per event), Grafana MUST look up the commit title, author and diff stat and the associated PR or merge request number and title from the provider.
- **FR-030**: Each source MUST have a list of allowed enrichment hosts, `github.com` or `gitlab.com` by default depending on type, editable by users who can manage the source. Grafana MUST only contact hosts on that list, keeping the scheme, host and port from the event's repository URL (GitHub Enterprise and self-managed GitLab API paths are derived from it). The enrichment token MUST be sent only to hosts on the list.
- **FR-031**: Enrichment MUST NOT reach loopback, link-local or cloud-metadata addresses, or private addresses unless the server admin allows internal enrichment hosts. It MUST NOT follow redirects to another host, and each request MUST time out after 10 seconds.
- **FR-032**: Generic and Argo CD sources MUST try GitLab and then GitHub conventions against an allowed host. GitHub and GitLab sources MUST use their own provider.
- **FR-033**: When a provider answers with an error, the event MUST record the status and up to the first 2 KB of the response body as the enrichment error. The event itself MUST still be recorded.
- **FR-034**: Enrichment results MUST be cached for 24 hours per source, provider host, repository and commit SHA, so a result fetched with one source's token is never served to another source.
- **FR-035**: Enrichment MUST be switchable off for the whole instance by a server setting.

**Quiet during deploys**

- **FR-036**: Quiet during deploys MUST be off by default and set per source, with a window of at least 1 minute and at most 2 hours (default 15 minutes).
- **FR-037**: When it is on, a `deploy.started` event that has a deployment ID and a `service` label MUST create a silence in the Grafana Alertmanager of every org the event is written to whose org allows inbound silences. The silence matches all the event's labels exactly, except Grafana's internal `change_*` labels.
- **FR-038**: A `deploy.started` for a deployment ID that already has an open window MUST extend that window to now + window, but never to more than 6 hours after it was first opened.
- **FR-039**: A `deploy.finished` or `deploy.failed` with the same deployment ID MUST expire the silence immediately in every org where it was opened.
- **FR-040**: These silences MUST carry the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and MUST be attributed to the change events service identity.
- **FR-041**: Disabling or deleting a source, or revoking an Also post to link, MUST expire its open silences in the affected orgs.

**Also post to (multi-org)**

- **FR-042**: A source MAY list additional orgs under Also post to. Users MUST only be able to add an org where they can manage change sources, both in the UI picker and through the API.
- **FR-043**: Nothing MUST be written into a listed org until an Org Admin of that org (or a user with change sources write permission there) accepts the inbound link. Accepting MUST separately say whether inbound deploy windows (silences) are allowed. The target org MUST be able to see and revoke inbound links at any time.
- **FR-044**: Once a link is accepted, every event from the source MUST be written into that org with the same labels, and deploy windows MUST open there if allowed (FR-037).
- **FR-045**: Sources and accepted links MUST belong to orgs, not users, and MUST keep working when the person who created them leaves.
- **FR-046**: Background work (recording events, enrichment, silences) MUST run as a dedicated change events service identity whose write access is limited to the source's own org and its accepted Also post to orgs.

**Permissions**

- **FR-047**: Reading sources (settings, ingest URL, masked secret, raw deliveries) MUST require `changesources:read`. Creating, editing, rotating, disabling, deleting, restoring and changing Also post to MUST require `changesources:write`. Both MUST be granted to Org Admins by default and MUST be available through new fixed roles `fixed:changesources:reader` and `fixed:changesources:writer`.
- **FR-048**: Reading change events MUST use the existing annotation read permission. Adding the Changes annotation to a dashboard MUST use the existing dashboard edit permission.

**Lifecycle**

- **FR-049**: Deleting a source MUST move it to **Recently deleted** for a server-configurable period (default 30 days). Restoring brings back the source, its secret, its settings and its links. Recorded events are never deleted by deleting the source.
- **FR-050**: Sources past their retention period MUST be purged with their secrets.

**Operations**

- **FR-051**: Grafana MUST expose metrics for deliveries by format and result, worker lag, enrichment requests by provider and status, and open deploy windows, with no per-source labels.
- **FR-052**: Grafana MUST log one info line per delivery with source identifier, format and result, and MUST never log secrets, tokens, signatures or delivery bodies.
- **FR-053**: Source create, update, delete, restore, rotation, and Also post to accept and revoke MUST be audited with the acting user.
- **FR-054**: The whole feature MUST sit behind the `changeEvents` feature toggle, off by default for the public preview.

### Key Entities

- **Change source**: An org-owned configuration that receives deliveries from one or more CI/CD tools. It has a name, type, accepted formats, default labels (with optional locks), linked dashboards and folders, signing secret (and previous secret during rotation), enrichment token and allowed enrichment hosts, Quiet during deploys settings, Also post to list, state, deletion time and audit fields.
- **Also post to link**: A relationship between a source and another org. It has a state (pending, accepted, revoked), whether inbound silences are allowed, and who requested, accepted or revoked it and when.
- **Delivery**: One request from a CI/CD tool to an ingest URL. It has its recognised format, authentication result, outcome and raw body.
- **Change event**: The normalised record of a change. It has a kind, time, message, deployment ID, labels, links, commit references, enrichment result or error, source and format, and raw delivery (kept only in the source's own org). It is stored once per target org as an org-wide annotation.
- **Deploy window**: An open quiet period for (org, source, deployment ID). It has the related silence, when it opened and when it ends.
- **Enrichment result**: Commit and PR details (title, author, PR number and title, additions, deletions) or an error, cached per source, host, repository and commit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Org Admin can connect a GitHub, GitLab, Argo CD or Generic tool and see the first change event arrive in under 5 minutes, with no CI scripts and no Grafana API tokens in CI.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms, and events show on dashboards within 5 seconds of delivery at 50 deliveries per second per instance.
- **SC-003**: 100% of deliveries without a valid credential for the source's accepted formats, or sent to a disabled or deleted source, record nothing. Security tests verify this for every format.
- **SC-004**: A Viewer sees the change markers for the dashboard's service in the selected time range without any extra permission grants.
- **SC-005**: At least 90% of events that refer to a commit on an allowed host show commit and PR details, or a readable enrichment error.
- **SC-006**: With Quiet during deploys on, no alert matching the deployed service's labels pages during the deploy, and matching alerts can page again within 1 minute of the deploy finishing or failing.
- **SC-007**: One source can feed 14 accepting orgs, and every accepting org sees each event. No org that has not accepted, or has revoked, receives anything.
- **SC-008**: GA adoption: 25% of active instances have at least one source; `deploy-markers` support tickets drop by 50%; the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

Decisions made where the PRD was open, ambiguous or in conflict with its own goals (nobody was available to answer questions):

- **Argo CD authentication (PRD §9.2 changed)**: The PRD made the ingest URL the only credential for Argo CD deliveries. Because the format is worked out from the request itself, that would let anyone who knows any source's URL skip signature checks by sending an Argo CD-shaped body. URLs also leak through tool configuration and logs. Decision: every format requires a credential. Argo CD sends the source secret as a static header, referenced from the Argo CD notifications secret store (a Kubernetes Secret, not Git). This meets the partners' "no secret in Git" requirement. Sources also only accept the formats they allow (FR-008).
- **Deliveries to deleted sources (PRD FR-23 changed)**: The PRD both kept accepting deliveries for deleted sources and promised that deleting a source stops all writes immediately (Goal 5, the documented response to a leaked secret). Decision: deleted sources reject deliveries like disabled ones. Restoring brings back all history recorded before the delete. A gap during the deleted period is accepted.
- **Also post to (PRD FR-19/FR-20 changed)**: Being a member of an org does not mean having permission to write into it, and links that outlive their creator must not let one org write annotations or silence alerts in another without that org agreeing. Decision: the user needs change sources write permission in each target org, and the target org has to accept the link (and separately allow silences). It can revoke at any time. Provisioned links are pre-accepted.
- **Raw delivery and Copy as curl (PRD FR-11 narrowed)**: Raw bodies can contain sensitive tool data, and the ingest URL is part of the source's configuration. Decision: both actions are restricted to `changesources:read` in the source's own org, the curl command uses a credential placeholder, and raw bodies are not copied into other orgs.
- **Enrichment hosts (PRD §9.3 narrowed)**: Working out the API host from a repository URL sent in a delivery would let delivery content point Grafana (and the source's enrichment token) at any host, including internal services. Decision: each source has an explicit allowed hosts list, defaulting to the public provider. Halvorsen covers three GitLab instances by listing three hosts on one source. Internal addresses are blocked unless the server admin allows them.
- **Enrichment cache scope (PRD §7.4 narrowed)**: The cache is kept per source, so private repository details fetched with one source's token never reach another source or org. The "fetch once for ten environments" goal still holds within a source.
- **Silence scope**: Silences need a `service` label so a delivery cannot silence a whole environment. Sources can lock default labels so a delivery cannot retarget silences to another team's service.
- **Maximum window extension**: Repeated `deploy.started` signals extend a window to at most 6 hours after it opened. This covers canary rollouts without allowing a never-ending silence. The 2-hour single-window maximum stays fixed for now (PRD open question 5).
- **Secret visibility**: Secrets are shown once at create and rotate, and masked afterwards, instead of being readable with `changesources:read`. Rotation offers immediate revocation for leaked secrets.
- **Replay protection**: Repeated Generic signatures within the 5-minute window, and repeated GitHub and GitLab delivery IDs, are recorded only once.
- **Delivery size**: Delivery bodies are limited to 1 MB, and events to 20 commit references and 20 links.
- **Open questions deferred**: GitHub `workflow_run` mapping, a Bitbucket format, showing changes on the Explore graph by default, and IRM auto-attach are out of scope for this specification. Changes are reachable in Explore through the Annotations query and the Changes drawer.
- **Non-goals** (from the PRD): deployment orchestration, change-risk scoring and correlation, replacing the annotations API, and bidirectional integrations.
- **Dependencies**: The existing annotations store and its retention, the multi-org Grafana Alertmanager silences, the secrets encryption service, the standard outgoing HTTP client and its proxy settings, the access control system (fixed roles), file provisioning, and enterprise auditing for the audit trail.
- **Server settings**: max deliveries per minute per source (600), max sources per org (100), deleted retention days (30), enrichment enabled (true), and allowing internal enrichment hosts (false).
