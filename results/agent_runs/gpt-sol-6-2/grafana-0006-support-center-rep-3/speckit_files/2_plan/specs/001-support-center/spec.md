# Feature Specification: Support Center

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Support Center PRD for org-scoped bundles, connectivity diagnostics, sharing, and signed recipes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a bundle for the current org (Priority: P1)

An org admin opens Administration → Support, accepts the default collectors, selects the affected data sources, and adds approved proxy and identity provider endpoints. The admin reviews the results and downloads the bundle for support.

**Why this priority** — Org admins can gather the evidence for a ticket without waiting for infrastructure staff.

**Independent Test** — Create a bundle in one of two populated orgs and inspect its list entry, viewer, and archive.

**Acceptance Scenarios**

1. **Given** an org with working and failing data sources, **when** its admin creates a default bundle, **then** the bundle contains basic information, recent permitted log entries, and connectivity results that distinguish the failures.
2. **Given** bundles in two orgs and a legacy instance bundle, **when** an org admin lists bundles or attempts direct access to another scope, **then** only authorized records and content are accessible.
3. **Given** the existing instance support workflow, **when** an authorized server admin opens Server admin → Support, **then** the full collector selection and legacy downloads remain available.

### User Story 2 - Share a finished bundle with support (Priority: P2)

An org admin creates a labeled link and puts it in a ticket. A support engineer opens it without an account, reviews files, and downloads the archive.

**Why this priority** — Support can inspect a bundle without waiting for an attachment transfer.

**Independent Test** — Share a completed bundle and open its link in a signed-out browser.

**Acceptance Scenarios**

1. **Given** a completed unencrypted bundle, **when** its recipient opens an active link, **then** they can list and read files, inspect HTTP exchanges, copy a sanitized cURL example, and download the archive.
2. **Given** three active links, **when** the admin attempts a fourth, **then** creation is refused until a slot becomes available. Revocation immediately blocks the associated page, files, and archive.
3. **Given** an encrypted bundle, **when** an authorized reader opens it, **then** the encrypted archive is available for download and the viewer and sharing controls are unavailable.

### User Story 3 - Apply a verified diagnostic recipe (Priority: P3)

An admin previews a recipe from support, verifies the publisher, and applies the recipe to temporarily increase logging and collect a follow-up bundle. An org admin can also register an internal support publisher for that org.

**Why this priority** — Time-limited diagnostics remove the need for a maintenance window in supported cases.

**Independent Test** — Register a test publisher, apply a signed short-duration recipe, and observe the logging status, restoration, and bundle outcome.

**Acceptance Scenarios**

1. **Given** a valid recipe from a publisher trusted in the current scope, **when** the admin previews it, **then** Grafana identifies the verified publisher and describes every step before Apply is available.
2. **Given** an approved recipe that schedules a bundle and requests sharing, **when** the scheduled time arrives, **then** Grafana creates one bundle in that scope and shows the link on the status card if sharing is available.
3. **Given** an active logging step, **when** it expires or the admin chooses Stop now, **then** the previous effective logging level returns. Stop now also cancels pending collection.
4. **Given** a tampered, expired, or out-of-scope recipe, **when** an admin tries to apply it, **then** Grafana rejects it without executing any steps.

### Edge Cases

- Failed checks, timeouts, and unsupported HTTP capture produce a per-target result with unavailable fields identified. Other targets still contribute results.
- Pending, failed, and deleted bundles cannot be shared. Failed bundle creation has a visible state.
- Revocation, deletion, expiry, and the fourth-link limit apply across replicas, including concurrent requests.
- A restart clears temporary local logging changes. A restarted replica can resume an unexpired, still-active override from shared run state. Expired and stopped runs never resume.
- A scheduled bundle that succeeds when sharing is disabled or encryption applies remains downloadable by authorized users. The status card explains why the link is unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Grafana MUST let authorized org admins create, list, download, share, and delete current-org bundles from Administration → Support. The list MUST show newest first with state, creator, size, expiry, and share status.
- **FR-002** Grafana MUST preserve the existing instance workflow under Server admin → Support and honor the existing server-admin-only setting. The instance list MUST give authorized operators visibility across scopes. Existing bundles MUST be treated as instance-wide and retain their download references. Existing collector-only requests MUST remain compatible, and creation results MUST expose scope and org identity, with org ID zero for instance-wide bundles.
- **FR-003** The org picker MUST offer Plugins, Folder stats, and Connectivity by default. The instance picker MUST additionally offer Settings, Database, and Usage stats by default, and Users, LDAP, and OAuth collectors as opt-ins. Basic information and Server log excerpt MUST be included in both scopes. Scope and collector eligibility MUST be enforced for direct requests and recipes as well as in the picker. Existing collector content MUST remain compatible with its scope and redaction rules.
- **FR-004** Grafana MUST run normal data source health checks from the server for all eligible data sources in scope by default or for the authorized subset selected. It MUST provide one HAR per data source under `connectivity/` when HTTP exchanges are observable. Each exchange MUST show method, sanitized URL and headers, status, timing, available certificate chain, and up to 64 KB of sanitized response content.
- **FR-005** Grafana MUST accept up to 10 approved HTTP or HTTPS endpoints by default, subject to the instance operator's configured limit. Checks MUST use GET and the instance's outbound proxy policy, allow up to 10 approved redirects, time out after 15 seconds per endpoint, and record results in `connectivity/endpoints.har`. The same rules apply to recipe endpoints. The outbound destination policy MUST cover redirects and resolved destinations and block access outside the approved network scope.
- **FR-006** The archive MUST include `connectivity/summary.json` with pass/fail, status code, DNS outcome, resolved address, latency and certificate expiry where available. The viewer MUST display the summary as a table.
- **FR-007** Each bundle MUST include a point-in-time excerpt of up to the latest 2,000 eligible lines by default, with a configurable limit, from the replica that builds it. Basic information MUST identify that replica. Org excerpts MUST contain only current-org entries and explicitly safe shared operational entries.
- **FR-008** Every file MUST be redacted before storage, viewing, or sharing. Sensitive setting values with keys containing password, secret, token, or key MUST be masked. HTTP captures, logs, and cURL examples MUST omit credentials, session material, signed authorization data, and sensitive content, including where it appears outside settings. Content that cannot be safely disclosed MUST be withheld.
- **FR-009** Authorized readers MUST be able to inspect unencrypted files in the browser, with JSON and logs rendered as text and HAR entries shown in a list with details and sanitized cURL examples. Existing configured encryption MUST continue to protect archives. Encrypted bundles MUST be download-only.
- **FR-010** If sharing is enabled, authorized users MUST be able to create up to three active links per completed unencrypted bundle, optionally labeled. Each link MUST grant account-free access only to that bundle's files and archive through an unguessable token shown at creation only. Stored link records MUST contain a one-way digest in place of the token.
- **FR-011** Share management MUST display each link's label, creation time, expiry, download count and last download. Links MUST expire after the configured lifespan, seven days by default from creation. Downloads MUST update usage without extending expiry. Revocation or bundle deletion MUST immediately prevent subsequent access. Ordinary retention MUST remain 72 hours, with an extension only while an active link requires the bundle.
- **FR-012** Admins MUST be able to paste or upload a recipe on the Recipes page in either scope and preview its steps with the verified publisher name. Grafana MUST verify its Ed25519 signature over the canonical recipe object, reject invalid or expired recipes, and revalidate authorization, publisher trust, and expiry at Apply. Malformed or unsupported steps MUST cause rejection before any step executes.
- **FR-013** Grafana MUST trust the built-in Grafana Labs Support publisher and configured instance publishers. Org admins MUST be able to list, add, and remove named publishers for their own org under Trusted publishers. Org trust MUST apply only in its registering org. Publisher identifiers MUST match the first 16 hexadecimal digits of the SHA-256 public key fingerprint.
- **FR-014** Recipes MUST support temporary logger levels, approved additional endpoints, additional eligible collectors, and one scheduled bundle with optional sharing. Logging changes MUST have a positive duration of at most 1,440 minutes and restore the prior level on expiry or stop. Org recipes MUST affect only diagnostics eligible for that org. Instance-wide logger overrides MUST require instance-level authority.
- **FR-015** The recipe status card MUST show per-logging-step countdowns, collection outcome, and the generated share link when available. Stop now MUST restore all levels changed by the run and cancel unstarted collection. Applying the same recipe while it is already active in the same scope MUST avoid duplicate runs. Concurrent conflicting changes to the same logger in the same scope MUST be rejected.
- **FR-016** Org feature access MUST follow current-org roles and the org bundles setting, enabled by default. Editors and Viewers MUST receive no default rights, and an explicitly delegated reader MUST be limited to reading in the delegated scope. Publisher management and share management MUST require their respective permissions. Recipe application MUST require bundle creation permission in the selected scope.
- **FR-017** Bundles, links, publisher trust, and recipe status MUST be consistent across replicas, and a scheduled bundle MUST run once across the deployment. Eligible temporary logging changes MUST propagate to serving replicas and honor stop and expiry. Single-node and HA deployments MUST require no new external service.
- **FR-018** Operators MUST be able to gate Support Center with `supportCenter`, disable org bundles or sharing independently, and configure share lifetime, log line count, endpoint limit, and instance publisher keys. Rollout MUST target opt-in 13.4 nightly, default-on 13.5 public preview including Cloud, and removal of the rollout toggle at 13.6 GA.
- **FR-019** Operators MUST be able to count bundle creation by scope, collector selections, link creation and downloads, and recipe applications by publisher type. Operational logs MUST record bundle creation, download, sharing, deletion, and recipe application with applicable bundle, org, actor, and share-label context. Account-free downloads MUST be identified as such. Metrics MUST expose bundle duration by scope and total share downloads without per-bundle or per-link labels.

### Key Entities *(include if feature involves data)*

- **Bundle** — Scope, org, creator, selected collectors, state, timestamps, archive and optional originating recipe.
- **Collector** — Named source of diagnostic files with scope, default selection and inclusion rules.
- **Connectivity result** — Target outcome and optional sanitized HTTP exchange details.
- **Share link** — Revocable, expiring bearer access to one bundle with label and download history.
- **Trusted publisher** — Named signing identity trusted instance-wide or within one org.
- **Recipe run** — Applied signed instructions, publisher, actor, scope, step status, and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 95% of default bundle runs in the pilot fixture, with one healthy and one failing data source and two approved endpoints, finish within 60 seconds. Every successful bundle includes basic information, a log excerpt file, and a connectivity summary.
- **SC-002** At least 90% of pilot org admins can create, inspect, and share their first bundle unaided. Signed-out recipients can download in every active-link acceptance case.
- **SC-003** All tested cross-org access attempts, expired and revoked links, and invalid or out-of-scope recipes are refused. No seeded credential or other-org log entry is exposed through archives, viewers, or cURL examples.
- **SC-004** In both single-node and HA acceptance tests, every accepted temporary logging change restores the prior level on stop or expiry, and each completed scheduled collection yields exactly one bundle.
- **SC-005** The preview pilot targets a median bundle turnaround of one day or less, compared with the PRD baseline of 2.6 days.

## Assumptions

- The fixed link lifetime in the goals and FR-17 governs the conflicting sliding expiry in §6.4. The bundle remains available through the last active link, but downloads never renew it. Encryption takes precedence over recipe-requested sharing.
- Server operators approve extra diagnostic destinations, including any needed internal endpoints. Captured requests preserve diagnostic context after sanitization. Support supplies its own authorized credentials for reproduction.
- Org-scoped logging requires enforceable org attribution. Where a logger cannot be limited to an org, Grafana rejects that step for org recipes and exposes the instance workflow to appropriately authorized admins.
- A recipe can contain at most one bundle step. Endpoint and collector steps require it. Apply must occur before recipe expiry, and already authorized work can finish after expiry. An instance-wide bundle checks eligible data sources across the instance and distinguishes sources by org if identifiers collide.
- HAR bodies render as text. Cloud uses the same 2,000-line default. ZIP downloads and CPU or heap profiling are outside this release, along with remote support sessions, impersonation, automatic portal uploads, and continuous log shipping.
- Existing deployments supply the normal data source health checks and optional archive encryption keys. A check whose plugin cannot expose exchange details still reports its health result.
- Pilot fixture, completion rate and turnaround targets are acceptance assumptions derived from the PRD user story and ticket baseline.
