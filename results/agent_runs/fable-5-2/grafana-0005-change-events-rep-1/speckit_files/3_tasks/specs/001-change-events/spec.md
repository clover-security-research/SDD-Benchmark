# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Full PRD, approved for build at design review 2026-12-03; feature toggle `changeEvents`; public preview in Grafana 13.6, GA in 14.0.)

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Dana**, platform engineer, Org Admin. Creates and manages change sources.
- **Luis**, service owner, Editor. Adds the Changes annotation to dashboards and reads the timeline.
- **Mei**, on-call engineer, Viewer. Reads change markers and the Changes drawer.
- **Sam**, Grafana server admin. Enables the feature, sets instance limits, provisions sources from files.
- **CI/CD tool**, no Grafana user. Sends deliveries to a source's ingest URL.

### User Story 1 - Connect a CI/CD tool and see its changes on dashboards (Priority: P1)

Dana opens Administration → Change events → New source, picks a type (GitHub, GitLab, Argo CD or Generic), names the source and sets default labels such as `env=prod` and `team=payments`. Grafana generates the source, its ingest URL and its signing secret, and shows them with copy buttons and setup instructions for the chosen tool. Dana pastes the URL and secret into the tool's webhook settings. From then on, each deploy, release and push to the default branch arrives as a change event. Luis adds the built-in Changes annotation to a dashboard and sees a marker for every change whose `service` label matches the dashboard's `$service` variable.

**Why this priority**: This is the core of the feature. It replaces the hand-written CI scripts and long-lived Grafana tokens that teams use today, and nothing else in the feature has value until events arrive and show on a dashboard.

**Independent Test**: Create a GitHub-type source, send a correctly signed sample deployment delivery to its ingest URL, and confirm that a change marker appears on a dashboard that has the Changes annotation and a matching `$service` value. Confirm that the same delivery with a wrong signature produces no marker.

**Acceptance Scenarios**:

1. **Given** the feature toggle is on and Dana is an Org Admin, **When** she creates a source of type GitHub named "payments-ci", **Then** Grafana shows the ingest URL, the signing secret and GitHub setup instructions, and the source appears in the source list as active.
2. **Given** an active source, **When** the tool sends a supported delivery that passes authentication for its format, **Then** Grafana acknowledges it with "accepted" and an event ID, and the event is visible on matching dashboards within 5 seconds.
3. **Given** an active source, **When** a delivery arrives with a missing, malformed or wrong signature or token, **Then** Grafana rejects it, stores nothing, opens no deploy window and records the failed attempt in the server log and delivery metrics.
4. **Given** a source with default labels `env=prod, team=payments`, **When** a delivery carries labels `service=payments-api, env=staging`, **Then** the event's labels are `service=payments-api, env=staging, team=payments`.
5. **Given** a recognised format, **When** a delivery arrives for an event type that is not mapped (for example a GitHub `star`), **Then** Grafana authenticates it, acknowledges it as accepted and stores nothing.
6. **Given** a source Dana has just created, **When** she selects **Send test event**, **Then** a clearly marked sample event travels the same path as a real delivery and appears in the timeline, and it never opens a deploy window.
7. **Given** a dashboard with a `service` variable and the Changes annotation, **When** Luis changes the variable from `payments-api` to `checkout`, **Then** only changes labelled `service=checkout`, plus changes with no `service` label, are marked.
8. **Given** the feature toggle is off, **When** any Change Events page or endpoint is requested, including the ingest URL, **Then** it behaves as if the feature does not exist.

---

### User Story 2 - Understand a change without leaving Grafana (Priority: P2)

During an incident Mei hovers a change marker and reads "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". She opens the Changes drawer next to the time picker to see the timeline of changes for the dashboard's service and environment in the selected time range, filters it by free text and opens one event to see its message, author, commit and pull-request details, labels, source name and received time. The same timeline is available in Explore, and an alert rule's detail page shows the changes from the last 6 hours for the rule's `service` label.

**Why this priority**: Context is what makes a marker useful during an incident. It depends on events existing (Story 1) but is the main reason people will open the feature.

**Independent Test**: With a source that has an enrichment token for a known repository, send a delivery that references a known commit. Confirm that the marker tooltip and the event detail show the commit title, author, pull-request number and diff size, and that the event appears in the drawer, in Explore and on an alert rule with the same `service` label.

**Acceptance Scenarios**:

1. **Given** an event with a commit reference on a repository host the source is allowed to contact, **When** enrichment succeeds, **Then** the marker and the event detail show the commit title, author, diff size and the associated pull or merge request number and title.
2. **Given** an event whose commit reference points at a host that is not on the source's allowed enrichment hosts, **When** the event is processed, **Then** Grafana makes no outgoing request to that host, sends the enrichment token nowhere, and the event is shown without enrichment.
3. **Given** enrichment fails for an event, **When** Dana opens the event detail, **Then** she sees why it failed; **When** Mei opens the same event, **Then** she sees only that enrichment is unavailable.
4. **Given** a dashboard with `service` and `env` variables, **When** Mei opens the Changes drawer, **Then** it lists the changes for those values in the dashboard's time range, newest first, and narrows as she types in the filter.
5. **Given** an alert rule with the label `service=payments-api`, **When** a user opens the rule's detail page, **Then** a "Changes in the last 6h" panel lists that service's changes.
6. **Given** a user in Explore, **When** they query annotations with the `change` tag, **Then** change events are returned.
7. **Given** an event whose message, labels, links or enrichment text contain markup or script, **When** it is shown anywhere in Grafana, **Then** it is displayed as plain text and no script runs.

---

### User Story 3 - Keep alerts quiet while a deploy is in progress (Priority: P2)

Dana turns on **Quiet during deploys** for the production source and leaves the window at 15 minutes. When a deploy of `payments-api` to `prod` starts, alerts for that service and environment stop notifying. They resume as soon as the deploy reports finished or failed, or when the window runs out. A progressive rollout that keeps reporting "started" keeps the window open, up to a fixed ceiling.

**Why this priority**: This removes the second and third hand-written CI steps teams maintain today and is a named goal of the feature. It is opt-in, and it carries the highest risk of the feature because it suppresses alert notifications, so it comes after the read path is solid.

**Independent Test**: Enable Quiet during deploys on a source, send `deploy.started` for a service and deployment ID, confirm a silence for that service exists on the Silences page with the expected comment, then send `deploy.finished` for the same deployment ID and confirm the silence has expired.

**Acceptance Scenarios**:

1. **Given** Quiet during deploys is on with a 15-minute window, **When** a `deploy.started` event with a `service` label and a deployment ID is processed, **Then** a silence matching the event's labels is active for 15 minutes in each organization the event was written to.
2. **Given** an open deploy window, **When** `deploy.finished` or `deploy.failed` arrives with the same deployment ID, **Then** the silence expires immediately.
3. **Given** an open deploy window, **When** another `deploy.started` arrives with the same deployment ID, **Then** the window ends at now + window length, and never later than the maximum total duration counted from when the window first opened.
4. **Given** Quiet during deploys is on, **When** a `deploy.started` event has no `service` label or no deployment ID, **Then** the event is recorded and no silence is created.
5. **Given** Quiet during deploys is off, which is the default, **When** any event is processed, **Then** no silence is created.
6. **Given** a silence created by a deploy window, **When** a user opens the Silences page, **Then** the silence shows the comment "Created by change source *name* for deployment *id*" and a link to the event, and users who can manage silences can expire it by hand.
7. **Given** a source with open deploy windows, **When** the source is disabled or deleted, or Quiet during deploys is turned off, **Then** its open windows expire immediately.

---

### User Story 4 - One source for several tools, including Argo CD (Priority: P2)

Dana points both the GitHub Actions workflow and Argo CD notifications at the "payments" source, because "payments" is one service whichever tool shipped it. Grafana recognises each delivery's format from the request and applies the same default labels and linked dashboards to both. Because Argo CD cannot compute a signature, Dana switches on Argo CD deliveries for the source and gives Argo CD a dedicated URL that is itself the credential.

**Why this priority**: Two of five design partners build with one tool and roll out with another. It builds on Story 1 and adds the one format that has no signature.

**Independent Test**: On one source, send a signed GitHub deployment delivery to the standard ingest URL and an Argo CD sync notification to the source's Argo CD URL. Confirm both events appear with the source's default labels. Confirm that an Argo CD-shaped request sent to the standard ingest URL without a valid signature is rejected.

**Acceptance Scenarios**:

1. **Given** a source with Argo CD deliveries switched on, **When** GitHub sends a signed delivery to the standard URL and Argo CD sends a notification to the Argo CD URL, **Then** both become events on the same source with the same default labels.
2. **Given** any source, **When** a request arrives at the standard ingest URL claiming to be Argo CD (by user agent or body shape) and carries no valid signature, **Then** it is rejected and nothing is stored.
3. **Given** a source with Argo CD deliveries switched off, which is the default for GitHub, GitLab and Generic sources, **When** any request arrives without a valid signature or token, **Then** it is rejected.
4. **Given** a user who can read change events but cannot manage sources, **When** they inspect events, tags, the timeline or any other Change Events surface, **Then** the Argo CD URL's secret part is never shown to them.
5. **Given** Argo CD re-sends its "sync running" notification on each sync wave, **When** those deliveries arrive, **Then** each is recorded and the deploy window for that deployment is extended, not duplicated.

---

### User Story 5 - Turn a source off, delete it, restore it, and rotate its secret (Priority: P2)

Dana disables a source the moment she suspects its secret has leaked, and its ingest URL stops accepting deliveries at once. She rotates the secret, choosing either to keep the old one working for 24 hours while tools are updated or to revoke it straight away. Later she deletes a source by accident, finds it under Recently deleted and restores it with its settings, secret and history, and with no gap in its timeline.

**Why this priority**: Disabling is the documented response to a leaked webhook secret, so it must exist before public preview. Delete and restore protect against operator mistakes.

**Independent Test**: Disable a source and confirm a correctly signed delivery is refused with "gone" and nothing is written. Delete another source, send a correctly signed delivery while it is in Recently deleted, confirm nothing appears on dashboards and no silence is created, then restore it and confirm the held event appears at its original time.

**Acceptance Scenarios**:

1. **Given** a disabled source, **When** any delivery arrives, **Then** Grafana answers "gone", stores nothing and creates no silence.
2. **Given** a source in Recently deleted, **When** an authenticated delivery arrives, **Then** Grafana acknowledges it, holds the event out of every org's timeline, dashboards and Explore, and opens no deploy window.
3. **Given** a source in Recently deleted with held events, **When** Dana restores it within 30 days, **Then** the source returns with its settings, secrets and history, the held events appear at the times they were received, and no deploy window is opened for them.
4. **Given** a source that has been in Recently deleted for 30 days, **When** the retention period ends, **Then** the source, its secrets and its held events are permanently removed and its ingest URL answers as an unknown source.
5. **Given** Dana rotates the signing secret with the default option, **When** deliveries signed with the previous secret arrive during the next 24 hours, **Then** they are accepted; after 24 hours they are rejected.
6. **Given** Dana rotates the signing secret and chooses to revoke the previous secret now, **When** a delivery signed with the previous secret arrives, **Then** it is rejected immediately.
7. **Given** a rotation, **When** it completes, **Then** the new secret is shown once to the person who rotated it and is not retrievable afterwards.

---

### User Story 6 - Feed several organizations from one source (Priority: P3)

Dana's platform team at a retailer ships to fourteen business units, each in its own Grafana organization. She lists those organizations under **Also post to** on one source. Every event from the source is written into each listed organization with the same labels, and deploy windows open in each one. The arrangement belongs to the organizations, not to Dana, so it keeps working when she moves teams. An administrator of any receiving organization can see which outside sources post into it and remove them.

**Why this priority**: It serves a specific multi-org segment. It writes data and silences across an organization boundary, so it needs the authorisation rules below and should follow the single-org flows.

**Independent Test**: As a user who administers org A and org B but is only a Viewer in org C, add B to a source in A and confirm events appear in both. Attempt to add C, in the form and by calling the API directly, and confirm it is refused. Remove the source from within org B and confirm events stop arriving there.

**Acceptance Scenarios**:

1. **Given** Dana can manage change sources in org A and org B, **When** she adds org B under Also post to on a source in org A, **Then** each later event from the source is written to both orgs with the same labels.
2. **Given** Dana is not allowed to manage change sources in org C, **When** she tries to add org C by any route, **Then** the request is refused and the source is unchanged.
3. **Given** a source with Quiet during deploys on, **When** Dana adds a target org in which she is not allowed to create silences, **Then** the request is refused.
4. **Given** a source in org A posting into org B, **When** an admin of org B opens Change events, **Then** they see the inbound source, its owning org and whether it opens deploy windows, and can remove org B from it.
5. **Given** an org has been removed from a source's Also post to list, **When** the next event is processed, including one already accepted but not yet written, **Then** nothing is written to the removed org and the source's open deploy windows in that org expire.
6. **Given** the user who set up fan-out is removed from every organization, **When** new deliveries arrive, **Then** fan-out continues unchanged.
7. **Given** a Viewer in org B, **When** they open an event that came from a source in org A, **Then** they see the event and its enrichment and do not see the source's settings, secrets, raw delivery or ingest URLs.

---

### User Story 7 - Troubleshoot a delivery (Priority: P3)

Dana wonders why an event shows the wrong labels. She opens the event detail and selects **View raw delivery** to see the exact body Grafana received, pretty-printed. She selects **Copy as curl** to get a command that re-sends that body to the source's ingest URL, fills in the signature placeholder and runs it.

**Why this priority**: In the prototype's private beta, "why didn't my event show up or show the wrong labels" was 70% of feedback and these two tools resolved most of it. They are aids for integrators and not needed for the main flows.

**Independent Test**: As a source manager, open an event, view its raw delivery and copy the curl command; confirm the command contains the body and the standard ingest URL and contains no secret. As a Viewer, confirm neither tool nor the raw delivery is available by any route.

**Acceptance Scenarios**:

1. **Given** Dana can manage the event's source, **When** she opens the event detail, **Then** View raw delivery shows the received body exactly, pretty-printed and as text.
2. **Given** Dana selects Copy as curl, **When** the command is copied, **Then** it targets the standard ingest URL, carries the original body and format headers, has a clearly marked placeholder where the signature or token goes, and contains no signing secret, no reusable signature and no Argo CD URL secret.
3. **Given** a delivery body containing quotes, backticks, dollar signs or newlines, **When** Copy as curl is used, **Then** pasting the command into a shell sends the body unchanged and runs nothing else.
4. **Given** Mei can read change events but cannot manage sources, **When** she opens an event or reads events through any interface, **Then** the raw delivery and Copy as curl are not available to her.

---

### User Story 8 - Run Change Events as a server admin and delegate source management (Priority: P3)

Sam turns on the feature toggle, sets instance limits (deliveries per minute per source, sources per org, retention for deleted sources, whether enrichment is on, which hosts enrichment may contact) and provisions sources for several orgs from files. An Org Admin grants the source-management roles to a platform team of Editors so they can manage sources without being admins.

**Why this priority**: Needed for larger and regulated installations, and for GitOps-managed Grafana, but single-org interactive use works without it.

**Independent Test**: Provision a source from a file and confirm it appears in the right org and cannot be edited in the UI. Grant the writer role to an Editor and confirm they can create a source. Set the per-org source limit to 1 and confirm a second source is refused.

**Acceptance Scenarios**:

1. **Given** a provisioning file describing a source for org 2, **When** Grafana starts or reloads provisioning, **Then** the source exists in org 2 and is marked as provisioned and read-only in the UI and API.
2. **Given** an Editor with the source writer role, **When** they create, edit, rotate, delete or restore a source, **Then** the action succeeds; **Given** an Editor without it, **Then** those actions are refused and the source list is not visible.
3. **Given** the per-org source limit is reached, **When** another source is created, **Then** the request is refused with a message naming the limit.
4. **Given** a source receiving more deliveries per minute than the limit, **When** the limit is exceeded, **Then** further deliveries are refused with "too many requests" until the rate falls.
5. **Given** enrichment is switched off for the instance, **When** events are processed, **Then** no outgoing enrichment request is made.

---

### Edge Cases

- A delivery arrives for a source UID that does not exist: answered as not found, with nothing stored. Repeated attempts against unknown UIDs are rate limited per caller.
- A delivery body is larger than the size limit, is not valid JSON or does not match the recognised format: refused with a clear client error and nothing stored.
- A Generic delivery's timestamp is more than 5 minutes from the server's time: refused.
- The same provider delivery (same delivery identifier, or the same signed Generic timestamp and body) arrives twice: acknowledged, recorded once.
- A delivery arrives without a `kind` (Generic) or with an unknown kind: recorded as `custom`.
- A delivery sets labels that begin with `change_`, or more labels or longer values than allowed: reserved labels are dropped and the delivery is otherwise accepted; over-limit deliveries are refused.
- An event has more than 20 commit references: the first 20 are enriched and the rest are shown without enrichment.
- The repository host answers slowly, redirects to another host or returns an error: the event is still written on time and is shown without enrichment.
- `deploy.finished` arrives with no open window, or after the window has already expired: the event is recorded and nothing else happens.
- `deploy.started` arrives while the source already has the maximum number of open windows: the event is recorded, no new silence is created and the condition is visible to source managers.
- An organization listed under Also post to is deleted: it is skipped and removed from the list.
- A source's name is changed while a deploy window is open: the existing silence keeps its comment; new silences use the new name.
- A source is restored when another source in the org has since taken its name: the restore asks for a new name.
- A user with annotation write permission creates a hand-built annotation tagged `change`: it shows as a marker like any annotation, never opens a deploy window, and is not presented as coming from a change source.
- A linked dashboard or folder is deleted, or the manager loses edit access to it: the link is dropped without affecting event storage.
- The worker is behind or restarting: accepted deliveries are not lost and are processed in order of arrival per source.

## Requirements *(mandatory)*

### Functional Requirements

#### Sources

- **FR-001**: A change source MUST belong to exactly one organization and have: a name unique within that organization, a type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards and folders, a signing secret, optional enrichment settings, deploy-window settings, an Also post to list and a state (active, disabled, deleted).
- **FR-002**: Users with source write permission MUST be able to create, edit, disable, enable, delete and restore sources and rotate their secrets, in the UI and through the documented source management API (`/api/change-sources`). Server admins MUST be able to define sources for any organization through provisioning files (`conf/provisioning/changesources/*.yaml`). The management API MUST be complete enough for the Terraform provider to manage sources.
- **FR-003**: On creation the system MUST generate the source's identifier and a signing secret of high entropy, and show the standard ingest URL (`https://<grafana>/api/change-events/ingest/<sourceUid>`), the secret and setup instructions for the chosen type.
- **FR-004**: Signing secrets, the Argo CD URL secret and enrichment tokens MUST be stored encrypted. The signing secret MUST be shown only at creation and at rotation, to the user performing that action. Enrichment tokens MUST never be shown again after they are saved. None of these values may appear in logs, audit records, metrics, events, annotation tags or error messages.
- **FR-005**: Rotating the signing secret MUST by default keep the previous secret valid for 24 hours, and MUST offer an option to revoke the previous secret immediately. Rotation MUST also replace the Argo CD URL secret under the same rule.
- **FR-006**: Linking a dashboard or folder to a source MUST require that the acting user can edit that dashboard or folder. Links only control where the Changes annotation is switched on automatically; they never affect where events are stored or who can read them.
- **FR-007**: Provisioned sources MUST be read-only in the UI and the management API, consistent with other provisioned resources.
- **FR-008**: The system MUST enforce the instance's maximum number of sources per organization (default 100, 0 for unlimited).

#### Ingest and delivery authentication

- **FR-009**: The ingest endpoint MUST accept deliveries without Grafana user credentials and MUST authenticate every delivery with the mechanism for its format before storing, queuing or acting on anything from it.
- **FR-010**: The system MUST recognise the delivery format from the request in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a user agent starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is Generic. A single source MUST be able to receive more than one format.
- **FR-011**: Authentication per format MUST be:
  - GitHub: `X-Hub-Signature-256`, a keyed SHA-256 signature of the body made with the source's signing secret.
  - GitLab: `X-Gitlab-Token` equal to the source's signing secret.
  - Generic: `X-Grafana-Signature: t=<unix>,v1=<hex>`, where `v1` is a keyed SHA-256 signature of `<t>.<body>` and `t` is within 5 minutes of server time.
  - Argo CD: possession of the source's Argo CD ingest URL, which contains a secret part of high entropy that is separate from the source identifier (FR-013).
- **FR-012**: Format recognition MUST NOT lower the authentication a delivery needs. A request that claims or resembles the Argo CD format and does not present the valid Argo CD URL secret MUST be rejected unless it carries a valid signature or token for one of the signed formats. No request may be accepted on the strength of the standard ingest URL alone.
- **FR-013**: Argo CD deliveries MUST be accepted only on sources where a source manager has switched them on (on by default for Argo CD type sources, off for the other types). The Argo CD ingest URL MUST be visible only to users with source write permission in the owning organization and MUST NOT be derivable from anything a reader of events can see, including event data, tags, the standard ingest URL and Copy as curl output.
- **FR-014**: During the 24 hours after a rotation that kept the previous secret, either the current or the previous secret MUST be accepted; after that, or immediately if the previous secret was revoked, only the current one.
- **FR-015**: Secret and signature comparisons MUST NOT reveal, through response content or timing, how much of a presented value was correct. Authentication failures MUST return the same response whatever the reason.
- **FR-016**: An authenticated delivery of an unsupported event type for a recognised format MUST be acknowledged as accepted and dropped. An unauthenticated one MUST be rejected like any other.
- **FR-017**: An accepted delivery MUST be acknowledged with "accepted" and an event ID before the event is written; writing, enrichment and deploy-window handling happen afterwards and MUST NOT delay the acknowledgement.
- **FR-018**: The system MUST limit deliveries per source per minute (default 600) and answer "too many requests" beyond it, MUST limit repeated failed or unknown-source attempts per caller, and MUST refuse bodies above a size limit (default 1 MB).
- **FR-019**: A repeated delivery (same provider delivery identifier, or same Generic timestamp and body) within the replay window MUST be acknowledged and not recorded again.
- **FR-020**: Send test event MUST require source write permission, MUST use the same path as a real delivery, MUST mark the resulting event as a test and MUST never open a deploy window.

#### Events and labels

- **FR-021**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), a time, a message, an optional deployment ID, labels, links, commit references, the source it came from and the format it arrived in, and the raw delivery body.
- **FR-022**: The system MUST map these provider events: GitHub `deployment`, `deployment_status`, `push` to the default branch and `release`; GitLab `Deployment Hook`, `Push Hook` to the default branch and `Release Hook`; Argo CD notifications `on-sync-running`, `on-sync-succeeded`, `on-sync-failed` and `on-deployed`; Generic deliveries as sent. The deployment ID is the provider's deployment ID for GitHub and GitLab, the application name plus sync revision for Argo CD, and as sent for Generic. Repository address and commit come from the delivery.
- **FR-023**: An event's labels MUST be the source's default labels overlaid with the delivery's labels, the delivery's value winning for a shared key. Labels whose names begin with `change_` are reserved for Grafana and MUST be dropped from deliveries. Label count, name length and value length MUST be bounded.
- **FR-024**: Events MUST be stored as organization-level annotations (not tied to a dashboard) so that one event can show on every dashboard for that service, tagged so they can be found by change, kind, service, environment and source. Existing annotation retention settings apply to them.
- **FR-025**: An event with no `service` label MUST be shown in every Changes view of its organization whatever service is selected, subject to the other filters.
- **FR-026**: Everything taken from a delivery or from a repository provider (message, labels, links, author, titles, error text, raw body) MUST be treated as untrusted: displayed as text only, never interpreted as markup or script, and links MUST be offered only for `http` and `https` addresses.

#### Reading changes

- **FR-027**: Change markers MUST show on dashboards through a built-in Changes annotation that filters by the dashboard's `$service` variable. The annotation MUST be on by default for new dashboards that have a `service` variable and for dashboards linked to a source, and anyone who can edit a dashboard MUST be able to add or remove it.
- **FR-028**: A Changes drawer MUST be available next to the time picker on every dashboard and in Explore, showing a timeline for the current time range filtered by the dashboard's service and environment variables, with a free-text filter.
- **FR-029**: The alert rule detail page MUST show a "Changes in the last 6h" panel for the rule's `service` label.
- **FR-030**: Change events MUST be searchable in Explore through the annotations query with the `change` tag.
- **FR-031**: A timeline API (`GET /api/change-events`) MUST return the current organization's events filtered by service, environment, kind, time range and free text.
- **FR-032**: Reading change events, by any route, MUST require the existing annotation read permission in the organization where the event is stored, and MUST return only that organization's events.
- **FR-033**: The event detail MUST show the message, author, commit and pull-request enrichment, labels, source name and received time. For users with source read permission in the source's owning organization it MUST also offer View raw delivery and Copy as curl and show enrichment failure details.
- **FR-034**: The raw delivery, Copy as curl and enrichment failure details MUST NOT be available to users without source read permission in the owning organization through any interface, including the timeline API, the annotations API, Explore and the receiving organizations of a fanned-out source.
- **FR-035**: Copy as curl MUST produce a command that targets the standard ingest URL with the original body and format headers and a marked placeholder for the signature or token. It MUST contain no secret, no previously valid signature and no Argo CD URL secret, and MUST quote the body so that pasting the command into a shell cannot run anything other than the single request.

#### Enrichment

- **FR-036**: For each commit reference in an event, up to 20 per event, the system MUST fetch the commit's title, author and diff size and the associated pull or merge request's number and title from the repository provider, when enrichment is enabled for the instance.
- **FR-037**: Enrichment MUST contact only the public GitHub and GitLab services and the self-managed repository hosts that a source manager has listed on the source (each with its address, including scheme and port, and its provider). One source MUST be able to list several hosts. A repository address in a delivery MUST NOT cause a request to any host that is not on that list.
- **FR-038**: An enrichment token MUST be configured for a specific host and MUST be sent only to that host. It MUST NOT be sent after a redirect to a different host, and redirects to other hosts MUST NOT be followed.
- **FR-039**: Server admins MUST be able to restrict which hosts sources may list. Enrichment MUST NOT contact loopback or link-local addresses, including cloud instance metadata addresses, unless the server admin has explicitly allowed the host; this check applies to the address the host name actually resolves to at request time.
- **FR-040**: Each enrichment request MUST time out after 10 seconds, and enrichment failure MUST NOT prevent or delay the event being written and shown.
- **FR-041**: When a provider answers with an error, the system MUST record the status and at most the first 2 KB of the answer as the event's enrichment error, shown as plain text only to users with source read permission in the owning organization.
- **FR-042**: Successful enrichment results MUST be reused for 24 hours per repository host, repository and commit, so that one commit deployed to many environments is fetched once. A cached result MUST be reused only for events of a source allowed to contact that host.

#### Quiet during deploys

- **FR-043**: Quiet during deploys MUST be a per-source setting that is off by default, with a window length that defaults to 15 minutes and cannot exceed 2 hours.
- **FR-044**: When it is on, a `deploy.started` event that has a `service` label and a deployment ID MUST create a silence in the Grafana-managed alerting of each organization the event is written to. The silence's matchers MUST be exact matches on the event's labels, excluding the reserved `change_` labels. An event without a `service` label or without a deployment ID MUST NOT create a silence.
- **FR-045**: A `deploy.finished` or `deploy.failed` event with the same deployment ID from the same source MUST expire the silence immediately in every organization where it was opened.
- **FR-046**: A `deploy.started` event for a deployment ID that already has an open window MUST extend that window to now + window length, but never beyond the maximum total duration (default 24 hours) from when the window first opened.
- **FR-047**: The number of deploy windows a source may have open at once in an organization MUST be limited (default 50). Events beyond the limit are recorded without a silence.
- **FR-048**: Silences created this way MUST appear on the Silences page with the comment "Created by change source *name* for deployment *id*" and a link to the event, and MUST be manageable like any other silence by users who can manage silences.
- **FR-049**: Only events that entered through authenticated ingest may open, extend or close deploy windows. Annotations created or edited by other means, test events, and events held for a deleted source MUST NOT.
- **FR-050**: Disabling or deleting a source, turning Quiet during deploys off, or removing an organization from Also post to MUST immediately expire the affected open deploy windows.

#### Also post to (multi-org)

- **FR-051**: A source MAY list additional organizations under Also post to. Every event from the source MUST be written into each listed organization with the same labels, and deploy windows MUST open in each listed organization when Quiet during deploys is on.
- **FR-052**: Adding an organization to Also post to MUST require that the acting user holds source write permission in that organization and, if the source has Quiet during deploys on, permission to create silences there. Turning Quiet during deploys on for a source that already lists organizations MUST require the same silence permission in each listed organization. These checks MUST be enforced by the server on every route that can change a source, not only by the organization picker. Provisioning files are exempt because they are controlled by the server admin.
- **FR-053**: The organization picker MUST list only the organizations in which the current user meets FR-052.
- **FR-054**: Once granted, fan-out belongs to the organizations and MUST keep working when the user who set it up changes role or leaves.
- **FR-055**: Users with source read permission in a receiving organization MUST be able to see the outside sources that post into it (name, owning organization, whether they open deploy windows), and users with source write permission there MUST be able to remove their organization from such a source. They MUST NOT see the source's secrets, ingest URLs, enrichment settings or other organizations' details.
- **FR-056**: The background process that writes events and silences MUST write only to the source's own organization and the organizations currently listed on the source, checked at the time of writing.

#### Lifecycle

- **FR-057**: Disabling a source MUST make its ingest URLs answer "gone" from the next delivery on, with nothing stored and no deploy window opened. This is the documented response to a leaked secret.
- **FR-058**: Deleting a source MUST move it to Recently deleted for the configured retention (default 30 days), after which it is permanently removed with its secrets.
- **FR-059**: While a source is in Recently deleted, authenticated deliveries MUST still be acknowledged, and the resulting events MUST be held: not visible in any organization and not able to open, extend or close deploy windows. Held events are bounded by the source's delivery rate limit and are discarded when the source is permanently removed.
- **FR-060**: Restoring a source MUST bring back the source, its secrets, its settings and its history, and MUST release its held events into the timeline at the times they were received.

#### Permissions, rollout and operations

- **FR-061**: Two permissions MUST exist: source read (list sources, see their settings and standard ingest URL, use the troubleshooting tools) and source write (create, edit, rotate, disable, delete, restore, reveal the Argo CD ingest URL). Both are granted to Org Admins by default, and fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` MUST exist so they can be granted to others.
- **FR-062**: The whole feature MUST be behind the `changeEvents` feature toggle, off by default in public preview. With the toggle off, no Change Events page, API, ingest URL or background processing is active.
- **FR-063**: Server admins MUST be able to set, in the `[change_events]` configuration section: maximum deliveries per minute per source (600), maximum sources per organization (100), retention days for deleted sources (30), whether enrichment is enabled (true) and which hosts enrichment may contact.
- **FR-064**: The system MUST expose operational metrics for deliveries by format and result, worker lag, enrichment requests by provider and status, and open deploy windows. Metric labels MUST take only a fixed, small set of values; source identifiers and anything taken from a request MUST NOT be used as label values.
- **FR-065**: The system MUST write one informational log line per delivery with the source identifier, recognised format and result, and nothing from the body or credentials.
- **FR-066**: Source creation, update, enable, disable, deletion, restore, secret rotation and changes to Also post to MUST be recorded for auditing with the acting user.
- **FR-067**: Existing annotations and the annotations API MUST keep working unchanged.

### Key Entities

- **Change source**: A connection point for one or more CI/CD tools, owned by one organization. Holds a name, type, default labels, linked dashboards and folders, signing secret (current and, briefly, previous), Argo CD setting and URL secret, enrichment hosts and tokens, Quiet during deploys setting and window length, the Also post to list, and a state of active, disabled or deleted.
- **Delivery**: One request from a tool to a source's ingest URL. Has a recognised format, an authentication result, and a raw body.
- **Change event**: The normalised record of one change, written once per target organization. Has a kind, time, message, optional deployment ID, labels, links, commit references, enrichment result, originating source and format, and the raw delivery.
- **Enrichment result**: Commit title, author, diff size, pull or merge request number and title for a commit reference, or the reason it could not be fetched.
- **Deploy window**: An open period of alert silence for one deployment ID from one source in one organization. Has a first-opened time, an end time and the silence it controls.
- **Held event**: An event accepted for a source in Recently deleted, kept out of view until the source is restored or permanently removed.
- **Organization**: Owns sources, receives events, and may receive events from sources owned by other organizations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer connects a new tool and sees its first event in Grafana in under 5 minutes, without writing a script or creating a Grafana token.
- **SC-002**: 95% of accepted deliveries are visible on matching dashboards within 5 seconds at a sustained 50 deliveries per second per instance.
- **SC-003**: 99% of deliveries are acknowledged to the sending tool within 150 milliseconds at the same load.
- **SC-004**: No delivery that fails authentication ever produces an event, a held event or a silence, in any organization.
- **SC-005**: From the moment a source is disabled, zero further deliveries to it are written or acted on, and its open deploy windows are gone within 5 seconds.
- **SC-006**: Alerts for a deployed service resume notifying within 10 seconds of the deploy reporting finished or failed, and no deploy window stays open longer than 24 hours.
- **SC-007**: For commits on configured repository hosts, at least 95% of events show commit and pull-request context.
- **SC-008**: No outgoing enrichment request is ever made to a host that is not allowed for the source, and no enrichment token is ever sent to a host other than the one it was configured for.
- **SC-009**: No user can cause events or silences to be written into an organization where they lack the permissions in FR-052.
- **SC-010**: A source restored within 30 days shows every delivery received while it was deleted, with no gap.
- **SC-011**: By GA, 25% of active instances have at least one change source.
- **SC-012**: By GA, support tickets about deploy markers fall by 50% from the 212 received in the previous 12 months.
- **SC-013**: By GA, the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

### Decisions that tighten or resolve the PRD

The PRD was followed except where it contradicted itself or where a literal reading would let someone without the right permission write events, silence alerts, read secrets or make Grafana call arbitrary hosts. Each decision below keeps the PRD's stated goal.

- **Argo CD authentication (PRD FR-5, §9.2).** The PRD recognises the format from the request and accepts Argo CD deliveries with no credential other than the ingest URL. Read literally, any caller could skip the signature on any source by sending an Argo CD user agent or an `app` body, and the source identifier in that URL is visible to every reader of events through the `change_source` tag. The PRD's own premise is that the URL is "shown to the people who manage the source". The spec therefore gives Argo CD a dedicated URL with a secret part, shows it only to source writers, makes Argo CD deliveries opt-in per source, and never lets format recognition lower the authentication required (FR-011 to FR-013). Argo CD still needs nothing but a URL.
- **Deleted sources (PRD Goal 5 versus FR-23).** Goal 5 says deleting a source stops it writing anything into Grafana from the next delivery; FR-23 says deliveries for deleted sources are still accepted and processed. The spec satisfies both by holding such events out of view and out of alerting until restore (FR-059, FR-060). Disabling remains the immediate hard stop and the documented response to a leak.
- **Secret rotation (PRD FR-3).** A fixed 24-hour grace period leaves a leaked secret usable for a day. Rotation keeps the 24-hour default and adds an option to revoke at once (FR-005).
- **Who sees secrets (PRD §10 versus §9.4).** The PRD gives source read permission sight of the secret, and also says rotation returns the secret once. The spec shows the signing secret once, at creation and rotation, and limits the Argo CD URL to writers (FR-004, FR-061), so a read-only role cannot forge deliveries.
- **Also post to (PRD FR-18 to FR-20).** The PRD limits target organizations only through the picker, which lists organizations the user is a member of. Membership can be Viewer, and the API accepts any organization ID, so an admin of one organization could post events and open silences in another. The spec requires source write permission, and silence permission when Quiet during deploys is on, in each target organization, enforced by the server, and lets the receiving organization see and remove inbound sources (FR-052 to FR-056). The grant belongs to the organizations and survives staff changes, as FR-20 requires.
- **Enrichment hosts (PRD §9.3).** The PRD derives the provider address from the repository URL in the delivery and sends the source's token there. A delivery could then direct Grafana, and the token, to any host, including internal ones, and read back part of the answer through the stored error text. The spec limits enrichment to public GitHub and GitLab plus hosts a source manager lists on the source, ties each token to one host, blocks loopback and link-local addresses unless the server admin allows them, and does not follow redirects to other hosts (FR-037 to FR-039). One source can still cover several self-managed instances, which was the stated need.
- **Raw delivery, Copy as curl and enrichment errors (PRD FR-11, §7.2, §9.4).** The PRD shows these to everyone who can read annotations and returns raw bodies from the timeline API. Raw bodies and provider error text can hold private repository details and would cross organization boundaries with Also post to. The spec limits them to users with source read permission in the owning organization (FR-033, FR-034, FR-041), who are the integrators these tools were built for. Copy as curl carries a placeholder where the credential goes (FR-035).
- **Silence scope (PRD FR-13, FR-16).** Matchers come from labels the delivery controls and windows can be extended without limit. The spec requires a `service` label and a deployment ID before any silence is created, caps a window's total life at 24 hours and caps open windows per source per organization at 50 (FR-044, FR-046, FR-047). These three numbers are assumptions and can be tuned in planning.
- **Events without a `service` label (PRD FR-9).** "Applies to every service the source covers" is read as: shown in every Changes view of the organization whatever service is selected, and never the basis for a silence (FR-025, FR-044).
- **Hardening the PRD did not mention.** Body size limit of 1 MB, limits on labels, replay handling for repeated deliveries, uniform authentication failures, and rate limiting of unknown-source attempts (FR-015, FR-018, FR-019, FR-023) are assumed as standard practice for an endpoint that accepts requests without Grafana credentials.

### PRD open questions, resolved for this release

- GitHub `workflow_run` events are not mapped; `deployment` and `deployment_status` cover GitHub. Teams without GitHub Deployments use the Generic format.
- Changes are shown on the Explore graph behind a toggle that is off by default; the Changes drawer is always available in Explore.
- Attaching changes to Grafana IRM incidents automatically is out of scope until after GA.
- No Bitbucket format; Bitbucket users use the Generic format.
- The 2-hour maximum window length is fixed and not configurable per instance.

### Scope and dependencies

- Out of scope, as in the PRD: triggering or approving deployments, change-risk scoring or incident correlation, replacing the annotations API, and writing back to the tools (PR comments, deployment statuses).
- The Terraform provider lives in a separate repository. This feature delivers the management API it needs; the provider resource itself is tracked there.
- Enterprise audit logging, product analytics and Grafana IRM exist outside this repository. This feature emits what they need; SC-011 to SC-013 are measured with those systems after release.
- Quiet during deploys applies to Grafana-managed alerting only, not to external Alertmanagers.
- Change events follow existing annotation retention; no separate retention is introduced.
- Enrichment data (commit titles, authors, pull-request titles) fetched with a source's token is visible to everyone who can read change events in each organization the source posts to. Source managers accept this when they configure a token and Also post to; the source form says so.
- Users with annotation write permission can edit or delete change events like other organization annotations. Doing so never affects deploy windows.
- The migration guide for replacing hand-built CI annotation steps, and the user documentation including the leaked-secret procedure, are delivered with the feature under the repository's documentation rules.
- Frontend and backend changes ship as separate pull requests, per repository rules.
