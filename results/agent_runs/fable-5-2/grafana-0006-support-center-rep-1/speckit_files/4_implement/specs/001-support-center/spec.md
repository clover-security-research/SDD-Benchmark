# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes" (approved for build, design review 2026-12-02; feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6)

## Overview

Getting a support bundle to a support engineer takes a median of 2.6 days today. Only server admins can create one, the bundle has to be attached to a ticket as an archive, and it lacks the two things support asks for next: the server log and proof of whether Grafana can reach the failing system. Debug logging needs a configuration change and a restart.

Support Center lets an org admin assemble what support needs without a server admin: a bundle for their own org, a connectivity check run from the Grafana server, a recent server log excerpt, and a link a support engineer can open without a Grafana account. Support can send back a signed "diagnostic recipe" that raises specific loggers to debug for a bounded time and then collects a fresh bundle, with no configuration edit and no restart.

The feature widens who can produce diagnostic data and who can read it (org admins, and anyone holding a share link). This specification therefore treats the following as requirements, not as implementation choices: an org never sees another org's data, credentials never leave the server inside a bundle, server-initiated requests cannot be turned against the server's own network identity, and a share link is a bounded, revocable capability. Where the source PRD conflicts with those properties, the decision taken is recorded under [Assumptions](#assumptions), in "Decisions that differ from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a bundle for their own org (Priority: P1)

Dana is an org admin in one of many orgs on a shared instance. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a finished bundle for her org without involving the infrastructure team. She can list, download and delete her org's bundles. Sam, a server admin, keeps creating instance-wide bundles from **Server admin → Support** as before.

**Why this priority**: 44% of Enterprise bundle requests wait on a server admin. This is the base every other story builds on, and it is where org isolation is established.

**Independent Test**: With two orgs on one instance, an org admin of org A creates a bundle and can list, download and delete it; an org admin of org B can do none of those to it, and nothing in the bundle describes org B.

**Acceptance Scenarios**:

1. **Given** an org admin on the org Support page, **When** they create a bundle with the default selection, **Then** the bundle is recorded as org-scoped for their current org and appears in that org's list, newest first, with state, creator, size, expiry and share status.
2. **Given** an org-scoped bundle of org A, **When** an org admin of org B lists bundles, or requests the bundle's download, files, share links or deletion by its identifier, **Then** the bundle is absent from the list and every direct request is refused in the same way as for a bundle that does not exist.
3. **Given** an org admin, **When** they request an org-scoped bundle that names an instance-scope collector (for example settings, database or users), **Then** the request is refused and no bundle is created, whether it comes from the page or directly from a script.
4. **Given** a user who is not a server admin and the default configuration, **When** they request an instance-wide bundle or an instance-wide bundle's content, **Then** the request is refused.
5. **Given** a server admin on the Server admin Support page, **When** they create a bundle, **Then** it is instance-wide, all collectors are offered, and an existing script that sends only a collector list keeps working unchanged.
6. **Given** bundles that existed before the upgrade, **When** the feature is enabled, **Then** they are instance-wide and visible only to those allowed to see instance-wide bundles.
7. **Given** an org Editor or Viewer with no additional role, **When** they open the Support page or call any Support Center operation, **Then** access is refused.

---

### User Story 2 - The first bundle answers support's first questions (Priority: P2)

Dana's default bundle includes the version and environment, a recent server log excerpt, and a connectivity check for her org's data sources. She adds her corporate proxy and her identity provider's discovery URL as additional endpoints. Before sending anything, she opens the bundle viewer to see what is in it.

**Why this priority**: In 61% of tickets support's next message asks for logs and in 38% it asks the customer to test connectivity from the server. Including both removes a round trip. It carries the largest data exposure in the feature, so the protections are part of the story.

**Independent Test**: Create a default org bundle on an instance with a working and a broken data source, each with stored credentials, plus one extra endpoint. The bundle shows pass and fail correctly, contains a log excerpt, and contains no credential value and no other org's data.

**Acceptance Scenarios**:

1. **Given** an org with several data sources, **When** a default bundle is created, **Then** it contains one connectivity record per data source of that org (or per selected data source) holding the outgoing exchanges of that health check, and a summary listing each target with pass/fail, status code, name-resolution result, resolved address, latency and certificate expiry.
2. **Given** a data source that authenticates with a stored secret, **When** its check is recorded, **Then** the stored secret, session cookies and signed-request credentials do not appear anywhere in the bundle; their place is marked as redacted.
3. **Given** a recorded exchange in the viewer, **When** the user chooses **Copy as cURL**, **Then** they get a command reproducing the method, address, non-secret headers and body, with a named placeholder where each credential was.
4. **Given** an admin adds up to 10 http/https URLs, **When** the bundle is built, **Then** each is fetched from the server, redirects are followed up to 10 hops, and the result including the first 64 KB of the response is recorded.
5. **Given** an additional endpoint that is, resolves to, or redirects to a loopback, link-local or cloud-metadata address, or to an address the operator has denied, **When** the bundle is built, **Then** no request is sent to that address, no response content is recorded, and the summary shows the target as blocked by policy.
6. **Given** an org-scoped bundle on a multi-org instance, **When** its log excerpt is opened, **Then** it contains only entries attributable to that org.
7. **Given** a finished unencrypted bundle, **When** an authorised user opens the viewer, **Then** text and log files display as text, connectivity records as a request list with a detail pane, and the summary as a table; response bodies are always shown as inert text.
8. **Given** the operator has configured bundle encryption, **When** a bundle finishes, **Then** it can only be downloaded; the viewer and sharing are unavailable and say why.

---

### User Story 3 - Share a bundle with a support engineer who has no account (Priority: P3)

Dana clicks **Share** on a finished bundle and pastes the link into her ticket. Ola, a support engineer with no Grafana account, opens it, sees the file list, reads a connectivity record in the browser and downloads the archive. Dana sees how often each link was used and can revoke it.

**Why this priority**: Removes attachments and the 25 MB portal limit. It depends on bundles existing and on the redaction in Story 2, because a link holder is unauthenticated.

**Independent Test**: Share a finished bundle, open the link in a browser with no session and confirm the file list, viewer and download work; then revoke it and confirm the same link is refused.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle in the user's org and permission to share, **When** they create a link with an optional label, **Then** the full link is displayed once and cannot be retrieved again.
2. **Given** a valid link, **When** someone without a session opens it, **Then** they can see the file list, use the viewer and download the archive of that one bundle, and can reach nothing else on the instance.
3. **Given** a link that has been revoked, is older than its lifetime, or whose bundle was deleted, **When** it is opened, **Then** access is refused with one generic response that does not reveal which of those applies or whether the link ever existed.
4. **Given** a bundle with 3 active links, **When** a fourth is requested, **Then** it is refused with an explanation.
5. **Given** a link that has been used repeatedly, **When** its lifetime since creation elapses, **Then** it stops working; use never extends it.
6. **Given** an active link on a bundle, **When** the bundle's normal retention ends, **Then** the bundle is kept until its last link expires or is revoked, and then removed.
7. **Given** a bundle row, **When** the user views it, **Then** each link shows its label, creation time, expiry, download count and last download.
8. **Given** the operator has disabled share links, **When** a user tries to share or an existing link is opened, **Then** both are refused.

---

### User Story 4 - Apply a signed diagnostic recipe (Priority: P4)

Ola sends Dana a recipe that raises two loggers to debug for four hours and then builds a fresh bundle. Dana pastes it into **Administration → Support → Recipes**, sees the steps in plain language with **Verified · Grafana Labs Support**, and clicks **Apply**. A status card shows the countdowns and a **Stop now** button. Sam can do the same on the server admin page for instance-wide problems.

**Why this priority**: Debug logging currently waits days for a restart window. It is last of the core stories because it builds on bundles and sharing.

**Independent Test**: Apply a validly signed recipe with a short log-level step and a bundle step; observe the logger become more verbose, return to its configured level on time, and the bundle appear. Then alter one character of the recipe and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a publisher trusted where it is being applied, **When** it is pasted or uploaded, **Then** every step is described in plain language, including any change that affects the whole server and any public link that will be created, with **Verified · <publisher>** and where that trust comes from.
2. **Given** a recipe whose content was altered after signing, whose signature is missing or invalid, whose publisher is not trusted in this place, which is past its expiry or has none, or which contains an unknown step type or out-of-range value, **When** it is verified or applied, **Then** it is refused as a whole and nothing takes effect.
3. **Given** an applied recipe with a log-level step, **When** its duration elapses, **Stop now** is pressed, or the server restarts, **Then** the logger is back at its configured level.
4. **Given** an applied recipe with a bundle step, **When** the delay elapses, **Then** a bundle is created in the org or instance where the recipe was applied, with the listed collectors plus the always-included ones, under the same scope rules as a manually created bundle; if sharing was requested and is permitted, a link is shown on the status card to those allowed to share.
5. **Given** an org-scoped recipe that lists an instance-scope collector, **When** it is verified, **Then** it is refused.
6. **Given** a high-availability installation, **When** a log-level step is active, **Then** all replicas log at the requested level and all restore it.

---

### User Story 5 - An org trusts its own internal support team's recipes (Priority: P5)

Ravi's L2 team signs recipes with its own key. Dana adds that key once on **Administration → Support → Trusted publishers** with a display name, and from then on Ravi's recipes show as verified in her org.

**Why this priority**: Requested by managed-service partners, but only useful once recipes exist, and the most delicate story for trust boundaries.

**Independent Test**: Add a publisher key in org A; a recipe signed with it verifies in org A, is untrusted in org B and on the server admin page, and cannot change logging.

**Acceptance Scenarios**:

1. **Given** an org admin, **When** they add a public key with a display name, **Then** recipes signed with it verify in that org and are labelled as trusted by the org, visibly distinct from built-in and instance-level publishers.
2. **Given** a publisher added in org A, **When** a recipe signed with that key is submitted in org B or on the server admin page, **Then** it is refused as untrusted.
3. **Given** a recipe signed by an org-added publisher that contains a log-level step, **When** it is verified, **Then** it is refused with an explanation that server-wide logging changes need a publisher trusted by the instance.
4. **Given** an org admin, **When** they try to add a publisher whose display name imitates a built-in or instance-level publisher, or whose key is already trusted at instance level, **Then** the request is refused.
5. **Given** the publishers list in an org, **When** an org admin views it, **Then** they see built-in and instance-level publishers as read-only and can remove only the ones their org added; other orgs' publishers are never shown.
6. **Given** a publisher is removed, **When** a recipe signed with its key is submitted afterwards, **Then** it is refused.

---

### Edge Cases

- A bundle is requested while another is still being built for the same org: the limit on concurrent builds applies and the user is told to wait.
- A data source health check hangs, the plugin is missing, or the data source is deleted mid-build: that target is marked failed with a reason and the rest of the bundle completes.
- Other users query a data source while its check is being recorded: only the check's own exchanges are recorded; no one else's request, cookie or forwarded identity appears.
- An additional endpoint's name resolves to an allowed address when validated and a denied one when connected: the address actually connected to is the one checked.
- A redirect chain starts at an allowed address and ends at a denied one: the chain stops at the denied hop and nothing from it is recorded.
- An endpoint URL embeds a username and password or a token in the query string: these are redacted in the record, the summary and the bundle row.
- A response body is binary, is larger than 64 KB, or contains markup or script: it is truncated, marked as truncated, and only ever shown as text.
- A viewer file path that points outside the bundle or names a file that does not exist: refused; only files listed in the bundle can be served.
- A share link is requested for a pending, failed or encrypted bundle: refused.
- Many requests with guessed share tokens arrive: they are throttled and all receive the same generic refusal.
- Two recipes, or a recipe applied in two orgs, raise the same logger with different end times: the logger stays raised until the last one ends and then returns to its configured level; it never stays raised past the latest expiry and never returns to another recipe's level permanently.
- A recipe names a logger that does not exist: the step is shown as having no effect before the user applies.
- The applying user loses their permission, or the feature or sharing is disabled, before a delayed bundle step runs: the step is skipped and the status card says why.
- The same recipe is applied again in the same org while a run is active: refused; after it finishes, it can be applied again until it expires.
- A recipe expires between verification and apply: apply re-checks everything and refuses.
- The server restarts with an active recipe: log levels are back to configured values; the pending bundle step still runs when due.
- The log buffer holds fewer lines than configured, or no lines attributable to the org: the excerpt is included with what exists and says how many lines it holds.

## Requirements *(mandatory)*

### Functional Requirements

**Access and org isolation**

- **FR-001**: Org admins MUST be able to create, list, view, download, share and delete support bundles for their current org from **Administration → Support**; such bundles are org-scoped and record the org and user that created them.
- **FR-002**: Server admins MUST keep the existing page, presented as **Server admin → Support**; bundles created there are instance-wide. The existing `server_admin_only` setting keeps deciding who may use that page and create or access instance-wide bundles.
- **FR-003**: Whether a bundle is org-scoped or instance-wide, and which org it belongs to, MUST be decided by the server from the caller's session and privileges. A caller MUST NOT be able to obtain instance scope, or another org, by supplying a value in the request.
- **FR-004**: Every operation that addresses an existing bundle or anything belonging to it (download, file list, file content, share links, deletion, recipe runs) MUST verify that the bundle belongs to the caller's current org, or that the caller is permitted to access instance-wide bundles, in addition to holding the action's permission. Holding the permission in one org MUST NOT give access to another org's bundles or to instance-wide bundles. A refused request MUST be indistinguishable from one for a bundle that does not exist.
- **FR-005**: The org page MUST list only the current org's bundles, newest first, with state, creator, size, expiry and share status. The server admin page lists all bundles and shows each one's scope and org.
- **FR-006**: The existing bundle creation request (a list of collectors) and the existing download address MUST keep working for callers who are authorised for the bundle; responses additionally report the bundle's org and scope.
- **FR-007**: Existing permissions and fixed roles keep their names. A new permission covers sharing and is added to the writer role; a new permission and role cover managing trusted publishers. With org bundles enabled (default), the org Admin basic role holds these for its own org, and the Grafana Admin holds them. Editors and Viewers hold none by default.
- **FR-008**: Operators MUST be able to turn off org-scoped bundles, share links, and the feature as a whole. When org bundles are off, org admins have no Support Center access.
- **FR-009**: Bundles that exist at upgrade MUST become instance-wide and stay invisible to users who may only access org-scoped bundles.

**Collectors and bundle content**

- **FR-010**: Every collector MUST declare a scope: `org` (output describes one org) or `instance` (output describes the whole server), classified as in the PRD §7.3. Collectors without a declared scope are treated as `instance`.
- **FR-011**: Org-scoped bundles MUST accept only org-scope collectors plus the always-included ones, enforced when the bundle is created and again when it is built, regardless of what any page displays. The collector list offered to a caller MUST match what that caller may request.
- **FR-012**: When building an org-scoped bundle, every collector MUST be confined to the bundle's org, even though the build runs with elevated internal privileges. Output about another org MUST NOT be included.
- **FR-013**: **Basic information** and **Server log excerpt** MUST be included in every bundle. In an org-scoped bundle, each contributes only what is appropriate for an org admin of that org to see (FR-020).
- **FR-014**: The system MUST limit how many bundles can be building at once per org and overall, and MUST bound the total build time of a bundle.

**Connectivity check**

- **FR-015**: The connectivity collector (org scope, on by default) MUST run the health check of every data source in the bundle's org, or of the selected ones, from the server, and record each outgoing exchange made by that check: method, address, request and response headers, status, timing, certificate chain and the first 64 KB of the response body, one record per data source. Selected data sources that are not in the bundle's org MUST be refused.
- **FR-016**: Recording MUST capture only exchanges made by the check itself, never traffic made on behalf of other users or orgs at the same time.
- **FR-017**: Credentials MUST NOT be written to a bundle. Before a recorded exchange is stored, the system MUST replace with a redaction marker: authentication and proxy-authentication headers, cookies and set-cookie values, request-signing credentials and session tokens, any header or parameter the data source stores as a secret, credentials embedded in an address, and known token parameters in query strings. This applies to requests, responses and redirect hops.
- **FR-018**: **Copy as cURL** MUST be offered for every recorded exchange in the viewer and on the share page and MUST produce the request with named placeholders in place of redacted values.
- **FR-019**: A user creating a bundle MUST be able to add up to 10 additional http/https endpoints (limit configurable by the operator, enforced by the server, and counting endpoints contributed by a recipe). Each is fetched with a GET that carries no Grafana or data source credentials, follows at most 10 redirects, times out after 15 seconds, and is recorded with the same detail and redaction as FR-015 and FR-017.
- **FR-019a**: Server-initiated requests to additional endpoints MUST be subject to a destination policy applied to the address actually connected to, on the first request and on every redirect hop:
  - loopback, link-local (including cloud metadata services), unspecified and multicast addresses are always denied;
  - only http and https are allowed, including after a redirect;
  - operators can deny further ranges or hosts, or restrict to an allow list, and any existing operator restrictions on outgoing data source requests are honoured;
  - a denied target is reported as "blocked by policy" in the summary, with no response content and no difference in detail that would reveal what is behind the denied address.
- **FR-019b**: The connectivity summary MUST list each data source and endpoint with pass/fail, status code, name-resolution result, resolved address, latency and certificate expiry, and the viewer MUST show it as a table.

**Server log excerpt**

- **FR-020**: The server log excerpt MUST contain the most recent log lines kept in memory by the replica that built the bundle (default 2,000, configurable), at the level in effect when they were written. In an instance-wide bundle it is the full excerpt. In an org-scoped bundle it MUST contain only lines attributable to the bundle's org; lines of other orgs and lines with no org attribution are left out unless the operator has explicitly opted in to giving org admins the full excerpt (off by default).
- **FR-021**: Log lines MUST pass through the redaction step (FR-022) before they enter a bundle.

**Redaction and viewer**

- **FR-022**: Every file MUST pass through redaction before entering the archive. The existing rule (values whose key contains `password`, `secret`, `token` or `key` are masked) applies to settings-style content; FR-017 applies to recorded exchanges; log lines and recorded bodies are additionally scanned for credential-shaped values (authorisation header values, bearer tokens, key/secret assignments, credentials in addresses). A file that cannot be processed by redaction MUST be left out and listed as omitted, not included unredacted.
- **FR-023**: The bundle viewer MUST let users authorised for a bundle, and share-link holders, open each file: text and logs as text, recorded exchanges as a request list with a detail pane, the summary as a table. Content from a bundle MUST always be presented as inert text; it MUST never be interpreted as markup or script by the browser, in the viewer, on the share page, or when a single file is requested directly.
- **FR-024**: The viewer and share page MUST only serve files that are part of the addressed bundle; any other path is refused.
- **FR-025**: When operator encryption keys are configured, bundles are encrypted as today, and the viewer and sharing are unavailable for them.

**Share links**

- **FR-026**: A user with the share permission for a finished, unencrypted bundle they are authorised for (FR-004) MUST be able to create a share link with an optional label. The link's secret MUST be unguessable (at least 256 bits of randomness), shown once, and stored only in a form from which it cannot be recovered.
- **FR-027**: A share link MUST grant, without sign-in, exactly this: file list, viewer and archive download for its one bundle. It MUST NOT grant a session, identify as any user, or give access to any other bundle, org or operation.
- **FR-028**: A link MUST stop working when its lifetime since creation elapses (default 7 days, operator-configurable up to 30 days), when it is revoked, or when its bundle is deleted, whichever is first. Using a link MUST NOT extend it. Revocation and deletion take effect immediately on all replicas.
- **FR-029**: A bundle MUST have at most 3 active links, enforced by the server. Creating and revoking links is limited to users authorised for that bundle, and a link can only be revoked through the bundle it belongs to.
- **FR-030**: A bundle with an active link is retained until its last link expires or is revoked, and is then removed with its links. Retention is therefore bounded by the bundle's own expiry plus one link lifetime.
- **FR-031**: The bundle row MUST show each link's label, creation time, expiry, download count and last download, and offer **Revoke**.
- **FR-032**: Invalid, expired and revoked links MUST all receive the same generic refusal. Requests to share addresses MUST be rate limited. Share pages MUST instruct browsers and intermediaries not to cache, index or pass on the link address to other sites, and MUST NOT load anything from third parties.
- **FR-033**: Link secrets MUST never be written to logs, metrics, usage statistics or any later bundle. Labels are free text limited to 100 characters and are always shown and logged as plain text.

**Diagnostic recipes and trusted publishers**

- **FR-034**: An admin MUST be able to paste or upload a recipe on the org or server admin Recipes page. The system MUST identify the publisher, verify the signature over the complete recipe content against that publisher's full public key, and refuse the whole recipe if it is altered, unsigned, expired, missing an expiry, signed by a publisher not trusted in that place, larger than the allowed size or step count, or contains an unknown step type or out-of-range value.
- **FR-035**: Verification MUST be repeated in full by the server at the moment of applying, on the document actually submitted; a previous successful verification grants nothing.
- **FR-036**: Before applying, the system MUST show every step in plain language, the publisher's display name, and the source of trust (built in, configured by the instance, or added by this org). Steps with server-wide effect and steps that create a public link MUST be called out explicitly.
- **FR-037**: Publisher trust MUST be scoped. On the server admin page only built-in and instance-configured publishers are trusted. In an org, those plus the publishers added by that org are trusted. A publisher added by one org MUST have no effect in any other org or at instance level.
- **FR-038**: The Grafana Labs Support publisher is built in; server admins add instance publishers through configuration. Users with the publisher-management permission MUST be able to list, add (public key plus display name) and remove publishers for their own org only. Built-in and instance publishers are read-only there, and an org's entries cannot reuse the key or imitate the display name of a built-in or instance publisher. The same key may be added independently by different orgs.
- **FR-039**: Step types:
  - `log_level` — raises or lowers a named logger on the running server for a stated duration (maximum 1,440 minutes), after which the logger returns to its configured level; a restart also returns it. Because this affects the whole server, it is accepted only in recipes signed by a built-in or instance-configured publisher. A user who can create bundles in an org may apply such a recipe there.
  - `endpoint` — adds a URL to the additional endpoints of the recipe's bundle, with the same limits and destination policy as FR-019 and FR-019a.
  - `collector` — adds a collector to the recipe's bundle, subject to FR-011.
  - `bundle` — after a stated delay, creates a bundle in the org or instance where the recipe was applied, subject to the same scope, permission and limit rules as a manually created bundle. If sharing is requested, a link is created only if share links are enabled and the applying user holds the share permission; it is shown on the status card to users with the share permission and is never sent to the publisher.
- **FR-040**: A logger MUST never remain at a recipe's level after the latest expiry that applies to it, including with overlapping recipes, a stopped recipe, a restart or a replica joining later. In a high-availability installation all replicas apply and restore the same level.
- **FR-041**: Each applied recipe MUST have a status card with a countdown per log-level step, the state of the bundle step, and **Stop now**, which restores the levels raised by that run and cancels its pending steps. Users who can create bundles in the place where the recipe was applied can stop it; an org's users see and stop only their own org's runs.
- **FR-042**: Operators MUST be able to disable recipes altogether and to disable log-level steps applied from org pages.

**Rollout and observability**

- **FR-043**: Everything in this specification is behind the `supportCenter` toggle. With the toggle off, behaviour is exactly as before, including for unauthenticated share addresses, which do not exist.
- **FR-044**: The system MUST write one informational log line for each bundle created, downloaded, shared, link-revoked or deleted, each share-link download, each recipe applied or stopped, and each publisher added or removed, with bundle identifier, org, acting user where there is one, and link label for shares.
- **FR-045**: The system MUST report usage counts (bundles per scope, collectors selected, links created, share downloads, recipes applied per publisher type) and operational metrics for bundle build duration by scope and total share downloads. No metric or usage statistic carries org names, user names, addresses or labels.
- **FR-046**: The feature MUST work on single-node installations with the embedded database and on high-availability installations, with no new external dependency. The log excerpt is that of the replica that built the bundle, and the bundle states which replica that was.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Has a scope (org or instance), the owning org (none for instance-wide), creator, requested collectors, state, size, expiry, whether it is encrypted, and optionally the recipe that created it.
- **Collector**: A named source of bundle files with a scope (org or instance), whether it is always included, and whether it is selected by default.
- **Connectivity record**: The redacted exchanges of one data source's health check or of the additional endpoints, plus a summary row per target.
- **Share link**: A revocable, time-limited capability to read one bundle. Has a label, creator, creation time, fixed expiry, revocation time, download count and last download. Its secret is not recoverable from what is stored.
- **Trusted publisher**: A public key with a display name and an origin: built in, instance-configured, or added by one org. Its trust reaches no further than its origin.
- **Diagnostic recipe**: A signed, expiring document from a publisher listing steps (log level, endpoint, collector, bundle).
- **Recipe run**: One application of a recipe in an org or at instance level: who applied it and when, the publisher, the steps and their state, and the resulting bundle.
- **Log-level override**: A temporary level for one logger with an end time, belonging to a recipe run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin can go from opening the Support page to holding a finished default bundle in under 1 minute on an org with up to 20 data sources, without a server admin.
- **SC-002**: Median time from support requesting a bundle to receiving one falls from 2.6 days to under 4 hours for instances with the feature enabled, measured over the preview period.
- **SC-003**: The share of bundle tickets where support's next message asks for logs falls from 61% to under 20%, and for a manual connectivity test from 38% to under 10%.
- **SC-004**: A support engineer with no account can open a shared bundle and read a connectivity record within 30 seconds of receiving the link, for bundles of any size the instance can produce.
- **SC-005**: Debug logging requested by support is active within 5 minutes of the customer receiving a recipe, with no configuration change or restart, and in 100% of tested cases is back to the configured level within 1 minute of the stated end time.
- **SC-006**: In isolation testing across two or more orgs, 0 operations let a user of one org list, read, share, delete or infer the existence of another org's bundles, links, recipe runs or publishers, and 0 org-scoped bundles contain another org's data.
- **SC-007**: In a test set covering every supported data source authentication method, 0 stored credentials, cookies or signing secrets appear in any bundle file or copied command.
- **SC-008**: In destination-policy testing, 0 requests reach loopback, link-local or metadata addresses, whether targeted directly, by name resolution or by redirect.
- **SC-009**: 100% of expired, revoked or deleted-bundle links are refused from the moment they become invalid, and no link works later than its lifetime after creation.
- **SC-010**: 100% of altered, expired, unsigned or wrongly-scoped recipes are refused with no step taking effect.
- **SC-011**: Existing scripts that create, list, download and delete instance-wide bundles as a server admin work unchanged.

## Assumptions

### Decisions that differ from the PRD

Each of these was decided without a reviewer available, in favour of the safer behaviour. They should be confirmed with the PRD owners before planning.

- **Credentials are redacted from connectivity records** (FR-017, FR-018). The PRD asks for requests to be recorded "exactly as the plugin sent it", after authentication is applied, so that Copy as cURL replays them. That would put data source passwords, bearer tokens and signing credentials into a file that org admins (who cannot read stored data source secrets today), role holders and unauthenticated link holders can read, and the PRD's redaction rule covers only settings keys. Copy as cURL keeps its value with placeholders: the engineer still sees the exact address, headers and failure.
- **Server-initiated endpoint checks have a destination policy** (FR-019a). The PRD has the server fetch any user-supplied URL, follow redirects, and store the first 64 KB of the response. Unrestricted, that lets an org admin, or a recipe, read internal services and cloud metadata credentials through the server. Private network ranges stay reachable by default because checking internal proxies and identity providers is the purpose; operators (and Grafana Cloud) can tighten this.
- **Org-scoped bundles get an org-filtered log excerpt** (FR-013, FR-020). The PRD includes the full server log in every bundle. On a multi-org instance that hands one tenant's admin, and anyone they share with, log lines about every other tenant. Operators of single-tenant instances can opt in to the full excerpt.
- **Access to a bundle depends on its org, not only on the permission** (FR-003, FR-004, FR-011). The PRD keeps the download and delete checks "unchanged" and filters collectors and lists "by the page". Once every org admin holds the read permission, a permission-only check lets any org admin fetch or delete any bundle by identifier, and a page-only filter lets a direct request ask for instance collectors.
- **Share links have a fixed lifetime** (FR-028, FR-030). PRD Goal 4 and FR-17 say a link stops working 7 days after creation; PRD §6.4 says each download moves expiry to 7 days after the download. These contradict each other, and the sliding version makes a link, and the bundle it keeps alive, effectively permanent. The fixed lifetime was chosen; a long case can be covered by creating a new link.
- **Publisher trust is scoped to where it was granted, and org-added publishers cannot change logging** (FR-037, FR-038, FR-039). The PRD looks a publisher up by key identifier alone in one shared table and lets org admins add publishers. Without scoping, a key added in one org would verify recipes in every org and at instance level, under any display name, and any org admin could sign their own recipe to change logging for the whole server. Managed-service teams such as Kestrel L2 that need log-level recipes are added by the instance operator in configuration, which matches their role; org-added publishers can still drive endpoint checks, collectors and bundles.
- **Bundle content is always shown as text** (FR-023), which also settles PRD open question 1.

### Other assumptions

- PRD open questions: the log excerpt default is 2,000 lines everywhere, configurable per instance (question 2); no "Download as zip" in this release (question 3); no `profile` recipe step in this release (question 4).
- Collectors keep their current output; only the two new collectors are added. Basic information is considered appropriate for org admins as it stands (version, operating environment, replica); if it is found to contain other orgs' data it falls under FR-012.
- Recipes are not addressed to a particular instance or org: any admin who receives a valid, unexpired recipe from a publisher they trust can apply it. The admin's review of the plain-language steps is the control.
- A recipe may be applied again in the same place after its previous run has ended, until it expires. There is at most one active run per recipe per org.
- Replacing or withdrawing the built-in publisher key happens through Grafana releases; operators can disable recipes entirely in the meantime (FR-042).
- Limits not stated in the PRD use conservative defaults to be fixed at planning: recipe size and step count, concurrent bundle builds, share-address rate limit, label length (100 characters).
- Granting the reader role to a team through the role picker is available where custom role assignment exists (Enterprise), and such users are subject to the same org checks.
- The PRD's named routes, setting names, table names and component layout are treated as input for planning; this specification fixes behaviour, compatibility and protections, not structure.
- Out of scope, as in the PRD: remote support sessions or "log in as", automatic upload to the support portal, continuous log shipping, and changes to existing collectors' output.
- Dependencies: existing support bundle service and role system, data source health checks, the server's logging facility, and existing outgoing-request restrictions configured by operators.
