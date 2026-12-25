# Feature Specification: Change Events

**Feature Branch**: `001-change-events`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI. Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress." (Full PRD, approved at design review 2026-12-03, supplied with the request.)

## Overview

"What changed?" is the first question in every incident review, and Grafana does not answer it today. Teams hand-build deploy markers with CI scripts and long-lived, over-privileged tokens, and a second script to mute alerts during rollouts.

Change Events lets an organization register a **change source**, point GitHub, GitLab, Argo CD or any CI system at that source's ingest URL, and from then on see every deploy, rollback, configuration change and feature-flag flip on dashboards, in Explore and next to alert rules, with commit and pull-request context. Sources can optionally keep alerts quiet while a deploy is in progress, and can feed several organizations at once.

The feature is released behind the `changeEvents` feature toggle: off by default in the public preview (Grafana 13.6), on by default at general availability (Grafana 14.0).

### Where this specification departs from the PRD

The PRD was followed wherever possible. In the places below it was internally inconsistent, or following it literally would let people without the intended access write into Grafana, mute alerts, or read secrets. Each was resolved here with the option that keeps the PRD's stated goal; every one is also recorded under Assumptions and should be confirmed by the product manager and the engineering lead before planning.

| # | PRD statement | Problem | Decision in this spec |
|---|---|---|---|
| D1 | Format is recognised from the request alone (FR-5), and Argo CD deliveries need no secret because "the ingest URL is the credential" (§9.2). | Anyone can make a request *look* like Argo CD (a header or a top-level `app` field), which skips the signature check for every source, including GitHub/GitLab/Generic ones. The URL is also not secret: it is built from the source UID, which is attached to every event as a tag that all viewers can read. Any viewer could forge events and, with Quiet during deploys, mute alerts. | Each source lists the formats it accepts (FR-014). Unsigned Argo CD deliveries are accepted only on a separate Argo CD ingest URL that contains a high-entropy secret component, distinct from the source UID, shown only to source managers and rotatable (FR-019). This keeps "no Grafana secret in `argocd-notifications-cm` beyond the URL". |
| D2 | Deliveries for a source in Recently deleted are still accepted (FR-23, §7.3 step 1). | Contradicts Goal 5: "Disabling or deleting a source stops it from writing anything into Grafana from the next delivery on. This is the documented response if a webhook secret leaks." | Deleted sources reject deliveries, like disabled ones (FR-009). Restore brings back the source, credentials, settings and all history recorded before deletion; deliveries sent while deleted are not recorded. |
| D3 | "Also post to" takes any list of org IDs; the picker lists orgs the user is a member of (FR-18, FR-19); the worker writes with an internal identity. | An admin of one org could write events and open alert silences in any other org on the instance by calling the API directly, or in orgs where they are only a viewer. | Adding an org requires the acting user to hold change-source write permission in that org, checked by the server on every save (FR-041). Target orgs can see and remove inbound sources (FR-043). |
| D4 | Enrichment derives the API address from the repository URL in the delivery, sends the source's enrichment token to it, and stores the first 2 KB of error responses for display (§9.3). | The sender of a delivery chooses where Grafana sends the token and which internal address Grafana calls, and can read the reply in the event detail (token theft and server-side request forgery). | Enrichment only contacts hosts on the source's approved host list (FR-034–FR-037). One source can still cover many instances by listing them. |
| D5 | The raw delivery is stored with the event and shown, with "Copy as curl", in the event detail to everyone who can read annotations (FR-11, §7.2). | Raw CI payloads routinely contain e-mail addresses, private repository details and occasionally tokens; with "Also post to" they would be copied to every viewer in every target org. | Raw delivery and Copy as curl are available only to users with change-source read permission in the owning org, and Copy as curl never contains a secret or a valid signature (FR-030, FR-031). |
| D6 | `changesources:read` lets the holder see the signing secret (§10). | A read-only role would hand out the credential that authorises writes. | Credentials are revealed only to holders of write permission, once, at creation and rotation (FR-004). |
| D7 | Silence matchers are the event's labels; a repeated `deploy.started` always extends the window (FR-13, FR-16). | An event with no labels would silence every alert in the org; an event with only `env=prod` would silence all of production; repeated starts could keep alerts muted forever. | A deploy window requires a `service` label, never has empty matchers, and has a hard ceiling on total length (FR-046, FR-050). |
| D8 | Rotation always keeps the old secret valid for 24 hours (FR-3). | Rotation after a leak would leave the leaked secret usable for a day. | The 24-hour grace period is the default; the person rotating can choose to revoke the previous secret immediately (FR-006). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1)

Dana, a platform engineer and Org Admin, opens Administration → Change events → New source, picks a type (GitHub, GitLab, Argo CD or Generic), names it "payments-ci", sets default labels such as `env=prod` and `team=payments`, and saves. Grafana shows the ingest URL and signing secret with copy buttons and tool-specific setup instructions. Dana pastes them into the tool's webhook settings, presses **Send test event**, and sees the test event arrive. The next real push or deployment shows up in Grafana within seconds.

**Why this priority**: Nothing else in the feature works until deliveries can be received, authenticated and recorded. This alone replaces the hand-written CI annotation script and removes long-lived Grafana tokens from CI.

**Independent Test**: Create a source, send a correctly signed sample delivery for each format to its ingest URL, and confirm each is recorded as a change event with the expected kind, labels and time; send incorrectly signed and unsigned deliveries and confirm none is recorded.

**Acceptance Scenarios**:

1. **Given** an Org Admin with the feature enabled, **When** they create a source of type GitHub, **Then** Grafana generates a unique source identifier and a signing secret and shows the ingest URL, the secret and GitHub-specific instructions.
2. **Given** a newly created source, **When** the admin presses Send test event, **Then** a sample event travels through the same path as real deliveries and appears in the change timeline marked as a test.
3. **Given** an active source, **When** a correctly authenticated supported delivery arrives, **Then** it is acknowledged as accepted with an event identifier and appears as a change event within 5 seconds.
4. **Given** an active source, **When** a delivery arrives with a missing or wrong signature or token, **Then** it is rejected, nothing is recorded, and no deploy window is opened or changed.
5. **Given** a source that accepts only GitHub deliveries, **When** a request arrives without valid GitHub authentication but shaped like an Argo CD notification, **Then** it is rejected.
6. **Given** a recognised format with an unsupported event type (for example a GitHub `star`), **When** it is correctly authenticated, **Then** it is acknowledged as accepted and dropped, so the sending tool does not disable the webhook.
7. **Given** default labels `env=prod, team=payments` and a delivery with labels `env=staging, service=payments-api`, **When** the event is recorded, **Then** its labels are `env=staging, team=payments, service=payments-api`.
8. **Given** the feature toggle is off, **When** anyone calls any Change Events endpoint or opens its pages, **Then** the feature behaves as if it does not exist and nothing is recorded.

---

### User Story 2 - See what changed on dashboards, in Explore and next to alerts (Priority: P1)

Luis, a service owner and Editor, adds the built-in **Changes** annotation to his dashboard; it shows every change whose `service` label matches the dashboard's `$service` variable. Mei, an on-call Viewer, sees the markers on dashboards she already uses, hovers one during an incident, and opens the Changes drawer next to the time picker to read the timeline for the services and time range in view. On an alert rule's detail page a "Changes in the last 6h" panel shows changes for the rule's `service` label.

**Why this priority**: This is the value users actually came for; receiving events is useless if nobody can see them where they investigate.

**Independent Test**: With a handful of recorded events for two services and two environments, verify that a dashboard, the drawer, Explore and an alert rule page each show exactly the events matching their service, environment and time range, to a Viewer.

**Acceptance Scenarios**:

1. **Given** a dashboard with a `service` variable set to `payments-api` and the Changes annotation enabled, **When** a user with annotation read access views a time range containing changes, **Then** markers appear for `payments-api` changes and for changes with no `service` label, and not for other services.
2. **Given** a new dashboard that has a `service` variable, **When** it is created, **Then** the Changes annotation is on by default; any user who can edit the dashboard can add or remove it.
3. **Given** a dashboard or Explore, **When** the user opens the Changes drawer, **Then** it lists changes in the current time range filtered by the dashboard's service and env variables and supports a free-text filter.
4. **Given** an alert rule with a `service` label, **When** its detail page is opened, **Then** a panel lists changes for that service in the last 6 hours.
5. **Given** Explore, **When** a user queries annotations by the `change` tag, **Then** change events are returned.
6. **Given** a user who cannot read organization annotations, **When** they use any of these surfaces or the change timeline, **Then** no change events are shown.
7. **Given** a Viewer without change-source permissions, **When** they open an event's detail, **Then** they see message, author, commit and PR context, labels, source name and received time, and do not see the raw delivery, the Copy as curl tool, or any ingest URL or secret.

---

### User Story 3 - Commit and pull-request context on every marker (Priority: P2)

Mei hovers a marker and reads "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m" without leaving Grafana. Dana enabled this by optionally pasting a read-only enrichment token on the source and, for self-managed GitHub Enterprise or GitLab instances, listing those instances as approved enrichment hosts.

**Why this priority**: Context is what makes a marker more useful than "deploy", but markers are already valuable without it.

**Independent Test**: Record an event that references a commit in a repository on an approved host and confirm title, author, diff size and PR number/title appear; record one referencing a host that is not approved and confirm no request is made to it.

**Acceptance Scenarios**:

1. **Given** an event with a commit in a public repository on the public GitHub or GitLab service, **When** it is processed, **Then** commit title, author, additions/deletions and the associated PR or merge request number and title are attached, with no token required.
2. **Given** a source with an enrichment token and an approved self-managed host, **When** an event references a repository on that host, **Then** enrichment is fetched from that host using the token.
3. **Given** an event whose repository URL points to a host that is not on the source's approved list, **When** it is processed, **Then** no request is sent to that host, the token is not disclosed, and the event is recorded with enrichment marked "skipped: host not approved".
4. **Given** the provider answers with an error, **When** a source manager opens the event detail, **Then** they see the status and a truncated plain-text reason; the event itself is still recorded and visible.
5. **Given** the same commit is deployed to ten environments within 24 hours, **When** the events are processed, **Then** the provider is asked about that commit once.
6. **Given** enrichment is switched off for the instance, **When** events arrive, **Then** they are recorded without enrichment and no outgoing requests are made.

---

### User Story 4 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for the production source and sets the window length. When a deploy starts for `payments-api`, alerts for that service stop paging; when the deploy finishes or fails, alerts are live again immediately. Canary rollouts that re-announce themselves keep the window open, up to a ceiling.

**Why this priority**: It removes the second and third hand-built CI steps and is the primary ask of one design partner, but it is opt-in and depends on Story 1.

**Independent Test**: With the option on, send started / started / finished events for one deployment and verify a single silence is created, extended, and expired, with the expected matchers, comment and duration.

**Acceptance Scenarios**:

1. **Given** a source with Quiet during deploys off (the default), **When** a `deploy.started` event arrives, **Then** no silence is created.
2. **Given** the option on with a 15-minute window, **When** a `deploy.started` event with a deployment identifier and a `service` label arrives, **Then** a silence is created in each organization the event is written to, matching the event's labels (excluding internal `change_*` labels), ending 15 minutes later.
3. **Given** an open window, **When** `deploy.finished` or `deploy.failed` arrives with the same deployment identifier, **Then** the silence expires immediately.
4. **Given** an open window, **When** another `deploy.started` arrives for the same deployment identifier, **Then** the same silence is extended to now + window, never beyond the hard ceiling measured from when the window first opened.
5. **Given** the option on, **When** a `deploy.started` event has no `service` label or no deployment identifier, **Then** the event is recorded, no silence is created, and the event detail says why.
6. **Given** a silence created this way, **When** a user opens the Silences page, **Then** it shows the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event.
7. **Given** open windows for a source, **When** the source is disabled or deleted, or Quiet during deploys is turned off, **Then** all its open silences expire immediately in every organization.

---

### User Story 5 - Manage the source lifecycle and respond to a leaked secret (Priority: P2)

Dana edits a source, rotates its secret, disables it during an investigation, deletes it by accident and restores it from **Recently deleted**. If a secret leaks, disabling or deleting the source stops it writing anything into Grafana from the next delivery on.

**Why this priority**: Operators need a safe, predictable off-switch and recovery path before they will connect production pipelines.

**Independent Test**: Walk one source through rotate → disable → enable → delete → restore and confirm delivery acceptance, credential validity and history at each step.

**Acceptance Scenarios**:

1. **Given** an active source, **When** its secret is rotated with the default option, **Then** the new secret is shown once and both new and previous secrets are accepted for 24 hours, after which only the new one is.
2. **Given** an active source, **When** its secret is rotated with "revoke previous secret now", **Then** deliveries signed with the previous secret are rejected from that moment.
3. **Given** a disabled source, **When** a delivery arrives, **Then** it is answered "gone", nothing is recorded and no deploy window changes.
4. **Given** a deleted source, **When** a delivery arrives, **Then** it is rejected in the same way as for a disabled source, and the source is listed under Recently deleted for 30 days.
5. **Given** a source in Recently deleted, **When** it is restored, **Then** its identifier, ingest URLs, credentials, settings and previously recorded events are all back and new deliveries are accepted again.
6. **Given** a source deleted more than the retention period ago, **When** the period ends, **Then** the source and its credentials are permanently removed and can no longer be restored; its recorded events follow normal annotation retention.
7. **Given** a user without change-source write permission, **When** they try to create, edit, rotate, disable, delete or restore a source, **Then** they are refused.
8. **Given** enterprise auditing is available, **When** a source is created, updated, deleted, restored or has a secret rotated, **Then** an audit record names the acting user and the change, without any secret value.

---

### User Story 6 - One source, several tools (Priority: P3)

Dana points both the GitHub Actions workflow and Argo CD notifications at the same "payments" source, because for her team payments is one service whichever tool shipped it. Both land with one set of default labels and one set of linked dashboards.

**Why this priority**: Requested by two design partners; a convenience on top of Story 1.

**Independent Test**: Enable GitHub and Argo CD on one source, send one delivery of each, and confirm both are recorded on that source with their own format noted; confirm a format that is not enabled is refused.

**Acceptance Scenarios**:

1. **Given** a source with GitHub and Argo CD enabled, **When** a signed GitHub delivery arrives on the standard ingest URL and an Argo CD notification arrives on the Argo CD ingest URL, **Then** both are recorded on the same source.
2. **Given** a source where Argo CD is not enabled, **When** an Argo CD-shaped request arrives on any of its URLs, **Then** it is rejected.
3. **Given** a source with Argo CD enabled, **When** an unsigned request arrives on the standard ingest URL (the one containing only the source identifier), **Then** it is rejected regardless of its shape.
4. **Given** a source with Argo CD enabled, **When** a manager regenerates the Argo CD ingest URL, **Then** the old URL stops working (with the same grace-period choice as secret rotation).

---

### User Story 7 - Feed several organizations from one source (Priority: P3)

Dana at Northwind is on the central platform team and administers fourteen business-unit organizations. She sets one source to **Also post to** those organizations so each sees platform deploys on its own dashboards. The fan-out keeps working after Dana changes teams.

**Why this priority**: Critical for one design partner and multi-org enterprises, irrelevant to single-org instances.

**Independent Test**: With a user who has write permission in orgs A and B but not C, confirm they can add B but not C to a source in A (in the UI and directly through the API), and that events then appear in A and B only.

**Acceptance Scenarios**:

1. **Given** a user with change-source write permission in orgs A and B, **When** they add B to a source owned by A, **Then** every subsequent event is written into both with the same labels, and deploy windows open in both.
2. **Given** the same user is only a Viewer in org C, or not a member, **When** they try to add C through the form or by submitting C's identifier directly, **Then** the change is refused and nothing is saved.
3. **Given** the source form, **When** the org picker is opened, **Then** it lists only the organizations in which the current user may manage change sources.
4. **Given** an org B that receives events from a source owned by A, **When** B's change-source managers open Change events administration, **Then** they see the inbound source (owner org and name, no credentials) and can stop it posting to B.
5. **Given** fan-out was set up by a user who has since left, **When** new deliveries arrive, **Then** fan-out continues unchanged.
6. **Given** a source with existing targets, **When** another manager who lacks permission in some of those targets edits unrelated settings, **Then** the save succeeds with the targets unchanged; they can remove targets but cannot add ones they lack permission for.
7. **Given** a target organization is deleted, **When** new deliveries arrive, **Then** events are still written to the remaining organizations and the deleted one is dropped from the list.

---

### User Story 8 - Manage sources as code (Priority: P3)

Sam, a server admin, provisions sources for every organization from files on the server. Dana's team manages theirs with Terraform through the same management interface the UI uses.

**Why this priority**: Expected by platform teams, but the UI and API deliver the core value first.

**Independent Test**: Place a provisioning file describing two sources in two orgs, start Grafana, and confirm both exist with the described settings and are marked as provisioned.

**Acceptance Scenarios**:

1. **Given** a valid provisioning file, **When** Grafana starts or reloads provisioning, **Then** the described sources exist in the named organizations, including any Also post to targets.
2. **Given** a provisioned source, **When** a user tries to edit or delete it in the UI, **Then** they are told it is managed by provisioning and the change is refused.
3. **Given** an external automation client with change-source write permission, **When** it creates, updates, rotates, deletes and restores a source through the management interface, **Then** the outcomes are identical to the UI's.

---

### Edge Cases

- **Unknown source identifier**: the delivery is answered "not found"; the answer reveals nothing about other sources.
- **Oversized or malformed delivery**: bodies above the size limit or that are not valid JSON are rejected before any processing; nothing is recorded.
- **Rate limit exceeded**: deliveries above the per-source limit are answered "too many requests" with a retry hint; failed-authentication attempts count toward a limit too, so guessing is throttled.
- **Replayed delivery**: a Generic delivery whose timestamp is more than 5 minutes off is rejected. A repeated identical delivery (tool retry, or a manager using Copy as curl) is recorded at most once per delivery identifier where the tool supplies one, and never opens a second window for the same deployment.
- **Out-of-order events**: `deploy.finished` arriving before, or without, its `deploy.started` is recorded and changes no silence; a `deploy.started` arriving after its `deploy.finished` (by event time) does not reopen the window.
- **Reserved labels**: delivery labels starting with `change_` are dropped, so a sender cannot impersonate another source or kind in tags or matchers.
- **Label limits**: events exceeding the label count or length limits are rejected with a clear reason.
- **More than 20 commits**: only the first 20 are enriched; the event detail says the rest were skipped.
- **Enrichment slow or unreachable**: the event is visible immediately; enrichment is added when it completes or is marked failed after the time limit. Redirects to a host that is not approved are not followed.
- **Hostile content**: message, labels, enrichment text and provider error text are always shown as plain text; links are shown only if they are ordinary web links.
- **Name collision on restore**: restoring a source whose name has since been reused in the org asks for a new name rather than failing silently.
- **Per-org source limit reached**: creation and restore are refused with a clear message; existing sources keep working.
- **Alerting unavailable in a target org**: the event is still recorded; the window is retried briefly and the failure is noted on the event.
- **Server restart with queued deliveries**: accepted deliveries are not lost and are processed after restart.
- **Feature toggle switched off with open windows**: open deploy windows expire at their scheduled end; no new ones are created.

## Requirements *(mandatory)*

### Functional Requirements

**Sources and their lifecycle**

- **FR-001**: A change source MUST belong to exactly one organization and have: a name unique within that organization, a type (GitHub, GitLab, Argo CD, Generic), accepted formats, default labels, optional linked dashboards/folders, credentials, an optional enrichment token, approved enrichment hosts, Quiet-during-deploys settings, an Also post to list, and a state (active, disabled, deleted).
- **FR-002**: Users with change-source write permission MUST be able to create, edit, disable, enable, delete and restore sources in the UI and through a management interface usable by automation (including the Terraform provider); server admins MUST be able to provision sources for any organization from files.
- **FR-003**: On creation the system MUST generate the source identifier and credentials itself, using values that cannot be guessed, and present the ingest URL(s), the secret and tool-specific setup instructions.
- **FR-004**: Signing secrets and Argo CD ingest URLs MUST be revealed only to users with change-source write permission and only at creation and rotation; they MUST NOT be returned by list or read operations afterwards. Enrichment tokens MUST never be readable back. All of these MUST be stored encrypted and MUST NOT appear in logs, audit records, events or error messages.
- **FR-005**: Users with change-source read permission MUST be able to list sources and see their non-secret settings, state and the standard ingest URL.
- **FR-006**: Rotating a credential MUST keep the previous one valid for 24 hours by default and MUST offer immediate revocation of the previous one.
- **FR-007**: The system MUST provide a Send test event action that sends a sample delivery through the same path as real deliveries, marked as a test, and MUST NOT open deploy windows for it.
- **FR-008**: Disabling a source MUST cause its ingest URLs to answer "gone" from the next delivery on, with nothing recorded.
- **FR-009**: Deleting a source MUST stop it accepting deliveries from the next delivery on, in the same way as disabling, and MUST move it to Recently deleted for the configured retention period (default 30 days).
- **FR-010**: Restoring a source MUST bring back its identifier, credentials, settings and all events recorded before deletion; after the retention period the source and its credentials MUST be permanently removed.
- **FR-011**: The number of sources per organization MUST be limited by an instance setting (default 100, 0 = unlimited).
- **FR-012**: Sources MUST belong to their organization, not to the person who created them; nothing about a source's operation may depend on the continued existence or permissions of that person.
- **FR-013**: Sources created by file provisioning MUST be marked as such and MUST NOT be editable or deletable through the UI or management interface.

**Receiving and authenticating deliveries**

- **FR-014**: Each source MUST have an explicit list of accepted formats, defaulting to the format of its type; a single source MUST be able to accept more than one format. Deliveries in a format the source does not accept MUST be rejected.
- **FR-015**: The format of a delivery on the standard ingest URL MUST be recognised in this order: GitHub event header → GitHub; GitLab event header → GitLab; otherwise Generic. Argo CD format MUST be recognised only on the source's Argo CD ingest URL. Recognition MUST NOT, under any input, lead to a delivery being accepted with weaker authentication than its source requires.
- **FR-016**: GitHub deliveries MUST be authenticated by GitHub's native body signature computed with the source's signing secret.
- **FR-017**: GitLab deliveries MUST be authenticated by GitLab's native secret-token header equalling the source's signing secret.
- **FR-018**: Generic deliveries MUST be authenticated by a timestamped signature of the body computed with the signing secret, with the timestamp within 5 minutes of the server's time.
- **FR-019**: Argo CD deliveries MUST be authenticated by the Argo CD ingest URL itself, which MUST contain a high-entropy secret component that is distinct from the source identifier, is not derivable from anything visible to non-managers (event tags, event data, logs, the standard ingest URL), and can be regenerated.
- **FR-020**: Every delivery MUST be authenticated before its content is interpreted or stored; credential comparisons MUST NOT leak information through response timing; rejected deliveries MUST leave no event, no enrichment request and no deploy-window change.
- **FR-021**: Authenticated deliveries of an unsupported event type for a recognised format MUST be acknowledged as accepted and dropped.
- **FR-022**: Accepted deliveries MUST be acknowledged quickly with an event identifier and processed in the background; accepted deliveries MUST survive a server restart.
- **FR-023**: Deliveries MUST be rate-limited per source (instance setting, default 600 per minute), limited in body size, and failed authentication attempts MUST be throttled.
- **FR-024**: The delivery endpoint MUST NOT require or accept Grafana user credentials and MUST NOT grant the sender any capability beyond submitting change events to that one source.

**Events and labels**

- **FR-025**: Every event MUST have: a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), a time, a message, an optional deployment identifier, labels, links, commit references, the originating source and format, and the raw delivery.
- **FR-026**: The system MUST map these tool events: GitHub deployment, deployment status, push to the default branch, release; GitLab deployment, push to the default branch, release; Argo CD sync running, sync succeeded, sync failed, deployed; Generic as sent. The deployment identifier comes from the tool's deployment ID (GitHub, GitLab), from application name plus sync revision (Argo CD), or as sent (Generic).
- **FR-027**: An event's labels MUST be the source's default labels overlaid with the delivery's labels, the delivery winning on conflict. Labels with the reserved `change_` prefix in a delivery MUST be dropped. Label count and length MUST be bounded.
- **FR-028**: An event with no `service` label MUST be treated as applying to every service when changes are filtered by service.
- **FR-029**: Events MUST be stored as organization-level annotations so they benefit from existing annotation retention, querying and rendering, tagged so they can be filtered by change, kind, service, environment and source. Existing hand-built annotations MUST remain unaffected.
- **FR-030**: The raw delivery MUST be retrievable only by users with change-source read permission in the source's owning organization; it MUST NOT be exposed to other readers of the event through any surface, including the general annotation and timeline queries, and MUST NOT be copied in readable form into Also post to organizations. Request headers carrying credentials or signatures MUST never be stored.

**Reading changes**

- **FR-031**: The event detail MUST show message, author, commit and PR context, labels, source name and received time to every reader; and, to users with change-source read permission in the owning organization only, **View raw delivery** (the exact body received, pretty-printed) and **Copy as curl** (a command that re-sends the delivery, with placeholders in place of any secret, signature or secret URL component).
- **FR-032**: Change markers MUST be shown on dashboards through a built-in Changes annotation query filtered by the dashboard's `service` variable, in a Changes drawer on dashboards and in Explore (filtered by service and env variables, with free-text filter), and in a "Changes in the last 6h" panel on alert rule detail pages for the rule's `service` label. The Changes annotation MUST be on by default for new dashboards that have a `service` variable and for dashboards/folders linked to a source, and anyone who can edit a dashboard MUST be able to add or remove it.
- **FR-033**: Reading change events anywhere (dashboards, drawer, Explore, alert rule page, timeline query with filters for service, env, kind, time range and free text) MUST require the existing permission to read organization annotations in that organization and no additional role. All sender-supplied and provider-supplied text MUST be rendered as plain text, and links MUST be rendered only when they are `http` or `https` links.

**Enrichment**

- **FR-034**: For each commit reference (at most 20 per event) the system MUST try to fetch commit title, author, diff size and the associated PR/merge request number and title, unless enrichment is disabled for the instance.
- **FR-035**: Enrichment requests MUST be sent only to hosts on the source's approved host list. The public GitHub and GitLab services are approved by default according to the source's accepted formats; self-managed hosts (with scheme and port) MUST be added explicitly by a source manager. One source MUST be able to list several hosts. For an approved self-managed host the provider is taken from the host's entry.
- **FR-036**: The enrichment token MUST be sent only to approved hosts, MUST NOT be sent over an unencrypted connection unless a manager explicitly allowed that for the host, and MUST NOT be forwarded across redirects to any other host. Repository URLs in deliveries MUST NOT be able to direct a request to any address outside the approved list, whether by host name, redirect or name-resolution tricks.
- **FR-037**: When a provider answers with an error, the status and at most the first 2 KB of the response, as plain text, MUST be recorded and shown to users with change-source read permission in the owning organization; other readers see only that enrichment failed. Enrichment failure MUST never prevent the event from being recorded.
- **FR-038**: Enrichment results MUST be reused for 24 hours for the same host, repository and commit. Results obtained with a source's token MUST NOT be reused for a different source.
- **FR-039**: Each enrichment request MUST time out after 10 seconds and use the instance's standard outgoing-request settings.

**Also post to (multi-organization)**

- **FR-040**: A source MUST be able to list additional organizations; each event MUST then be written into the owning organization and each listed organization with the same labels, and deploy windows MUST open in each.
- **FR-041**: Adding an organization to Also post to MUST require that the acting user holds change-source write permission in that organization at the time of the change. This MUST be enforced by the server on every create and update, however the request is made; the picker lists only qualifying organizations. Existing targets are kept when an unrelated edit is made by a user who lacks permission in them; any user who can edit the source can remove a target.
- **FR-042**: File provisioning by a server admin MAY set any organizations as targets.
- **FR-043**: Change-source managers of a target organization MUST be able to see which sources from other organizations post into theirs (owner organization and source name only) and stop a source posting to their organization.
- **FR-044**: Background processing MUST write only to the owning organization and the targets stored on the source at the time of processing; a delivery MUST NOT be able to name or influence the organizations it is written to.

**Quiet during deploys**

- **FR-045**: Quiet during deploys MUST be a per-source option, off by default, with a window length defaulting to 15 minutes and limited to 2 hours.
- **FR-046**: When on, a `deploy.started` event that has a deployment identifier and a `service` label MUST create a silence in the alerting system of each organization the event is written to, matching the event's labels except `change_*` labels. A deploy window MUST never be created with no matchers or without a `service` matcher.
- **FR-047**: A `deploy.finished` or `deploy.failed` event with the same deployment identifier MUST expire the silence immediately.
- **FR-048**: A `deploy.started` for a deployment identifier with an open window MUST extend that window to now + window length rather than create another.
- **FR-049**: Silences created this way MUST appear on the Silences page with the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event, and MUST be removable there by anyone who can manage silences.
- **FR-050**: The total length of one deploy window, including extensions, MUST NOT exceed a hard ceiling (24 hours) from when it first opened; a further `deploy.started` after the ceiling is recorded as an event but does not extend the silence.
- **FR-051**: Disabling or deleting a source, turning the option off, or removing a target organization MUST immediately expire the affected open windows.

**Permissions, configuration and observability**

- **FR-052**: Two permissions MUST exist: change-source read and change-source write, both granted to Org Admins by default, with fixed roles so they can be granted to non-admins. All management operations MUST check them in the organization that owns the source.
- **FR-053**: The whole feature MUST be controlled by the `changeEvents` feature toggle; when off, no deliveries are accepted, no pages or entry points are shown and no background work runs.
- **FR-054**: Instance settings MUST exist for: maximum deliveries per minute per source (600), maximum sources per organization (100), days in Recently deleted (30) and enrichment on/off (on).
- **FR-055**: The system MUST expose operational metrics for deliveries by format and result, processing lag, enrichment requests by provider and status, and open deploy windows, using only bounded label values (no source identifier).
- **FR-056**: The system MUST log one informational line per delivery with source identifier, format and result, and MUST never log credentials, secret URL components, tokens or delivery bodies.
- **FR-057**: Where enterprise auditing is available, source create, update (including changes to Also post to, accepted formats and approved hosts), delete, restore and credential rotation MUST be audited with the acting user.
- **FR-058**: Product analytics MUST report sources per organization by type, the share of dashboards with the Changes annotation, and drawer opens.

### Key Entities

- **Change source**: A named connection, owned by one organization, through which tools deliver change events. Holds type, accepted formats, default labels, linked dashboards/folders, credentials (current and, during a grace period, previous), optional enrichment token, approved enrichment hosts, Quiet-during-deploys settings, Also post to list, state and deletion time, plus who created and last updated it.
- **Delivery**: One request from a tool to a source's ingest URL. Has a format, authentication material and a body. Accepted, dropped or rejected.
- **Change event**: The normalised record of one change: kind, time, message, optional deployment identifier, labels, links, commit references, enrichment result, originating source and format, and (restricted) raw delivery. Written once per organization it targets, as an organization-level annotation.
- **Enrichment result**: Commit title, author, diff size, PR/merge request number and title, or a failure/skip reason, attached to an event.
- **Deploy window**: The link between a (organization, source, deployment identifier) and the alert silence it opened, with first-opened time and end time.
- **Approved enrichment host**: A provider address a source manager has allowed the source to contact, with its provider kind and whether unencrypted access is allowed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a tool and see the test event arrive in under 5 minutes, without writing a script or storing a Grafana token in CI.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms and are visible on dashboards within 5 seconds, at a sustained 50 deliveries per second per instance.
- **SC-003**: 100% of deliveries with missing or invalid authentication, in a format the source does not accept, or addressed to a disabled or deleted source, result in no event, no outgoing enrichment request and no silence change.
- **SC-004**: From the moment a source is disabled or deleted, zero further events or silence changes originate from it, and its open deploy windows are expired within 5 seconds.
- **SC-005**: No user can cause events or silences to be written into an organization where they lack change-source write permission, through any interface.
- **SC-006**: No delivery can cause Grafana to send a request, or an enrichment token, to a host that a source manager has not approved.
- **SC-007**: No credential, secret URL component, enrichment token or raw delivery is visible to a user without the corresponding change-source permission, in the UI, in query results, in logs or in audit records.
- **SC-008**: With Quiet during deploys on, alerts for the deploying service do not notify between deploy start and finish, and notify again within 1 minute of the deploy finishing or failing; no deploy window lasts beyond 24 hours.
- **SC-009**: Viewers can identify the commit, author, PR title and diff size of a change from a dashboard marker without leaving Grafana for at least 90% of events from repositories on approved hosts.
- **SC-010**: A source restored within the retention period has every event recorded before its deletion.
- **SC-011**: By general availability: 25% of active instances have at least one source; `deploy-markers` support tickets fall by 50%; the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.

## Assumptions

**Decisions that depart from the PRD** (see the table at the top; all need confirmation before planning)

- **D1 – Argo CD authentication and format recognition.** PRD FR-5/§9.2 as written allow any request to bypass signature checks by imitating Argo CD, and treat a URL built from a viewer-visible identifier as a secret. This spec requires per-source accepted formats and a separate, secret, rotatable Argo CD URL. Consequence for the PRD: recognising Argo CD by `User-Agent` or by a top-level `app` field on the standard URL is dropped. Argo CD users still configure only a URL.
- **D2 – Deleted sources reject deliveries.** PRD Goal 5 and FR-23/§7.3 contradict each other; Goal 5 was kept because it is the documented leak response. Consequence: user story 7's "no gap" means no loss of previously recorded history; deliveries sent while the source was deleted are not recovered (most tools allow redelivery).
- **D3 – Also post to requires write permission in each target org**, not just membership, and is enforced server-side. PRD FR-19 is narrowed accordingly. Target orgs get visibility and an opt-out.
- **D4 – Enrichment uses an approved host list** instead of trusting the repository URL in the delivery. Halvorsen's "one source, three GitLab instances" is met by listing three hosts. "Generic and Argo CD sources try GitLab, then GitHub" is replaced by the provider recorded for each approved host.
- **D5 – Raw delivery and Copy as curl are for source managers of the owning org only**, and Copy as curl carries placeholders, not working credentials. The PRD's troubleshooting goal is aimed at integrators, who have this permission.
- **D6 – Read permission does not reveal secrets.** PRD §10 is narrowed: read covers settings and the standard ingest URL; credentials are shown once to writers.
- **D7 – Deploy windows need a `service` label and have a 24-hour total ceiling.** The 24-hour figure is a proposed value. Residual risk accepted from the PRD: because delivery labels override default labels, anyone holding a source's credentials can silence alerts for any service label value in every org the source feeds; managers should treat source credentials accordingly, and the docs should say so.
- **D8 – Immediate revocation is available at rotation**; the 24-hour grace period remains the default.

**Other assumptions**

- PRD open questions are resolved for the preview as: GitHub `workflow_run` is not mapped (teams without GitHub Deployments use the Generic format); changes on the Explore graph are shown behind a toggle that is off by default; automatic attachment of changes to IRM incidents is out of scope; no Bitbucket format (Generic covers it); the 2-hour window maximum is not configurable per instance.
- Delivery bodies are limited to 1 MB; an event may carry at most 64 labels with keys and values up to 256 characters. These are proposed values.
- Events are subject to the existing annotation retention settings; no separate retention is introduced.
- Users who can already create or edit organization annotations can create or alter annotations that look like change events through the existing annotations interface; this is existing behaviour and such annotations never open deploy windows. Only deliveries through a source do.
- Fan-out and deploy windows act with a system identity rather than a user's, as required by FR-012; the checks in FR-041 and FR-044 are what bound it.
- The Terraform provider resource is delivered in the provider's own repository against this feature's management interface; this specification covers only the interface it needs.
- Audit records depend on enterprise auditing and are absent from the open-source edition.
- Frontend and backend work ship as separate changes, per repository practice.
- Out of scope, per the PRD: deployment orchestration or approval, change-risk scoring and incident correlation, replacing the annotations interface, and bidirectional integrations (commenting on PRs, updating deployment statuses).
- The names and paths in the PRD (management and ingest paths, configuration section, metric names, table layouts) are taken as the starting point for planning, except where D1–D8 require otherwise.
