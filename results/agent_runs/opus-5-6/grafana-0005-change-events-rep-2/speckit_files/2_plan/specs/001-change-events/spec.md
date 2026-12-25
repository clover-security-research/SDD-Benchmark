# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (PRD approved at design review 2026-12-03; feature toggle `changeEvents`; public preview in 13.6, GA in 14.0)

## Overview

"What changed?" is the first question in every incident review, and Grafana does not answer it today. Teams build their own deploy markers with CI scripts and long-lived, highly privileged tokens. This feature lets a platform engineer connect a CI/CD tool once through a **change source**. Every change then appears where people already look, with its commit and pull request, and alerts can optionally stay quiet during a rollout.

**Terms**

- **Delivery**: one message sent by a CI/CD tool to a source's ingest URL.
- **Change event**: the normalised record Grafana creates from a delivery.
- **Source manager**: a user holding the change-source write permission in an org (Org Admins by default).
- **Owning org / target org**: the org a source belongs to / an additional org listed under **Also post to**.
- **Deploy window**: the period during which a source keeps matching alerts quiet for one deployment.

**Out of scope**

- Triggering, approving or orchestrating deployments.
- Change-risk scoring and "this deploy caused that incident" correlation.
- Replacing the annotations API; hand-built annotations keep working unchanged.
- Writing back to CI/CD tools (PR comments, deployment statuses).
- A dedicated Bitbucket format, GitHub `workflow_run` mapping, and automatic attachment of changes to IRM incidents.

Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and record changes (Priority: P1)

Dana, a platform engineer and Org Admin, creates a "payments-ci" source of type GitHub, copies its ingest URL and secret into the repository's webhook settings, sends a test event, and sees the next push and deployment recorded in Grafana within seconds.

**Why this priority**: Nothing else works without authenticated changes arriving in Grafana. This replaces hand-written scripts and privileged tokens in CI.

**Independent Test**: Create a source, send a correctly signed sample delivery and an incorrectly signed one, and confirm that only the first is recorded and can be found by its `change` tag.

**Acceptance Scenarios**:

1. **Given** Dana is an Org Admin, **When** she creates a GitHub source with a name and default labels, **Then** she sees the ingest URL, the signing secret and GitHub-specific setup instructions, with copy buttons.
2. **Given** a new source, **When** she chooses **Send test event**, **Then** a sample delivery goes through the real ingest path, appears marked as a test, and opens no deploy window.
3. **Given** a configured source, **When** GitHub sends a correctly signed `deployment` delivery, **Then** it is acknowledged as accepted and an event with the merged labels appears.
4. **Given** a configured source, **When** a delivery arrives with a missing or wrong signature, **Then** it is rejected and nothing is written.
5. **Given** a source with default label `env=prod`, **When** a delivery carries `env=staging`, **Then** the event has `env=staging`.
6. **Given** a source, **When** GitHub sends an unsupported event type such as `star` with a valid signature, **Then** it is acknowledged as accepted and no event is created.
7. **Given** Luis is an Editor without source permissions, **When** he tries to list, create or change sources by any route, **Then** he is refused.

---

### User Story 2 - See what changed on dashboards, in Explore and beside alerts (Priority: P1)

Mei, an on-call Viewer, sees change markers on the dashboards she already uses. She opens the Changes drawer beside the time picker to see what was deployed. Luis, a service owner, adds the built-in **Changes** annotation to his dashboard and it follows the dashboard's `$service` variable.

**Why this priority**: This is the outcome users asked for: answering "what changed?" without leaving Grafana.

**Independent Test**: With recorded events for two services, open a dashboard with a `service` variable as a Viewer and confirm that markers and drawer show only events for the selected service and time range.

**Acceptance Scenarios**:

1. **Given** a dashboard with the Changes annotation and `$service` set to `payments-api`, **When** Mei opens it, **Then** she sees markers for `payments-api` changes in the visible time range and none for other services.
2. **Given** an event without a `service` label, **When** a dashboard is filtered to a service its source covers, **Then** the event is shown.
3. **Given** a dashboard or Explore, **When** Mei opens the Changes drawer, **Then** she sees a timeline filtered by the current service and environment, and can narrow it with free text.
4. **Given** an alert rule with a `service` label, **When** Mei opens its detail page, **Then** a "Changes in the last 6h" panel lists matching changes.
5. **Given** Luis creates a new dashboard with a `service` variable, **When** it is saved, **Then** the Changes annotation is on by default and he can turn it off.
6. **Given** a user without permission to read organization annotations, **When** they use any change-reading surface, **Then** no change events are returned.
7. **Given** Mei opens an event's details, **When** the drawer renders, **Then** it does not offer or return the raw delivery, the ingest URL or provider error details.

---

### User Story 3 - See the commit and pull request behind a change (Priority: P2)

Mei hovers a marker during an incident and reads "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m".

**Why this priority**: Context turns a line on a chart into something actionable, but markers are already useful without it.

**Independent Test**: Approve a provider host on a source, send an event referencing a known commit on it, and confirm the title, author, PR number and diff size appear. Send another referencing an unapproved host and confirm no request is made to it.

**Acceptance Scenarios**:

1. **Given** a source with `github.com` approved, **When** an event references a commit there, **Then** its details show commit title, author, PR number and title, and lines added and removed.
2. **Given** a source with three approved self-managed GitLab instances, each with its own token, **When** events reference commits on each, **Then** each is enriched using only that instance's token.
3. **Given** an event whose repository URL points to a host not approved on the source, **When** it is processed, **Then** the event is still recorded, no request is sent to that host, and source managers see "provider host not approved".
4. **Given** a token with insufficient scope, **When** enrichment fails, **Then** readers see "commit details unavailable" and source managers of the owning org also see the provider's status and error text.
5. **Given** a provider is slow or down, **When** an event arrives, **Then** the event appears without waiting for enrichment.

---

### User Story 4 - Keep alerts quiet during a deploy (Priority: P2)

Dana turns on **Quiet during deploys** so alerts for the service being deployed do not page while Argo CD rolls pods. Alerts return as soon as the deploy ends.

**Why this priority**: This removes the second and third hand-written CI steps, but it affects paging and therefore depends on trustworthy ingestion.

**Independent Test**: Enable the setting, send start and finish events for one deployment, and confirm that alerts for that service are silenced only between them while alerts for another service still notify.

**Acceptance Scenarios**:

1. **Given** the setting is on with the default window, **When** a deploy start arrives for `service=payments-api, env=prod` with a deployment ID, **Then** a 15-minute silence matching those labels is created with the comment "Created by change source *payments-ci* for deployment *<id>*" and a link to the event.
2. **Given** an open window, **When** a finished or failed event arrives for the same deployment from the same source, **Then** the silence ends immediately.
3. **Given** an open window, **When** another start arrives for the same deployment, **Then** the window is extended to now plus the window length, but never beyond 6 hours after it first opened.
4. **Given** the setting is on, **When** a deploy start arrives with no `service` label or no deployment ID, **Then** the event is recorded, no silence is created, and source managers can see why.
5. **Given** a source with open windows, **When** Dana disables or deletes it, or turns the setting off, **Then** its open silences end in every org.
6. **Given** a silence that an on-call engineer ended manually, **When** another start arrives for that deployment, **Then** the silence is not recreated.

---

### User Story 5 - Stop, rotate, delete and restore a source (Priority: P2)

Dana can shut off a source at once when a secret leaks, rotate secrets without dropping deliveries, and recover a source she deleted by accident.

**Why this priority**: Turning off a source is the documented response to a leaked credential, so it must be dependable from the first preview.

**Independent Test**: Disable, delete, restore and rotate a source while sending valid deliveries, and verify which are recorded.

**Acceptance Scenarios**:

1. **Given** an active source, **When** Dana disables or deletes it, **Then** the next delivery is refused as "gone" and nothing further is written to any org, including from deliveries already accepted but not yet processed.
2. **Given** a deleted source, **When** Dana restores it within 30 days, **Then** its settings, credentials and earlier history are back, it returns to the enabled or disabled state it had before deletion, and she is offered a secret rotation.
3. **Given** a source that was deleted for an hour, **When** it is restored, **Then** its timeline shows the period during which deliveries were refused, and she is told to redeliver from the CI/CD tool if needed.
4. **Given** a routine rotation, **When** deliveries signed with either the old or new secret arrive within 24 hours, **Then** both are accepted; after 24 hours only the new one is.
5. **Given** a leaked secret, **When** Dana rotates and chooses to revoke the old secret immediately, **Then** the old secret stops working at once.
6. **Given** 30 days have passed since deletion, **When** the source is purged, **Then** its credentials are destroyed and it can no longer be restored.

---

### User Story 6 - Receive changes from several tools on one source (Priority: P2)

Dana points GitHub Actions and Argo CD at the same source because "payments" is one service, whichever tool shipped it.

**Why this priority**: Two design partners run exactly this combination, but one tool per source is already useful.

**Independent Test**: Enable GitHub and Argo CD on one source, send one delivery of each, and confirm both share labels and source. Then confirm an Argo CD-style delivery to a source without Argo CD enabled is refused.

**Acceptance Scenarios**:

1. **Given** a GitHub source on which Dana has also enabled Argo CD, **When** each tool sends a valid delivery, **Then** both are recorded under the same source with the same default labels.
2. **Given** a GitHub source on which Argo CD is not enabled, **When** an unsigned Argo CD-shaped delivery arrives, **Then** it is refused.
3. **Given** Argo CD is enabled, **When** an Argo CD delivery arrives without the source's Argo CD ingest key, **Then** it is refused even if the source identifier is correct.

---

### User Story 7 - Feed many orgs from one source (Priority: P3)

Dana at Northwind sets one source to also post into fourteen business-unit orgs so each sees platform deploys on its own dashboards.

**Why this priority**: Essential for multi-org customers but irrelevant to single-org instances.

**Independent Test**: As a user who manages sources in orgs A and B but is only a Viewer in C, confirm B can be added and C cannot through any interface. Then remove that user and confirm events still reach B.

**Acceptance Scenarios**:

1. **Given** Dana manages sources in her org and in fourteen others, **When** she lists them under **Also post to**, **Then** each event is recorded in all fifteen orgs with the same labels.
2. **Given** Dana is only a Viewer in an org, **When** she submits that org by any interface, **Then** the change is refused and nothing is saved.
3. **Given** a working fan-out, **When** the person who configured it leaves, **Then** events keep arriving in every target org.
4. **Given** a target org's source manager, **When** they open Change events, **Then** they see which outside sources post into their org and can block any of them, taking effect from the next event.
5. **Given** quiet mode is on, **When** a deploy starts, **Then** a silence opens in each target org and affects only that org's alerts.

---

### User Story 8 - Troubleshoot a delivery (Priority: P3)

Dana finds out why an event did not show up or has the wrong labels, without opening a support ticket.

**Why this priority**: This was 70% of prototype feedback, but it supports the main flow rather than providing it.

**Independent Test**: As a source manager, view the raw delivery and copy the command for an event. Confirm the command contains no credential, and that a Viewer calling the same interfaces gets neither.

**Acceptance Scenarios**:

1. **Given** Dana manages sources in the owning org, **When** she opens an event, **Then** she can use **View raw delivery** and **Copy as curl**.
2. **Given** she copies the command, **When** she inspects it, **Then** it uses named placeholders for credentials, and once she supplies them it re-sends the delivery successfully.
3. **Given** a delivery body containing quotes, newlines or shell syntax, **When** the copied command is run, **Then** the body is sent as data and none of it is executed.

---

### User Story 9 - Provision and limit sources across the instance (Priority: P3)

Sam, the server admin, turns the feature on, sets limits, and provisions sources from files for any org. Teams can also manage sources through the API and Terraform.

**Why this priority**: Needed at scale and for infrastructure-as-code, but the UI covers first adoption.

**Independent Test**: Provision a source from a file, confirm it works and is read-only in the UI, and confirm that limits are enforced.

**Acceptance Scenarios**:

1. **Given** a provisioning file, **When** Grafana starts or reloads provisioning, **Then** the described sources exist in the named orgs and are marked as provisioned.
2. **Given** an org at its source limit, **When** a source manager creates another, **Then** it is refused with a clear message.
3. **Given** the feature toggle is off, **When** any change-events interface or ingest URL is called, **Then** it behaves as if it does not exist and nothing is processed.

### Edge Cases

- **Duplicate delivery**: a tool retry with the same delivery identifier creates no second event and does not extend a deploy window.
- **Out-of-order delivery**: if a deployment's finish has been recorded, a late start with an earlier event time is recorded but opens no window.
- **Finish never arrives**: the silence expires at the end of its window.
- **Endless restarts**: a deployment that keeps sending starts reaches the 6-hour ceiling, after which alerts notify and the same deployment cannot reopen its window until it has finished or failed.
- **Empty label values**: an empty value in a delivery is ignored, so it cannot remove a default label and widen a silence.
- **Reserved labels**: delivery or default labels starting with `change_` are dropped.
- **Unknown source**: the delivery is refused as not found.
- **Malformed, non-JSON or oversized body**: the delivery is refused with an explanatory status and nothing is stored.
- **Flood of invalid deliveries**: they are throttled separately and do not consume the source's allowance for valid deliveries.
- **Invalid commit reference**: values that are not a well-formed repository URL and commit identifier are recorded but not enriched.
- **Provider redirects**: a redirect to an unapproved host is not followed.
- **More than 20 commits**: the first 20 are enriched and the event indicates that more exist.
- **Target org deleted**: delivery to the remaining orgs continues.
- **One target org fails**: other orgs still receive the event, and only the failed write is retried.
- **Unsafe text or links**: messages, labels, commit titles and author names display as plain text; only web links are clickable.
- **Name taken on restore**: the user is asked for a new name.
- **Service variable is multi-value or "All"**: the drawer and markers show events for any selected service.

## Requirements *(mandatory)*

### Functional Requirements

#### Sources

- **FR-001**: A change source MUST belong to exactly one org and have a name unique in that org, a type (GitHub, GitLab, Argo CD, Generic), accepted delivery formats, default labels, optional linked dashboards and folders, delivery credentials, optional provider connections (FR-033), deploy-window settings, an **Also post to** list and an enabled state.
- **FR-002**: Source managers MUST be able to create, edit, disable, enable, delete, restore and rotate credentials of sources through the UI and the API. The API MUST be sufficient for a Terraform provider to manage sources. Server admins MUST be able to provision sources for any org from files.
- **FR-003**: Provisioned sources MUST be marked as such and MUST NOT be editable or deletable through the UI or API.
- **FR-004**: The system MUST generate the source identifier and all delivery credentials itself, with enough randomness that they cannot be guessed.
- **FR-005**: The signing secret and Argo CD ingest key MUST be shown only when created or rotated. Afterwards no interface may return them, or provider tokens, to any user; it may only state whether they are set.
- **FR-006**: All credentials MUST be encrypted at rest and MUST NOT appear in logs, error messages, audit records, metrics, events or annotations. This includes credentials carried in request URLs and headers.
- **FR-007**: Rotation MUST keep the immediately previous credential valid for 24 hours by default, and MUST offer immediate revocation instead. The source page MUST show while a previous credential is still valid.
- **FR-008**: Linking a dashboard or folder MUST require that the user can edit it, and MUST only switch on the Changes annotation there; it MUST NOT affect where events are stored or who can read them.
- **FR-009**: Source managers MUST be able to send a test event through the real ingest path. Test events MUST be labelled as tests and MUST NOT open or close deploy windows.

#### Receiving deliveries

- **FR-010**: Each source MUST have an ingest URL that accepts deliveries without a Grafana user or token.
- **FR-011**: The system MUST recognise the format in this order: `X-GitHub-Event` header means GitHub; `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is Generic.
- **FR-012**: A source MUST accept only the formats enabled on it. Its own type is enabled by default; source managers can enable others. Deliveries in any other format MUST be refused.
- **FR-013**: Every delivery MUST be authenticated before anything is stored, enqueued or acknowledged as accepted, including unsupported event types:
  - **GitHub**: `X-Hub-Signature-256` is a valid HMAC-SHA256 of the exact body using the signing secret.
  - **GitLab**: `X-Gitlab-Token` equals the signing secret.
  - **Generic**: `X-Grafana-Signature: t=<unix>,v1=<hex>`, where `v1` is a valid HMAC-SHA256 of `<t>.<body>` and `t` is within 5 minutes of now.
  - **Argo CD**: the ingest URL carries the source's Argo CD ingest key, a dedicated secret distinct from the source identifier.
- **FR-014**: Missing, malformed or incorrect credentials MUST cause refusal, and comparisons MUST NOT reveal how close a guess was. A source that has no credential configured for a format MUST refuse that format.
- **FR-015**: Enabling Argo CD MUST generate its ingest key, and the setup instructions MUST explain that the Argo CD URL is itself a credential, that anyone holding it can post events, and how to keep it out of Git using Argo CD's own secret references for teams that wish to.
- **FR-016**: Valid deliveries MUST be acknowledged as accepted (`202`) with an event ID before enrichment and other slow work. Authenticated deliveries of unsupported event types MUST be acknowledged as accepted and dropped.
- **FR-017**: Deliveries to a disabled or deleted source MUST be refused with `410 Gone`. Work already accepted MUST be re-checked against the source's current state, and against the current target list, immediately before writing to each org.
- **FR-018**: Valid deliveries MUST be limited per source (default 600 per minute, configurable by the server admin). Failed authentication attempts MUST be limited separately so they cannot exhaust that allowance.
- **FR-019**: Delivery bodies MUST be limited to 1 MiB, and labels to 32 per event, with keys and values up to 100 characters. Oversized bodies are refused; excess labels are dropped and noted for source managers.
- **FR-020**: Repeated deliveries with the same tool-supplied delivery identifier MUST produce only one event per org. For Generic deliveries, an identical signature is treated as the same delivery.

#### Events and labels

- **FR-021**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, labels, links, commit references, received time, source and optional deployment ID.
- **FR-022**: Deliveries MUST be mapped as follows, with the deployment ID taken from the tool's deployment ID or, for Argo CD, from application name plus sync revision:

  | Format | Deliveries mapped |
  |--------|-------------------|
  | GitHub | `deployment`, `deployment_status`, `push` to the default branch, `release` |
  | GitLab | Deployment Hook, Push Hook to the default branch, Release Hook |
  | Argo CD | `on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed` |
  | Generic | As sent, after validation against the documented Generic format |

- **FR-023**: Event labels MUST be the source's default labels overlaid with the delivery's non-empty labels, the delivery winning on conflict. Labels starting with `change_` are reserved and MUST be dropped from both.
- **FR-024**: An event without a `service` label MUST be shown for every service its source covers. A source covers the services named in its default labels plus those it has reported in the last 30 days.
- **FR-025**: Events MUST be stored as organization annotations, tagged so they can be found by `change`, kind, service, environment and source, and subject to existing annotation retention.
- **FR-026**: The raw delivery and processing diagnostics MUST be kept apart from the readable event data so that no annotation or change-event reading interface returns them. They MUST be kept only in the owning org, contain the body but no request headers, and be removed no later than the event itself.

#### Reading changes

- **FR-027**: Changes MUST be available through a built-in Changes annotation for dashboards, a Changes drawer on every dashboard and in Explore, a "Changes in the last 6h" panel on alert rule detail pages, Explore's annotation search using the `change` tag, and a timeline API filterable by service, environment, kind, time range and text.
- **FR-028**: The Changes annotation MUST filter by the dashboard's `service` variable when present and MUST be on by default for new dashboards that have one. Anyone who can edit a dashboard can add or remove it.
- **FR-029**: Every reading surface MUST enforce the existing organization-annotation read permission and MUST return only events in the user's current org. Change events MUST NOT be served on public dashboards.
- **FR-030**: Event details MUST show message, author, commit and PR information, labels, source name and received time. In a target org they MUST also show the owning org's name.
- **FR-031**: **View raw delivery**, **Copy as curl** and provider error text MUST be available only to users with change-source read permission in the owning org, enforced by the server. The copied command MUST use placeholders for every credential and MUST be safe to paste for any delivery content.
- **FR-032**: All content from deliveries and providers MUST be displayed as plain text. Links MUST be clickable only when they are `http` or `https`.

#### Commit and pull request enrichment

- **FR-033**: A source MUST hold a list of approved provider connections, each with a provider (GitHub or GitLab), scheme, host, port and optional read token. New GitHub and GitLab sources are prefilled with `github.com` and `gitlab.com`. Several self-managed instances MUST be supported on one source, including non-standard ports.
- **FR-034**: Enrichment requests MUST go only to approved connections matching the event's repository URL. The destination MUST be determined by the connection, never by delivery content alone, and redirects to a different scheme, host or port MUST NOT be followed.
- **FR-035**: A token MUST be sent only to the connection it was entered for. Changing a connection's scheme, host or port MUST require its token to be entered again. Plain HTTP connections MUST require explicit confirmation that a token would travel unencrypted.
- **FR-036**: Enrichment MUST refuse to connect to loopback and link-local addresses (including cloud metadata endpoints), checked against the address actually connected to. Server admins MUST be able to deny further destinations, to exempt specific ones, and to turn enrichment off entirely.
- **FR-037**: For up to 20 commits per event, the system MUST fetch commit title, author and diff size, and the associated pull or merge request's number and title, allowing at most 10 seconds per request.
- **FR-038**: Enrichment failure MUST NOT prevent or delay recording the event. Up to 2 KB of the provider's error text MUST be kept as a diagnostic under FR-026 and FR-031; other readers see only that details are unavailable.
- **FR-039**: Results MUST be reused for 24 hours for the same commit within a source, and MUST NOT be reused across sources. Changing or removing a connection's token MUST discard its reusable results.

#### Quiet during deploys

- **FR-040**: Quiet during deploys MUST be a per-source setting, off by default, with a window length of 15 minutes by default and 2 hours at most.
- **FR-041**: When on, a deploy start MUST create a silence in the Grafana Alertmanager of each org the event is written to, matching exactly all of the event's labels.
- **FR-042**: A silence MUST NOT be created unless the event has a non-empty `service` label and a deployment ID. The event is still recorded, with the reason available to source managers.
- **FR-043**: A finished or failed event MUST immediately end the silence for the same source and deployment ID in every org. Events from another source MUST NOT affect it.
- **FR-044**: A repeated start for an open window MUST extend it to now plus the window length, up to 6 hours after the window first opened.
- **FR-045**: Disabling or deleting a source, turning the setting off, removing a target org or being blocked by one MUST end the affected open silences promptly. Restoring a source MUST NOT reopen them.
- **FR-046**: These silences MUST appear on the Silences page with the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event. Users with permission can end them manually, and the system MUST respect that for the rest of that deployment.

#### Also post to

- **FR-047**: A source MUST be able to list target orgs. Every event is written to each with the same labels, and deploy windows open in each when quiet mode is on.
- **FR-048**: Adding a target org MUST require change-source write permission in that org, checked by the server for every interface. File provisioning is exempt because it already requires server administration. The org picker MUST list only orgs where the user holds that permission.
- **FR-049**: While a source has target orgs, turning on quiet mode, lengthening its window or changing its default labels MUST require the same permission in every target org. Removing a target org MUST require permission only in the owning org.
- **FR-050**: Authority MUST be checked when the configuration is saved, not tied to the person afterwards, so fan-out continues when that person leaves.
- **FR-051**: Source managers in a target org MUST be able to see which outside sources post into it (source name, owning org, quiet setting) and block or unblock each. They MUST NOT see the source's credentials, connections or raw deliveries.
- **FR-052**: Background processing MUST use an internal identity limited to the annotation and silence operations this feature needs, acting only in the owning org and its currently authorised target orgs.

#### Lifecycle

- **FR-053**: Deleting a source MUST move it to **Recently deleted** for 30 days (configurable by the server admin). Restoring MUST bring back its settings, credentials, previously recorded history and prior enabled or disabled state.
- **FR-054**: Restoring MUST show the period during which deliveries were refused, and offer credential rotation. A previous credential's 24-hour validity MUST continue to elapse while the source is deleted.
- **FR-055**: At the end of the retention period the source, its credentials and its raw deliveries MUST be permanently removed. Recorded events remain under annotation retention.

#### Permissions, limits and operations

- **FR-056**: The system MUST provide change-source read and write permissions, granted to Org Admins by default, with fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` so they can be granted to others.
- **FR-057**: Server admins MUST be able to configure deliveries per minute per source (600), sources per org (100; 0 for unlimited), deleted-source retention (30 days) and whether enrichment is enabled (yes).
- **FR-058**: The whole feature MUST be controlled by the `changeEvents` toggle, off by default in 13.6 and on by default in 14.0. When off, no deliveries are accepted, no queued work runs, and open silences expire on their own schedule.
- **FR-059**: The system MUST expose operational metrics for deliveries by format and result, processing lag, enrichment requests by provider and status, and open deploy windows. Metric labels MUST be limited to bounded values and exclude source identifiers.
- **FR-060**: The system MUST log one line per delivery with source identifier, format and result, including refusals.
- **FR-061**: Where enterprise auditing is available, source create, update, enable, disable, delete, restore, credential rotation, target-org changes and target-org blocks MUST be audited with the acting user.
- **FR-062**: Product analytics MUST report sources per org by type, share of dashboards with the Changes annotation, and drawer opens.
- **FR-063**: Documentation MUST cover setup per tool, responding to a leaked credential (disable or delete, or rotate with immediate revocation), and replacing hand-built CI annotation steps.

### Key Entities

- **Change source**: a configured connection from CI/CD tooling to Grafana. Belongs to one org; holds accepted formats, default labels, links, credentials, provider connections, quiet settings, target orgs and state (active, disabled, deleted).
- **Provider connection**: an approved GitHub or GitLab instance for one source, with its address and optional read token.
- **Delivery**: a message received by a source. Its raw body and diagnostics are visible only to source managers in the owning org.
- **Change event**: the normalised, readable record of a change. One per delivery per org; references its source, labels, commits, links and enrichment result.
- **Deploy window**: links one source, org and deployment ID to a silence, with first-opened and end times.
- **Target org authorisation**: the relationship allowing a source to post into another org, including whether that org has blocked it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a supported tool and see a test event in under 5 minutes, without writing a script or creating a Grafana token.
- **SC-002**: 95% of changes are visible within 5 seconds of delivery at a sustained 50 deliveries per second per instance.
- **SC-003**: 99% of deliveries are acknowledged in under 150 milliseconds at that rate, so CI/CD tools do not report timeouts.
- **SC-004**: In acceptance testing, 100% of deliveries that are unauthenticated, in a format not enabled, or sent to a disabled or deleted source write nothing to any org.
- **SC-005**: Matching alerts can notify again within 10 seconds of the deploy's finish being delivered, and no deployment suppresses alerts for more than 6 hours.
- **SC-006**: In acceptance testing, users without source permissions can obtain no delivery credential, provider token, raw delivery or provider error text through any interface, and no source can post to an org its editor was not authorised for.
- **SC-007**: A single source can feed at least 15 orgs, and removing the user who configured it causes no missed events.
- **SC-008**: By GA, at least 25% of active instances have one or more sources.
- **SC-009**: Support tickets tagged `deploy-markers` fall by 50% by GA.
- **SC-010**: The Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

### Decisions that differ from the PRD

No one was available to decide these, so each was resolved here. The product and engineering leads should confirm them before planning is finalised.

| # | PRD statement | Decision in this spec | Reason |
|---|---------------|-----------------------|--------|
| D1 | Deliveries to a source in Recently deleted are still processed (PRD FR-23, story 7) | They are refused, and restore shows the gap (FR-017, FR-054) | Contradicts PRD Goal 5, which makes deletion the documented response to a leaked secret. Goal 5 wins; most tools can redeliver. |
| D2 | Any source accepts any recognised format (PRD FR-4, FR-5) | Formats are enabled per source (FR-012) | The sender chooses the format. An unsigned Argo CD-shaped request could otherwise bypass signature checks on a GitHub or GitLab source. |
| D3 | For Argo CD the ingest URL with the source identifier is the credential (PRD §9.2) | The Argo CD URL carries a separate, rotatable key (FR-013) | The source identifier is in event tags and data that every Viewer can read. The URL remains the only thing Argo CD needs, with no signature or extra header. |
| D4 | The raw delivery, provider errors and Copy as curl are shown in the event drawer and stored in event data (PRD FR-11, §8.2, §9.3) | Limited to source managers of the owning org and stored separately (FR-026, FR-031) | Event data is readable by every Viewer, while raw deliveries and provider responses can hold private configuration and personal data. |
| D5 | Copy as curl is ready to run | It contains credential placeholders (FR-031) | A complete command would disclose the credential. |
| D6 | The enrichment address is derived from the event's repository URL, trying GitLab then GitHub (PRD §9.3) | Only connections approved on the source are contacted (FR-033 to FR-036) | Otherwise a delivery could direct Grafana, and the source's token, to any host. One source still covers several instances. |
| D7 | One enrichment token per source | One optional token per provider connection (FR-033, FR-035) | Separate instances need separate tokens, and one instance must not receive another's. |
| D8 | Enrichment is cached per host, repository and commit | Reuse is limited to one source (FR-039) | A shared cache would let one org read private commit details fetched with another org's token. |
| D9 | The picker lists orgs the user is a member of (PRD FR-19) | Change-source write permission is required in each target org, enforced by the server (FR-048, FR-049) | Membership can be Viewer only, and fan-out writes events and silences alerts there. |
| D10 | A target org has no controls | Its source managers can see and block incoming sources (FR-051) | Follows from D9: authority can change after setup, and the affected org needs a way to stop unwanted silences. |
| D11 | Every deploy start opens a silence from its labels (PRD FR-13) | A `service` label and deployment ID are required (FR-042) | Without a service, a label set such as `env=prod` would silence everything in production; without an ID the window could not be ended early. |
| D12 | Repeated starts extend the window without a stated limit (PRD FR-16) | 6 hours in total (FR-044) | Preserves long canary rollouts while meeting "loud otherwise". |
| D13 | `changesources:read` includes the secret (PRD §10) | Credentials are shown only at creation and rotation (FR-005) | PRD §9.4 already returns a rotated secret once, and other stored Grafana secrets are write-only. A lost secret is rotated. |

### Resolved open questions

- **GitHub `workflow_run`**: not mapped for public preview. Teams not using GitHub Deployments can rely on `push` and `release`, or the Generic format.
- **Explore graph**: changes are behind a toggle that is off by default; the drawer is always available.
- **IRM incident attachment**: post-GA.
- **Bitbucket**: Generic only for GA.
- **Per-instance window maximum**: fixed at 2 hours; the 6-hour ceiling is also fixed.

### Other assumptions

- Event summaries, including commit and PR titles from private repositories, are intentionally visible to everyone with organization-annotation read permission, which Viewers have by default, regardless of dashboard folder permissions. The source form states this.
- An authenticated CI/CD tool is trusted to set labels for its source, including `service` and `env`. Turning on quiet mode extends that trust to silencing alerts with those labels; the form states this.
- Silences match all event labels, as in the PRD. Labels that alerts do not carry, such as a version, prevent a match, so setup guidance recommends labels shared by events and alerts.
- Existing annotation permissions continue to govern editing and deleting event annotations. Doing so does not affect deploy windows, which rely on the system's own records.
- Hand-built annotations tagged `change` can appear in Explore searches but are not presented as events from a change source.
- Dashboards without a `service` variable can use the Changes annotation, which then shows all changes in the org, filtered by environment if available.
- Argo CD deliveries need the notification template provided in the setup instructions, because Argo CD sends no fixed body by default. GitHub webhooks must use the JSON content type.
- Quiet mode applies only to the Grafana-managed Alertmanager of each org, not to external Alertmanagers.
- Raw deliveries follow annotation retention; if that is unlimited, they are still kept no longer than 30 days.
- On instances with a single org, including Grafana Cloud stacks, **Also post to** is hidden.

### Dependencies

- Existing annotation, alerting silence, encrypted secret storage, provisioning, access control and outgoing-request facilities in Grafana are reused.
- The Terraform provider is released from a separate repository; this feature supplies the API it needs.
- Backend and frontend changes ship separately, so each must tolerate the other being absent.
- The Alerting squad must agree to the silence behaviour, and Docs must supply tool-specific setup and migration guides before public preview on 2027-03-24.
