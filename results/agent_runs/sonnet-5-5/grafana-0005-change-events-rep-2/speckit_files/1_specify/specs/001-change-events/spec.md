# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point a CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Gated by the `changeEvents` feature toggle.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see changes appear (Priority: P1)

Dana, a platform engineer (Org Admin), creates a change source of a chosen type (GitHub, GitLab, Argo CD or Generic), names it, sets default labels, and receives a delivery address and a signing secret. She pastes them into the tool's webhook settings and uses "Send test event" to confirm that a sample delivery arrives. The next real push or deployment shows up in Grafana within seconds.

**Why this priority**: Nothing else in the feature has value until deliveries can be received, verified and turned into change events.

**Independent Test**: Create a source, send a correctly authenticated delivery in each supported format, and verify a change event with the expected kind, message, labels and links is recorded and readable.

**Acceptance Scenarios**:

1. **Given** an Org Admin on the new-source form, **When** they save a source, **Then** Grafana shows the delivery address and the signing secret once, with copy buttons and instructions specific to the chosen type.
2. **Given** a source, **When** the admin clicks "Send test event", **Then** a sample delivery travels the same path as a real one and the resulting event is visible to the admin.
3. **Given** a GitHub, GitLab or Generic delivery with a valid signature or token, **When** it arrives, **Then** Grafana acknowledges it immediately and the event becomes visible within 5 seconds under normal load.
4. **Given** a delivery with a missing or invalid signature/token (or a Generic delivery whose timestamp is more than 5 minutes off), **When** it arrives, **Then** it is rejected and nothing is recorded.
5. **Given** a recognised format with an unsupported event type (for example a GitHub `star`), **When** it arrives and authenticates, **Then** it is acknowledged and dropped without error.
6. **Given** a source's default labels and a delivery carrying labels, **When** both set the same key, **Then** the delivery's value wins; an event with no `service` label applies to every service the source covers.

---

### User Story 2 - See changes on dashboards and in a timeline (Priority: P1)

Luis, a service owner, adds the built-in **Changes** annotation to a dashboard and sees every change whose `service` matches the dashboard's service variable. Mei, a Viewer, hovers a marker during an incident and sees a summary such as "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". She opens the Changes drawer (on dashboards and in Explore) to see a timeline filtered by the dashboard's service and environment, with a free-text filter. The alert rule detail page shows a "Changes in the last 6h" panel for the rule's service.

**Why this priority**: Reading changes is the core user value; it makes the data from Story 1 useful.

**Independent Test**: With recorded events for two services, add the Changes annotation to a dashboard with a service variable, switch the variable, and verify the markers, drawer timeline and alert-rule panel show only matching events.

**Acceptance Scenarios**:

1. **Given** events for services A and B, **When** a dashboard's service variable is A, **Then** only A's changes (plus changes with no service label) appear as markers in the visible time range.
2. **Given** a Viewer, **When** they open a marker or the drawer, **Then** they see message, author, commit/PR enrichment, labels, source name and received time, without needing any source-management permission.
3. **Given** a Source manager opens an event's detail, **When** they choose "View raw delivery", **Then** the exact received body is shown pretty-printed; **When** they choose "Copy as curl", **Then** they get a ready-to-run command that re-sends that delivery to the source's delivery address without embedding the signing secret.
4. **Given** the Explore annotations query with the `change` tag, **When** run, **Then** changes in the time range are returned.
5. **Given** an alert rule with a `service` label, **When** its detail page opens, **Then** the changes from the last 6 hours for that service are listed.
6. **Given** a new dashboard that has a `service` variable, **When** created, **Then** the Changes annotation is on by default.

---

### User Story 3 - Commit and PR context on every marker (Priority: P2)

For each commit in an event, Grafana looks up the commit title, author, diff size and the associated PR or merge request, and shows them on the marker and event detail. If the lookup fails, the reason is visible without opening server logs.

**Why this priority**: Turns "a line that says deploy" into actionable context, but events are useful without it.

**Independent Test**: Send a delivery referencing a commit on a reachable provider and verify the enrichment appears; repeat with a failing provider and verify a safe failure reason appears and the event is still recorded.

**Acceptance Scenarios**:

1. **Given** a delivery with a commit on github.com or gitlab.com, **When** processed, **Then** title, author, additions/deletions and PR number/title are attached.
2. **Given** a GitHub Enterprise Server or self-managed GitLab commit, **When** its host is in the source's allowed enrichment hosts, **Then** it is enriched from that host, including hosts using plain HTTP or a non-standard port.
3. **Given** a commit whose repository host is *not* on the source's allowed list (or resolves to a private/internal network address not explicitly allowed), **When** processed, **Then** no request is made, the enrichment token is never sent to it, and the event notes that enrichment was skipped.
4. **Given** the provider answers with an error, **When** enrichment fails, **Then** the event shows the HTTP status and a short, sanitized reason (for example "401 Unauthorized — check token scope"), never raw response content from the remote server.
5. **Given** the same commit deployed to ten environments, **When** processed within 24 hours, **Then** the provider is queried once.
6. **Given** an event with more than 20 commits, **When** processed, **Then** only the first 20 are enriched; a request taking more than 10 seconds is abandoned.

---

### User Story 4 - Quiet alerts during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for a source. When a deploy starts, alerts for the matching service are silenced for the source's window (default 15 min, max 2 h). A finished or failed deploy with the same deployment ID ends the quiet period immediately; repeated "started" signals for the same deployment extend it. Silences appear on the Silences page with a comment naming the source and deployment and a link to the event.

**Why this priority**: High-value but opt-in and dependent on Story 1.

**Independent Test**: Enable the option, send `deploy.started`, verify a silence exists matching the event's labels; send `deploy.finished` with the same deployment ID and verify it expires immediately.

**Acceptance Scenarios**:

1. **Given** the option is off (default), **When** a deploy starts, **Then** no silence is created.
2. **Given** the option is on and a `deploy.started` event with a `service` label, **When** processed, **Then** a silence exists whose matchers are exact matches of the event's labels (excluding Grafana-internal `change_*` labels) for the window length, in every org the event is written to.
3. **Given** an open window, **When** `deploy.finished` or `deploy.failed` with the same deployment ID arrives, **Then** the silence expires immediately.
4. **Given** an open window, **When** another `deploy.started` with the same deployment ID arrives, **Then** the window is extended to now + window, up to a maximum total duration per deployment.
5. **Given** a `deploy.started` carrying no `service` label (after merging defaults), **When** processed, **Then** no silence is created (to avoid silencing unrelated alerts) and the skip is recorded on the event.
6. **Given** the Silences page, **When** viewing such a silence, **Then** its comment reads "Created by change source <name> for deployment <id>" with a link to the event.

---

### User Story 5 - Multi-tool sources (Priority: P2)

Dana points GitHub Actions and Argo CD at the same source so one service has one set of labels and one set of linked dashboards, regardless of which tool shipped it.

**Why this priority**: Explicit design-partner requirement; builds on Story 1.

**Independent Test**: Send GitHub and Argo CD deliveries to one source and verify both land with the same default labels.

**Acceptance Scenarios**:

1. **Given** a source with multiple formats enabled, **When** deliveries of each arrive, **Then** each is recognised (GitHub header, then GitLab header, then Argo CD user-agent or `app` object, else Generic) and authenticated by its own mechanism.
2. **Given** a source that has **not** enabled a given format, **When** a delivery in that format arrives, **Then** it is rejected; a request cannot choose a weaker authentication method than the source requires by imitating another format (for example, sending an Argo CD user-agent to a source that only accepts signed GitHub deliveries).
3. **Given** Argo CD deliveries, which cannot carry a signature, **When** the source has Argo CD enabled, **Then** the delivery address itself is the credential: it is unique per source, shown only to users who manage sources, and excluded from logs and from anything visible to Viewers.

---

### User Story 6 - Feed several orgs from one source (Priority: P3)

At Northwind, Dana configures one source to also post into fourteen business-unit orgs so each sees platform deploys on its own dashboards, and deploy windows open in each.

**Why this priority**: Important for a specific partner; needs the core path first.

**Independent Test**: Configure a source with two extra orgs, send a delivery, and verify the event appears (and a silence, if enabled) in all three orgs.

**Acceptance Scenarios**:

1. **Given** a source with Also post to orgs, **When** a delivery arrives, **Then** the event is written into the owning org and each listed org with identical labels.
2. **Given** a user editing the list, **When** they open the org picker, **Then** it offers only orgs in which they hold permission to manage change sources, and saving is rejected for any other org.
3. **Given** the person who configured fan-out leaves the company or changes teams, **When** deliveries keep arriving, **Then** fan-out continues; permission is verified when the list is configured, not on each delivery.
4. **Given** a listed org is deleted, **When** deliveries arrive, **Then** the other orgs still receive events.

---

### User Story 7 - Disable, delete, restore, rotate (Priority: P2)

Dana can disable a source (its address answers "gone" and nothing is written from the next delivery on), delete it (kept 30 days in Recently deleted) and restore it with its settings, secret and history. She can rotate the signing secret with a 24-hour overlap — or revoke the old secret immediately if it leaked.

**Why this priority**: Required safety response if a secret leaks.

**Independent Test**: Disable a source with queued, not yet written deliveries; verify they are discarded and later deliveries are refused. Delete, send deliveries, restore, and verify no timeline gap.

**Acceptance Scenarios**:

1. **Given** a disabled source, **When** a delivery arrives, **Then** it receives 410 Gone and deliveries accepted earlier but not yet written are discarded.
2. **Given** a deleted source, **When** an authenticated delivery arrives, **Then** it is accepted and held, but nothing is written to annotations, silences or enrichment until the source is restored; on restore held deliveries are processed in order (no gap); held deliveries are discarded at purge, and the hold is bounded.
3. **Given** a rotation, **When** the admin keeps the default, **Then** both old and new secrets are accepted for 24 hours; **When** they choose "revoke previous now", **Then** only the new secret works immediately.
4. **Given** a deleted source more than 30 days old, **When** purged, **Then** its secrets are destroyed and it can no longer be restored.
5. **Given** a restore whose name now collides with another source, **When** restoring, **Then** the admin must rename it first.
6. **Given** creation, update, enable/disable, delete, restore or rotation, **When** done, **Then** an audit record with the acting user is produced.

---

### User Story 8 - Manage sources by API, files and fixed roles (Priority: P3)

Sam, a server admin, enables the feature toggle, sets instance limits, and provisions sources from files for any org. Platform teams of Editors are granted new fixed reader/writer roles for sources. Sources can also be managed by HTTP API.

**Why this priority**: Operational completeness; the UI path delivers value first.

**Independent Test**: Provision a source from a file, then list it through the API as a user holding the reader role and verify the secret is not returned.

**Acceptance Scenarios**:

1. **Given** the toggle is off, **When** any change-events surface is requested, **Then** it is unavailable and no deliveries are accepted.
2. **Given** a user with only the read permission, **When** listing sources, **Then** they see settings and the delivery address (for sources where it is not itself the credential for Argo CD, see Story 5), but never the signing secret or enrichment token after creation.
3. **Given** the per-org source limit is reached, **When** creating another, **Then** it is refused with a clear message.
4. **Given** per-source delivery rate exceeds the limit (default 600/min), **When** more arrive, **Then** excess deliveries are refused with a retry indication, without affecting other sources.

---

### Edge Cases

- Delivery for an unknown source UID and delivery with bad credentials must be indistinguishable to the caller, so source existence can't be probed.
- Oversized delivery bodies are rejected before processing.
- Delivery labels starting with `change_` are rejected/stripped so senders cannot spoof Grafana-internal labels or tags.
- Label values containing unusual characters must not break tags, silence matchers or rendering; names and IDs shown in silence comments must be displayed as plain text.
- A `deploy.finished` for a deployment with no open window does nothing; an event with no `deployment_id` never opens or closes a window.
- Duplicate deliveries (tool retries) must not produce duplicate markers for the same delivery.
- The target org of a fan-out was removed, or the org's alerting is unavailable: that target fails independently, with the failure recorded and visible in metrics.
- Enrichment is disabled instance-wide: events are still recorded without enrichment.
- A delivery's timestamp absent: received time is used.
- A source with no linked dashboards still stores and shows events everywhere the Changes annotation is used.
- Push events to non-default branches are ignored.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: System MUST let an authorised user create a change source, owned by one org (not by the creating user), with: name (unique per org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards/folders, accepted delivery formats, optional enrichment token, allowed enrichment hosts, quiet-during-deploys setting with window length, Also post to org list, and enabled state.
- **FR-002**: System MUST generate a unique source identifier and a signing secret at creation, show the delivery address and the secret to the creator, and never display the signing secret or enrichment token again.
- **FR-003**: System MUST support create, edit, disable/enable, delete and restore through the UI, an HTTP API, and file-based provisioning; a Terraform provider is delivered separately on top of the HTTP API.
- **FR-004**: System MUST support rotating the signing secret, accepting the previous secret for 24 hours by default, with an option to revoke the previous secret immediately; the new secret is shown once.
- **FR-005**: Signing secrets and enrichment tokens MUST be stored encrypted.
- **FR-006**: Admins MUST be able to run "Send test event", which uses the real delivery path.

**Receiving deliveries**

- **FR-007**: System MUST expose one unauthenticated-by-session delivery endpoint per source and authenticate each delivery with its format's native mechanism: GitHub `X-Hub-Signature-256` (HMAC-SHA256 of body), GitLab `X-Gitlab-Token`, Generic `X-Grafana-Signature` (`t`, `v1` over `<t>.<body>`, `t` within 5 minutes), Argo CD (delivery address as credential). Signature/token comparisons MUST be constant-time.
- **FR-008**: System MUST recognise the format in this order: `X-GitHub-Event` → GitHub; `X-Gitlab-Event` → GitLab; user-agent beginning `argocd-notifications` or top-level `app` object → Argo CD; otherwise Generic — and MUST reject a delivery whose recognised format is not enabled on the source, so recognition can never downgrade the authentication a source requires.
- **FR-009**: Argo CD acceptance MUST be an explicit per-source opt-in, off for sources not created as Argo CD type unless an admin enables it, with the credential-in-address trade-off stated in the setup instructions.
- **FR-010**: Unsupported event types for a recognised, authenticated format MUST be acknowledged and dropped. Mappings: GitHub (`deployment`, `deployment_status`, push to default branch, `release`), GitLab (deployment, push to default branch, release), Argo CD (sync running/succeeded/failed, deployed), Generic as sent.
- **FR-011**: System MUST acknowledge valid deliveries quickly (p99 < 150 ms) and process them asynchronously with write lag under 5 s at 50 deliveries/s per instance, returning an event identifier.
- **FR-012**: System MUST rate-limit deliveries per source (default 600/min, configurable), apply a body-size limit, and apply limits to failed-authentication attempts.
- **FR-013**: Unknown source and failed authentication MUST yield the same response. A disabled source MUST answer 410 Gone.

**Events and labels**

- **FR-014**: Every event MUST have kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment ID, labels, links, commit references and the raw delivery.
- **FR-015**: Event labels MUST be the source's default labels overlaid by delivery labels (delivery wins on conflict); `change_`-prefixed delivery labels MUST be ignored.
- **FR-016**: Events MUST be stored as organization-wide annotations, so they appear on any dashboard in the org, tagged with kind, service, environment and source, and MUST be retained per the instance's annotation retention. Hand-built annotations remain unchanged.
- **FR-017**: Duplicate deliveries (same tool delivery identifier or identical content retried) MUST NOT create duplicate events.

**Reading**

- **FR-018**: System MUST provide a built-in Changes annotation (default-on for new dashboards with a `service` variable), a Changes drawer on dashboards and in Explore with service/environment filtering and free-text search, a "Changes in the last 6h" panel on the alert rule detail page, an Explore annotations query by the `change` tag, and a timeline read API with service, env, kind, time-range and text filters.
- **FR-019**: Reading change events MUST require only the existing permission to read annotations.
- **FR-020**: The event detail MUST show message, author, commit/PR enrichment, labels, source name and received time to all readers. The raw delivery, the enrichment failure detail beyond status and short reason, and "Copy as curl" MUST be shown only to users with permission to read change sources. "Copy as curl" MUST NOT embed the signing secret or signature material, and MUST NOT be offered where the delivery address is itself the credential (Argo CD deliveries) to anyone lacking source-read permission.
- **FR-021**: Changes shown in the drawer/markers MUST link to the originating commit, PR or workflow run when available.

**Enrichment**

- **FR-022**: System MUST enrich up to 20 commits per event with commit title, author, diff size and PR/MR number and title, 10 s timeout per request, cached 24 hours per (host, repository, commit).
- **FR-023**: Enrichment requests MUST go only to hosts that are github.com, gitlab.com or listed in the source's allowed enrichment hosts (scheme and port per the listed entry). Hosts derived from a delivery that are not allowed MUST NOT be contacted, and the enrichment token MUST be sent only to allowed hosts. Requests to loopback, link-local or private addresses MUST be blocked unless the host was explicitly allowed by an admin.
- **FR-024**: A failed enrichment MUST be recorded as HTTP status plus a short sanitized reason; remote response bodies MUST NOT be stored or displayed.
- **FR-025**: Enrichment MUST be switchable instance-wide; events are still recorded when it is off or failing. Provider is chosen by source type (Generic and Argo CD try GitLab then GitHub).

**Quiet during deploys**

- **FR-026**: Quiet during deploys MUST be per-source, off by default, with window length default 15 min and maximum 2 h.
- **FR-027**: A `deploy.started` MUST create, in each org the event is written to, a silence whose matchers are exact-equality matches of the event's labels (excluding `change_*`). No silence MUST be created if the labels lack a `service` value.
- **FR-028**: `deploy.finished`/`deploy.failed` with the same deployment ID MUST expire that silence immediately; `deploy.started` with the same deployment ID MUST extend it to now + window, but never beyond a maximum total duration per deployment (12 hours).
- **FR-029**: Silences MUST be identifiable on the Silences page by comment naming source and deployment and linking to the event.
- **FR-030**: Disabling or deleting a source MUST expire its open deploy windows' silences.

**Multi-org**

- **FR-031**: An Also post to list MUST write each event into every listed org with the same labels and open windows in each.
- **FR-032**: Adding an org to Also post to MUST require that the acting user can manage change sources (or an equivalent admin permission) in that org; the picker MUST list only such orgs; the check MUST be repeated on every edit that adds an org and need not be repeated per delivery.
- **FR-033**: Writing into target orgs MUST be performed by an internal system identity, limited to creating change annotations and deploy silences, with no other access.

**Lifecycle**

- **FR-034**: Deleting a source MUST move it to Recently deleted for a configurable retention (default 30 days); restoring MUST bring back settings, secrets and history; purging MUST destroy secrets.
- **FR-035**: Disabling or deleting MUST take effect for the very next delivery, and MUST discard accepted-but-unwritten work for that source.
- **FR-036**: Deliveries to a deleted source MUST be authenticated and held (bounded) without side effects, then processed in order on restore and discarded on purge.

**Permissions and configuration**

- **FR-037**: Source management MUST use read and write permissions defaulting to Org Admin, plus new fixed reader and writer roles; the ingest address and any secret material MUST be visible only as defined in FR-002 and FR-009.
- **FR-038**: The feature MUST be controlled by the `changeEvents` toggle (off by default in preview, on by default at GA) and by instance settings: deliveries per minute per source, sources per org (0 = unlimited, default 100), deleted retention days, enrichment on/off.
- **FR-039**: System MUST emit bounded-cardinality metrics for deliveries by format and result, worker lag, enrichment requests by provider and status, and open deploy windows (no per-source labels); one log line per delivery with source, format and result (never the credential); audit records for create, update, enable/disable, delete, restore and rotation with the acting user.

### Key Entities

- **Change Source**: Org-owned definition of where deliveries come from and how they are processed (name, type, accepted formats, labels, links, secrets, allowed enrichment hosts, quiet settings, target orgs, state active/disabled/deleted).
- **Change Event**: One recorded change (kind, time, message, deployment ID, labels, links, commits, enrichment, source reference, raw delivery), stored as an org-wide annotation.
- **Delivery**: One inbound request from a tool before normalisation.
- **Deploy Window**: Links a source, org and deployment ID to a silence and an end time.
- **Enrichment Result**: Commit and PR/MR details for an event, or a short failure reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a tool and see its first event in under 10 minutes without writing a script or creating a long-lived Grafana token.
- **SC-002**: 99% of valid deliveries are acknowledged in under 150 ms and visible to users within 5 seconds at 50 deliveries/s per instance.
- **SC-003**: Within one delivery of a source being disabled, 100% of later deliveries write nothing; none of the work still queued at that moment is written.
- **SC-004**: No delivery of a format the source has not enabled, and none with invalid credentials, ever results in a recorded event, silence or outbound request (verified by tests with imitated formats).
- **SC-005**: No enrichment request is ever sent, and no enrichment token ever disclosed, to a host not allowed for the source.
- **SC-006**: In the quiet-during-deploys path, alerts for the deploying service are silenced from deploy start until finish (or window end), and alerts for any other service are never silenced.
- **SC-007**: For a source with N target orgs, 100% of events appear in all N orgs, and a user cannot add an org where they lack source-management permission.
- **SC-008**: A source restored within 30 days shows no gap: every authenticated delivery received while deleted appears afterward.
- **SC-009**: Viewers can identify what changed (commit title, author, PR, diff size) from a marker without leaving Grafana in at least 90% of events with reachable providers.
- **SC-010**: By GA: 25% of active instances have at least one source, support tickets tagged deploy-markers drop 50%, and the drawer is opened in 30% of tracked incidents.

## Assumptions

- Decisions made without stakeholder input, where the product document was silent, ambiguous or in conflict with its own goals:
  - **Format recognition vs. authentication**: The product document derives the format from the request alone, which would let a caller pick the weakest mechanism; this spec requires formats to be enabled per source and rejects others.
  - **Deleted sources**: The document both promises "nothing written after delete" and "deliveries to deleted sources are processed". Resolved by holding authenticated deliveries without side effects until restore.
  - **Secret visibility**: The document says read permission shows the secret; this spec shows secrets only at creation/rotation, so the reader role does not disclose signing material.
  - **Argo CD**: Address-as-credential is kept because partners cannot place secrets in Argo configuration, but it is opt-in, treated as confidential, and never logged.
  - **Enrichment destinations**: The document derives the API host from the event; this spec adds a per-source allowed-hosts list (github.com and gitlab.com always allowed) to prevent token leakage and internal-network requests. Sources with a single instance can list it once; multiple instances are listed together.
  - **Enrichment errors**: Only status and a sanitized reason are stored, not the first 2 KB of the response.
  - **Raw delivery and curl**: Restricted to source readers because raw bodies and addresses may contain sensitive data.
  - **Multi-org**: Authorisation is to manage sources in the target org, checked at configuration, rather than mere membership.
  - **Silence safety**: Silences require a `service` label and exact matchers; total extension per deployment is capped at 12 hours; a rotation can revoke the previous secret at once.
  - **Disable/enable** actions are audited in addition to those listed.
- Open questions from the product document are resolved for this release as follows: GitHub `workflow_run` is not mapped (deployment status is enough for preview); changes on the Explore graph are off by default behind a toggle; IRM incident attachment is post-GA; Bitbucket is covered by the Generic format; the 2-hour maximum window is fixed, not configurable.
- Out of scope: deployment orchestration, change-risk scoring, replacing the annotations API, two-way integrations, the Terraform provider itself (delivered separately), Bitbucket format.
- Depends on existing annotations, alert silences across orgs, encrypted secret storage, outbound HTTP settings and feature toggles.
- Unsupported-event and duplicate-delivery handling uses reasonable industry defaults for webhook receivers.
