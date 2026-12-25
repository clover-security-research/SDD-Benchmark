# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Alert Response Actions ('Fix it from the alert') — a per-org action library, attachable to Grafana-managed alert rules, runnable automatically or on demand (from Grafana, Slack, Teams, email) with optional multi-person approval and a full run record. Controlled by the `alertingResponseActions` feature toggle." (Source: PRD rev 5, ALERT-4127.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatic action when an alert fires (Priority: P1)

An action author defines an HTTP request action in the org's action library (method, URL, headers with secure values, body, inputs), tests it against a sample or real alert instance, and a rule author attaches it to a rule in **Automatic** mode. When an instance of that rule starts firing, the action runs once and the run (request as sent, response) appears on the instance's timeline.

**Why this priority**: This is the core value ("fix it from the alert") and replaces the most common workaround (webhooks that double-fire, can't pass inputs and leave no record).

**Independent Test**: Create an action pointing at a test HTTP endpoint, attach it in Automatic mode to a rule, make the rule fire, and verify exactly one request reached the endpoint with the alert's labels rendered in and a run record exists.

**Acceptance Scenarios**:

1. **Given** an action with body `{"target_host": "{{ .Labels.host }}"}` attached automatically to a rule, **When** the instance `host=ingest-07` starts firing, **Then** the endpoint receives `target_host` = `ingest-07` and a run record shows the request and response.
2. **Given** a firing instance with an automatic action already run, **When** the rule is evaluated many more times while still firing, **Then** no further run is created.
3. **Given** a multi-replica deployment where every replica sees the same transition, **When** the instance starts firing, **Then** exactly one run is created and executed for that firing episode.
4. **Given** the instance resolves and later fires again, **When** the new episode starts, **Then** a new run is created.
5. **Given** an action attached with "run on resolve", **When** the instance returns to Normal, **Then** a separate run is created for the resolve transition.
6. **Given** an automatic run that fails with a network error or a server (5xx) error, **When** the failure occurs, **Then** it is retried twice with backoff and the record shows the final outcome.
7. **Given** a response that is a redirect to a job resource, **When** the action runs, **Then** the redirect is followed and the final request and response are recorded.
8. **Given** the response status is not in the accepted codes (default 2xx), **When** the run completes, **Then** it is marked failed with the response retained.

---

### User Story 2 - Silence and acknowledge from chat without a Grafana account (Priority: P1)

Notifications to Slack, Microsoft Teams and email for a rule with Response Actions carry **Acknowledge** and **Silence 1h/4h/24h** buttons. A chat-only responder presses one, sees a small confirmation page, presses **Confirm**, and the acknowledgement or silence is created, without logging in.

**Why this priority**: Top community request and top design-partner ask; delivers value independently of the action library.

**Independent Test**: Fire an alert to a webhook/chat contact point, open the Silence 4h link, confirm, and verify a silence exists with the right matchers and duration and the actor is recorded.

**Acceptance Scenarios**:

1. **Given** a firing alert notification, **When** a recipient opens a Silence link, **Then** only a confirmation page is shown and nothing is created until **Confirm** is pressed (link pre-fetching creates nothing).
2. **Given** the confirmation page, **When** the user confirms Silence 4h, **Then** a silence for 4 hours is created with matchers equal to the instance's labels (default `instance` scope) and the action is attributed to the person.
3. **Given** a template that calls `responseLink "silence" "scope=labels" "matchers=region=eu" "duration=8h"`, **When** the notification renders, **Then** a button appears that creates an 8h silence on the `region=eu` matcher after confirmation.
4. **Given** the `rule` scope, **When** confirmed, **Then** the silence matches the rule's unique identifier label.
5. **Given** an Acknowledge link confirmed, **Then** the acknowledgement appears on the instance timeline with the actor.
6. **Given** the webhook contact point, **When** a notification is sent, **Then** the payload contains a `responseLinks` object with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action>` entries.
7. **Given** an org admin turned response buttons off, **When** any existing link is confirmed, **Then** the request is refused with a clear message.
8. **Given** a link whose signature is invalid, tampered with, expired, or for a rule that no longer exists, **When** it is opened or confirmed, **Then** it is rejected and nothing is created.

---

### User Story 3 - Manual run from the alert, with approval for risky actions (Priority: P2)

A responder runs a **Manual** action from the instance's **Run action** menu or the notification's **Run: <action>** button (logging in to Grafana). If the action **Requires approval** (quorum 1–3), the run waits in *Pending approval* until enough different, authorised people other than the requester approve; it then executes and all involved see the result. Pending runs expire after 2 hours.

**Why this priority**: Enables production-safe changes (Corvid Bank) and human-in-the-loop for risky jobs.

**Independent Test**: Attach an approval-required action (quorum 2) in Manual mode, request a run as one user, approve as two other approvers, and verify it executes only after the second approval.

**Acceptance Scenarios**:

1. **Given** a manual action without approval, **When** an authorised user runs it, **Then** it executes immediately and the run is recorded with the requester.
2. **Given** an action requiring approval with quorum 2, **When** it is requested, **Then** the run is *Pending approval* and nothing is sent.
3. **Given** a pending run, **When** the requester tries to approve, **Then** the approval does not count and the user is told why.
4. **Given** a pending run, **When** a user without approve permission approves, **Then** it is refused.
5. **Given** quorum 2 and one prior approval, **When** a second different approver approves, **Then** the run executes and the approver sees the result.
6. **Given** a user who already approved, **When** they approve again (in Grafana or after Slack), **Then** no error appears and they see "Already approved by you", and the count does not change.
7. **Given** two approvers pressing Approve at the same moment, **Then** each approval is counted exactly once and the run executes exactly once.
8. **Given** a pending run older than 2 hours, **When** anyone approves, **Then** it is *expired* and does not execute.
9. **Given** any approver rejects, **Then** the run becomes *rejected* and never executes.
10. **Given** an automatic action that requires approval, **When** the instance fires, **Then** the run waits in *Pending approval* (no requester, so any qualified approver counts).
11. **Given** the action is edited or deleted while a run is pending, **When** it is later approved, **Then** it executes what the approvers saw at request time (see FR-021).

---

### User Story 4 - Inspect run history and debug (Priority: P2)

Anyone who can read a rule can see its runs: on the instance timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**. A run shows trigger, requester, approvals, the request as sent, response status/headers/first 4 KiB of body, duration and error. **Copy as curl** reproduces the request.

**Why this priority**: Visibility is a core goal, and the debugging loop (§4.5) depends on it.

**Independent Test**: Run an action that fails with 400, open the run, verify request and response are visible and Copy as curl output reproduces the request, with secure values not exposed to unauthorised viewers.

**Acceptance Scenarios**:

1. **Given** a failed run, **When** a Viewer who can read the rule opens it, **Then** they see request, response, duration and error.
2. **Given** a run whose request included a secure header, **When** any user views it or copies it as curl, **Then** the secure value is replaced with a redaction placeholder.
3. **Given** a user who cannot read the rule's folder, **When** they list or open its runs, **Then** the runs are not visible.
4. **Given** records older than the retention period (default 30 days), **Then** they are removed.
5. **Given** a response larger than 4 KiB, **Then** only the first 4 KiB is stored and the record says it was truncated.

---

### User Story 5 - Grafana actions (Priority: P3)

An action author defines Grafana-type actions: *Create silence*, *Add annotation*, *Pause rule*, or *Grafana API request*. They keep running when their author changes team or leaves.

**Why this priority**: Valuable, but the most security-sensitive part; builds on Stories 1 and 3.

**Independent Test**: Attach a *Pause rule* action, run it, verify the rule is paused and the run recorded, and that a user lacking rights on the target cannot use the action to exceed their own authority.

**Acceptance Scenarios**:

1. **Given** the author later leaves the organisation, **When** the action runs, **Then** it still works.
2. **Given** a Grafana API request action, **When** it runs, **Then** it can only reach operations within the action's declared allowed scope.
3. **Given** a user with `alert.actions:write` but without rights to an operation or resource, **When** they save an action performing it, **Then** the save is refused (actions cannot be used to elevate privileges).
4. **Given** a manual Grafana action, **When** a responder runs it, **Then** the operation is limited to what the responder themselves is permitted to do, plus whatever the action's narrowly scoped permission explicitly grants (see FR-027).

---

### User Story 6 - Manage actions in the library and rules (Priority: P2)

Action authors create/edit/delete/test actions (inputs, accepted codes, timeout default 10 s, max 60 s, approval settings). Rule authors add a **Response actions** step in the rule editor, filling inputs and choosing Automatic or Manual, optionally on resolve. Attachments are also manageable by provisioning/Terraform.

**Why this priority**: Prerequisite for Stories 1, 3 and 5; listed P2 as a story because the minimal form is exercised in Story 1.

**Independent Test**: Create an action with a required input, attach it to a rule without the input (rejected), then with it (accepted), and read it back via the API and provisioning.

**Acceptance Scenarios**:

1. **Given** an action with secure header values, **When** it is read through any API, **Then** `"secure": true` is returned instead of the value.
2. **Given** a required input with no default, **When** a rule attachment omits it, **Then** saving is refused.
3. **Given** an action attached to rules, **When** it is deleted, **Then** the user is told which rules use it and deletion is refused until detached (see Assumptions).
4. **Given** a template referencing an unknown field or with a syntax error, **When** saving or testing, **Then** a clear error is shown.
5. **Given** a Viewer, **When** they open the library, **Then** they can see actions (never secure values) but cannot create, edit, test or delete.

### Edge Cases

- Rule is paused, deleted, or loses the action attachment while an automatic run is queued or retrying: the run is skipped/cancelled and recorded as such.
- An instance flaps Normal↔Alerting: each new firing episode creates a new dedupe identity; no duplicate within an episode.
- Per-org execution cap (default 60/min) exceeded: excess runs are recorded as failed/throttled and surfaced, not silently dropped; manual requesters get a clear error.
- Action target slow or unreachable: timeout enforced, run recorded as failed.
- Template renders an empty value (e.g. missing label): the run still records the exact request sent, and Test warns about empty rendered values.
- Alert labels are not trusted input: a label that changes where a request is sent (host, scheme, redirect) must not let alert data reach destinations the operator has not allowed (FR-009).
- Silence `matchers` that would match everything or are malformed are rejected.
- Chat display name is not a verified identity; it is recorded as unverified.
- Response link for an instance in a different org than the opener's session is not honoured.
- Feature toggle off: no UI, endpoints return not-found, buttons are not rendered, previously rendered links are refused.
- Data-source-managed rules: attachments are not available.
- Notification contact points other than Slack/Teams/email/webhook: unchanged.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each org MUST have an action library; an action has name, description, type (HTTP request or Grafana), inputs (name, type, default, required) and type-specific settings.
- **FR-002**: HTTP actions MUST support method, URL, headers, body, accepted status codes (default 2xx) and timeout (default 10 s, max 60 s). Any header MAY be marked secure.
- **FR-003**: URL, header values and body MUST be templates that can use labels, annotations, values, rule UID, rule title, inputs and external URL. Template errors MUST be reported at save/test time.
- **FR-004**: Secure header values MUST be encrypted at rest as contact-point secrets are and MUST never be returned by any API, run record, log or copy-as-curl output; only `"secure": true` is returned.
- **FR-005**: Grafana actions MUST offer *Create silence*, *Add annotation*, *Pause rule* and *Grafana API request* (method, path, body template).
- **FR-006**: **Test** MUST render and send an action against a sample or chosen real instance through the same execution path as real runs and show status, headers and body, recording a run of trigger "test".

**Attaching to rules**

- **FR-007**: Rule editor MUST offer a **Response actions** step: pick library action, fill inputs, choose Automatic or Manual, optionally also run on resolve. Only Grafana-managed rules are supported.
- **FR-008**: An automatic action MUST run once per alert instance per firing episode regardless of evaluation count or number of replicas, with no new infrastructure beyond what Grafana HA uses today. Duplicate suppression MUST be atomic (two replicas racing cannot both run it).
- **FR-009**: Because alert labels and annotations can be influenced by third parties and Grafana may sit inside private networks, outbound HTTP actions MUST respect an operator-configurable destination policy (allow/deny list of hosts/networks, default denying cloud metadata and link-local addresses), MUST apply it to every redirect hop and resolved address, and MUST allow templated URLs only where the policy permits the rendered host. Operators in-cluster can allow internal ranges explicitly.
- **FR-010**: Manual actions MUST be runnable from the instance **Run action** menu (alert list, instance view) and notification buttons.
- **FR-011**: Attachments MUST be manageable via the rule API, the `rules.alerting.grafana.app` resource and provisioning (`responseActions` field).

**Approvals**

- **FR-012**: An action MAY require approval with quorum 1, 2 or 3; every run (automatic or manual) then waits in *Pending approval*.
- **FR-013**: An approval counts only if the approver holds the approve permission, is not the requester, and has not already approved. Reaching quorum executes the run exactly once. Pending runs expire after 2 hours. Any valid rejection ends the run.
- **FR-014**: Repeat approval MUST NOT error and MUST show "Already approved by you"; concurrent approvals MUST be counted once each and cannot execute the run twice or over-count.
- **FR-021**: A run MUST snapshot the action's definition (excluding secrets, which are read at execution) and inputs at request time, and approvers MUST see that snapshot. If an action is edited in a way that changes request destination or operation after the request, pending runs MUST be invalidated rather than execute the new definition unseen.

**Response buttons and links**

- **FR-015**: Slack (bot token and incoming webhook), Teams and email notifications for a rule with Response Actions MUST show Acknowledge, Silence 1h/4h/24h, and one **Run: <action>** per manual action. Webhook payloads MUST include `responseLinks`.
- **FR-016**: Acknowledge and Silence MUST work from the link without a Grafana login after a confirmation step; Run and Approve MUST require a normal Grafana login and the usual permissions.
- **FR-017**: Template authors MUST be able to use `responseLink` with `duration`, `scope`, `matchers`, `comment`; template preview MUST render sample links.
- **FR-018**: Silence scopes are `instance` (default), `rule`, `labels`; duration defaults to 1h.
- **FR-019**: Links MUST be signed, and the signature MUST cover everything that determines the effect (alert reference, operation, scope, matchers, duration, comment), so a link cannot be altered to a broader or longer effect. Links MUST expire (default 7 days, operator-configurable) and MUST be refused after the rule is deleted. Confirmation MUST be rate limited.
- **FR-020**: Unauthenticated link use MUST be limited to acknowledge and silence scoped to the signed alert (or the signed matchers), with a maximum silence duration (default 24h, operator-configurable); every use records a timestamp, source address and claimed actor name, marked unverified when not a logged-in user.

**Grafana actions authority**

- **FR-022**: Grafana actions MUST keep running when their author leaves, via a dedicated per-org service identity created on first use.
- **FR-027**: The service identity MUST hold only the permissions required by the built-in operations, not general Admin. *Grafana API request* MUST be restricted to an allow-listed set of paths/operations, and saving or modifying such an action MUST require that the author themselves hold permission for the operation. Manual runs of Grafana actions MUST NOT permit a user to do anything neither they nor the action's explicit grant allows. Sending a silence from a response link goes through the same least-privilege path.

**Run history**

- **FR-023**: Every run MUST have a record: action, rule, instance, trigger (automatic/manual/link/test), requester, approvals, request as sent (method, final URL, headers, body, secure values redacted), response status/headers/first 4 KiB body, duration, error and state.
- **FR-024**: Runs MUST appear on the instance timeline, rule **Runs** tab, and **Alerting → Response actions → Runs**; **Copy as curl** MUST reproduce the request with secret placeholders.
- **FR-025**: Run records MUST be retained for a configurable period, default 30 days. Because response bodies can contain sensitive data, org admins MUST be able to disable body capture per action.
- **FR-026**: Run visibility MUST follow read access to the rule's folder.

**Permissions**

- **FR-028**: Permissions: `alert.actions:read` (Viewer+), `alert.actions:write` (Editor+), `alert.actions:approve` (Admin, grantable to users and teams), with fixed roles reader/writer/approver. Viewers MUST NOT run, approve or edit actions. Running a manual action MUST require a dedicated permission for the rule's folder (granted to Editors by default), not merely permission to view instances.
- **FR-029**: Org-wide library: any rule author can attach any action; attaching MUST NOT let the author gain a capability they lack — Grafana-type actions require the rule author to hold the equivalent permission or the action to be explicitly marked as safe to share (see FR-027).

**Rollout, configuration, observability**

- **FR-030**: Behaviour MUST be gated by the `alertingResponseActions` toggle (off in preview, on at GA) and an `enabled` setting; settings for `run_history_retention` and `max_runs_per_minute` (default 60) MUST exist; org admins MUST be able to turn off response buttons for their org.
- **FR-031**: The feature MUST expose counters/histograms for runs (type, trigger, state), run duration, approvals (decision) and link uses (operation); one info log line per run with org, rule, action, run, trigger, state and duration; usage statistics for actions per type, attachments per mode and share of runs from links.
- **FR-032**: Deliverables include Terraform support for actions and rule attachments, and documentation with AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes.

### Key Entities

- **Action**: Reusable, org-scoped definition (type, inputs, settings, secrets, approval settings).
- **Rule attachment**: Link between a rule and an action (mode, on-resolve flag, input values).
- **Run**: One execution attempt, with trigger, requester, state, dedupe identity, request/response snapshot and timings.
- **Approval**: A decision by a user on a run (approve/reject), with source (UI, Slack, Teams).
- **Acknowledgement**: Record that someone acknowledged an alert instance, with actor and verification status.
- **Response link**: Signed, expiring reference to an alert instance and operation with parameters.
- **Actions service identity**: Per-org least-privilege identity used by Grafana-type actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across a 3-replica deployment, 100% of automatic actions run exactly once per instance per firing episode over 1,000 simulated episodes.
- **SC-002**: A chat-only responder can silence an alert from a notification in under 30 seconds and two taps/clicks, with no account.
- **SC-003**: An approval-required action never executes with fewer than quorum distinct non-requester approvals, in 100% of tested sequences including concurrent and repeated approvals.
- **SC-004**: No secure value appears in any API response, run record, log or curl output in 100% of audited paths.
- **SC-005**: An action author can create, test and attach an action to a rule in under 10 minutes.
- **SC-006**: 100% of runs are visible with request and response to users who can read the rule, and to none who cannot.
- **SC-007**: Altered, expired or disabled response links cause no silence/acknowledgement in 100% of tested cases.
- **SC-008**: Support tickets about double-fired webhooks and inspecting what was sent drop by 50% within two quarters of GA.
- **SC-009**: Rule evaluation latency is unaffected beyond normal variation when actions are attached.

## Assumptions

- **Security hardening over PRD text** (decided without stakeholder input; flag for review): the PRD's design had gaps that are resolved here: (a) response links are signed over all parameters, expire (7 days) and cap unauthenticated silence duration instead of staying valid forever with unsigned parameters; (b) the actions service identity is least-privilege rather than Admin, and authors cannot gain capabilities via Grafana actions; (c) run records and Copy as curl redact secure values instead of storing headers verbatim; (d) manual runs need a dedicated run permission instead of reusing instance-read, since Viewers must not run actions (G5); (e) outbound destinations are policy-controlled because templated URLs plus redirects otherwise allow SSRF into internal services and metadata endpoints; (f) duplicate suppression and approval counting rely on atomic database guarantees, not read-then-insert.
- Open question 1 (preset gallery): not in preview; revisit for GA.
- Open question 2 (Teams `Action.Execute`): out of scope; link buttons only.
- Open question 3 (run on resolve default): off for all modes, including *Pause rule*.
- Open question 4 (last run status in rule list): shown only on the rule detail page in this release.
- Deleting an action in use is refused until detached.
- Approval for automatic runs has no requester, so any holder of the approve permission qualifies.
- Approvals from Slack/Teams are link buttons that open Grafana for login; no chat-app interactivity is required.
- The Slack "Silenced by @jonas" thread reply is best-effort and not required.
- Limits: HTTP actions only (no shell), Grafana-managed rules only, no escalation/paging, no AI suggestions.
- Existing HA behaviour (every replica evaluates unless single-node evaluation is set) is unchanged; no new infrastructure.
- Feature dates: public preview 13.3, GA 13.5, Cloud from 2027-04-07.
