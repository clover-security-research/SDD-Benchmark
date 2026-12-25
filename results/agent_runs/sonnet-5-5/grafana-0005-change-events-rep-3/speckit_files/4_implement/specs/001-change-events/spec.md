# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point a CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Feature toggle: `changeEvents`.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1)

Dana, a platform engineer (Org Admin), creates a change source of type GitHub, GitLab, Argo CD or Generic, copies its ingest URL and signing secret into the tool's webhook settings, presses "Send test event", and sees the test event arrive. From then on every supported delivery from that tool becomes a change event in Grafana within seconds, without any CI script or long-lived Grafana token in CI.

**Why this priority**: Nothing else works without sources and ingestion. This is the MVP: setup in one form and one URL.

**Independent Test**: Create a source, send a correctly authenticated delivery, and confirm a change event with the right kind, message, time and labels (source default labels overlaid by delivery labels) is stored and returns an acceptance response containing an event ID.

**Acceptance Scenarios**:

1. **Given** an Org Admin on the Change events page, **When** they create a source with a name, type, default labels and optional linked dashboards/folders and enrichment token, **Then** Grafana shows the ingest URL and the signing secret (with copy buttons and tool-specific instructions) and the secret is displayed in full only at that moment.
2. **Given** an active source, **When** the admin presses "Send test event", **Then** a sample delivery passes through the real ingest path and appears as an event.
3. **Given** a GitHub source, **When** a correctly signed `deployment`, `deployment_status`, default-branch `push` or `release` delivery arrives, **Then** it is accepted and recorded as a change event with the deployment identifier taken from the delivery.
4. **Given** a delivery of a recognised format but an unsupported event type (for example GitHub `star`), **When** it arrives and authenticates, **Then** it is acknowledged as accepted and dropped without creating an event.
5. **Given** a delivery with a missing or wrong credential, **When** it arrives, **Then** it is rejected, nothing is recorded, and no event, silence or outbound request results.
6. **Given** source default labels `env=prod,team=payments` and a delivery label `env=staging`, **When** the event is created, **Then** its labels are `env=staging,team=payments`.

---

### User Story 2 - See changes on dashboards, in the drawer, in Explore and on alert rules (Priority: P1)

Luis adds the built-in **Changes** annotation to his dashboard and sees every change whose `service` label matches the dashboard's service variable. Mei (Viewer) hovers a marker during an incident and sees the service, version, PR title and number, diff size and who deployed. She opens the Changes drawer (dashboards and Explore) to view a timeline filtered by the dashboard's service and env, with free-text search. The alert rule detail page shows "Changes in the last 6h" for the rule's service.

**Why this priority**: This is the user-visible value ("what changed?"). It is co-equal with ingestion for an MVP.

**Independent Test**: With a few stored events for different services, open a dashboard with a service variable and verify only matching events render, hover shows context, and the drawer/Explore/alert page list the same events within their filters.

**Acceptance Scenarios**:

1. **Given** events for services `payments-api` and `checkout`, **When** a dashboard with `$service=payments-api` has the Changes annotation, **Then** only `payments-api` events (plus events with no `service` label from sources covering that service) appear in the selected time range.
2. **Given** an enriched event, **When** a Viewer hovers its marker, **Then** they see message, PR title and number, diff size and author without leaving Grafana.
3. **Given** the Changes drawer, **When** the user types a free-text filter, **Then** the timeline narrows to matching events; selecting one opens the event detail with message, author, commit/PR enrichment, labels, source name and received time.
4. **Given** the Explore Annotations query type with the `change` tag, **When** run, **Then** change events are returned.
5. **Given** an alert rule with a `service` label, **When** its detail page opens, **Then** a panel lists changes for that service in the last 6 hours.
6. **Given** a new dashboard that has a `service` variable, **When** it is created, **Then** the Changes annotation is enabled by default; existing dashboards are not altered.
7. **Given** a user who can read annotations today, **When** they view changes, **Then** no extra permission is needed; a user who cannot read annotations sees no changes.

---

### User Story 3 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for a source. When a `deploy.started` event arrives, alerts for the service being deployed are silenced for the source's window (default 15 min, max 2 h) and the silence ends as soon as a matching finished/failed event arrives. Repeated starts for the same deployment extend the window (canary rollouts, repeated Argo CD sync waves). The silence is visible on the Silences page with a comment naming the source and deployment and linking to the event.

**Why this priority**: High-value differentiator and a top support theme, but depends on ingestion and is opt-in.

**Independent Test**: Enable the setting, send `deploy.started`, `deploy.started` again, then `deploy.finished` with the same deployment ID, and verify a single silence is created, extended, then ended immediately.

**Acceptance Scenarios**:

1. **Given** the setting is off (the default), **When** `deploy.started` arrives, **Then** no silence is created.
2. **Given** the setting is on and the event has a `service` label, **When** `deploy.started` arrives, **Then** a silence exists in each target org matching exactly the event's non-internal labels, for the configured window.
3. **Given** an open window, **When** `deploy.finished` or `deploy.failed` with the same deployment ID arrives, **Then** the silence ends immediately and alerts resume.
4. **Given** an open window, **When** `deploy.started` with the same deployment ID arrives again, **Then** the same silence is extended to now + window rather than a second one being created.
5. **Given** a window, **When** viewed on the Silences page, **Then** its comment reads "Created by change source *name* for deployment *id*" and links to the event.
6. **Given** a `deploy.started` event with no `service` label, **When** processed, **Then** no silence is created, so that a delivery can never silence all alerts.

---

### User Story 4 - Rich context through commit and PR enrichment (Priority: P2)

For each commit reference in an event, Grafana looks up the commit title, author, diff size and the associated PR/MR number and title from the code host, so markers show "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". Self-managed GitHub Enterprise Server and GitLab instances are supported by one source.

**Why this priority**: Goal 3 ("context, not just a line"); events are useful without it, hence P2.

**Independent Test**: Deliver an event with a commit reference to a stubbed code host and verify enrichment fields appear; deliver the same commit again within 24 hours and verify no second lookup; make the host fail and verify a safe error is recorded.

**Acceptance Scenarios**:

1. **Given** an event with a commit on github.com or gitlab.com, **When** processed, **Then** enrichment is fetched using the public API (with the source's enrichment token if set; public repositories work without one).
2. **Given** the same commit delivered to ten environments, **When** processed, **Then** the code host is contacted once per commit per 24 hours.
3. **Given** the code host answers with an error, **When** processed, **Then** the event is still stored, shows that enrichment failed with the HTTP status and a short, safe reason, and does not expose raw upstream response content.
4. **Given** an event with more than 20 commits, **When** processed, **Then** only the first 20 are enriched; requests time out after 10 seconds each.
5. **Given** a repository URL in a delivery that points to a host not approved for the source, **When** processed, **Then** no request is made and no token is sent to that host (see FR-024).
6. **Given** enrichment is disabled at instance level, **When** events arrive, **Then** events are stored without enrichment and no outbound requests are made.

---

### User Story 5 - One source for many tools (Priority: P2)

Dana points both GitHub Actions and Argo CD at one source, because "payments" is one service whichever tool shipped it. Both land with one set of labels and linked dashboards. Argo CD cannot sign deliveries, so its deliveries are authenticated by the unguessable ingest credential rather than a signature, and no Grafana secret needs to be stored in Argo CD's configuration.

**Why this priority**: Real design-partner requirement (Halvorsen, Brightwater), and the Argo CD authentication model is a core trust decision.

**Independent Test**: Send a signed GitHub delivery and an Argo CD delivery to the same source; both are recorded. Send a delivery that claims to be Argo CD to a source that does not accept Argo CD deliveries; it is rejected.

**Acceptance Scenarios**:

1. **Given** a delivery, **When** format is determined, **Then** the order is: GitHub header, GitLab header, Argo CD (user agent starting with `argocd-notifications` or a top-level `app` object in the body), else Generic.
2. **Given** a source that has not enabled Argo CD deliveries, **When** a delivery arrives that is recognised as Argo CD, **Then** it is rejected, so a caller cannot choose a weaker authentication path by claiming a format.
3. **Given** a source that accepts Argo CD deliveries, **When** an Argo CD delivery arrives with the correct ingest credential, **Then** it is accepted without any signature.
4. **Given** a GitHub delivery with a bad signature, **When** it arrives at a source that also accepts Argo CD, **Then** it is rejected and is not re-interpreted as another format.

---

### User Story 6 - Fan one source out to many orgs (Priority: P2)

Dana at Northwind sets one source to "Also post to" the fourteen business-unit orgs so each BU sees platform deploys on its own dashboards (and, if enabled, gets quiet windows in its own Alertmanager). The configuration belongs to the source's org and keeps working when its creator leaves.

**Why this priority**: Key enterprise ask but not needed for single-org MVP.

**Independent Test**: Configure a source with two extra orgs, send a delivery, verify one event per org with identical labels and (with quiet mode) one window per org.

**Acceptance Scenarios**:

1. **Given** a source with "Also post to" orgs, **When** a delivery arrives, **Then** an event is written into the source's org and each listed org with the same labels, and deploy windows open in each when enabled.
2. **Given** a user editing the source, **When** they add a target org, **Then** the picker offers only orgs where they hold sufficient rights to manage change sources and write annotations and silences; adding an org they lack those rights in is refused.
3. **Given** the creator of a source has left the company or lost access, **When** deliveries arrive, **Then** fan-out continues unchanged.
4. **Given** a target org that has been deleted, **When** a delivery arrives, **Then** the other orgs still receive the event.
5. **Given** a user without access to a target org, **When** they list the source, **Then** they see only a count or an opaque reference for orgs they are not a member of, never names or details of those orgs.

---

### User Story 7 - Lifecycle: rotate, disable, delete, restore (Priority: P2)

Dana can rotate the signing secret (previous secret stays valid 24 hours so tools can be updated, with an option to revoke it immediately), disable a source (instantly stops all writing, the documented response to a leaked secret), delete it (30 days in "Recently deleted") and restore it with its settings and history.

**Why this priority**: Goal 5 and the incident response story; required before GA but not for a first demo.

**Independent Test**: Disable a source with an open deploy window; the next delivery is refused with `410 Gone` and the open silence is ended. Delete and restore; history and settings are back.

**Acceptance Scenarios**:

1. **Given** a rotation, **When** within 24 hours a delivery signed by either secret arrives, **Then** it is accepted; after 24 hours, or after the admin revokes the previous secret, only the new one is accepted.
2. **Given** a disabled source, **When** any delivery arrives, **Then** the response is `410 Gone` and nothing is written, no enrichment requests are made and no silences are created.
3. **Given** a source is disabled or deleted while deploy windows are open, **When** the change takes effect, **Then** the silences created by that source end immediately.
4. **Given** a deleted source, **When** a delivery arrives, **Then** it is refused like a disabled one and nothing is written (see Assumptions); the previously recorded history remains and is visible again on restore.
5. **Given** a source in Recently deleted, **When** an admin restores it, **Then** it returns as active with its secret, settings and earlier events; after the retention period (default 30 days) it is permanently purged along with its secrets.
6. **Given** the rotate action, **When** it completes, **Then** the new secret is shown once and never retrievable afterwards.

---

### User Story 8 - Troubleshoot an event (Priority: P3)

Anyone managing sources can open an event and use **View raw delivery** (the exact JSON body Grafana received, pretty-printed) and **Copy as curl** (a command that re-sends the delivery to the source's ingest URL) to work out why an event did not appear or has the wrong labels.

**Why this priority**: Resolved ~70% of prototype feedback, but is a refinement over the core flow.

**Independent Test**: Open an event as a source manager and as a Viewer; only the manager sees the two tools, and the copied command contains no live secret.

**Acceptance Scenarios**:

1. **Given** a user with source-read permission, **When** they open an event, **Then** they can see the raw body, pretty-printed.
2. **Given** a user with only annotation-read permission, **When** they open an event or query the timeline, **Then** the raw delivery is neither displayed nor returned, and neither is the ingest URL.
3. **Given** Copy as curl, **When** used, **Then** the command targets the ingest URL, uses a placeholder for the signature or secret (never the real secret), and for Argo CD events, where the URL itself is the credential, is available only to users who can read the source.

---

### User Story 9 - Provision and automate sources (Priority: P3)

Sam (server admin) enables the feature, sets instance limits and provisions sources from files for any org. Sources are also manageable by API and by the Terraform provider.

**Why this priority**: Operational scale; needed for GA, not for first value.

**Independent Test**: Place a provisioning file, start Grafana, verify the source exists in the named org and cannot be edited in the UI; manage the same source via API.

**Acceptance Scenarios**:

1. **Given** a provisioning file, **When** Grafana starts, **Then** the declared sources exist in the named orgs.
2. **Given** the per-org source limit is reached, **When** another source is created, **Then** creation is refused with a clear message (0 means unlimited).
3. **Given** the feature toggle is off, **When** any change-event route is called, **Then** the feature is unavailable and nothing is ingested.

---

### Edge Cases

- Delivery body is malformed, empty, oversized or not JSON: rejected with a client error and no side effects; there is a maximum body size.
- Generic delivery with timestamp older/newer than 5 minutes: rejected.
- Delivery of a known-good signed body replayed within the allowed window: accepted but duplicates for the same deployment and kind do not open additional silences.
- Delivery contains labels whose names begin with the reserved internal prefix `change_`: they are discarded, so deliveries cannot forge Grafana's internal labels or tags.
- Labels with unusual characters or very long values/too many labels: validated and limited.
- Event has no `service` label: shows on every dashboard whose Changes annotation covers the source, but never creates a silence.
- `deploy.finished` arrives without a prior start, or after the window already expired: no error, no side effect on alerting.
- Two sources use the same `deployment_id`: windows are tracked per source and org, so one source can never end another's silence.
- Source name collision in an org: rejected.
- Rate limit exceeded: excess deliveries receive a rate-limit response; deliveries that fail authentication do not consume a source's quota, so an outsider who knows a source URL cannot starve legitimate tools.
- Unknown source UID: indistinguishable from a bad credential in timing and body wherever feasible, and the failures are rate limited per client.
- Code host unreachable, slow, or returning redirects: event still stored; redirects are not followed to unapproved hosts.
- Worker backlog or restart: queued deliveries are not lost; event time reflects the delivery, not processing time.
- Linked dashboards/folders later deleted: references are ignored without error.
- Hand-built annotations remain untouched; users cannot create or edit annotations using reserved `change_`-prefixed tags or the `change` marker through the annotations API.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: A change source MUST belong to exactly one org and have: name (unique per org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards/folders, signing secret, optional enrichment token, quiet-during-deploys setting and window length, an "Also post to" list of orgs, an approved-enrichment-hosts list (FR-024), an option to accept Argo CD deliveries (FR-009), and a state (active, disabled, deleted).
- **FR-002**: Sources MUST be creatable, editable, disableable, deletable and restorable through the UI and the HTTP API, and declaratively through file provisioning (server admin, any org); the API MUST be sufficient for an external Terraform provider.
- **FR-003**: Signing secrets and enrichment tokens MUST be stored encrypted, shown in full only at creation/rotation, and never returned afterwards by any API, log, audit entry or error.
- **FR-004**: Rotating the secret MUST keep the previous secret valid for 24 hours and MUST offer immediate revocation of the previous secret.
- **FR-005**: The number of sources per org MUST be limited by an instance setting (default 100, 0 = unlimited).

**Ingest and authentication**

- **FR-006**: There MUST be one public ingest endpoint per source that carries no Grafana user credentials; each delivery is authenticated by the mechanism of its format and returns acceptance with an event ID once queued.
- **FR-007**: Format MUST be recognised from the request in the order given in User Story 5; an unsupported event type of a recognised format MUST be acknowledged and dropped.
- **FR-008**: GitHub deliveries MUST be authenticated by HMAC-SHA256 signature of the body; GitLab by shared token equal to the secret; Generic by a timestamped HMAC signature with a 5-minute tolerance. Comparisons MUST NOT leak the secret through timing. Either current or (within its validity) previous secret is accepted.
- **FR-009**: Argo CD deliveries, which cannot be signed, MUST be authenticated by the ingest URL itself. The credential embedded in the URL MUST be unguessable and unenumerable (not merely a short identifier), and a source MUST accept Argo CD deliveries only when it is an Argo CD source or an admin has explicitly enabled this on it. A recognised-format claim MUST never allow a weaker authentication path than the one the source is configured for.
- **FR-010**: Ingest MUST enforce a per-source delivery rate limit (default 600/min, instance-configurable), a maximum body size, and a separate per-client limit on failed authentications.
- **FR-011**: A disabled source or a source in Recently deleted MUST respond `410 Gone` and write nothing, make no outbound requests and create no silences.

**Events and labels**

- **FR-012**: Every event MUST have kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment identifier, labels, links, commit references and the raw delivery body.
- **FR-013**: Event labels MUST be the source's default labels overlaid by delivery labels (delivery wins on conflict). Delivery labels using the reserved `change_` prefix MUST be dropped.
- **FR-014**: An event without a `service` label MUST apply to every service the source covers for display purposes.
- **FR-015**: GitHub (`deployment`, `deployment_status`, default-branch `push`, `release`), GitLab (Deployment, default-branch Push, Release hooks), Argo CD (`on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed`) and Generic deliveries MUST be mapped to events with the deployment identifier, repository URL and commit SHA taken from the fields listed in the PRD; GitHub `workflow_run` and a Bitbucket format are out of scope.
- **FR-016**: Events MUST be stored so that one event is visible on every dashboard that cares about its service (organization-level), is retained under the same retention as other annotations, is searchable by `change`, kind, service, env and source, and each fan-out target org receives its own copy.
- **FR-017**: Processing MUST be asynchronous so that acceptance is returned quickly, with no loss of queued deliveries across restarts. Each fan-out org's write MUST succeed or fail independently of the others.

**Reading**

- **FR-018**: Changes MUST be visible via the Changes annotation query on dashboards (matching the dashboard's service variable), the Changes drawer on dashboards and Explore (filtered by service and env variables with a free-text filter), the alert rule detail page (last 6 hours for the rule's service), Explore's Annotations query type with the `change` tag, and a timeline API with filters service, env, kind, from, to and free-text query.
- **FR-019**: Reading changes MUST use the existing annotation read permission scoped to the org; no new reader role is required.
- **FR-020**: The timeline API and event detail MUST return the normalised event and enrichment to annotation readers, but MUST NOT return the raw delivery, ingest URL or any credential to anyone lacking source-read permission.
- **FR-021**: Source managers MUST have **View raw delivery** and **Copy as curl**. The generated command MUST use placeholders instead of real secrets.
- **FR-022**: Event detail MUST show message, author, commit/PR enrichment, labels, source name and received time.
- **FR-023**: Users MUST NOT be able to create or edit annotations that carry the reserved change marker or `change_`-prefixed tags via the annotations API, so change events cannot be spoofed by users.

**Enrichment**

- **FR-024**: Enrichment MUST contact only approved hosts: github.com and gitlab.com by default, plus self-managed GitHub Enterprise Server / GitLab hosts (scheme, host and port) explicitly listed on the source or approved by the server admin. Repository URLs in deliveries MUST NOT by themselves cause requests to arbitrary hosts, including private/internal addresses not on the approved list, and redirects to unapproved hosts MUST NOT be followed. This lets one source cover several instances (Halvorsen's three GitLab instances) without enabling request forgery.
- **FR-025**: The enrichment token MUST be sent only to the host it is configured for among approved hosts, never to a host merely named in a delivery. Provider is selected by source type; Generic and Argo CD sources try GitLab and then GitHub, each only on approved hosts.
- **FR-026**: Enrichment MUST fetch commit title, author, diff stat and the associated PR/MR number and title; time out after 10 seconds per request; handle at most 20 commits per event; and cache results for 24 hours per (host, repository, commit).
- **FR-027**: On a non-success response from the code host, the event MUST record the HTTP status and a short, fixed-vocabulary reason (for example insufficient token scope, not found, rate limited, unreachable). Raw upstream response content MUST NOT be stored or displayed.
- **FR-028**: Enrichment failure MUST never prevent the event from being stored, and enrichment MUST be switchable off instance-wide.

**Quiet during deploys**

- **FR-029**: When enabled on a source (off by default), `deploy.started` MUST create one silence per target org covering exactly the event's labels (excluding internal `change_` labels) as exact-match matchers, for the source's window (default 15 min, max 2 hours). No silence MUST be created if the event lacks a `service` label.
- **FR-030**: `deploy.finished` or `deploy.failed` with the same source and deployment identifier MUST end that silence immediately in each org.
- **FR-031**: A repeated `deploy.started` for an open deployment MUST extend the existing silence to now + window, up to an absolute maximum total duration per deployment (12 hours) after which it is not extended further.
- **FR-032**: Silences MUST be shown on the Silences page with the comment "Created by change source *name* for deployment *id*" and a link to the event.
- **FR-033**: Disabling or deleting a source, or turning off quiet mode, MUST end its open silences immediately.

**Multi-org**

- **FR-034**: A source MAY list additional target orgs. Adding an org MUST require that the acting user holds source-management rights in the source's org and rights to write annotations and silences in the target org; removing an org needs no such check. The source stays owned by its org, not by its creator.
- **FR-035**: Processing for target orgs MUST be performed by an internal system identity that is restricted to the orgs listed on the source and to creating events and deploy-window silences, nothing else.
- **FR-036**: Users MUST see only the orgs they are allowed to see in the org picker and in source listings.

**Lifecycle**

- **FR-037**: Deleting a source MUST move it to Recently deleted for a configurable number of days (default 30), after which it and its secrets are permanently purged; restore MUST return it as active with settings, secret and recorded history.
- **FR-038**: Disable/delete MUST take effect for the very next delivery.

**Permissions, rollout and operations**

- **FR-039**: Source read and write MUST be separate permissions, held by Org Admin by default, with two new fixed roles (reader, writer) assignable to others. Changes annotation can be added by anyone who can edit the dashboard.
- **FR-040**: The whole feature MUST sit behind the `changeEvents` toggle (off by default in the first release, on by default at GA).
- **FR-041**: Instance settings MUST exist for deliveries per minute per source, sources per org, deleted-source retention days and enrichment on/off.
- **FR-042**: Operators MUST get counters for deliveries (by format and result), enrichment requests (by provider and status), open deploy windows and a worker-lag gauge, using only bounded label values (no source identifiers); one log line per delivery with source, format and result; audit records for create, update, delete, restore, rotate and enable/disable, "Also post to" and approved-host changes, with the acting user; and product analytics for sources by type, dashboards using the Changes annotation and drawer opens.
- **FR-043**: Existing annotations and the existing annotations API MUST continue to behave unchanged.

### Key Entities

- **Change source**: org-owned configuration for receiving deliveries: name, type, default labels, linked dashboards/folders, secrets (current, previous with rotation time), enrichment token, approved enrichment hosts, Argo CD acceptance, quiet-mode settings, target orgs, state, deletion time, audit fields.
- **Change event**: a recorded change: kind, time, message, deployment identifier, labels, links, commits, enrichment result (or safe error), originating source and format, raw delivery (restricted visibility). One copy per target org.
- **Deploy window**: per (org, source, deployment) record tying a deployment to its alert silence and its end time.
- **Delivery**: one inbound request from a tool, with a recognised format and an outcome.
- **Enrichment result**: commit title, author, additions/deletions, PR number/title, or a safe error.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can create a source and see their first real or test change in Grafana in under 5 minutes, with no CI scripts and no Grafana token in CI.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms, and events become visible within 5 seconds at 50 deliveries per second on one instance.
- **SC-003**: Within 1 second of disabling or deleting a source, 100% of subsequent deliveries are refused and write nothing, and any silences it opened have ended.
- **SC-004**: 100% of deliveries with missing or invalid credentials are rejected with no event, silence or outbound request, including deliveries that claim a different format.
- **SC-005**: A viewer can identify the commit, author, PR title and diff size behind a marker from the marker alone in under 10 seconds.
- **SC-006**: With quiet mode on, alerts for the deployed service are silenced from deploy start and resume within 1 minute of the finished/failed event in 100% of tested sequences; a delivery can never silence alerts for services other than the labelled one.
- **SC-007**: One source fans out to 14 orgs with every org receiving the event within the same 5-second visibility target.
- **SC-008**: A source restored within retention shows 100% of its prior history and settings.
- **SC-009**: No credential, raw delivery or upstream error body is visible to users who only have annotation-read access (verified by test).
- **SC-010**: By GA, 25% of active instances have at least one source, support tickets tagged deploy-markers fall by 50%, and the drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

- Grafana's existing annotation, alerting-silence, secrets, outgoing-HTTP and permission capabilities are reused; the Terraform provider lives in a separate repository and only depends on the API delivered here.
- **Decision (PRD conflict: deleted sources)**: the PRD both says deleted sources stop writing instantly (Goal 5, the leaked-secret response) and that deliveries to deleted sources are still processed (to avoid timeline gaps). Security wins: deleted sources behave like disabled ones. "No gap" is interpreted as the history recorded before deletion being fully restored; deliveries arriving while deleted are not recorded.
- **Decision (Argo CD authentication)**: the URL-as-credential model is kept for design-partner reasons, hardened by an unguessable credential in the URL, explicit per-source opt-in, and restriction of Copy as curl/ingest URL to source managers.
- **Decision (raw delivery and curl)**: the PRD shows these to everyone who can open event detail; since they can expose credentials and arbitrary payload content, they are limited to users with source-read permission.
- **Decision (enrichment hosts)**: the PRD derives the API base from the repository URL in the delivery. Because deliveries are attacker-influenced, hosts must be approved; github.com and gitlab.com are approved by default, and the PRD's "one source for many self-managed instances" is met by listing hosts on the source.
- **Decision (enrichment errors)**: the 2 KB upstream body is replaced by a status and a short fixed reason.
- **Decision (fan-out authorization)**: the PRD's org picker lists orgs where the user is a member; this is tightened to orgs where the user has the needed rights, checked when added. Continuing fan-out after the creator leaves is preserved.
- **Decision (silence scope and duration)**: silences use exact matchers from non-internal labels, never apply without a `service` label, and have a 12-hour absolute cap on extension.
- **Decision (secret visibility)**: the PRD lists "secret" as readable by source readers but also "returns the new secret once"; the secret is shown only once at creation/rotation. Readers see the ingest URL.
- **Decision (open questions)**: GitHub `workflow_run` is not mapped (deployment_status only); Bitbucket is covered by Generic; changes on the Explore graph are off by default behind a user toggle; automatic IRM attachment is post-GA; the 2-hour window maximum is fixed, not per-instance configurable.
- Default values: 600 deliveries/min per source, 100 sources per org, 30-day deleted retention, 15-min window, 24-hour secret overlap and enrichment cache, 10-second enrichment timeout, 20 commits per event, 5-minute Generic timestamp tolerance.
- Out of scope: orchestrating deployments, change-risk scoring and incident correlation, replacing the annotations API, and writing back to code hosts.
- Provisioned sources are managed by file and are read-only in the UI.
