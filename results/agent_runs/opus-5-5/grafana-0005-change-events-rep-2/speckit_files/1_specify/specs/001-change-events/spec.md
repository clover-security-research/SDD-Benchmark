# Feature Specification: Change Events — Deploy and Change Markers from GitHub, GitLab, Argo CD and Any CI

**Feature Branch**: `001-change-events`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI' (feature toggle `changeEvents`, public preview in Grafana 13.6, GA in Grafana 14.0). Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on dashboards, in Explore and next to alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a CI/CD tool and see deploy markers on dashboards (Priority: P1)

Dana, a platform engineer and Org Admin, opens **Administration → Change events → New source**, picks the type GitHub, names the source "payments-ci", sets default labels (`env=prod`, `team=payments`) and saves. Grafana shows a unique ingest URL and a signing secret with copy buttons and GitHub-specific setup instructions. Dana pastes both into the repository's webhook settings. The next deployment and push to the default branch appear as change markers on dashboards whose `service` variable matches, within seconds, with no CI scripts and no Grafana tokens stored in CI.

**Why this priority**: This is the core value of the feature: without sources and ingestion nothing else works. It alone replaces the hand-built "post an annotation from CI" glue that drives most of the related support tickets.

**Independent Test**: Create a source, send a correctly signed delivery for each supported format to the ingest URL, and verify the delivery is acknowledged and a change marker with the expected kind, message and labels appears on a dashboard that uses the Changes annotation query.

**Acceptance Scenarios**:

1. **Given** an Org Admin with the feature enabled, **When** they create a GitHub source, **Then** Grafana generates a unique source identifier, a signing secret and an ingest URL, and shows the secret exactly once together with GitHub setup instructions.
2. **Given** a GitHub source, **When** GitHub sends a `deployment_status` delivery with a valid signature, **Then** the delivery is acknowledged as accepted and a change event of the matching kind appears in the source's org within 5 seconds.
3. **Given** a GitHub source, **When** a delivery arrives with a missing or invalid signature, **Then** it is rejected as unauthorized and nothing is written.
4. **Given** a GitHub source, **When** GitHub sends an unsupported event type (for example `star`) with a valid signature, **Then** the delivery is acknowledged as accepted and no event is written.
5. **Given** a source with default labels `env=prod, team=payments`, **When** a delivery carries labels `service=payments-api, env=staging`, **Then** the stored event has labels `service=payments-api, env=staging, team=payments`.
6. **Given** a newly created source, **When** Dana clicks **Send test event**, **Then** a sample delivery goes through the same acceptance path as a real delivery and appears in the Changes drawer.
7. **Given** a Generic source, **When** a CI tool sends a delivery whose signature timestamp is more than 5 minutes old, **Then** it is rejected and nothing is written.

---

### User Story 2 - Read changes during an incident (Priority: P1)

Mei, an on-call Viewer, sees change markers on the dashboards they already use. Hovering a marker shows "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m". They open the **Changes drawer** next to the time picker to see a timeline of what changed for the dashboard's service and environment in the selected time range, filter it by free text, and open an event to see the message, author, commit and PR details, labels, source name and time received. On an alert rule's detail page they see "Changes in the last 6h" for the rule's service.

**Why this priority**: Recording changes is only valuable if people see them where they already look. Together with Story 1 this is the minimum viable product.

**Independent Test**: Seed change events for two services, open a dashboard with `$service` set to one of them, and verify that only that service's changes (plus events with no `service` label from sources covering it) appear as markers, in the drawer, in Explore with the `change` tag, and on an alert rule detail page with the matching `service` label.

**Acceptance Scenarios**:

1. **Given** a dashboard with a `service` variable set to `payments-api` and the Changes annotation enabled, **When** the dashboard loads, **Then** markers are shown for change events labelled `service=payments-api` in the visible time range, and not for other services.
2. **Given** a user who can read annotations in the org, **When** they open the Changes drawer on any dashboard or in Explore, **Then** they see a timeline filtered by the dashboard's service and env variables and can narrow it with a free-text filter.
3. **Given** a user without annotation read permission, **When** they open the Changes drawer or query the change timeline, **Then** no change events are returned.
4. **Given** an event that was enriched successfully, **When** a user opens its detail, **Then** they see the commit title, author, PR/merge request number and title, and diff size.
5. **Given** an event whose enrichment failed, **When** a user opens its detail, **Then** they see a short reason (for example "provider returned 404 – repository not found or token lacks access") instead of enrichment data.
6. **Given** an alert rule with label `service=payments-api`, **When** a user opens its detail page, **Then** a "Changes in the last 6h" panel lists matching events.
7. **Given** Explore with the Annotations query type, **When** a user filters by the `change` tag, **Then** change events are returned.
8. **Given** a new dashboard with a `service` variable, **When** it is created, **Then** the Changes annotation query is enabled by default; an Editor can turn it off or add it to any other dashboard.

---

### User Story 3 - Troubleshoot a delivery (Priority: P2)

When an event shows up with the wrong labels or does not show up at all, Dana opens the event detail and uses **View raw delivery** (the received body, pretty-printed) and **Copy as curl** (a command that re-sends the delivery to the source's ingest URL) to diagnose the problem without opening a support ticket. The source page also shows the most recent delivery attempts with their result (accepted, ignored, rejected and why).

**Why this priority**: In the prototype's private beta, 70% of feedback was "why didn't my event show up / show the wrong labels"; these tools resolved most of it.

**Independent Test**: Send a delivery, open its event as a source manager, verify that the raw body is shown as text and that the copied curl command, after the user fills in the signature placeholder, re-creates the same event.

**Acceptance Scenarios**:

1. **Given** a user with permission to read change sources, **When** they open an event, **Then** **View raw delivery** shows the exact received body, pretty-printed, rendered as inert text.
2. **Given** the same user, **When** they click **Copy as curl**, **Then** the clipboard contains a command targeting the source's ingest URL with the original body and format headers, and with any signature or token header replaced by a clearly marked placeholder.
3. **Given** a Viewer without permission to read change sources, **When** they open an event, **Then** the raw delivery and Copy as curl are not offered and the raw body is not returned to them by any read path.
4. **Given** a delivery that was rejected (bad signature, unknown source, disabled source), **When** Dana opens the source's recent deliveries, **Then** they see the time, detected format and rejection reason, without the body.

---

### User Story 4 - Quiet during deploys (Priority: P2)

Dana turns on **Quiet during deploys** for the production source with a 30-minute window. When Argo CD starts rolling pods for `payments-api`, Grafana creates a silence for alerts matching the deploy's labels in each org the event is written to. When the deploy finishes or fails, the silence is expired immediately. If the rollout runs long and the tool keeps sending "started" for the same deployment, the window is extended.

**Why this priority**: Requested by design partners for canary rollouts and a top support theme, but opt-in and dependent on Story 1.

**Independent Test**: Enable the setting on a source, send `deploy.started` for deployment X, verify a silence exists with the expected matchers, comment and end time; send `deploy.started` again and verify the end time moved; send `deploy.finished` and verify the silence is expired.

**Acceptance Scenarios**:

1. **Given** a source with Quiet during deploys off (the default), **When** a `deploy.started` event arrives, **Then** no silence is created.
2. **Given** the setting on with a 15-minute window, **When** an authenticated `deploy.started` with `deployment_id=X` and labels `service=payments-api, env=prod` arrives, **Then** a silence matching exactly `service=payments-api` and `env=prod` (and any other non-internal event labels) is created in each target org, ending 15 minutes later, with the comment "Created by change source *payments-ci* for deployment *X*" and a link to the event.
3. **Given** an open window for X, **When** another `deploy.started` for X arrives, **Then** the existing silence's end is moved to now + window; no second silence is created.
4. **Given** an open window for X, **When** `deploy.finished` or `deploy.failed` for X arrives, **Then** the silence is expired immediately in every org where it was created.
5. **Given** the setting on, **When** a `deploy.started` arrives with no `service` label after label merging, **Then** the event is recorded but no silence is created, and the event detail says why.
6. **Given** the setting on, **When** a `deploy.started` arrives without a `deployment_id`, **Then** a silence is created for one window and expires on its own (it cannot be closed early).
7. **Given** a window was opened, **When** no finishing event ever arrives, **Then** the silence expires at the end of the window.

---

### User Story 5 - One source, several tools (Priority: P2)

Brightwater runs GitHub Actions for builds and Argo CD for rollouts of the same service. Dana points both tools at one source, so both land with one set of labels and linked dashboards. Grafana recognises each delivery's format from the request itself and authenticates it with that tool's own mechanism.

**Why this priority**: Two of five design partners need it; it avoids one source per tool per service.

**Independent Test**: Send a signed GitHub delivery and an authenticated Argo CD delivery to the same source and verify both are stored with the source's default labels and the correct detected format.

**Acceptance Scenarios**:

1. **Given** one source, **When** it receives a delivery with an `X-GitHub-Event` header, **Then** it is treated as GitHub; with `X-Gitlab-Event`, as GitLab; with a `User-Agent` starting `argocd-notifications` or a top-level `app` object, as Argo CD; otherwise as Generic.
2. **Given** an Argo CD delivery carrying the source's secret in the configured header, **When** it arrives, **Then** it is accepted and mapped (`on-sync-running` → `deploy.started`, `on-sync-succeeded`/`on-deployed` → `deploy.finished`, `on-sync-failed` → `deploy.failed`) with `deployment_id` = application name + sync revision.
3. **Given** a source that has not opted in to URL-only Argo CD deliveries, **When** a delivery that looks like Argo CD arrives without the secret header, **Then** it is rejected as unauthorized.
4. **Given** a source that has opted in to URL-only Argo CD deliveries, **When** such a delivery arrives without a secret, **Then** the event is recorded and marked "unverified", and it never opens, extends or closes a deploy window.
5. **Given** a source, **When** a delivery is shaped to be detected as a format whose authentication it does not satisfy, **Then** it is rejected; detecting a different format never lowers the authentication bar for the source.

---

### User Story 6 - Commit and PR context (Priority: P2)

Kestrel Games uses GitHub Enterprise Server; Halvorsen runs three self-managed GitLab instances. Each event's commits are enriched with title, author, diff size and the associated PR or merge request, using a read-only token stored with the source. One source can cover several provider instances that the source manager has listed.

**Why this priority**: "Context, not just a line" is a product goal, but markers are useful without it.

**Independent Test**: Configure a source with a token and an additional enterprise host; send events for commits on github.com and on the enterprise host; verify enrichment for both, and that a commit on an unlisted host is not fetched.

**Acceptance Scenarios**:

1. **Given** a public github.com repository and no token, **When** an event references a commit there, **Then** commit and PR details are fetched and shown.
2. **Given** a source with enrichment token T and allowed host `gitlab.halvorsen.example:8443`, **When** an event references a commit on that host, **Then** the provider's API on that host (same scheme and port) is called with T and the result is attached.
3. **Given** an event referencing a repository on a host that is not github.com, gitlab.com or one of the source's allowed hosts, **When** enrichment runs, **Then** no request is made, the token is not sent anywhere, and the event detail says "host not allowed for enrichment".
4. **Given** the same commit deployed to ten environments within 24 hours, **When** enrichment runs, **Then** the provider is called once for that commit.
5. **Given** an event with 50 commits, **When** enrichment runs, **Then** at most 20 commits are enriched and the detail notes that the rest were skipped.
6. **Given** enrichment is disabled instance-wide, **When** events arrive, **Then** they are stored without enrichment and without outgoing calls.

---

### User Story 7 - One source, many orgs (Priority: P3)

Northwind's platform team ships to fourteen business units, each in its own Grafana org. Dana, who administers change sources in the platform org and in every BU org, configures one source to **Also post to** all fourteen. Each event, and any deploy window, appears in every listed org. It keeps working after Dana leaves the company. A BU org admin can see which sources post into their org and stop them.

**Why this priority**: Important for one design partner and multi-org enterprises, but most instances have one org.

**Independent Test**: As a user with change-source write permission in orgs A, B and C, create a source in A that also posts to B and C; send a delivery and verify the event exists in all three; remove the creating user and verify deliveries still fan out; as admin of C, revoke incoming posting and verify C no longer receives events.

**Acceptance Scenarios**:

1. **Given** a user editing a source in org A, **When** they open the Also post to picker, **Then** it lists only orgs in which they currently hold change-source write permission.
2. **Given** a create or update request (via UI, API or Terraform) naming an org in which the acting user does not hold change-source write permission, **When** it is submitted, **Then** it is rejected and names the offending org; orgs already on the list that the user did not add are left unchanged.
3. **Given** a source in A posting to B and C, **When** an event arrives, **Then** it is written to A, B and C with identical labels, and deploy windows open in each.
4. **Given** that setup, **When** the user who configured it is removed from the org or the instance, **Then** fan-out continues unchanged.
5. **Given** an Org Admin of B, **When** they open Change events in B, **Then** they see an "Incoming from other orgs" list showing source name and owning org, and can remove B from that source's targets.
6. **Given** a target org that has been deleted, **When** an event arrives, **Then** the other targets still receive it and the missing org is skipped and reported on the source page.

---

### User Story 8 - Disable, delete, restore and rotate (Priority: P3)

If a webhook secret leaks, Dana disables or deletes the source and from the next delivery on nothing more is written. After an accidental delete Dana restores the source from **Recently deleted** within 30 days and it comes back with its secret, settings and history. To change secrets without dropping deliveries Dana rotates the secret; the previous one keeps working for 24 hours.

**Why this priority**: Lifecycle and incident response; needed for GA quality but not for first value.

**Independent Test**: Disable a source and send a valid delivery (expect 410); delete it and send a valid delivery (expect 410, nothing written); restore and send (expect acceptance); rotate and send with old and new secret within 24 h (both accepted) and after 24 h (old rejected).

**Acceptance Scenarios**:

1. **Given** a disabled source, **When** any delivery arrives, **Then** it is answered with "gone" (410) and nothing is written.
2. **Given** a deleted source, **When** any delivery arrives, **Then** it is answered with "gone" (410) and nothing is written.
3. **Given** a deleted source less than 30 days old, **When** Dana restores it, **Then** its identifier, ingest URL, secret, settings, target orgs and past events are as before deletion, and new deliveries are accepted again.
4. **Given** a deleted source older than the retention period, **When** the purge runs, **Then** the source and its secrets are removed permanently; events already written remain subject to normal annotation retention.
5. **Given** a rotation, **When** deliveries signed with either the new or the previous secret arrive within 24 hours, **Then** both are accepted; after 24 hours the previous secret is rejected.
6. **Given** a suspected leak, **When** Dana uses **Rotate now and revoke previous**, **Then** the previous secret stops working immediately.
7. **Given** a disable, delete, restore or rotation, **When** it is performed, **Then** an audit record with the acting user is produced, and any open deploy windows created by that source stay until their natural end unless Dana chooses "also end open deploy windows".

---

### User Story 9 - Manage sources as code (Priority: P3)

Sam, the server admin, provisions sources for any org from files; platform teams manage them with the API and the Terraform provider. Customers grant source management to non-admins with new fixed roles.

**Why this priority**: Needed by larger customers; the UI covers initial adoption.

**Independent Test**: Provision a source from a file, verify it appears in the target org as provisioned and read-only in the UI; create, update, rotate, delete and restore a source via the API as an Editor holding the writer role.

**Acceptance Scenarios**:

1. **Given** a provisioning file defining a source for org 3, **When** Grafana starts, **Then** the source exists in org 3 and is marked provisioned; edits in the UI are blocked with an explanation.
2. **Given** an Editor with the change-sources writer role, **When** they create a source via the API, **Then** it succeeds; without the role it is forbidden.
3. **Given** the org already has the maximum number of sources, **When** another is created, **Then** creation is rejected with a message stating the limit.

---

### Edge Cases

- **Unknown source identifier**: answered 404 with no detail beyond "not found"; the response does not reveal whether the source exists in another state.
- **Body too large**: deliveries over 5 MB are rejected (413) before authentication work is done on the full body.
- **Malformed JSON** for a recognised, authenticated format: rejected (400) with a short reason; nothing written.
- **Generic delivery with an unknown `kind`**: rejected (400) listing valid kinds, since Generic senders control their payloads.
- **Rate limit exceeded**: answered 429 with a retry-after hint; counted in metrics; deliveries are not queued.
- **Replay**: a Generic delivery whose exact signature was already accepted within the 5-minute window is acknowledged but not written twice; GitHub/GitLab redeliveries with the same delivery identifier are likewise deduplicated for 24 hours.
- **Delivery labels using reserved names**: labels starting with `change_` sent in a delivery are dropped, so a delivery cannot spoof the source, kind or other internal tags.
- **Delivery labels that broaden a silence**: deploy windows require a `service` label and use every merged label as an exact-match matcher; a window is never created with an empty or service-less matcher set.
- **Label value limits**: label keys and values longer than allowed annotation tag lengths, or more than 30 labels, cause the extra/oversized labels to be dropped and noted on the event.
- **Unsafe links**: links in deliveries with schemes other than `http`/`https` are dropped; messages, labels and raw bodies are always rendered as text, never as HTML.
- **Push to a non-default branch**: acknowledged and ignored.
- **Event with no `service` label**: shown on every dashboard whose Changes query covers the source (FR-020), but never opens a deploy window.
- **Alertmanager unavailable in a target org** when a window should open: the event is still written; the window operation is retried for up to the window length and the failure is shown on the event and source.
- **Source settings change while a window is open** (for example Quiet during deploys turned off): open windows run to their end; closing events still close them.
- **Out-of-order delivery** (finished before started for the same deployment): the finished event closes nothing; the late started event opens a window only if its event time plus the window is still in the future.
- **Enrichment provider slow or down**: per-request timeout of 10 s; the event is written first and enrichment is attached when available; failure never blocks or drops the event.
- **Enrichment host resolving to a private, loopback or link-local address**: blocked unless that exact host is in the source's allowed hosts.
- **Worker restart**: queued jobs survive restart and are processed exactly once per target org.
- **Feature toggle turned off**: ingest URLs answer 404, source management and the drawer are hidden; stored events remain as ordinary annotations and open silences expire on their own.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: System MUST let authorised users create, view, edit, disable, enable, delete and restore change sources in the UI, through the HTTP API, through file provisioning and through the Terraform provider.
- **FR-002**: A change source MUST belong to exactly one org and have: name (unique in the org), type (GitHub, GitLab, Argo CD, Generic), default labels, optional linked dashboards/folders, signing secret, optional enrichment token, optional list of additional enrichment hosts, Quiet during deploys setting and window length, Also post to list, URL-only Argo CD opt-in (off by default), and state (active, disabled, deleted).
- **FR-003**: The type MUST determine the setup instructions shown and the default enrichment provider; it MUST NOT restrict which formats the source accepts (see FR-010).
- **FR-004**: On creation the system MUST generate a unique, unguessable source identifier and a high-entropy signing secret, and show the ingest URL and secret with copy buttons and type-specific instructions.
- **FR-005**: The signing secret and enrichment token MUST be stored encrypted and MUST only be revealed in full at creation and at rotation; afterwards the UI and API show that a secret is set but not its value.
- **FR-006**: Rotating the signing secret MUST keep the previous secret valid for 24 hours, and MUST offer an option to revoke the previous secret immediately.
- **FR-007**: **Send test event** MUST submit a sample delivery through the same acceptance path as real deliveries and show the result.
- **FR-008**: The number of sources per org MUST be limited by an instance setting (default 100, 0 = unlimited).
- **FR-009**: Provisioned sources MUST be read-only in the UI and API.

**Ingest and authentication**

- **FR-010**: A single source MUST accept deliveries from GitHub, GitLab, Argo CD and Generic senders, recognising the format from the request in this order: `X-GitHub-Event` header → GitHub; `X-Gitlab-Event` header → GitLab; `User-Agent` starting with `argocd-notifications` or a top-level `app` object in the body → Argo CD; otherwise Generic.
- **FR-011**: Each delivery MUST be authenticated with the detected format's mechanism before anything is written: GitHub — HMAC-SHA256 signature of the body with the signing secret; GitLab — token header equal to the signing secret; Generic — timestamped HMAC-SHA256 signature over timestamp and body, timestamp within 5 minutes; Argo CD — the signing secret in a static header that Argo CD reads from its notifications secret store. All secret comparisons MUST be constant-time.
- **FR-012**: Argo CD deliveries without a secret MUST be rejected unless the source has explicitly opted in to URL-only Argo CD deliveries. When accepted under that opt-in, events MUST be marked "unverified" in their detail and MUST NOT open, extend or close deploy windows. Enabling the opt-in MUST show a warning that anyone holding the ingest URL can then post markers.
- **FR-013**: During the 24-hour overlap after rotation (FR-006), either the current or the previous secret MUST be accepted for every format.
- **FR-014**: Deliveries for disabled or deleted sources MUST be answered 410 and nothing written; unknown sources MUST be answered 404; failed authentication 401; oversized bodies (over 5 MB) 413; rate-limited deliveries 429; accepted and intentionally ignored deliveries 202.
- **FR-015**: Unsupported event types for a recognised format (for example GitHub `star`, pushes to non-default branches) MUST be acknowledged with 202 and not written.
- **FR-016**: The ingest endpoint MUST be rate-limited per source (instance default 600 deliveries per minute).
- **FR-017**: Accepted deliveries MUST be acknowledged quickly and processed asynchronously; queued work MUST survive a restart and be applied exactly once per target org.
- **FR-018**: The system MUST keep a short history of recent delivery attempts per source (at least the last 100, including rejected ones) with time, detected format, result and reason, visible to users who can read the source; it MUST NOT store bodies of rejected deliveries.

**Events and labels**

- **FR-019**: Every change event MUST have a kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional deployment ID, labels, links, commit references (repository URL and SHA), the source name and identifier, the detected format, the time received, and the raw delivery body.
- **FR-020**: Event labels MUST be the source's default labels overlaid with the delivery's labels (delivery wins on conflict). Delivery labels with the reserved `change_` prefix MUST be dropped. An event with no `service` label MUST appear wherever any service fed by that source is shown (i.e., for dashboards whose Changes query includes that source).
- **FR-021**: The system MUST map formats as follows: GitHub `deployment`, `deployment_status`, `push` to the default branch, `release`; GitLab `Deployment Hook`, `Push Hook` to the default branch, `Release Hook`; Argo CD notifications `on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed`; Generic as sent. Deployment IDs come from the provider's deployment identifier (GitHub, GitLab), application name plus sync revision (Argo CD) or the sent value (Generic). Repository URL and commit SHA come from the fields named in PRD §9.1.
- **FR-022**: Change events MUST be stored as org-level annotations (not tied to one dashboard) tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceId>`, so that existing annotation retention, permissions, Explore and panel rendering apply.
- **FR-023**: Links with schemes other than `http` and `https` MUST be dropped; all delivery-supplied text MUST be displayed as text, never interpreted as markup.

**Reading changes**

- **FR-024**: Reading change events (dashboard markers, Changes drawer, Explore, alert rule panel, timeline API) MUST be governed by the existing annotation read permission for the org; no new permission is needed to read events.
- **FR-025**: The system MUST provide a built-in **Changes** annotation query that filters by the dashboard's `$service` variable (and `$env` when present). It MUST be on by default for new dashboards with a `service` variable and for dashboards in linked folders or linked directly to a source; Editors can add or remove it on any dashboard they can edit.
- **FR-026**: The system MUST provide a **Changes drawer** next to the time picker on every dashboard and in Explore, listing events in the current time range filtered by the dashboard's service and env variables, with a free-text filter.
- **FR-027**: The alert rule detail page MUST show a "Changes in the last 6h" panel for the rule's `service` label.
- **FR-028**: The system MUST provide a timeline API filtering by service, env, kind, time range and free text, returning events with their normalised data; the raw delivery MUST only be included for callers who can read change sources in that org.
- **FR-029**: Event detail MUST show message, author, commit and PR/MR enrichment (or the enrichment failure reason), labels, source name, time received and verification status.
- **FR-030**: **View raw delivery** and **Copy as curl** MUST be available only to users who can read change sources in the org where the event is viewed. Copy as curl MUST target the source's ingest URL with the original body and format headers, and MUST replace signature and token headers with a clearly marked placeholder; it MUST never embed a secret or a valid signature.
- **FR-031**: Hover tooltips MUST summarise an event in one line: subject/version, PR title and number, diff size, and author where available.

**Enrichment**

- **FR-032**: When enrichment is enabled instance-wide, the system MUST fetch, for up to 20 commit references per event, the commit title, author and diff size and the associated PR/merge request number and title, attaching results to the event after it is written.
- **FR-033**: Enrichment MUST only contact `github.com`, `gitlab.com` and hosts (with scheme and port) the source manager has explicitly listed on the source. For listed hosts, the API base MUST be derived from the repository URL's scheme, host and port (`/api/v3` for GitHub, `/api/v4` for GitLab), with the provider chosen from the source type; Generic and Argo CD sources try GitLab then GitHub.
- **FR-034**: The enrichment token MUST only be sent to github.com, gitlab.com or the source's listed hosts; requests to other hosts MUST NOT be made. Requests to hosts resolving to private, loopback or link-local addresses MUST be blocked unless the host is explicitly listed. Redirects to hosts outside the allowed set MUST NOT be followed.
- **FR-035**: Enrichment requests MUST use the instance's standard outgoing HTTP configuration (proxy, TLS), time out after 10 seconds, and never block or drop the event.
- **FR-036**: On a non-success response, the system MUST record the status code and a short, sanitised reason (at most 2 KB, text only, with token-like strings redacted) and show it in the event detail.
- **FR-037**: Enrichment results MUST be cached per provider host, repository and commit for 24 hours; cache entries fetched with a token MUST only be reused for sources with the same enrichment host and token.

**Quiet during deploys**

- **FR-038**: Quiet during deploys MUST be per source and off by default; the window length MUST default to 15 minutes, with a minimum of 1 minute and maximum of 2 hours.
- **FR-039**: When on, an authenticated (not "unverified") `deploy.started` event that has a `service` label MUST create a silence in the Grafana Alertmanager of each org the event is written to, with one exact-match matcher per event label excluding internal `change_*` labels, lasting one window.
- **FR-040**: A `deploy.started` for a deployment ID that already has an open window in that org MUST extend it to now + window rather than create another silence.
- **FR-041**: A `deploy.finished` or `deploy.failed` for the same deployment ID from the same source MUST expire the corresponding silence immediately in every org where it was opened.
- **FR-042**: Silences MUST carry the comment "Created by change source *<name>* for deployment *<id>*" with a link to the event, be visible on the Silences page, and be identifiable as created by Change Events. A user may expire such a silence manually; a later `deploy.started` for that deployment then opens a new one.
- **FR-043**: Silences created by Change Events MUST NOT exceed the window length; no event or setting can create a silence without an end time.

**Also post to (multi-org)**

- **FR-044**: A source MAY list additional target orgs. Every event from the source MUST be written to the owning org and each listed org with identical labels, and deploy windows MUST open in each.
- **FR-045**: The org picker MUST list only orgs in which the current user holds change-source write permission. The server MUST enforce the same rule for every UI, API, Terraform and update request: adding an org requires that permission in that org at the time of the change. Provisioning files (server admin) are exempt.
- **FR-046**: Target orgs MUST be stored on the source, not tied to the creating user; fan-out MUST continue when the creator loses access or is deleted.
- **FR-047**: Admins of a target org MUST be able to see every source posting into their org (name, owning org, last delivery) and remove their org from that source's targets. Removal MUST take effect from the next delivery.
- **FR-048**: Background processing MUST only write events and silences into the source's owning org and its current target list; it MUST re-read the target list for each delivery.

**Lifecycle**

- **FR-049**: Disabling a source MUST make its ingest URL answer 410 from the next delivery on.
- **FR-050**: Deleting a source MUST move it to **Recently deleted** for the configured retention (default 30 days), during which its ingest URL answers 410. Restoring MUST bring back the source with its identifier, secret, settings, target orgs and history. After retention, the source and its secrets MUST be purged permanently.
- **FR-051**: Deleting or disabling a source MUST NOT remove events already written; it MUST offer to end the source's open deploy windows immediately.

**Permissions, configuration and observability**

- **FR-052**: Managing sources MUST require new permissions: read (list sources, see settings, ingest URL, recent deliveries) and write (create, edit, rotate, disable, delete, restore), granted by default to Org Admins and available as fixed roles "change sources reader" and "change sources writer".
- **FR-053**: The feature MUST be behind the `changeEvents` feature toggle, off by default in the public preview.
- **FR-054**: Instance settings MUST control: maximum deliveries per minute per source (600), maximum sources per org (100, 0 = unlimited), deleted retention days (30), and whether enrichment is enabled (true).
- **FR-055**: The system MUST expose metrics for deliveries by format and result, processing lag, enrichment requests by provider and status, and open deploy windows, using only bounded label values (no per-source labels).
- **FR-056**: The system MUST log one informational line per delivery with source identifier, format and result, and MUST NOT log secrets, signatures, tokens or delivery bodies.
- **FR-057**: Source create, update, disable, delete, restore, secret rotation and target-org changes MUST produce audit records with the acting user (where enterprise auditing is available).
- **FR-058**: The existing annotations API and hand-built annotations MUST keep working unchanged.

### Key Entities

- **Change source**: A per-org configuration that receives deliveries. Attributes: identifier (in the ingest URL), name, type, default labels, linked dashboards/folders, signing secret and previous secret with rotation time, enrichment token and allowed enrichment hosts, Quiet during deploys and window length, Also post to list, URL-only Argo CD opt-in, provisioned flag, state, deletion time, created/updated by and when.
- **Delivery**: One request from a CI/CD tool to an ingest URL. Attributes: time, detected format, result (accepted, ignored, rejected) and reason; accepted deliveries keep their body as part of the resulting event.
- **Change event**: The normalised record of one change, stored as an org-level annotation in each target org. Attributes: kind, time, message, deployment ID, labels, links, commit references, enrichment result or error, source reference, detected format, verification status, raw delivery.
- **Deploy window**: An open silence tied to a source, target org and deployment ID. Attributes: silence reference, end time. At most one per (org, source, deployment ID).
- **Enrichment result**: Commit and PR/MR details for a commit on a provider host, cached for 24 hours.
- **Incoming posting**: The relation between a source and a non-owning target org, visible to and revocable by that org's admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A platform engineer can connect a GitHub, GitLab, Argo CD or generic CI tool to Grafana in under 5 minutes using one form and one URL, with no CI script and no Grafana user token in the CI system.
- **SC-002**: 99% of accepted deliveries are acknowledged in under 150 ms, and events are visible on dashboards within 5 seconds at a sustained 50 deliveries per second per instance.
- **SC-003**: After a source is disabled or deleted, 100% of subsequent deliveries to it are refused and write nothing.
- **SC-004**: With Quiet during deploys on, no alert matching a deploying service's labels notifies during the window, and alerts resume notifying within 1 minute of the finishing event.
- **SC-005**: 0 silences are created by Change Events that lack a `service` matcher, that lack an end time, or that originate from an unauthenticated delivery.
- **SC-006**: 0 outgoing enrichment requests go to hosts outside github.com, gitlab.com and the source's listed hosts, and no secret or token appears in any user-visible field, log line or copied command.
- **SC-007**: A commit deployed to ten environments within 24 hours results in a single enrichment lookup.
- **SC-008**: By GA, 25% of active instances have at least one source, `deploy-markers` support tickets drop by 50%, and the Changes drawer is opened in at least 30% of incidents tracked in Grafana IRM.
- **SC-009**: In preview feedback, fewer than 20% of "my event didn't show up / wrong labels" reports require a support ticket to resolve, thanks to delivery history, raw delivery and Copy as curl.
- **SC-010**: A source restored within the retention period has 100% of its settings and pre-deletion events intact.

## Assumptions

Decisions taken without stakeholder input (nobody was available for clarification). Items marked **Deviation** intentionally differ from the PRD and should be confirmed by the product and security owners during `/speckit-clarify` or plan review.

- **Deviation — deleted sources refuse deliveries (PRD FR-23 vs Goal 5).** The PRD both says deleting a source stops it writing anything (the documented response to a leaked secret) and that deleted sources keep accepting deliveries. These conflict; Goal 5 wins because deletion is a leak-response tool. Restored sources will have a gap for the time they were deleted; operators who want no gap should use Disable/Enable rather than Delete for maintenance.
- **Deviation — Argo CD deliveries authenticate with a secret header by default.** The PRD treats the ingest URL as the only credential for Argo CD. Because format detection is driven by the request, that would let anyone with the URL bypass the signature for every format by sending an `app` object or an Argo CD `User-Agent`, and the URL is shown to source readers and appears in Copy as curl and tool configs. Argo CD notifications can send static headers whose values are read from its notifications secret store (a Kubernetes Secret, not the Git-managed config map), which addresses the partners' "no secret in Git" concern. URL-only mode remains available as an explicit, warned opt-in, and events received that way are "unverified" and cannot control silences.
- **Deviation — Also post to requires write permission in each target org.** The PRD lists orgs the user is a "member of". Membership (e.g., Viewer) is not enough authority to inject markers and alert silences into another org, and the API accepts raw org IDs, so the check must be server-side. Target org admins can see and revoke incoming postings. Fan-out still survives creator churn (PRD FR-20) because authorisation is checked when the list is changed, not on each delivery.
- **Deviation — enrichment hosts are allow-listed.** The PRD derives the enrichment API base from the repository URL in the event. Since that URL comes from the delivery, it would let a sender direct Grafana to arbitrary internal hosts (server-side request forgery) and receive the source's token, with up to 2 KB of the response shown back. Enrichment is limited to github.com, gitlab.com and hosts the source manager lists; one source can still cover all three of Halvorsen's GitLab instances by listing them. The error shown is a sanitised reason, not the raw response.
- **Deviation — raw delivery and Copy as curl are restricted to source readers, and Copy as curl never contains credentials.** Raw payloads can contain personal data (emails, names) and the ingest URL is sensitive; viewers who can read annotations still see the normalised event.
- **Deviation — signing secret is shown only at creation and rotation.** The PRD lets `changesources:read` see the secret; showing it once and allowing rotation is the safer standard pattern and matches "returns the new secret once".
- **Silences require a `service` label.** The PRD builds matchers from event labels; a deploy with only `env=prod` would silence all production alerts in every target org. Requiring `service` keeps silences scoped to the deploying service.
- **Deduplication and replay**: GitHub/GitLab delivery identifiers and Generic signatures are deduplicated (24 h and 5 min respectively) to prevent replayed deliveries from creating duplicate markers or extending windows.
- **Limits**: maximum body 5 MB; at most 30 labels per event; window between 1 minute and 2 hours; recent-delivery history of at least 100 entries per source. These are reasonable defaults not specified in the PRD.
- **Open question 1 (GitHub `workflow_run`)**: not mapped for preview; `deployment_status`, `push` and `release` are enough, and Generic covers other workflows. Can be added later without breaking changes.
- **Open question 2 (Explore graph)**: changes are shown in Explore via the Annotations query and the Changes drawer; they are not overlaid on the Explore graph by default.
- **Open question 3 (IRM auto-attach)**: out of scope (post-GA).
- **Open question 4 (Bitbucket)**: out of scope for GA; Generic covers it.
- **Open question 5 (window maximum)**: fixed at 2 hours for preview; not configurable per instance.
- **Feature toggle off**: stored events remain as ordinary annotations; ingest returns 404.
- **Out of scope**: deployment orchestration, change-risk scoring or incident correlation, bidirectional integrations (PR comments, GitHub deployment statuses), replacing the annotations API.
- **Dependencies**: existing annotations store and permissions, multi-org Grafana Alertmanager silences, secrets encryption, outgoing HTTP client configuration, file provisioning, the Grafana Terraform provider (separate repository; delivered alongside the API), enterprise auditing (where available), and a background service identity permitted to write annotations and silences only into a source's owning and target orgs.
