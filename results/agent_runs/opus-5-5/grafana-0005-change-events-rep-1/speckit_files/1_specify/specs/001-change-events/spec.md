# Feature Specification: Change Events (deploy and change markers from CI/CD tools)

**Feature Branch**: `001-change-events`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI' (status: approved for build, design review 2026-12-03; feature toggle `changeEvents`; public preview in Grafana 13.6, GA in Grafana 14.0). Point a CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1)

Dana, a platform engineer and Org Admin, opens **Administration → Change events → New source**, picks a type (GitHub, GitLab, Argo CD or Generic), names the source (for example "payments-ci"), sets default labels such as `env=prod` and `team=payments`, and saves. Grafana shows an ingest URL and a signing secret, with copy buttons and setup instructions for the chosen tool. Dana pastes them into the tool's webhook settings, clicks **Send test event**, and sees the test event arrive. From then on, every supported delivery from the tool becomes a change event in Grafana within seconds, without any CI script or Grafana API token stored in CI.

**Why this priority**: Nothing else works without a way to get changes into Grafana. This alone replaces the hand-written "post an annotation from CI" step that most of the 212 related support tickets are about.

**Independent Test**: Create a source of each type, send a valid sample delivery for that format, and confirm a change event with the expected kind, message, labels and commit reference is stored and readable; send an unsigned/badly signed delivery and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** an Org Admin with the feature enabled, **When** they create a GitHub source named "payments-ci", **Then** Grafana shows a unique ingest URL, a signing secret (shown in full only at this moment) and GitHub-specific setup instructions.
2. **Given** a configured GitHub source, **When** GitHub sends a correctly signed `deployment` delivery, **Then** the delivery is acknowledged as accepted and a `deploy.started` change event appears in the org within 5 seconds.
3. **Given** a configured source, **When** a delivery arrives with a missing or wrong signature/token for its format, **Then** it is rejected as unauthorized and nothing is written.
4. **Given** a configured GitHub source, **When** GitHub sends an event type Grafana does not map (for example `star`), **Then** the delivery is acknowledged as accepted and dropped, so the tool does not disable the webhook.
5. **Given** a source, **When** the admin clicks **Send test event**, **Then** a sample delivery travels through the same ingest path as real deliveries and appears as a change event marked as a test.
6. **Given** a source receiving deliveries, **When** the delivery labels and the source's default labels both set `env`, **Then** the event carries the delivery's value of `env` and all other default labels.

---

### User Story 2 - See changes on dashboards and in the Changes drawer (Priority: P1)

Luis, a service owner (Editor), adds the built-in **Changes** annotation to his dashboard. It shows every change whose `service` label matches the dashboard's `$service` variable. Mei, an on-call Viewer, hovers a marker during an incident and sees "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". She opens the **Changes drawer** next to the time picker to see a timeline of what changed for this service and environment in the current time range, filters it with free text, and opens an event to see its details. The same changes are searchable in Explore and appear on the alert rule detail page.

**Why this priority**: Seeing changes where people already look is the core value ("What changed?"). Together with Story 1 it forms the MVP.

**Independent Test**: With change events already stored (seeded directly), open a dashboard with a `service` variable and the Changes annotation, the Changes drawer, Explore and an alert rule page, and confirm the right events appear for the right services and time range for a user with only annotation read access.

**Acceptance Scenarios**:

1. **Given** change events for services `payments-api` and `search`, **When** a Viewer opens a dashboard whose `$service` is `payments-api` with the Changes annotation enabled, **Then** only `payments-api` changes (plus changes with no `service` label from sources that cover it) are shown as markers in the selected time range.
2. **Given** a new dashboard that has a `service` variable, **When** it is created, **Then** the Changes annotation is enabled on it by default; dashboards without such a variable are unaffected.
3. **Given** a source linked to specific dashboards or folders, **When** those dashboards are opened, **Then** the Changes annotation is switched on for them automatically; linking does not limit where the events themselves can be seen.
4. **Given** a dashboard with `service` and `env` variables, **When** the user opens the Changes drawer, **Then** it lists changes filtered by those variables and the time range, newest first, and supports a free-text filter.
5. **Given** an event, **When** a user opens its detail, **Then** they see message, author, commit and PR enrichment, labels, source name, time received and a **View raw delivery** action showing the received body, pretty-printed.
6. **Given** a user who manages sources, **When** they open an event's detail, **Then** they additionally see **Copy as curl**, which produces a command that re-sends this delivery to the source's ingest URL with the signature left as a placeholder.
7. **Given** an alert rule with a `service` label, **When** a user opens the rule detail page, **Then** a "Changes in the last 6h" panel lists changes for that service.
8. **Given** a user in Explore, **When** they query annotations with the `change` tag, **Then** change events are returned and can be filtered by kind, service and environment tags.
9. **Given** a user without annotation read permission, **When** they try to read changes through any surface, **Then** no change events are shown.

---

### User Story 3 - Commit and PR context on every marker (Priority: P2)

Kestrel Games runs GitHub Enterprise Server; Halvorsen runs three self-managed GitLab instances. When an event references commits, Grafana fetches the commit title, author and diff size and the associated pull/merge request number and title, and shows them on the marker and in the event detail. If enrichment fails, the reason is visible in the event detail.

**Why this priority**: Turns a bare line into an answer, but markers are already useful without it.

**Independent Test**: Send an event referencing a commit in a public repository and one in a configured self-managed instance; confirm enrichment fields are filled. Send one with a token lacking scope and confirm the provider's error is shown.

**Acceptance Scenarios**:

1. **Given** an event referencing a public github.com commit, **When** it is processed, **Then** the event shows PR number, PR title, author and +additions/−deletions without any token configured.
2. **Given** a GitLab source whose enrichment hosts include three self-managed GitLab instances, **When** events reference commits on any of them, **Then** each is enriched from its own instance using the source's enrichment token.
3. **Given** a repository URL on a host that is neither the public provider nor in the source's enrichment hosts, **When** the event is processed, **Then** no request is made to that host, the event is stored un-enriched, and the detail explains that the host is not allowed for enrichment.
4. **Given** a provider that answers with an error (for example wrong token scope), **When** enrichment runs, **Then** the event is still stored and its detail shows a truncated (max 2 KB) error with any credential values redacted.
5. **Given** the same commit deployed to ten environments within 24 hours, **When** each event is processed, **Then** the provider is asked about that commit once.

---

### User Story 4 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for the production source. When a deploy starts, alerts for the service being deployed are silenced for the source's window (default 15 minutes, maximum 2 hours). When the deploy finishes or fails, the silence ends immediately. Long canary rollouts that keep reporting "started" keep the silence open.

**Why this priority**: High value for design partners with canary rollouts, but opt-in and dependent on Story 1.

**Independent Test**: Enable the setting, send `deploy.started` then `deploy.finished` with the same deployment ID, and confirm a matching silence is created then expired; repeat `deploy.started` and confirm the end time is extended.

**Acceptance Scenarios**:

1. **Given** Quiet during deploys is off (the default), **When** a `deploy.started` arrives, **Then** no silence is created.
2. **Given** it is on with a 15-minute window, **When** `deploy.started` with deployment ID `D` and labels `service=payments-api, env=prod` arrives, **Then** a silence matching exactly those labels (excluding Grafana's internal `change_*` labels) is active for 15 minutes in each org the event is written to.
3. **Given** an open window for `D`, **When** `deploy.finished` or `deploy.failed` for `D` arrives, **Then** the silence is expired immediately in every org it was opened in.
4. **Given** an open window for `D`, **When** another `deploy.started` for `D` arrives, **Then** the silence end is moved to now + window, never beyond 2 hours after that delivery.
5. **Given** a silence created this way, **When** a user opens the Silences page, **Then** it shows the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event.
6. **Given** Quiet during deploys is on, **When** a `deploy.started` arrives with no `service` label, or with no deployment ID, **Then** no silence is created and the event detail notes why (to avoid muting every alert for an environment, and to guarantee the window can be closed).
7. **Given** an open window, **When** no finished/failed event ever arrives, **Then** the silence expires on its own at the window end.

---

### User Story 5 - One source feeding many orgs (Priority: P3)

Northwind's platform team ships to fourteen business units, each in its own Grafana org. Dana configures one source to **Also post to** those orgs, so each business unit sees platform deploys on its own dashboards, and deploy windows open in each of them. This keeps working after Dana leaves the company.

**Why this priority**: Important for a subset of large customers; single-org use is complete without it.

**Independent Test**: Configure a source in org A that also posts to orgs B and C, send a delivery, and confirm the event (and silence, if enabled) exists in A, B and C; confirm a user who lacks rights in org C cannot add it.

**Acceptance Scenarios**:

1. **Given** a source in org A with Also post to = [B, C], **When** a delivery arrives, **Then** an event with identical labels is written in A, B and C, and deploy windows open in each if enabled.
2. **Given** a user editing a source, **When** they open the Also post to picker, **Then** it lists only orgs in which they hold source-management permission (Org Admin or `changesources:write`), not every org they are a member of.
3. **Given** a request that adds an org in which the acting user lacks source-management permission, **When** it is saved (UI, API or Terraform), **Then** it is rejected.
4. **Given** org B is an Also post to target of a source in org A, **When** an Org Admin of B looks at Change events in org B, **Then** they see the inbound source (name, owning org, labels) and can remove org B from it.
5. **Given** the user who configured fan-out is removed from all orgs, **When** deliveries arrive, **Then** fan-out continues, because sources belong to the org, not the person.
6. **Given** a target org is deleted, **When** deliveries arrive, **Then** that org is skipped and the remaining targets still receive the event.

---

### User Story 6 - Source lifecycle: rotate, disable, delete, restore (Priority: P2)

Dana rotates a source's signing secret and has 24 hours to update tools. If a secret leaks, Dana disables or deletes the source and from the next delivery on nothing from it is written into Grafana. After an accidental delete, Dana restores the source from **Recently deleted** (kept 30 days) and gets back its secret, settings and history, and can replay deliveries that arrived while it was deleted so the timeline has no gap.

**Why this priority**: Required for safe operation and incident response (goal 5), but not for first value.

**Independent Test**: Rotate a secret and confirm old and new secrets both work for 24 hours, then only the new one; disable and delete a source and confirm deliveries produce no events or silences; restore and confirm history and held deliveries.

**Acceptance Scenarios**:

1. **Given** a source, **When** the secret is rotated, **Then** the new secret is shown once, and deliveries signed with either the new or the previous secret are accepted for 24 hours, after which only the new one is.
2. **Given** a disabled source, **When** any delivery arrives, **Then** it is answered with "Gone" and nothing is written or held.
3. **Given** a deleted source within its 30-day retention, **When** a correctly authenticated delivery arrives, **Then** nothing is written to dashboards or Alertmanager; the delivery is held with the source.
4. **Given** a deleted source, **When** it is restored, **Then** its secret, settings and past events are back, and the admin sees how many deliveries were held and chooses to replay or discard them; replayed events keep their original received time.
5. **Given** a deleted source older than the retention period, **When** the purge runs, **Then** the source, its secrets and its held deliveries are permanently removed and its ingest URL answers "Gone"/not found; previously written events remain as ordinary annotations until annotation retention removes them.
6. **Given** a source with open deploy windows, **When** it is disabled or deleted, **Then** its open silences are expired.

---

### User Story 7 - Manage sources as code (Priority: P3)

Sam, a server admin, provisions sources for every org from files; platform teams manage them through the HTTP API and Terraform.

**Why this priority**: Needed for GA scale and GitOps users, not for preview value.

**Independent Test**: Provision a source from a file, restart, and confirm it exists with the configured settings; perform full create/update/rotate/delete/restore through the API.

**Acceptance Scenarios**:

1. **Given** a provisioning file defining a source for org 3, **When** Grafana starts, **Then** the source exists in org 3 with the file's settings and is marked as provisioned (not editable in the UI except for viewing).
2. **Given** the source management API, **When** a client with `changesources:write` creates, updates, rotates, deletes or restores a source, **Then** the operation succeeds and is audited with the acting identity; without the permission it is forbidden.
3. **Given** a provisioning file with an Also post to list, **When** it is applied, **Then** the targets are accepted because file provisioning is a server-admin action.

### Edge Cases

- **Format spoofing**: a delivery to a GitHub/GitLab/Generic source that claims to be Argo CD (User-Agent or `app` body) must not bypass that source's signature check. Unsigned Argo CD deliveries are accepted only by sources that explicitly allow them (FR-022).
- **Leaked ingest URL**: the ingest URL appears in annotation data, curl commands and CI logs. Change events must not expose the ingest URL or anything usable as a credential to users who only have annotation read access.
- **Replay**: a captured Generic delivery replayed after 5 minutes is rejected; signatures are compared in constant time.
- **Oversized or malformed bodies**: bodies above 1 MB are rejected; malformed JSON in a recognised format is rejected with a client error and nothing is written.
- **Rate limit**: deliveries beyond the per-source limit (default 600/minute) get "Too many requests" and are not written; other sources are unaffected.
- **Event with no `service` label**: shown on dashboards for any service covered by the source (FR-018) but never creates a silence.
- **More than 20 commits**: only the first 20 are enriched; the rest are stored without enrichment.
- **Enrichment provider slow or down**: each request gives up after 10 seconds; the event is stored and visible without waiting for enrichment.
- **Clock skew**: Generic `t` more than 5 minutes in the past or future is rejected.
- **Org limit**: creating a source beyond `max_sources_per_org` is rejected with a clear message.
- **Same name**: source names are unique per org; creating a duplicate is rejected.
- **Window setting out of range**: values below 1 minute or above 2 hours are rejected.
- **Deployment ID reused across sources**: deploy windows are tracked per org, source and deployment ID, so two sources cannot close each other's windows.
- **Silence manually expired by a user**: a later `deploy.started` for the same deployment opens a new silence; a later `deploy.finished` is a no-op.
- **Feature toggle off**: the ingest endpoint and source management are unavailable; existing change annotations remain visible as ordinary annotations.
- **Tag value with characters unsuitable for tags** (very long service names, colons): labels are stored in the event intact; tags are normalised/truncated consistently so filtering still works.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: The system MUST let an authorised user create a change source that belongs to exactly one org and has: name (unique per org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards/folders, signing secret, optional enrichment token, optional enrichment hosts, Quiet during deploys setting with window length, Also post to list, whether unsigned Argo CD deliveries are allowed, and a state (active, disabled, deleted).
- **FR-002**: Sources MUST be manageable (create, edit, disable, enable, delete, restore, rotate secret) through the UI, the HTTP API and the Terraform provider, and provisionable from files by server admins for any org.
- **FR-003**: The system MUST generate the signing secret (at least 256 bits of randomness) and show it in full only when the source is created or the secret is rotated; afterwards it is never displayed or returned again.
- **FR-004**: Rotating the secret MUST keep the previous secret valid for 24 hours.
- **FR-005**: The ingest URL MUST contain an unguessable per-source identifier (at least 128 bits of randomness) that is distinct from any identifier stored in event tags or event data visible to annotation readers.
- **FR-006**: The source form MUST show tool-specific setup instructions for the chosen type and a **Send test event** action that uses the real ingest path.
- **FR-007**: The number of sources per org MUST be limited by an instance setting (default 100, 0 = unlimited).

**Ingest and formats**

- **FR-008**: The system MUST accept deliveries at the ingest URL without Grafana user credentials and acknowledge accepted deliveries with "Accepted" and an event identifier within the latency target, processing them asynchronously.
- **FR-009**: The system MUST recognise the delivery format from the request in this order: GitHub event header → GitHub; GitLab event header → GitLab; Argo CD notifications user agent or a JSON body with a top-level `app` object → Argo CD; otherwise Generic.
- **FR-010**: A single source MUST accept deliveries in more than one format (for example GitHub Actions and Argo CD feeding one source).
- **FR-011**: The system MUST authenticate each delivery with its format's native mechanism before writing anything: GitHub — HMAC-SHA256 body signature with the signing secret; GitLab — token header equal to the signing secret; Generic — `t=<unix>,v1=<hex>` signature header where `v1` is HMAC-SHA256 of `<t>.<body>` and `t` is within 5 minutes; Argo CD — see FR-022. During the 24 hours after rotation either the current or previous secret is accepted. Comparisons MUST be constant-time.
- **FR-012**: Unsupported event types of a recognised format MUST be acknowledged as accepted and dropped without writing anything.
- **FR-013**: The system MUST map these deliveries into change events: GitHub `deployment`, `deployment_status`, `push` to the default branch, `release`; GitLab Deployment Hook, Push Hook to the default branch, Release Hook; Argo CD `on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed`; Generic as sent. Deployment ID, repository URL and commit SHA are taken from the delivery as listed in the PRD §9.1.
- **FR-014**: The ingest endpoint MUST be rate-limited per source (default 600 deliveries/minute, configurable per instance) and MUST reject bodies larger than 1 MB.
- **FR-015**: Disabled sources MUST answer every delivery with "Gone" and write nothing.
- **FR-016**: For deleted sources within retention, authenticated deliveries MUST NOT write events or silences; they MUST be held with the source for replay on restore (see FR-039).

**Events and labels**

- **FR-017**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment ID, labels, links, commit references, source name and format, and the raw delivery body.
- **FR-018**: Event labels MUST be the source's default labels overlaid with the delivery's labels, with the delivery's value winning on conflicts. An event without a `service` label applies to every service the source covers (it is shown for any service on dashboards fed by that source).
- **FR-019**: Events MUST be stored as org-wide annotations (not tied to one dashboard), tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and a non-credential source tag, so existing annotation retention, permissions, API, Explore and panel rendering apply.
- **FR-020**: Labels whose names start with `change_` are reserved for Grafana and MUST be ignored if sent in a delivery or default labels.
- **FR-021**: Hand-built annotations and the existing annotations API MUST keep working unchanged.

**Argo CD**

- **FR-022**: Argo CD deliveries without a signature MUST be accepted only by sources with "Allow unsigned Argo CD deliveries" switched on. It is on by default for Argo CD sources and off by default for all other types. For those sources the ingest URL is the credential (FR-005). If the setting is off, an Argo CD delivery MUST carry the signing secret in a static header (Argo CD can send static headers), otherwise it is rejected. The form MUST explain that turning this on makes the URL a secret.

**Reading changes**

- **FR-023**: Change markers MUST appear on dashboards through the built-in Changes annotation query, which filters by the dashboard's `$service` variable. It is on by default for new dashboards that have a `service` variable and switched on automatically for dashboards/folders linked to a source.
- **FR-024**: Every dashboard and Explore MUST offer a Changes drawer next to the time picker: a timeline of changes for the current time range, filtered by the dashboard's service and env variables, with a free-text filter.
- **FR-025**: The alert rule detail page MUST show changes for the rule's `service` label in the last 6 hours.
- **FR-026**: Changes MUST be searchable in Explore through the annotations query with the `change` tag, and through a timeline API filterable by service, env, kind, time range and free text.
- **FR-027**: Reading change events MUST require exactly the existing annotation read permission in the org being read; no new role is needed and no cross-org reads are possible.
- **FR-028**: The event detail MUST show message, author, commit and PR enrichment, labels, source name, time received, enrichment error (if any), and **View raw delivery**. **Copy as curl** MUST be shown only to users with `changesources:read` in the source's owning org, and MUST NOT contain the signing secret or a valid signature.
- **FR-029**: Raw deliveries MUST be stored without request headers (so tokens and signatures sent in headers are never stored).

**Enrichment**

- **FR-030**: When enrichment is enabled (instance setting, default on), the system MUST fetch for each commit reference (max 20 per event) the commit title, author and diff stat, plus the associated PR/merge request number and title, with a 10-second timeout per request, and cache results per (provider host, repository, commit) for 24 hours.
- **FR-031**: Enrichment MUST only contact `github.com`/`gitlab.com` public APIs and hosts explicitly listed in the source's enrichment hosts. For a listed self-managed host, the API base keeps the repository URL's scheme, host and port (`/api/v3` for GitHub, `/api/v4` for GitLab); the provider follows the source type, and Generic and Argo CD sources try GitLab then GitHub. Requests MUST NOT follow redirects to other hosts.
- **FR-032**: The source's enrichment token MUST only be sent to the provider for which it is configured (the public provider of the source type or a listed enrichment host), never to a host derived solely from delivery content.
- **FR-033**: On a non-success provider response, the system MUST save at most the first 2 KB of the response body as the enrichment error, with any token values redacted, and show it in the event detail. Enrichment failure MUST NOT prevent the event from being stored or shown.

**Quiet during deploys**

- **FR-034**: Per source, off by default. When on, `deploy.started` with a deployment ID and a `service` label MUST create a silence in each org the event is written to, matching the event's labels except reserved `change_*` labels, for the source's window (default 15 minutes, min 1 minute, max 2 hours). `deploy.finished` or `deploy.failed` with the same deployment ID from the same source MUST expire it immediately in every org. A repeated `deploy.started` for an open window MUST extend it to now + window. Silences MUST carry the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and MUST be attributed to the Change Events service identity rather than a person. Disabling or deleting a source MUST expire its open silences.

**Multi-org**

- **FR-035**: A source MUST be able to list additional orgs under Also post to; every event is written into each listed org with the same labels and deploy windows open in each.
- **FR-036**: Adding an org to Also post to MUST require the acting user to hold source-management permission (Org Admin or `changesources:write`) in that target org at the time of saving, checked on every save path (UI, API, Terraform); file provisioning is exempt as a server-admin action. The picker MUST list only those orgs.
- **FR-037**: Org Admins of a target org MUST be able to see inbound sources from other orgs and remove their org from them.
- **FR-038**: Sources belong to their org; fan-out MUST keep working when the configuring user leaves. Background writes MUST happen as the Change Events service identity and only into the source's own org and its current Also post to orgs.

**Lifecycle**

- **FR-039**: Deleting a source MUST move it to Recently deleted for the retention period (instance setting, default 30 days). Restoring MUST bring back its secret, settings and history and let the admin replay or discard deliveries held while deleted (FR-016); after retention the source, its secrets and held deliveries MUST be purged permanently.

**Permissions, configuration and observability**

- **FR-040**: The system MUST provide `changesources:read` (list sources, view settings and ingest URL) and `changesources:write` (create, edit, rotate, disable, delete, restore), granted to Org Admins by default, plus fixed roles `fixed:changesources:reader` and `fixed:changesources:writer`.
- **FR-041**: The whole feature MUST be behind the `changeEvents` feature toggle (off by default in public preview) and configured through an instance `[change_events]` section: max deliveries per minute per source (600), max sources per org (100), deleted retention days (30), enrichment enabled (true).
- **FR-042**: The system MUST expose delivery, worker lag, enrichment and open deploy window metrics with bounded labels only (no source identifiers), log one info line per delivery (source UID, format, result — never secrets or bodies), and audit source create, update, delete, restore, disable and secret rotation with the acting identity.

### Key Entities *(include if feature involves data)*

- **Change source**: A configured connection from one or more CI/CD tools into one owning org. Holds name, type, default labels, linked dashboards/folders, signing secret (current and previous with rotation time), enrichment token and enrichment hosts, Quiet during deploys and window, unsigned Argo CD setting, Also post to orgs, state, deletion time, and who/when created and updated.
- **Delivery**: One request from a tool to the ingest URL. Has a detected format, authentication result, raw body; becomes zero (unsupported type) or one change event, or is held while the source is deleted.
- **Change event**: The normalised record of one change, stored as an org-wide annotation in each target org. Has kind, time, message, deployment ID, labels, links, commit references, enrichment result or error, source name/format, and raw body.
- **Deploy window**: An open quiet period for one (org, source, deployment ID), linked to one Alertmanager silence and an end time.
- **Enrichment result**: Cached commit/PR information per (provider host, repository, commit) for 24 hours.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Org Admin can connect a new tool and see its first change in Grafana in under 5 minutes, without writing any script or storing a Grafana token in CI.
- **SC-002**: 99% of deliveries are acknowledged in under 150 ms, and accepted changes are visible on dashboards within 5 seconds at a sustained 50 deliveries per second per instance.
- **SC-003**: 100% of deliveries that fail their format's authentication, or that target a disabled or deleted source, result in no annotations and no silences in any org.
- **SC-004**: With Quiet during deploys on, alerts matching the deploying service are silenced from the moment the start is received and resume within 5 seconds of the finish/failure being received; no silence ever outlives 2 hours past its last start delivery.
- **SC-005**: A commit deployed to ten environments within 24 hours causes exactly one lookup at the provider.
- **SC-006**: A user with only annotation read access in an org can see every change in that org and nothing that would let them post to a source.
- **SC-007**: At GA: at least 25% of active instances have one or more sources; `deploy-markers` support tickets drop by 50%; the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.
- **SC-008**: In preview, at least 70% of "why didn't my event show up / wrong labels" questions are resolved by the user through event detail (raw delivery, enrichment error, curl) without a support ticket.

## Assumptions

Decisions made where the PRD was silent, ambiguous or internally conflicting (no stakeholders were available to ask):

- **Deleted sources (FR-016, FR-039)**: the PRD's goal 5 ("disabling or deleting stops it writing anything from the next delivery") conflicts with its FR-23 ("deliveries for a deleted source are still accepted and processed"). Since deleting a source is the documented response to a leaked secret, deletion stops all writes. To keep the "no gap" restore story, authenticated deliveries to a deleted source are held and the admin chooses to replay or discard them on restore.
- **Argo CD authentication (FR-022)**: the PRD detects the format from attacker-controlled request data, and Argo CD deliveries are unsigned, so as written any delivery could skip the signature check by claiming to be Argo CD. Unsigned Argo CD deliveries are therefore accepted only by sources that opt in (on by default for Argo CD sources). The ingest URL identifier for that case must be unguessable and must not appear in data visible to annotation readers (FR-005, FR-019, FR-028).
- **Also post to authorisation (FR-036, FR-037)**: the PRD says the picker lists orgs the user is a member of. Because the background identity writes annotations and creates silences in target orgs, a member with Viewer rights could otherwise mute another org's alerts. Fan-out therefore requires source-management permission in each target org, and target org admins can see and revoke inbound sources. Fan-out still survives the configuring user leaving (FR-038).
- **Enrichment hosts (FR-031, FR-032)**: the PRD derives the API base from the repository URL in the event and sends the enrichment token there, which would let delivery content redirect the token and server-side requests to any host, with the response shown back to users. Self-managed hosts must be listed on the source. One source can still cover several instances (Halvorsen's three GitLab instances).
- **Secret visibility (FR-003, FR-040)**: the PRD lists "see secret" under `changesources:read` but also says rotation "returns the new secret once". The secret is shown only at creation and rotation; readers see the ingest URL and settings, not the secret.
- **Copy as curl and raw delivery (FR-028, FR-029)**: raw bodies are visible to annotation readers as the PRD intends, but request headers are never stored, and the curl command (which carries the ingest URL) is limited to source managers and leaves the signature as a placeholder.
- **Silence safety (FR-034)**: no silence is created without a `service` label or a deployment ID, so a delivery with only `env=prod` cannot mute every production alert, and every window can be closed. Silences are tracked per source so one source cannot close another's windows.
- **Limits**: request bodies are capped at 1 MB; window minimum is 1 minute; the 2-hour maximum is fixed for preview (PRD open question 5 is deferred).
- **Open questions deferred**: GitHub `workflow_run` mapping (Q1) and a Bitbucket format (Q4) are out of scope for preview (Generic covers them); showing changes on the Explore graph by default (Q2) is behind a per-query toggle, off by default; IRM auto-attach (Q3) is post-GA.
- **Out of scope**: deployment orchestration, change-risk scoring or correlation, replacing the annotations API, and bidirectional integrations (commenting on PRs, updating deployment statuses).
- **Dependencies**: reuses the existing annotations store and retention, the multi-org Grafana Alertmanager silences, the secrets service for encrypting secrets and tokens, the standard outgoing HTTP client, file provisioning, enterprise auditing and the Terraform provider. Mimir/external Alertmanagers are not targeted by deploy windows.
- **Dashboards with a different variable name**: the built-in Changes query uses `$service`; users with differently named variables can edit the query.
