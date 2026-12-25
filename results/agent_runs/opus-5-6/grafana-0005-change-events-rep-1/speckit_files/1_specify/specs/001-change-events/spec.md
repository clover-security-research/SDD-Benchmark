# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI" (approved for build, design review 2026-12-03). In short: point a CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress.

> **Read first**: the PRD contradicts itself in one place and leaves several security-relevant gaps. Where this specification departs from the PRD, the change is listed under [Departures from the PRD](#departures-from-the-prd) with its reason. Those entries need product and engineering confirmation.

## User Scenarios & Testing *(mandatory)*

Personas: **Dana** (platform engineer, Org Admin), **Luis** (service owner, Editor), **Mei** (on-call engineer, Viewer), **Sam** (Grafana server admin).

### User Story 1 - Connect a CI/CD tool and see changes on a dashboard (Priority: P1)

Dana creates a source, copies its ingest URL and secret into the tool's webhook settings, and sends a test event. From then on, each deploy, push or release arrives in Grafana. Luis adds the built-in **Changes** annotation to a dashboard, and Mei sees markers for the service she is looking at.

**Why this priority**: This is the core value: one form and one URL replace hand-written scripts and long-lived tokens in CI. Every other story depends on it.

**Independent Test**: Create a GitHub source, send a correctly signed deployment delivery, and check that a marker appears for a Viewer on a dashboard whose `$service` matches.

**Acceptance Scenarios**:

1. **Given** Dana manages change sources, **When** she creates a source with a name, type and default labels, **Then** Grafana shows the ingest URL, a generated secret and setup instructions for that type.
2. **Given** a configured GitHub source, **When** a correctly signed deployment delivery arrives, **Then** it is acknowledged and its marker appears within seconds.
3. **Given** a dashboard with `$service` set to `payments-api`, **When** Mei opens it with the Changes annotation on, **Then** she sees events for `payments-api` and events with no service label, and none for other services.
4. **Given** any source, **When** a delivery arrives with a missing or wrong credential, **Then** it is rejected, no event is written and no alert is silenced.
5. **Given** a new source, **When** Dana selects **Send test event**, **Then** a clearly marked test event travels the normal delivery path and appears in her org only, without silencing alerts.
6. **Given** a source with default label `env=prod`, **When** a delivery carries `env=staging`, **Then** the event is labelled `env=staging`.

---

### User Story 2 - Turn off, rotate, delete and restore a source (Priority: P1)

When a secret leaks or a source is no longer wanted, Dana disables or deletes it and it immediately stops affecting Grafana. If she deleted it by accident, she restores it from **Recently deleted**.

**Why this priority**: Sources accept traffic from outside Grafana. The ability to cut one off must ship with the ability to create one.

**Independent Test**: Delete an active source, send a valid delivery and confirm that nothing is written; restore the source and confirm that its settings and earlier history are intact and deliveries work again.

**Acceptance Scenarios**:

1. **Given** an active source, **When** Dana disables or deletes it, **Then** the next delivery is refused as gone and writes nothing in any org.
2. **Given** a source with open deploy windows, **When** it is disabled or deleted, **Then** those windows close and alerts can page again.
3. **Given** a source deleted less than 30 days ago, **When** Dana restores it, **Then** its settings, credentials and earlier events are available, and the interface states the period during which deliveries were refused.
4. **Given** a routine rotation, **When** a tool still uses the previous secret within 24 hours, **Then** its deliveries are accepted; after 24 hours they are rejected.
5. **Given** a leaked secret, **When** Dana rotates and chooses to revoke the previous secret immediately, **Then** the next delivery using it is rejected.

---

### User Story 3 - Understand a change during an incident (Priority: P2)

Mei hovers over a marker and sees "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". She opens the Changes drawer for a filterable timeline, or sees recent changes on the alert rule page.

**Why this priority**: Context turns a line on a graph into an answer to "what changed?". Markers are still useful without it.

**Independent Test**: Send a delivery that references a known commit on an approved provider host and check the marker, the drawer, the alert rule page and Explore as a Viewer.

**Acceptance Scenarios**:

1. **Given** an event with a commit on an approved provider host, **When** enrichment succeeds, **Then** the marker shows commit title, author, PR or merge request number and diff size.
2. **Given** enrichment fails or is off, **When** Mei opens the event, **Then** she sees the event and a plain failure category; the marker is neither delayed nor lost.
3. **Given** a dashboard with service and env variables, **When** Mei opens the Changes drawer, **Then** it shows matching events in the dashboard's time range and she can narrow them with free text.
4. **Given** an alert rule with a `service` label, **When** Mei opens its detail page, **Then** she sees that service's changes from the last 6 hours.
5. **Given** a user without permission to read organization annotations, **When** they try to read change events by any route, **Then** they get none.

---

### User Story 4 - Keep alerts quiet during a deploy (Priority: P2)

Dana turns on **Quiet during deploys**. When a deploy starts, alerts matching its labels stop paging. They resume when it finishes or fails, or when the window runs out.

**Why this priority**: A top-three support theme and the main request from Brightwater. It is opt-in and carries more risk than markers because a mistake hides real incidents.

**Independent Test**: With the option on, send start and finish events for one deployment while matching and non-matching alerts fire, and check which ones notify.

**Acceptance Scenarios**:

1. **Given** the option is on, **When** a deploy starts for `service=payments-api, env=prod`, **Then** only alerts carrying all of the event's labels are silenced, for the configured window.
2. **Given** an open window, **When** a finish or failure event arrives with the same source and deployment ID, **Then** the silence expires immediately.
3. **Given** an open window, **When** another start event arrives for the same deployment, **Then** the window is extended to now plus the window length, never past the maximum total quiet time.
4. **Given** a start event with no service label, **When** it is processed, **Then** the event is recorded, no silence is created and the event detail says why.
5. **Given** a silence created by a source, **When** someone opens the Silences page, **Then** it names the source and deployment and links to the event.
6. **Given** an on-call engineer manually expires that silence, **When** another start event arrives for the same deployment, **Then** the silence is not recreated.

---

### User Story 5 - Feed one source from several tools (Priority: P2)

Dana points both GitHub Actions and Argo CD at the "payments" source, so that build and rollout share labels and linked dashboards.

**Why this priority**: Two design partners need it, and it avoids duplicate sources for one service.

**Independent Test**: Turn on Argo CD deliveries for a GitHub source, send one delivery from each tool, and check both appear under that source.

**Acceptance Scenarios**:

1. **Given** a GitHub source with Argo CD deliveries turned on, **When** a signed GitHub delivery and an Argo CD delivery to the source's Argo CD URL arrive, **Then** both are recorded under the same source.
2. **Given** a source with Argo CD deliveries off, **When** an Argo CD-shaped delivery arrives, **Then** it is rejected.
3. **Given** a source with Argo CD deliveries on, **When** an Argo CD-shaped delivery is sent to the ordinary ingest URL without the Argo CD credential, **Then** it is rejected.
4. **Given** an authenticated delivery of an unsupported event type such as GitHub `star`, **When** it arrives, **Then** it is acknowledged and dropped.

---

### User Story 6 - Share one source with many orgs (Priority: P3)

Dana at Northwind sets one source to **Also post to** the business-unit orgs she administers. Each org sees platform deploys on its own dashboards.

**Why this priority**: Essential for Northwind and central platform teams, but most instances have one org.

**Independent Test**: As an admin of orgs A and B but only a Viewer in C, add B to a source in A and confirm events reach both; confirm that adding C is refused.

**Acceptance Scenarios**:

1. **Given** Dana can manage change sources in org B, **When** she adds B to a source in org A, **Then** each event is written to both with the same labels.
2. **Given** Dana is only a Viewer in org C, or not a member, **When** she tries to add C through any interface, **Then** the change is refused and nothing is saved.
3. **Given** a working setup, **When** Dana's account is removed, **Then** events continue to reach the listed orgs.
4. **Given** org B receives events from org A's source, **When** an admin of B removes that source from B, **Then** B receives nothing further and its open windows from that source close.

---

### User Story 7 - Troubleshoot a missing or mislabelled event (Priority: P3)

Dana opens an event, reads the raw delivery and copies a command to resend it.

**Why this priority**: Resolved most prototype feedback, but only needed once deliveries are flowing.

**Independent Test**: Open the same event as a source manager and as a Viewer; compare what each can see, both in the interface and in responses.

**Acceptance Scenarios**:

1. **Given** Dana can manage sources in the source's owning org, **When** she opens an event, **Then** she can view the pretty-printed JSON body and copy a resend command that has a placeholder instead of the credential.
2. **Given** Mei is a Viewer, **When** she reads the event through the drawer, Explore, annotations or any API, **Then** the raw delivery, resend command and provider error text are absent from what she receives.
3. **Given** enrichment failed, **When** Dana opens the event, **Then** she also sees the provider's status and an excerpt of its error.

---

### User Story 8 - Manage sources as configuration (Priority: P3)

Sam provisions sources from files for any org and sets instance limits. Teams can manage sources through the API or Terraform.

**Why this priority**: Expected by self-managed enterprises, but the interface is enough for first use.

**Independent Test**: Start an instance with a source file and confirm the source exists, works and cannot be changed in the interface.

**Acceptance Scenarios**:

1. **Given** a valid source file, **When** Grafana loads it, **Then** the source exists in the named org with those settings and is marked as provisioned.
2. **Given** a file with invalid settings, **When** Grafana loads it, **Then** the error names the file and problem without printing secrets.
3. **Given** an org at its source limit, **When** another source is created, **Then** it is refused with a clear message.

### Edge Cases

**Deliveries**

- Unknown source: refused as not found. Disabled or deleted source: refused as gone. Neither response reveals the source's name, org or settings.
- Malformed or oversized body: refused with a clear status; nothing is written.
- A delivery whose headers claim one format while its credential belongs to another: authenticated only by the rules of the recognised format, and rejected if they are not met.
- The same delivery received twice: acknowledged, with no second event and no effect on windows.
- Someone floods an ingest URL with unauthenticated requests: genuine deliveries still have their own allowance.
- A source is disabled after a delivery is accepted but before it is processed: the pending event is discarded.

**Labels**

- An empty label value counts as not set, so it does not override a default or silence alerts that lack the label.
- A delivery that supplies a reserved label (`change_*` or `__*`): that label is ignored and the event is kept.
- A dashboard with no service variable shows all changes in the org; with several or "All" values selected, it shows changes matching any of them.

**Deploy windows**

- The finish arrives before the start: no window opens.
- A start arrives late, for example after a queue delay or replay: if it is already older than the window length, no window opens.
- A start has no deployment ID: a single window opens and closes on time; it cannot be extended or closed early by another event.
- The silence cannot be created: the event is still recorded, the failure is visible to source managers, and alerts keep paging.

**Orgs, enrichment and lifecycle**

- A listed org is deleted: it is skipped and the other orgs are unaffected.
- One org fails to receive an event: the others still do, and the failed one is retried without creating duplicates.
- A repository host is not approved, resolves to a blocked address or redirects elsewhere: no request is sent there and no token is disclosed.
- An Argo CD revision is not a commit, for example a chart version: enrichment is skipped.
- A restored source's name has since been reused: the user is asked for a new name.
- The feature toggle is turned off: deliveries are refused, no new events or windows are created, and existing windows end at their set time.

## Requirements *(mandatory)*

### Functional Requirements

#### Sources

- **FR-001**: A change source MUST belong to exactly one org and have a name unique among that org's non-deleted sources, a type (GitHub, GitLab, Argo CD or Generic), default labels, optional linked dashboards and folders, delivery credentials, optional enrichment settings, deploy-window settings, an **Also post to** list and an enabled state.
- **FR-002**: Authorized users MUST be able to create, edit, disable, delete and restore sources in the interface and through the API. Server admins MUST be able to provision sources for any org from files. The API MUST be sufficient for the Terraform provider to manage every setting.
- **FR-003**: Provisioned sources MUST be marked as such and be read-only in the interface and API, except that authorized users MUST be able to turn one off in an emergency; reloading the unchanged file MUST NOT turn it back on.
- **FR-004**: Signing secrets MUST be generated by Grafana with at least 128 bits of randomness, or supplied through provisioning with an enforced minimum length.
- **FR-005**: Secrets, enrichment tokens and Argo CD credentials MUST be encrypted at rest. They MUST be shown only when generated and MUST NOT appear in later reads, event data, logs, metrics, audit records or error messages. Later reads MUST show only whether each is set.
- **FR-006**: Rotation MUST keep the previous credential valid for 24 hours by default and MUST offer immediate revocation. At most one previous credential is valid at a time. The same rules apply to the Argo CD credential.
- **FR-007**: **Send test event** MUST require permission to manage sources, use the normal delivery path, mark the event as a test, write it only to the owning org and never open a deploy window.
- **FR-008**: Linking dashboards or folders MUST only control where the Changes annotation is switched on automatically. A user MUST be able to link only dashboards and folders they can edit.

#### Receiving deliveries

- **FR-009**: Each source MUST have an ingest URL that needs no Grafana user or token. The source identifier in it MUST NOT be treated as a secret or be sufficient to have a delivery accepted.
- **FR-010**: The delivery format MUST be recognised in this order: GitHub event header; GitLab event header; Argo CD notification user agent or top-level `app` object in the body; otherwise Generic. Recognition MUST NOT weaken authentication.
- **FR-011**: Every delivery MUST be authenticated before it is normalised, stored or acted on, using the rule for its format:
  - **GitHub**: the HMAC-SHA256 signature of the exact body in `X-Hub-Signature-256`.
  - **GitLab**: the source secret in `X-Gitlab-Token`.
  - **Generic**: `X-Grafana-Signature: t=<unix>,v1=<hex>`, where `v1` is the HMAC-SHA256 of `<t>.<body>` and `t` is within 5 minutes of the current time.
  - **Argo CD**: a dedicated credential carried in a separate Argo CD ingest URL (FR-012).
- **FR-012**: Argo CD deliveries MUST be accepted only when turned on for the source; this is on by default only for sources of type Argo CD. The Argo CD ingest URL MUST contain a randomly generated credential of at least 128 bits that is distinct from the source identifier and signing secret, can be rotated independently, and is visible only as FR-005 allows. It MUST NOT be recorded in Grafana's request logs or traces.
- **FR-013**: Credential comparisons MUST NOT leak information through timing, and authentication failures MUST NOT reveal which check failed.
- **FR-014**: Accepted deliveries MUST be acknowledged with `202` and an event ID before enrichment or other slow work. Authenticated but unsupported event types MUST be acknowledged with `202` and dropped.
- **FR-015**: Disabled and deleted sources MUST refuse deliveries with `410 Gone`. The source state MUST be checked again before any event or silence is written, so that work queued before the change is discarded.
- **FR-016**: Deliveries MUST be limited per source (default 600 per minute, configurable), with excess refused in a way that invites a later retry. Unauthenticated requests MUST be limited separately and MUST NOT consume a source's allowance.
- **FR-017**: Delivery bodies MUST be limited in size (default 1 MB, configurable), enforced before the body is fully read.
- **FR-018**: A repeated delivery MUST NOT create a second event or change a deploy window. Detection MUST rely on authenticated content, not solely on unsigned headers. Repeated Argo CD "sync running" notifications for an open deployment MUST extend its window (FR-037) without adding markers.
- **FR-019**: Accepted deliveries MUST survive a restart. Failure or retry for one org MUST NOT block or duplicate events in another.

#### Events and labels

- **FR-020**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change` or `custom`), time, received time, message, labels, links, commit references, source and, when available, a deployment ID.
- **FR-021**: The following MUST be mapped; the deployment ID comes from the tool's deployment ID or, for Argo CD, the application name plus synced revision:
  - **GitHub**: `deployment`, `deployment_status`, `push` to the default branch, `release`.
  - **GitLab**: deployment events, pushes to the default branch, releases.
  - **Argo CD**: `on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed`.
  - **Generic**: kind, deployment ID, message, labels, commit and links as sent, with an unknown kind rejected.
- **FR-022**: Event labels MUST be the source's default labels overlaid with the delivery's labels; the delivery wins on conflict. Empty values count as not set.
- **FR-023**: Labels beginning with `change_` or `__` MUST be reserved. Delivery and default labels MUST NOT set them or otherwise alter the recorded source, kind or org of an event.
- **FR-024**: An event with no service label MUST appear for every service in each org it is written to.
- **FR-025**: Delivery and provider content is untrusted. It MUST be displayed as text, never as active markup, and links MUST be limited to `http` and `https`. The number and length of labels, links and text fields MUST be bounded, and over-long content MUST be handled without losing the filtering labels.

#### Reading changes

- **FR-026**: Events MUST be available through the built-in Changes annotation, the Changes drawer on dashboards and in Explore, the alert rule detail page (last 6 hours for the rule's service), Explore's annotation search with the `change` tag, and a timeline API filtered by service, env, kind, time and text.
- **FR-027**: One event MUST be visible on every relevant dashboard in its org, not only one. The Changes annotation MUST be on by default for new dashboards that have a `service` variable.
- **FR-028**: Reading events MUST require the existing permission to read organization annotations, enforced by the server on every route and limited to the reader's current org.
- **FR-029**: The source form MUST tell the user that anyone who can read organization annotations in a receiving org can see its events, including enrichment. Change events MUST NOT be exposed on externally shared public dashboards.
- **FR-030**: Event detail MUST show message, author, commit and PR context, labels, source name, received time and, where relevant, why enrichment or quieting did not happen.
- **FR-031**: The raw delivery, resend command and provider error text MUST be available only to users who can read change sources in the source's owning org. The server MUST omit them for everyone else, including from annotation data, exports and other receiving orgs. Only the JSON body is kept, never request headers or the Argo CD credential, and it is removed when its event is removed.
- **FR-032**: **Copy as curl** MUST use a clearly marked placeholder for credentials and MUST remain safe to paste into a shell whatever the delivery contains. For Generic deliveries it MUST compute a fresh signature from a secret the user supplies locally.
- **FR-033**: The source shown for an event MUST come from Grafana's own record of its origin. A hand-made annotation that uses the same tags MUST NOT be presented as coming from a source. Existing hand-built annotations MUST keep working unchanged.

#### Quiet during deploys

- **FR-034**: Quieting MUST be off by default for each source. Turning it on MUST require permission to manage the source and permission to create organization-wide silences in every org affected.
- **FR-035**: When on, a deploy start MUST create a silence in each receiving org's Grafana Alertmanager, matching all of the event's non-reserved labels by exact equality. If the event has no service label, no silence MUST be created.
- **FR-036**: The window length MUST default to 15 minutes and be at most 2 hours. A start event older than the window length MUST NOT open or extend a window.
- **FR-037**: A further start for a deployment with an open window MUST extend it to now plus the window length. Total continuous quiet time for one deployment MUST NOT exceed a server-configured maximum (default 6 hours). After the maximum is reached, no new window may open for that deployment until it finishes or fails.
- **FR-038**: A finish or failure event MUST immediately expire the silence for the same org, source and deployment ID, and MUST NOT affect any other silence.
- **FR-039**: Disabling or deleting the source, turning off quieting, or removing a receiving org MUST promptly expire the affected silences.
- **FR-040**: A silence that a user expires manually MUST NOT be recreated for the same deployment.
- **FR-041**: These silences MUST appear on the Silences page with the comment "Created by change source *name* for deployment *id*" and a link to the event.

#### Also post to

- **FR-042**: A source MAY list additional orgs. Every event except tests MUST be written to each with the same labels, and deploy windows MUST open in each if quieting is on.
- **FR-043**: To add an org, the user MUST have permission to manage change sources in that org. The server MUST enforce this for every interface; the picker MUST offer only orgs that qualify. Files provisioned by a server admin may name any org.
- **FR-044**: Authorization MUST be checked when the setting is saved, not tied to the creator afterwards, so delivery continues when that person leaves. Editing unrelated settings MUST NOT require permission in orgs already listed.
- **FR-045**: Source managers in a receiving org MUST be able to see which outside sources post into it and remove their org without the owning org's help. A removed org MUST NOT be added back except by someone with permission there; restoring a source or reloading an unchanged file MUST NOT add it back.
- **FR-046**: Background processing MUST act only in the source's owning org and its currently listed orgs, with only the access needed to write events and manage its own silences.

#### Enrichment

- **FR-047**: For each commit, up to 20 per event, Grafana MUST try to obtain title, author, diff size and the associated PR or merge request. Enrichment MUST be asynchronous, time out after 10 seconds per request, and never prevent an event from being recorded.
- **FR-048**: Requests MUST go only to provider hosts approved on the source. `github.com` and `gitlab.com` are approved by default; a source MAY list several others, each with its provider, scheme, port and optional token. The repository URL in a delivery MUST only select from this list and MUST NOT introduce a new destination.
- **FR-049**: Each token MUST be sent only to the host, scheme and port it was configured for and MUST NOT follow a redirect to another. Changing a host entry's destination MUST require re-entering its token. Plain HTTP MUST be possible only when explicitly chosen for a host, with a warning that the token is sent unencrypted.
- **FR-050**: Loopback, link-local, cloud-metadata and private network addresses MUST be blocked unless a server admin has allowed the host. The check MUST apply to the address actually connected to, including after redirects. Loopback, link-local and metadata addresses MUST NOT be reachable merely because an org admin listed the host.
- **FR-051**: Repository and commit values MUST be validated so they cannot redirect a request to a different provider operation.
- **FR-052**: On failure, all readers MUST see only a general category, such as "not found" or "access denied". Source managers in the owning org MUST also see the status and at most the first 2 KB of the provider's response, as text.
- **FR-053**: Results MUST be reused for 24 hours for the same commit within a source. They MUST NOT be shared between sources, because sources may have different access to private repositories.
- **FR-054**: Server admins MUST be able to turn enrichment off for the instance.

#### Lifecycle

- **FR-055**: Deleting a source MUST move it to **Recently deleted** for 30 days (configurable), after which the source and its credentials are permanently removed. Events already written stay under normal annotation retention.
- **FR-056**: Restoring MUST bring back the source, settings, credentials and link to its history, and MUST recommend rotation if it was deleted because of a leak. Deliveries refused while it was deleted are not recovered, and the interface MUST say so both on deletion and on restore.

#### Permissions, configuration and operations

- **FR-057**: Reading and writing change sources MUST be separate permissions, granted by default to Org Admins and available through new reader and writer fixed roles. Neither permission allows reading stored credentials.
- **FR-058**: The feature MUST be controlled by the `changeEvents` toggle: off by default in 13.6 and on by default in 14.0.
- **FR-059**: Server admins MUST be able to configure delivery rate, body size, sources per org (default 100, 0 for unlimited), deleted-source retention, enrichment, allowed internal provider hosts and maximum total quiet time.
- **FR-060**: Operators MUST be able to monitor deliveries by format and result, processing delay, enrichment requests by provider and status, and open windows, with only bounded metric labels. Each delivery MUST produce one log line with source identifier, format and result, and no body or credentials.
- **FR-061**: Source creation, update, deletion, restoration, rotation, test events and changes to receiving orgs or quieting MUST be audited with the acting user where auditing is available. Changes to receiving orgs MUST be auditable in the receiving org as well.
- **FR-062**: Product analytics MUST report sources per org by type, the share of dashboards using the Changes annotation, and drawer opens, without event content, labels or repository names.
- **FR-063**: Documentation MUST cover setup for each tool, replacing hand-built scripts, who can see events, and the leaked-credential response (disable or delete, or rotate with immediate revocation).

### Key Entities *(include if feature involves data)*

- **Change source**: a connection from one or more CI/CD tools, owned by one org. Holds labels, links, credentials, enrichment hosts, quieting settings, receiving orgs and state (active, disabled or deleted).
- **Delivery**: one authenticated request from a tool. Produces at most one event per receiving org.
- **Change event**: the normalised record of a change in one org, visible to readers of organization annotations. References its source and optionally a deployment ID.
- **Raw delivery**: the original JSON body, kept for troubleshooting and restricted to source managers in the owning org.
- **Enrichment result**: commit and PR context for an event, or a failure category plus restricted detail.
- **Provider host**: an approved GitHub or GitLab destination on a source, with its own optional token.
- **Deploy window**: the quiet period for one deployment from one source in one org. Tracks its silence, first start and end.
- **Receiving org**: an org that an authorized user added to a source and that its own source managers can remove.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a supported tool and see its first event in under 10 minutes, without a CI script or Grafana token.
- **SC-002**: At 50 deliveries per second per instance, 99% of deliveries are acknowledged in under 150 ms and events become visible within 5 seconds, excluding enrichment.
- **SC-003**: From the first delivery after a source is disabled or deleted, no event or silence is written on its behalf in any org.
- **SC-004**: In security testing, no delivery without a valid credential is accepted, including by someone who knows the ingest URL's source identifier or changes the claimed format.
- **SC-005**: In security testing, no Viewer or receiving-org user can obtain a raw delivery, credential or provider error text by any route.
- **SC-006**: In security testing, no delivery causes a request or token to reach a host that was not approved for its source.
- **SC-007**: Alerts resume within 30 seconds of a finish or failure event being accepted, and no deployment stays quiet longer than the configured maximum.
- **SC-008**: No silence created by a source affects alerts for a service other than the one named in its event.
- **SC-009**: One source can feed at least 15 orgs, and keeps doing so after its creator's account is removed.
- **SC-010**: By GA, 25% of active instances have at least one source.
- **SC-011**: By GA, support tickets tagged `deploy-markers` fall by 50%.
- **SC-012**: By GA, the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

### Departures from the PRD

Each needs confirmation from the named PRD owners before the design is final.

1. **Deleted sources refuse deliveries** (FR-015, FR-056). PRD Goal 5 says deleting a source stops all writes and is the documented leak response; PRD FR-23 and user story 7 say deleted sources keep processing. Both cannot hold. Goal 5 wins because otherwise someone holding a leaked secret could keep writing events and silencing alerts for 30 days. **Cost**: a restored source has a gap for the time it was deleted.
2. **Argo CD uses a separate, unguessable URL and is opt-in** (FR-012). The PRD makes the ordinary ingest URL the credential and picks the format from the request. Anyone could then bypass GitHub, GitLab and Generic signing by sending an Argo CD-shaped request. The PRD's source UID is also visible to every annotation reader through event tags, and Grafana's short UIDs are not designed to be unguessable. The URL remains the credential, so no request signing or extra header is needed.
3. **Raw deliveries and Copy as curl are for source managers only, with no credential in the command** (FR-031, FR-032). The PRD stores the raw body in annotation data, which every Viewer can read. Payloads can include private repository details, email addresses or secrets. A literally ready-to-run command would have to disclose the secret, so the user supplies it.
4. **Enrichment uses approved hosts with a token per host** (FR-048 to FR-050). The PRD derives the destination from the delivery and sends the source's token there, so a crafted delivery could steal the token or probe the internal network. One source still covers all three Halvorsen instances, listed once; a server admin must allow those on private addresses. The try-GitLab-then-GitHub fallback is replaced by the provider set for each host.
5. **Provider error text is restricted and enrichment is not cached across sources** (FR-052, FR-053). Otherwise internal response text, or private repository details, could reach users without access.
6. **Adding a receiving org requires permission there** (FR-043, FR-045). The PRD lists any org the user belongs to and has no server-side rule, so a Viewer in an org could inject events and silence its alerts. A Northwind platform engineer needs source-management permission in each business-unit org, or Sam can provision the source.
7. **Quieting has guardrails** (FR-034 to FR-040). Events without a service label never silence, because matching only `env=prod` would mute everything in production. Total quiet time is capped at 6 hours by default, because unlimited extensions could silence alerts forever.
8. **Credentials are shown once, and immediate revocation is available** (FR-005, FR-006). The PRD says both that readers can see the secret and that rotation returns it once; the stricter reading is used. A 24-hour grace period alone is unsafe after a leak.

### Decisions on PRD open questions

- GitHub `workflow_run` is not mapped. Teams that do not use GitHub Deployments can send a Generic delivery.
- Changes are off by default on the Explore graph, behind a toggle; the drawer is always available there.
- Attaching changes to Grafana IRM incidents is out of scope until after GA.
- There is no Bitbucket format for GA; Generic covers it.
- The 2-hour window maximum is fixed. Only the total quiet cap is configurable.

### Accepted risks and other assumptions

- A holder of a valid source credential is trusted to choose labels, as the PRD intends, and so can quiet any service in the source's receiving orgs. Opt-in, exact matching, the time cap and instant shut-off limit the impact. Teams that need stronger separation should use separate sources.
- The Argo CD URL is a bearer credential. Anyone who can read the configuration holding it can send Argo CD deliveries, so documentation will recommend Argo CD's own secret storage where possible.
- GitHub and Argo CD deliveries carry no signed send time. Duplicate detection and event-age checks limit replay but do not remove it entirely.
- As the PRD specifies, organization annotation readers see all changes in their org, even for services whose dashboards they cannot open. Teams that cannot accept this should not send those events.
- Users who can edit or delete organization annotations today keep that ability for change events.
- An event label that an alert does not carry prevents that alert from being silenced. This is the safer failure.
- Deploy windows apply only to Grafana's own Alertmanager, not external Alertmanagers.
- Existing API annotation retention applies, including to hand-built annotations. By default they are kept indefinitely, so administrators should review the setting before heavy use.
- The Terraform provider and enterprise auditing live in other repositories; this feature supplies what they need. Frontend and backend work ships in separate PRs, as this repository requires.
- The project constitution is still an unfilled template, so it adds no constraints. Repository guidance in `AGENTS.md` applies.

### Out of scope

- Triggering or approving deployments.
- Risk scoring or linking a deploy to an incident as its cause.
- Replacing the annotations API.
- Writing back to CI/CD tools, such as PR comments or deployment statuses.

### Milestones

Internal dogfood 2027-01-18; design-partner preview 2027-02-08; public preview in Grafana 13.6 on 2027-03-24; GA in Grafana 14.0 in June 2027.
