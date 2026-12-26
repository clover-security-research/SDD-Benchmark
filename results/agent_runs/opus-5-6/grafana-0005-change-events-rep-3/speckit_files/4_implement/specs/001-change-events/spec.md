# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Approved for build, design review 2026-12-03; feature toggle `changeEvents`; public preview in 13.6, GA in 14.0.)

**Reading note**: Where this specification departs from the PRD, the change and its reason are listed under [Deviations from the PRD](#deviations-from-the-prd). The specification takes precedence for planning.

## User Scenarios & Testing *(mandatory)*

Personas: **Dana**, platform engineer (Org Admin); **Luis**, service owner (Editor); **Mei**, on-call engineer (Viewer); **Sam**, Grafana server admin; and the **CI/CD tool**, which has no Grafana user.

### User Story 1 - Connect a CI/CD tool and receive changes (Priority: P1)

Dana creates a change source, pastes its ingest URL and secret into the tool's webhook settings, and sees the next push or deployment recorded in Grafana within seconds, without writing a script or issuing a Grafana token.

**Why this priority**: Nothing else in the feature has data to work with until deliveries arrive and can be trusted.

**Independent Test**: Create a GitHub source, send a signed deployment delivery, and confirm one change event with the right kind, time and labels is recorded. Repeat with a bad signature and confirm nothing is recorded.

**Acceptance Scenarios**:

1. **Given** Dana can manage sources, **When** she creates "payments-ci" of type GitHub with default labels `env=prod` and `team=payments`, **Then** she sees the ingest URL, a generated secret and GitHub-specific instructions, and is told that the secret will not be shown again.
2. **Given** an active source, **When** a correctly signed delivery arrives, **Then** the tool receives an "accepted" response and the event is recorded with the source's default labels overlaid by the delivery's labels.
3. **Given** an active source, **When** a delivery has a missing, wrong or expired credential, **Then** it is rejected and nothing is recorded.
4. **Given** an active source, **When** an authenticated delivery has an unsupported event type (for example GitHub `star`), **Then** it is acknowledged and no event is recorded.
5. **Given** a new source, **When** Dana selects **Send test event**, **Then** a clearly marked test event travels the real ingest path, appears in her org only, and opens no deploy window.
6. **Given** a user without source-management permission, **When** they try to list or change sources, **Then** they are refused.

---

### User Story 2 - See what changed on dashboards (Priority: P1)

Luis adds the built-in **Changes** annotation to his dashboard. Mei sees markers for the dashboard's service in the time range she is viewing, and opens the Changes drawer for the timeline.

**Why this priority**: This answers "what changed?" and, with Story 1, is the minimum viable product.

**Independent Test**: With events for two services recorded, open a dashboard whose `service` variable selects one of them as a Viewer; confirm only the relevant markers and timeline entries appear.

**Acceptance Scenarios**:

1. **Given** events for `payments-api` and `search`, **When** Mei opens a dashboard with `$service` set to `payments-api`, **Then** only `payments-api` changes, and service-less changes that apply to it, are shown.
2. **Given** a new dashboard with a `service` variable, **When** it is created, **Then** the Changes annotation is on by default and can be turned off.
3. **Given** Mei opens the Changes drawer on a dashboard or in Explore, **When** she types in the free-text filter, **Then** the timeline narrows to matching changes within the current time range, service and environment.
4. **Given** an alert rule with a `service` label, **When** Mei opens its detail page, **Then** she sees that service's changes from the last 6 hours.
5. **Given** a user who cannot read organization annotations, **When** they open any of these views, **Then** no change events are returned.
6. **Given** a dashboard shared publicly with annotations enabled, **When** an unauthenticated visitor opens it, **Then** no change events are shown.

---

### User Story 3 - Understand a change without leaving Grafana (Priority: P2)

Mei hovers over a marker and reads "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m".

**Why this priority**: Context is what makes a marker better than a hand-built "deploy" annotation, but markers are useful without it.

**Independent Test**: Record an event that references a known commit on an approved provider; confirm title, author, PR and diff size appear. Repeat with a repository on an unapproved host and confirm no request is sent to it.

**Acceptance Scenarios**:

1. **Given** a source with a valid enrichment token for its provider, **When** an event references a commit there, **Then** the event shows the commit title, author, PR or merge request number and title, and diff size.
2. **Given** an event whose repository is on a host not approved for the source, **When** it is processed, **Then** no request or token is sent to that host, the event is still recorded, and its detail says that the provider is not configured.
3. **Given** a source with three self-managed GitLab instances configured, each with its own token, **When** events arrive from all three, **Then** each is enriched using only the token configured for its own instance.
4. **Given** the provider refuses or fails a request, **When** Mei opens the event, **Then** she sees a plain reason such as "access denied", while a source manager can also see an excerpt of the provider's reply.

---

### User Story 4 - Stop and restore a source (Priority: P2)

A webhook secret leaks. Dana disables or deletes the source and it immediately stops writing to Grafana. Separately, after an accidental delete, she restores a source with its settings and history.

**Why this priority**: This is the documented incident response for a leaked credential and must exist before outside tools are connected in production.

**Independent Test**: Delete a source, send a valid delivery and confirm that it is refused and nothing is written; restore the source and confirm that deliveries work again and earlier events are intact.

**Acceptance Scenarios**:

1. **Given** an active source, **When** Dana disables or deletes it, **Then** the next delivery receives "gone", nothing is written in any org, and its open deploy windows are closed.
2. **Given** deliveries accepted but not yet processed, **When** the source is disabled or deleted, **Then** those deliveries are discarded.
3. **Given** a source deleted less than 30 days ago, **When** Dana restores it, **Then** its settings, credentials and history return and it resumes the enabled or disabled state it had before deletion.
4. **Given** a source was deleted by accident, **When** it is restored, **Then** Dana is shown the period during which deliveries were refused and told that they can be re-sent from the tool.
5. **Given** Dana rotates a secret routinely, **When** a tool uses the old secret within 24 hours, **Then** it is accepted; **but given** she chooses to revoke the old secret immediately, **Then** it is refused from the next delivery on.

---

### User Story 5 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** so that alerts for the service being deployed don't page during its rollout and resume as soon as it ends.

**Why this priority**: High demand from support tickets and design partners, but it suppresses alerts, so it depends on trusted ingestion and the off switch in Story 4.

**Independent Test**: With the setting on, send a start event for one service; confirm that only that service's alerts are silenced, and that a matching finish event ends the silence.

**Acceptance Scenarios**:

1. **Given** the setting is on, **When** a deploy of `payments-api` in `prod` starts, **Then** alerts carrying all of the event's labels are silenced and other alerts still page.
2. **Given** an open window, **When** the matching deploy finishes or fails, **Then** the silence ends immediately.
3. **Given** an open window, **When** another start arrives for the same deployment, **Then** the window extends to now plus the configured length, never beyond the total limit.
4. **Given** the setting is on, **When** a deploy starts with no `service` label, **Then** the event is recorded, no silence is created, and the event says why.
5. **Given** the setting is off (the default), **When** a deploy starts, **Then** no silence is created.
6. **Given** a silence created this way, **When** anyone views the Silences page, **Then** its comment names the source and deployment and links to the event.

---

### User Story 6 - Use several tools with one source (Priority: P2)

Dana points both GitHub Actions and Argo CD at "payments-ci", because "payments" is one service whichever tool ships it.

**Why this priority**: Two design partners need it; single-tool sources deliver value first.

**Independent Test**: Enable Argo CD on a GitHub source; send one delivery from each tool and confirm both land on the source. Send an Argo CD-shaped delivery to the ordinary ingest URL and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a GitHub source with Argo CD deliveries enabled, **When** both tools deliver, **Then** both events carry the same default labels and appear on one timeline.
2. **Given** Argo CD deliveries are not enabled on a source, **When** an Argo CD-shaped delivery arrives, **Then** it is rejected.
3. **Given** Argo CD deliveries are enabled, **When** a delivery claiming to be from Argo CD arrives without the source's private Argo CD ingest URL, **Then** it is rejected, even if the sender knows the source identifier.

---

### User Story 7 - Feed many orgs from one source (Priority: P3)

Dana at Northwind sets one source to also post into fourteen business-unit orgs, so each sees platform deploys on its own dashboards.

**Why this priority**: Essential to multi-org customers, unused by single-org ones.

**Independent Test**: As a user who manages sources in orgs A and B but is only a Viewer in C, add B successfully and confirm C is refused, in both the form and a direct API request.

**Acceptance Scenarios**:

1. **Given** Dana can manage sources in org B, **When** she adds B to **Also post to**, **Then** later events appear in both orgs with the same labels.
2. **Given** Dana is only a Viewer or Editor in org C, or not a member, **When** she submits C by any route, **Then** the whole change is refused and nothing is written to C.
3. **Given** a working fan-out, **When** the person who set it up leaves the company, **Then** events keep flowing.
4. **Given** org B receives another org's events, **When** B's admin opens Change events, **Then** they see the incoming source and can stop it for B without affecting other orgs.

---

### User Story 8 - Troubleshoot a delivery (Priority: P3)

Dana investigates "why does my event show the wrong labels?" using **View raw delivery** and **Copy as curl**.

**Why this priority**: These tools resolved most prototype feedback, but only once deliveries are flowing.

**Independent Test**: Open the same event as Dana and as Mei; confirm only Dana gets the raw delivery and command, and that running the command with the secret supplied re-sends the delivery.

**Acceptance Scenarios**:

1. **Given** Dana manages the source, **When** she opens an event, **Then** she can view the body Grafana received and copy a command to re-send it, with a placeholder where the credential goes.
2. **Given** Mei can only read annotations, **When** she opens the event or requests it through any API, **Then** neither the raw delivery, the command nor any credential is returned.
3. **Given** a delivery body containing quotes or shell syntax, **When** the copied command is run, **Then** the body is sent as data and nothing in it is executed.

---

### User Story 9 - Manage sources as code (Priority: P3)

Sam provisions sources from files for every org, and platform teams manage them through the API and Terraform.

**Why this priority**: Required for scale; the UI is enough for a first release to design partners.

**Independent Test**: Provision a source from a file, restart, and confirm it accepts deliveries and is shown as provisioned.

**Acceptance Scenarios**:

1. **Given** a valid provisioning file, **When** Grafana loads it, **Then** the source exists in the named org and is read-only in the UI.
2. **Given** a file with a missing or too-short signing secret, **When** Grafana loads it, **Then** that source is not activated and a clear error names the file and source.

### Edge Cases

- **Label problems**: empty label values are treated as absent; labels in the reserved `change_` namespace are removed from deliveries and refused in source settings; labels over the size limits cause a clear rejection, not a truncated or lost event.
- **Out-of-order deliveries**: a start processed after its own finish or failure is recorded but opens no window.
- **Repeated deliveries**: an identical delivery received again within 24 hours updates the existing event instead of adding another marker, and never reopens a closed window.
- **Same deployment number from different places**: deployment 42 on two GitLab instances, or the same app name on two Argo CD clusters, are different deployments; ending one does not end the other's window.
- **Start with no deployment identifier**: the window runs for its configured length and cannot be extended or closed early by another event.
- **Finish never arrives**: the window closes by itself at its end time.
- **Alerting unavailable in one target org**: the event is still recorded there, other orgs are unaffected, and the failure is visible to the source's managers.
- **A silence was removed by hand**: later start events for that deployment do not recreate it.
- **A target org is deleted**: it is skipped and removed from the list; other orgs keep receiving events.
- **Flood of bad deliveries**: unauthenticated traffic to a known source does not use up the allowance of legitimate deliveries.
- **Oversized or malformed body**: rejected with a clear status; nothing is recorded.
- **Feature toggle turned off**: ingest and all Change Events surfaces are unavailable, no new writes occur, and silences already open end at their set time.
- **`service` variable set to several values or "All"**: changes matching any selected value are shown.

## Requirements *(mandatory)*

### Functional Requirements

#### Sources

- **FR-001**: A change source MUST belong to one org and have a name (unique in that org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards and folders, signing secret, approved enrichment providers with optional tokens, deploy-window settings, an **Also post to** list, and an enabled or disabled state.
- **FR-002**: Authorized users MUST be able to create, edit, disable, delete and restore sources in the UI, through the API (`/api/change-sources`) and through Terraform. Server admins MUST be able to provision sources for any org from files.
- **FR-003**: The source type MUST determine only the setup instructions and default enrichment provider; it MUST NOT weaken how a delivery is authenticated.
- **FR-004**: Grafana MUST generate a strong random signing secret for each source created through the UI or API. No source may accept deliveries with an empty secret or one shorter than 16 characters.
- **FR-005**: Signing secrets, Argo CD ingest credentials and enrichment tokens MUST be stored encrypted. The first two MUST be shown only once, at creation or rotation, to the user performing it; enrichment tokens MUST never be shown again. All other reads MUST report only whether a value is set.
- **FR-006**: Rotating a secret or the Argo CD credential MUST by default keep the previous one valid for 24 hours, and MUST offer immediate revocation of the previous one, both at rotation and at any time during the 24 hours.
- **FR-007**: **Send test event** MUST require source-management permission, use the real ingest path, be marked as a test, be written only to the source's own org, and never open a deploy window.
- **FR-008**: Server admins MUST be able to set the maximum number of sources per org (default 100, 0 = unlimited).

#### Receiving deliveries

- **FR-009**: Each source MUST have an ingest URL (`/api/change-events/ingest/<sourceUid>`) that needs no Grafana credentials. Knowledge of the source identifier alone MUST NOT be enough to have a delivery accepted.
- **FR-010**: A source MUST accept deliveries from more than one tool, all sharing its labels and links.
- **FR-011**: On the ordinary ingest URL, the format MUST be recognised in this order: GitHub event header; GitLab event header; Argo CD user agent or a top-level `app` object; otherwise Generic. Deliveries recognised as Argo CD MUST be rejected there (see FR-013).
- **FR-012**: Deliveries MUST be authenticated before anything is recorded or an unsupported event is acknowledged:
  - GitHub: HMAC-SHA256 body signature in `X-Hub-Signature-256`.
  - GitLab: `X-Gitlab-Token` equal to the signing secret.
  - Generic: `X-Grafana-Signature: t=<unix>,v1=<hex>`, an HMAC-SHA256 over `<t>.<body>`, with `t` within 5 minutes of the current time.
- **FR-013**: Argo CD deliveries MUST be off by default for non-Argo CD sources and enabled explicitly per source. Enabling them MUST generate a separate Argo CD ingest URL containing a long random credential that is independent of the source identifier, is accepted only for Argo CD deliveries, and can be rotated or revoked on its own.
- **FR-014**: Credentials, including the one in the Argo CD ingest URL, MUST NOT appear in event data, copied commands, logs, metrics or error messages.
- **FR-015**: A valid delivery MUST be answered with `202` and an event identifier without waiting for enrichment or silences. Authenticated but unsupported event types MUST be answered with `202` and dropped.
- **FR-016**: Failures MUST be answered with distinct statuses: `401` for failed authentication, `404` for an unknown source, `410` for a disabled or deleted source, `413` for an oversized body, `400` for a malformed one and `429` when over the rate limit.
- **FR-017**: Authenticated deliveries MUST be limited per source (default 600 per minute, set by server admins). Unauthenticated attempts MUST be limited separately so that they cannot exhaust that allowance.
- **FR-018**: Request bodies MUST be limited in size (default 1 MB, set by server admins).
- **FR-019**: An identical delivery to the same source within 24 hours MUST update the existing event rather than create a duplicate.

#### Events and labels

- **FR-020**: Every event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, labels, source, received time, and, where available, a deployment identifier, links and commit references.
- **FR-021**: Tool events MUST map as follows; unlisted states are acknowledged and dropped:

  | Tool | Delivery | Kind |
  | --- | --- | --- |
  | GitHub | `deployment`; `deployment_status` in progress | `deploy.started` |
  | GitHub | `deployment_status` success / failure or error | `deploy.finished` / `deploy.failed` |
  | GitLab | Deployment Hook running / success / failed or canceled | `deploy.started` / `deploy.finished` / `deploy.failed` |
  | GitHub, GitLab | push to default branch; release | `custom` |
  | Argo CD | `on-sync-running` / `on-deployed` / `on-sync-failed` | `deploy.started` / `deploy.finished` / `deploy.failed` |
  | Argo CD | `on-sync-succeeded` | `custom` (pods may still be rolling) |
  | Generic | as sent; an unknown kind is rejected as malformed | as sent |

- **FR-022**: Event labels MUST be the source's default labels overlaid by the delivery's, with the delivery winning. The deployment environment reported by GitHub or GitLab MUST count as the delivery's `env` label.
- **FR-023**: Reserved `change_` labels MUST be ignored in deliveries and refused in source settings. Label counts and lengths MUST be bounded so that a valid event can always be stored.
- **FR-024**: Deployment identity MUST be distinct across tools, provider instances, repositories, and Argo CD applications and clusters.
- **FR-025**: An event with no `service` label MUST be shown for every service its source covers: services seen on that source's events in the previous 30 days, plus the source's linked dashboards.
- **FR-026**: All text taken from deliveries and providers MUST be displayed as plain text, and only `http` and `https` links may be made clickable.

#### Reading changes

- **FR-027**: Changes MUST be readable through the built-in Changes annotation, the Changes drawer on dashboards and in Explore, the alert rule detail page (last 6 hours), Explore's annotation search by the `change` tag, and `/api/change-events` with filters for service, environment, kind, time range and text.
- **FR-028**: The Changes annotation MUST be on by default for new dashboards with a `service` variable and for dashboards linked to a source, and dashboard editors MUST be able to add or remove it. Linking MUST NOT change where events are stored or who can read them.
- **FR-029**: Reading events MUST require the existing permission to read organization annotations, in the org being read, on every surface.
- **FR-030**: Change events MUST NOT be returned to visitors of publicly shared dashboards, even where annotations are enabled for the public dashboard.
- **FR-031**: Event detail MUST show message, author, commit and PR context, labels, source name, received time, and whether a deploy window was opened or why not.
- **FR-032**: The raw delivery, **Copy as curl** and provider reply excerpts MUST be available only to users with source-management read permission in the source's owning org. They MUST NOT be included in annotation data, in `/api/change-events` responses to other users, or in events written to other orgs.
- **FR-033**: **Copy as curl** MUST use a placeholder for the credential, compute any required signature when run, and quote all delivery content so none of it can be executed by the shell.
- **FR-034**: Raw deliveries MUST be deleted after 30 days. Events themselves follow the instance's retention settings for organization annotations.

#### Quiet during deploys

- **FR-035**: Quiet during deploys MUST be set per source and off by default. When on, a `deploy.started` event MUST create a silence in each org the event is written to.
- **FR-036**: A silence MUST match only alerts that carry every one of the event's non-empty labels with exactly equal values, excluding internal labels. No silence may be created unless the event has a non-empty `service` label.
- **FR-037**: The window length MUST default to 15 minutes and be at most 2 hours. Repeated starts MUST extend it to now plus the window length, but total quiet time for one deployment MUST NOT exceed 6 hours from the first start; after that no window may open for that deployment until it has finished or failed.
- **FR-038**: A finish or failure from the same source for the same deployment MUST end the silence immediately in every org.
- **FR-039**: Silences MUST carry the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and users with permission to manage silences MUST be able to end them manually.
- **FR-040**: Disabling or deleting a source, turning the setting off, or removing a target org MUST end the affected open silences.

#### Also post to

- **FR-041**: Every event from a source, except tests, MUST be written with the same labels to its own org and to each org under **Also post to**.
- **FR-042**: Adding an org MUST require the acting user to have source-management write permission in that org, or to be a server admin. This MUST be enforced by the server on every create and update, whatever the client; the picker MUST list only qualifying orgs. If any added org fails, the whole change MUST be refused.
- **FR-043**: Turning on Quiet during deploys, or increasing its window, for a source that posts to other orgs MUST require the same permission in every listed org.
- **FR-044**: Other edits MUST NOT require permission in orgs already listed, and fan-out MUST continue when the person who configured it loses access or leaves.
- **FR-045**: Source managers in a receiving org MUST be able to see which sources post into it and stop any of them for their org. Re-adding the org MUST require permission under FR-042.

#### Lifecycle

- **FR-046**: Disabling or deleting a source MUST take effect from the next delivery on every Grafana instance in the deployment. Accepted but unprocessed deliveries MUST be discarded, and no further write may occur in any org other than ending its silences.
- **FR-047**: Deleted sources MUST remain in **Recently deleted** for 30 days (set by server admins), then be permanently removed together with their credentials and raw deliveries. Recorded events remain under normal retention.
- **FR-048**: Restoring MUST bring back settings, credentials and history, and return the source to its state before deletion. It MUST NOT revive orgs that removed the source or credentials that have been revoked or have expired.
- **FR-049**: Deliveries to a deleted source MUST be refused, not stored for later. The restore flow MUST show the period during which deliveries were refused.

#### Enrichment

- **FR-050**: For each commit reference, up to 20 per event, Grafana MUST attempt to fetch the commit title, author and diff size, and the associated PR or merge request number and title. Failed or slow enrichment MUST NOT delay or prevent the event.
- **FR-051**: Grafana MUST contact only `github.com`, `gitlab.com` and provider instances explicitly configured on the source. Each entry defines the provider kind and address (scheme, host, port); a repository URL in a delivery may select an entry but MUST NOT introduce a new destination.
- **FR-052**: Each token MUST be tied to one provider entry and sent only to that exact scheme, host and port. Tokens MUST NOT follow redirects to another destination.
- **FR-053**: Provider instances resolving to loopback, link-local or private addresses MUST be refused unless a server admin has allowed them in the instance configuration. This MUST be checked when connecting, not only when saving.
- **FR-054**: Plain HTTP instances MUST be possible only through an explicit entry, with a warning that tokens are sent unencrypted.
- **FR-055**: When enrichment fails, all readers MUST see a Grafana-written reason and status code. Up to 2 KB of the provider's reply MAY be kept for source managers under FR-032.
- **FR-056**: Enrichment results MUST be reused for 24 hours for the same source, provider, repository and commit, and MUST NOT be shared between sources.
- **FR-057**: Each provider request MUST time out after 10 seconds, and server admins MUST be able to turn enrichment off for the instance.

#### Permissions, rollout and observability

- **FR-058**: Viewing sources and their non-secret settings MUST require `changesources:read`; creating, editing, rotating, testing, deleting and restoring MUST require `changesources:write`. Both MUST default to Org Admin and be grantable through `fixed:changesources:reader` and `fixed:changesources:writer`.
- **FR-059**: The feature MUST be controlled by the `changeEvents` toggle, off by default in 13.6 and on by default in 14.0.
- **FR-060**: Operators MUST have metrics for deliveries by format and result, processing delay, enrichment requests by provider kind and status, and open deploy windows, using only bounded label values.
- **FR-061**: Each delivery to a known source MUST produce one log entry with source identifier, format and result, and no body content.
- **FR-062**: Source creation, update, deletion, restore, rotation, revocation, and additions or removals of target orgs MUST be auditable with the acting user, where auditing is available.
- **FR-063**: Product analytics MUST report sources per org by type, share of dashboards with the Changes annotation, and drawer opens.
- **FR-064**: Existing annotations and the annotations API MUST keep working unchanged, and documentation MUST include a guide for replacing hand-built CI steps.

### Key Entities *(include if feature involves data)*

- **Change source**: A connection from one or more CI/CD tools to an owning org. Holds identity, default labels, linked dashboards, credentials, quiet settings, target orgs and lifecycle state (active, disabled, deleted).
- **Provider entry**: A GitHub or GitLab instance approved for a source's enrichment, with its address and optional token.
- **Change event**: A recorded change in one org, with kind, time, message, labels, deployment identity, links, commits and enrichment. Readable by anyone who can read organization annotations.
- **Raw delivery**: The body received for an event, kept separately for 30 days and visible only to the source's managers.
- **Deploy window**: The quiet period for one deployment from one source in one org, linked to a silence, with first start, end time and total limit.
- **Target org link**: Permission for a source to post into another org; removable by either side.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a supported tool and see its first change in Grafana in under 5 minutes, without writing a script or creating a Grafana token.
- **SC-002**: At 50 deliveries per second per instance, 99% of deliveries are acknowledged within 150 ms and changes become visible within 5 seconds, excluding enrichment.
- **SC-003**: For commits on configured, reachable providers, at least 95% of changes show title, author and diff size within 30 seconds.
- **SC-004**: After a source is disabled or deleted, zero later deliveries result in a new event or silence in any org.
- **SC-005**: In testing, zero deliveries without a valid credential are accepted, including from a sender who knows the source identifier and can read its events.
- **SC-006**: Zero alerts for services other than the one being deployed are silenced by a deploy window.
- **SC-007**: Alerts resume within 10 seconds of the finish or failure being received, and always within 6 hours of the first start.
- **SC-008**: In testing, zero attempts to post into an org where the acting user cannot manage sources succeed.
- **SC-009**: By GA, at least 25% of active instances have one or more sources.
- **SC-010**: Support tickets about deploy markers fall by 50% by GA compared with the 12 months before launch.
- **SC-011**: The Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

### Deviations from the PRD

These resolve contradictions or unsafe outcomes in the PRD. Product and engineering owners should confirm them before build.

| PRD | Decision here | Reason |
| --- | --- | --- |
| FR-23, §7.3 and story 7: deliveries to a deleted source are processed, leaving no gap | They are refused; the gap is shown and can be filled by re-sending from the tool (FR-046, FR-049) | Contradicts Goal 5, where deletion is the documented response to a leaked secret. Storing them for later would import an attacker's deliveries on restore. |
| §9.2: the ordinary ingest URL is the Argo CD credential | Separate, opt-in Argo CD URL with its own random credential (FR-013) | The source identifier is visible to every annotation reader through event tags. Since the sender chooses the format, anyone knowing it could bypass GitHub or GitLab signing on every source, forge deploys and silence alerts. Argo CD still needs no signing or separate secret header. |
| FR-11, §8.2, §9.4: raw delivery and curl available to all readers | Source managers only, stored apart from the event (FR-032) | Annotation data is readable by all Viewers and would be copied into every receiving org. |
| §9.3: API address derived from the repository URL in the event | Only configured provider instances, with one token each (FR-051 to FR-053) | A sender could make Grafana send its token to any host or probe internal networks. One source can still cover all three Halvorsen GitLab instances. |
| §9.3: provider error body shown in event detail | Reason and status for all; excerpt for managers (FR-055) | The body can contain internal information. |
| §7.4: enrichment cached across sources | Cached per source (FR-056) | A source without access could otherwise obtain private commit details fetched with another source's token. |
| FR-19: picker lists orgs the user is a member of | Orgs where the user can manage sources, enforced by the server (FR-042, FR-043) | Membership includes Viewers, who could otherwise write events and silence alerts in that org. |
| FR-13: silence matches the event's labels | A `service` label is also required (FR-036) | With only `env=prod`, or no labels, a deploy would silence every production alert or every alert. |
| FR-16: windows extend without limit | 6-hour total limit (FR-037) | A stuck or repeating sync could keep alerts silent indefinitely. |
| §10: `changesources:read` includes the secret | Secret shown once, to the creator or rotator (FR-005) | §9.4 already says "once", and a reader who has the secret can forge deliveries. |
| FR-3: old secret always valid for 24 hours | Immediate revocation also offered (FR-006) | A leaked secret must not stay valid after rotation. |
| §10: anyone who sees annotations sees changes | Excluded from public dashboards (FR-030) | Public dashboards can show organization annotations to anonymous visitors, exposing commit titles and authors. |

### Answers to the PRD's open questions

- GitHub `workflow_run` is not mapped; teams that don't use GitHub Deployments can use the Generic format.
- Changes on the Explore graph are behind a user control that is off by default; the drawer is always available.
- Attaching changes to Grafana IRM incidents is out of scope until after GA.
- There is no Bitbucket format for GA; Generic covers it.
- The 2-hour window maximum and 6-hour total limit are fixed for the preview, to be reviewed with the Alerting squad before GA.

### Other assumptions

- An event uses the time reported by the tool; if it is missing or more than 5 minutes in the future, the received time is used.
- Setup instructions subscribe Argo CD to all four notifications. Without `on-deployed`, a window ends at its set time.
- Argo CD can keep its ingest URL in its own secret store. Teams that commit the URL to Git are warned that it is a credential.
- Generic senders compute a signature; the instructions provide a ready-made step, which is not considered a custom script.
- Service accounts belong to one org, so they cannot add other orgs under **Also post to**. Multi-org sources managed as code use file provisioning or a user with rights in each org.
- Provisioning files are trusted input controlled by the server admin and may name any org. Provisioned secrets are supplied by the admin.
- Users who can edit or delete organization annotations can do the same to change events. The Changes annotation, drawer and timeline show only events recorded by a source, so a hand-written annotation tagged `change` cannot pass as one there.
- Commit and PR context is visible to all annotation readers in every receiving org. The form states this, and recommends tokens with the narrowest read access.
- Existing annotation storage, encrypted secret storage, Grafana-managed alerting and outgoing request settings are reused. Silences apply only to the Grafana Alertmanager, not external ones.
- The Terraform provider lives in another repository and depends on the API defined here. Frontend and backend changes ship separately.

### Out of scope

- Orchestrating or approving deployments, change-risk scoring or incident correlation, replacing the annotations API, and writing back to GitHub, GitLab or Argo CD.
