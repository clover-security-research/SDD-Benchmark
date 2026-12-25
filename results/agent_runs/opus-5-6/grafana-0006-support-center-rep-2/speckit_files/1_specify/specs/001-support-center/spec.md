# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart." (Approved for build, design review 2026-12-02. PRD requirement numbers are cited below as "PRD FR-n" or "PRD §n".)

## Background

Support asked for a bundle in 3,410 tickets over the last 12 months. The median wait was 2.6 days, 61% of those tickets then needed the server log, and 38% needed proof that Grafana could reach the failing system. Only server admins can create bundles by default, debug logging needs a configuration change and a restart, and the support portal rejects attachments over 25 MB.

**Personas**

| Persona | Role | Uses Support Center to |
|---|---|---|
| Dana, org admin | Org Admin in a customer org | Create and share bundles for her org, check connectivity, apply recipes, trust her internal support team's key |
| Sam, server admin | Grafana Server Admin | Create instance-wide bundles, configure the feature, oversee log-level changes |
| Ola, support engineer | No account in the org | Open share links, read bundles, write and sign recipes |
| Ravi, internal platform team | None, or Org Admin in some orgs | Publish signed recipes for the orgs his team supports |

**Terms**

- **Org-scoped bundle**: created for one org from **Administration → Support**.
- **Instance-wide bundle**: describes the whole server, created from **Server admin → Support**.
- **Instance-wide access**: being a server admin or, when `server_admin_only` is `false`, also holding the relevant support bundle permission.
- **Operator**: whoever controls the server configuration, normally the server admin.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a bundle for their own org (Priority: P1)

Dana opens **Administration → Support**, clicks **New bundle**, keeps the defaults and gets a downloadable bundle with version and environment details, the recent server log for her org and org-level diagnostics. She does not involve a server admin, and she never sees another org's data.

**Why this priority**: Every other story builds on this one. It removes the server-admin dependency that delayed 44% of Enterprise bundle requests.

**Independent Test**: On an instance with two orgs, sign in as an admin of org A, create and download a default bundle, and confirm it has the expected files and nothing belonging to org B.

**Acceptance Scenarios**:

1. **Given** an org admin who is not a server admin, **When** they create a bundle with the default collectors, **Then** it completes and appears first in the org's list with state, creator, size, expiry and share status.
2. **Given** the collector picker on the org page, **When** it opens, **Then** it offers only org collectors, plus the always-included ones shown as not removable.
3. **Given** an org admin, **When** they submit a request naming an instance collector such as `settings`, bypassing the page, **Then** the request is rejected and no bundle is created.
4. **Given** a bundle in org B, **When** an admin of org A tries to download, view, share or delete it by its identifier, **Then** the response is the same as for a bundle that does not exist.
5. **Given** server log lines produced by requests in org A, in org B and by no org, **When** an org A admin creates a bundle on this multi-org instance, **Then** the log excerpt has org A's lines only and says how many lines were left out.
6. **Given** an org Editor or Viewer with no added role, **When** they open the page or call its endpoints, **Then** access is denied.

---

### User Story 2 - Prove what Grafana can reach (Priority: P1)

Dana's bundle includes a connectivity check of her data sources and of extra addresses she adds, such as the corporate proxy and the identity provider's discovery URL. Support sees what Grafana sent and received, without seeing any credentials.

**Why this priority**: It answers the follow-up question asked in 38% of tickets. Without it the first bundle is not enough.

**Independent Test**: Configure one working and one broken data source plus one extra endpoint, create a bundle, and check the summary, the exchange recordings and the absence of every configured credential.

**Acceptance Scenarios**:

1. **Given** a data source whose upstream returns 502, **When** the bundle is built, **Then** the summary shows it failed with the status code, DNS result, resolved IP, latency and TLS expiry, and the recording holds the failing exchange.
2. **Given** data sources using basic auth, a bearer token, a custom header and request signing, **When** the bundle is built, **Then** no password, token, header secret or signature appears in any file, and each masked value is visibly marked as masked.
3. **Given** a data source that first fetches an access token, **When** the check runs, **Then** neither the client secret sent nor the token returned appears in the bundle.
4. **Given** an extra endpoint that redirects, **When** it is checked, **Then** up to 10 redirects are followed and each hop is recorded.
5. **Given** an extra endpoint that is, resolves to or redirects to a loopback or link-local address (including cloud metadata addresses), **When** it is checked, **Then** no request is sent to that address and the summary says the destination is blocked.
6. **Given** an 11th extra endpoint or a URL that is not `http` or `https`, **When** the request is submitted, **Then** it is rejected with a message naming the problem.
7. **Given** other users querying the same data source during the check, **When** the bundle is built, **Then** none of their traffic is in the recording.

---

### User Story 3 - Review a bundle in the browser before sharing (Priority: P2)

Dana opens a finished bundle and reads each file in Grafana, so she knows what she is about to send.

**Why this priority**: Automatic masking cannot recognise every sensitive value. Review is the person's safeguard, and the share page reuses the same viewer.

**Independent Test**: Open each file type in a finished bundle and compare it with the downloaded archive. Include a recorded page containing active HTML and confirm nothing executes.

**Acceptance Scenarios**:

1. **Given** a finished unencrypted bundle, **When** its files are opened, **Then** JSON and logs show as text, recordings as a request list with a detail pane, and the connectivity summary as a table.
2. **Given** a recorded response with HTML and script, **When** it is viewed, **Then** it shows as plain text and nothing in it runs or loads.
3. **Given** a recorded request with quotes, line breaks or shell characters in its URL, headers or body, **When** **Copy as cURL** is used and the result pasted into a shell, **Then** it runs one cURL command and nothing else, with placeholders where credentials were masked.
4. **Given** an encrypted bundle, **When** its row is shown, **Then** only download is offered, with the reason explained.

---

### User Story 4 - Share a bundle by link (Priority: P2)

Dana clicks **Share**, copies the link into her ticket, and Ola opens it without a Grafana account to read or download the bundle. Dana can see use of the link and revoke it.

**Why this priority**: It removes the 25 MB attachment limit and the email hand-off. It needs a finished bundle first.

**Independent Test**: Create a link, open it in a signed-out browser, view a file, download the archive, revoke the link and confirm it stops working.

**Acceptance Scenarios**:

1. **Given** a finished unencrypted bundle, **When** Dana creates a link, **Then** the full link is shown once, with a warning that anyone holding it can read the bundle.
2. **Given** a valid link, **When** a signed-out person opens it, **Then** they can list files, use the viewer and download that bundle, and can reach nothing else in Grafana.
3. **Given** a link created 7 days ago and downloaded an hour ago, **When** it is opened, **Then** it no longer works.
4. **Given** a link, **When** it is revoked or its bundle is deleted, **Then** the next request with it fails.
5. **Given** unknown, expired and revoked links, **When** each is opened, **Then** all three give the same response.
6. **Given** 3 active links, **When** a fourth is requested, including by simultaneous requests, **Then** it is refused.
7. **Given** a link that has been used, **When** server logs, new bundles, metrics, traces and browser telemetry are searched, **Then** the link's token is in none of them.

---

### User Story 5 - Apply a signed diagnostic recipe (Priority: P2)

Ola sends Dana a recipe that turns on debug logging for named loggers for 4 hours and then builds a bundle. Dana pastes it in, sees who signed it and what it will do, and clicks **Apply**. Logging returns to normal by itself.

**Why this priority**: It replaces a configuration change and restart that can take over a week. It depends on bundles, and on sharing for its last step.

**Independent Test**: With a recipe signed by a built-in or operator-added test key, verify, apply, observe debug output, then confirm levels return after the time runs out and after **Stop now**.

**Acceptance Scenarios**:

1. **Given** a valid recipe signed by Grafana Labs Support, **When** Dana pastes it, **Then** she sees **Verified · Grafana Labs Support** and every step in plain language, including that log-level changes affect the whole server, before anything takes effect.
2. **Given** a recipe that was altered, is expired, or is signed by a key not trusted in this org, **When** it is verified or applied, **Then** it is refused with a specific reason and no step runs.
3. **Given** an applied log-level step, **When** its duration passes, **Then** the logger returns to its configured level on every server replica without anyone acting.
4. **Given** a running recipe, **When** **Stop now** is clicked, **Then** all level changes from that recipe end on every replica and steps not yet run are cancelled.
5. **Given** two running recipes that raise the same logger, **When** one ends, **Then** the other stays in effect, and the configured level returns only when both have ended.
6. **Given** a recipe with a delayed bundle step, **When** the server restarts before it is due, **Then** the bundle is still created, exactly once across all replicas.
7. **Given** a recipe applied in an org that names an instance collector, **When** it is verified, **Then** it is refused.

---

### User Story 6 - Trust an internal support team's key (Priority: P3)

Dana adds Kestrel L2's public key once. After that, recipes from Ravi's team show as **Verified · Kestrel L2** in her org.

**Why this priority**: It matters most to managed service providers. Recipes from Grafana Labs work without it.

**Independent Test**: Add a key in org A, verify a recipe signed with it in org A, and confirm the same recipe is refused in org B.

**Acceptance Scenarios**:

1. **Given** Dana adds a key and display name, **When** a recipe signed with it is pasted in her org, **Then** it shows **Verified · Kestrel L2**, marked as added by this org.
2. **Given** a key trusted only in org A, **When** a recipe signed with it is used in org B or on the server admin page, **Then** the publisher is reported as not trusted.
3. **Given** a publisher added by an org, **When** its recipe contains a log-level step, **Then** the recipe is refused and the message says a server admin must trust the publisher for the instance first.
4. **Given** the operator has added Kestrel L2's key to the server configuration, **When** Ravi's recipe with a log-level step is applied in any org, **Then** it is accepted.
5. **Given** two orgs that each add the same key, **When** both save, **Then** both succeed, and neither learns about the other.

---

### User Story 7 - Server admin keeps instance-wide bundles and oversight (Priority: P3)

Sam keeps creating instance-wide bundles, now under **Server admin → Support**, and existing scripts keep working. Sam can also see and stop any log-level change in effect.

**Why this priority**: It protects existing behaviour and gives the infrastructure team control over a new server-wide effect.

**Independent Test**: Run an existing creation and download script unchanged against the new version, then apply a recipe as an org admin and stop it as server admin.

**Acceptance Scenarios**:

1. **Given** a script that sends only a list of collectors as a server admin, **When** it runs after the upgrade, **Then** it creates an instance-wide bundle and the download works as before.
2. **Given** bundles that existed before the upgrade, **When** Sam opens the page, **Then** they are listed as instance-wide and no org admin gains access to them.
3. **Given** `server_admin_only = true`, **When** an org admin asks for an instance-wide bundle by any route, **Then** it is refused.
4. **Given** log-level changes started from several orgs, **When** Sam opens the server page, **Then** each is listed with org, recipe, publisher, person and end time, and can be stopped.

### Edge Cases

**Bundles**

- A collector fails: the bundle still completes with the remaining files and records which collector failed.
- Masking fails for a file: that file is left out and the omission recorded. An unmasked file is never stored.
- The server restarts mid-build: the bundle becomes failed instead of staying pending forever.
- Deleting a pending bundle is refused, as today.
- An org is deleted: its bundles, links, publishers and recipe runs go with it.
- The creator switches orgs after starting a bundle: it still belongs to the org where it was started.

**Connectivity**

- The org has no data sources: the summary is empty and the bundle succeeds.
- A data source makes no HTTP calls (for example SQL), has no health check, or its plugin cannot be recorded: the summary gives the result with the reason there is no recording.
- A data source forwards the signed-in user's identity: it is reported as not checkable in the background. The user's credentials are not borrowed.
- An endpoint's name resolves to an allowed address when validated and a blocked one when connecting: the connection is refused.
- An upstream sends a huge or endless body: reading stops at the recorded limit for endpoint checks, and the timeout applies.

**Sharing**

- Encryption is switched on after an unencrypted bundle was made: each bundle keeps its own encrypted or unencrypted treatment.
- `share_links_enabled` is turned off: existing links stop working at once.
- The bundle's normal 72 hours pass while a link is active: the bundle stays until its last link ends, then is removed.

**Recipes**

- The person who applied the recipe loses access before a delayed step: the step is cancelled with a reason.
- A recipe asks to share, but the person cannot create links or the bundle would be encrypted: this is reported before applying.
- The same recipe is applied twice in an org while running: the second attempt is refused.
- A logger name is not recognised: the reviewer sees a warning, since some loggers register only when first used.
- A recipe tries to make a logger quieter than configured: refused, since that could hide activity.
- A replica restarts during a log-level change: it comes back at configured levels, and the status card says that a restart ends the change on that replica.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and org isolation

- **FR-001**: Org admins MUST be able to create, list, view, download, share and delete support bundles for their current org from **Administration → Support**. Each bundle MUST record the org it was created in. (PRD FR-1)
- **FR-002**: Every operation on a bundle, link, publisher or recipe run by its identifier MUST check, on the server, that the item belongs to the caller's current org or that the caller has instance-wide access. Holding the permission alone MUST NOT be enough. Failures MUST look the same as "not found". Only server admins may reach org-scoped bundles of an org that is not their current one.
- **FR-003**: Creating or accessing instance-wide bundles, collectors or recipe runs MUST require instance-wide access. This MUST be decided from the caller's rights, never from which page or scope the request claims to come from.
- **FR-004**: The existing page MUST move to **Server admin → Support**, keep creating instance-wide bundles, and list all bundles for server admins. The old address MUST keep leading there. (PRD FR-2)
- **FR-005**: With `org_bundles_enabled` on, the bundle reader, bundle writer and publisher writer roles MUST be granted to the Admin basic role in each org and to server admins. Editors and Viewers MUST get nothing by default. With it off, access MUST match today's behaviour. (PRD §9)
- **FR-006**: Creating and revoking links MUST require the new share permission, which the writer role gains. Managing publishers MUST require the new publisher permission. (PRD §8, §9)

#### Bundles and collectors

- **FR-007**: Every collector MUST declare whether it is about one org or the whole instance, as classified under "Collector classification". The org page MUST offer only org collectors, the server page all collectors. The server MUST reject instance collectors requested for an org-scoped bundle, except those always included. (PRD FR-3)
- **FR-008**: A collector with no declared scope, for example from an extension, MUST be treated as instance-wide.
- **FR-009**: In an org-scoped bundle, org collectors MUST return only that org's data. The existing plugin collector reports every org's plugin settings today and MUST be limited for org-scoped bundles. Output in instance-wide bundles stays as today, apart from masking.
- **FR-010**: Basic information and the server log excerpt MUST be in every bundle. (PRD FR-4)
- **FR-011**: The creation request MUST keep accepting a body with only a collector list, and gain optional connectivity options and an optional scope. Without a scope, callers with instance-wide access MUST get an instance-wide bundle and others an org-scoped one. The response MUST include org and scope. (PRD FR-5)
- **FR-012**: The org list MUST show the current org's bundles newest first, with state, creator, size, expiry and share status. (PRD FR-6)
- **FR-013**: Bundles MUST expire 72 hours after creation unless an active link keeps them longer (FR-038). Expired items MUST be inaccessible from the moment they expire, even if not yet removed. Removal MUST recur for as long as the server runs.
- **FR-014**: Each org MUST be limited to 1 bundle being built and 20 stored bundles at a time. Beyond that, requests MUST be refused with an explanation. Instance-wide bundles are exempt.

#### Connectivity check

- **FR-015**: The connectivity collector, on by default, MUST run the health check of every data source in the org, or those selected, from the Grafana server. It MUST include only data sources that belong to the org and that the bundle's creator is allowed to query. (PRD FR-7)
- **FR-016**: For each data source it MUST produce one recording with every outgoing HTTP exchange of that check: method, URL, request and response headers, request body, status, timing, TLS certificate chain, and the first 64 KB of the response body. Bodies MUST be cut at 64 KB each and marked when cut. Failed connections MUST be recorded too.
- **FR-017**: A recording MUST contain only exchanges caused by that check.
- **FR-018**: Credentials MUST be masked before a recording is stored, viewed, shared or downloaded, by any user including server admins. At minimum this covers:
  - authorization, proxy authorization, cookie and signature headers;
  - every other request or response header not on a maintained list of headers known to be safe;
  - user information, signatures and credential parameters in URLs, including redirect targets and referrers;
  - credential fields in request and response bodies, including token exchanges;
  - every secret stored for that data source, and the proxy's credentials, wherever they appear, including in common encoded forms and in error messages.
- **FR-019**: Masking MUST keep the name and position of the value and show that something was masked, so support can tell a missing credential from a masked one.
- **FR-020**: Users MUST be able to add up to 10 `http` or `https` URLs per bundle (`connectivity_max_endpoints`). Grafana MUST send each a `GET` using the instance's outgoing proxy settings, with a 15-second limit, follow up to 10 redirects, and record the result as in FR-016. (PRD FR-8)
- **FR-021**: Endpoint checks MUST NOT carry the user's or any data source's credentials, and MUST NOT pass credentials or cookies from one host to another on redirect.
- **FR-022**: Endpoint checks MUST refuse loopback, link-local (including cloud metadata), unspecified and multicast addresses, in every textual form and in both IPv4 and IPv6. This MUST be enforced on the address actually connected to, for the first request and every redirect. When a proxy makes the connection, the destination MUST be checked before the request is handed to the proxy. Private network addresses are allowed, because internal services are the main use.
- **FR-023**: Operators MUST be able to allow specific otherwise-blocked destinations and to deny further destinations, including whole private ranges. A deny MUST win over an allow. An existing data source proxy allowlist, when set, MUST also limit endpoint checks. Blocked destinations MUST be reported as blocked, without revealing anything about them.
- **FR-024**: The summary MUST list each data source and endpoint with pass or fail, status code, DNS result, resolved IP, latency and TLS expiry, plus a reason when a value or recording is unavailable. (PRD FR-9)
- **FR-025**: Connectivity work in one bundle MUST have a 60-second total limit. Checks not finished by then MUST be listed as not completed, and the bundle MUST still complete.
- **FR-026**: For an instance-wide bundle, data source checks MUST cover the org the server admin is in when creating it, and the page and summary MUST name that org.

#### Server log excerpt

- **FR-027**: The excerpt MUST contain the most recent server log lines, 2,000 by default (`server_log_lines`), at the level in effect when they were written, from memory on the replica that built the bundle. Memory use MUST be bounded, including for very long lines. Basic information MUST identify that replica. (PRD FR-10, §6.6)
- **FR-028**: In an org-scoped bundle on an instance with more than one org, the excerpt MUST contain only lines produced on behalf of that org, taken from the most recent lines held. Attribution MUST come from the context in which the line was written, not from searching its text. Lines with no org MUST be left out. The file MUST state how many lines were left out and that a server admin can supply the full log.
- **FR-029**: Instance-wide bundles, and org-scoped bundles on an instance with exactly one org, MUST contain the full excerpt.

#### Masking and viewer

- **FR-030**: Every file MUST pass through masking before it is put in the archive. Values whose key contains `password`, `secret`, `token` or `key` MUST be replaced with `*********`, and everything today's settings masking covers MUST stay covered. This applies to structured data and to key-value pairs in log lines. Log lines MUST also have authorization values and credentials in URLs masked. (PRD FR-11)
- **FR-031**: The interface MUST tell people that automatic masking may miss sensitive values, and offer review before sharing.
- **FR-032**: Users with read access to a bundle, and holders of a valid link, MUST be able to view each file in the browser: JSON and logs as text, recordings as a request list with details, the summary as a table. (PRD FR-12)
- **FR-033**: All bundle content MUST be treated as untrusted. It MUST be shown as text, never rendered as HTML or other active content, including when a file's address is opened directly. Only files in that bundle may be requested.
- **FR-034**: **Copy as cURL** MUST be available for every recorded request, in the viewer and on the share page. It MUST reproduce the request with placeholders for masked values, and MUST be safe to paste into a shell whatever the recorded content.
- **FR-035**: When encryption keys are configured, bundles MUST be encrypted as today. Encrypted bundles MUST NOT be viewable or shareable by link, only downloadable by signed-in users with access. (PRD FR-13)

#### Share links

- **FR-036**: Users with the share permission MUST be able to create a link to a finished, unencrypted bundle they can access. The link MUST contain an unguessable token of 32 random bytes, be shown once, and be stored only as a SHA-256 hash. (PRD FR-14)
- **FR-037**: A link MUST stop working at the earliest of 7 days after creation (`share_link_ttl`), revocation, or deletion of the bundle. Downloads MUST NOT extend it. Changing the setting affects new links only. (PRD Goal 4, FR-17)
- **FR-038**: A bundle with an active link MUST be kept until its last link ends.
- **FR-039**: A bundle MUST have at most 3 active links, also under simultaneous requests. Each may have a label. (PRD FR-15)
- **FR-040**: The bundle row MUST show each link's label, creation time, expiry, archive download count and last download, with a **Revoke** action effective from the next request on every replica. (PRD FR-16)
- **FR-041**: A link MUST give read-only access to that one bundle. The share page MUST NOT reveal the creator, other links, or org or user details beyond the bundle's own content.
- **FR-042**: The full token MUST NOT appear in server logs, traces, metrics, error messages, browser telemetry or referrers. Share responses MUST NOT be cached by intermediaries or indexed by search engines.
- **FR-043**: Requests using links MUST be rate limited so that signed-out callers cannot degrade the server for signed-in users.
- **FR-044**: Turning off `share_links_enabled`, support bundles or the feature toggle MUST disable all existing links immediately.

#### Diagnostic recipes

- **FR-045**: Admins MUST be able to paste or upload a recipe on **Administration → Support → Recipes** or **Server admin → Support → Recipes**. Grafana MUST verify its Ed25519 signature over the canonical JSON (RFC 8785) of the recipe and show the publisher and every step before **Apply** is possible. (PRD FR-18)
- **FR-046**: Applying MUST repeat every check on the exact document submitted, without relying on the earlier verification. Unknown publishers, invalid signatures, expired recipes, unknown step types or fields, duplicate fields and out-of-range values MUST be refused, with no way to override.
- **FR-047**: Publisher lookup MUST consider only built-in keys, operator-configured keys and, for an org, keys that org added. On the server page only the first two count. The key identifier is for lookup only; the signature MUST be verified against the full key.
- **FR-048**: Recipes MUST support these steps (PRD FR-20):
  - **log level**: raise a named logger to a level for up to 1,440 minutes;
  - **endpoint**: add a URL to the recipe's bundle, with all the limits in FR-020 to FR-023;
  - **collector**: add a collector to the recipe's bundle, within FR-007;
  - **bundle**: create a bundle in the org or instance where the recipe was applied after up to 1,440 minutes, optionally with a link.
- **FR-049**: A recipe MUST have at most 20 steps and one bundle step. Endpoint and collector steps without a bundle step MUST be refused.
- **FR-050**: A log-level step applied in an org MUST be accepted only from a built-in or operator-configured publisher, because it changes logging for every org on the server.
- **FR-051**: Log-level steps MUST only make logging more detailed than configured. While several apply to one logger the most detailed wins. When the last ends, the configured level MUST return.
- **FR-052**: Log-level changes MUST take effect and end on all replicas within 60 seconds, end on time even if replicas cannot communicate, and MUST NOT survive a restart of the replica.
- **FR-053**: Anyone who can create bundles in an org can apply recipes there. A recipe that creates a link MUST also require the share permission. These rights, and org membership, MUST be checked again when a delayed step runs. (PRD FR-21)
- **FR-054**: If a recipe asks for a link, the link MUST be generated and shown once on the status card when the recipe is applied, with a note that it opens when the bundle is ready. Its 7 days run from that moment. It MUST NOT be stored in readable form.
- **FR-055**: The status card MUST show the state of each step, a countdown for each log-level step, and **Stop now**, which ends that recipe's changes and cancels its remaining steps. Users in an org MUST be able to stop only runs in their org.
- **FR-056**: Server admins MUST be able to see and stop every log-level change in effect, whichever org started it.
- **FR-057**: Delayed bundle steps MUST survive restarts and run exactly once across replicas. A recipe MUST NOT run twice at once in the same org.

#### Trusted publishers

- **FR-058**: The Grafana Labs Support key MUST be built in and not removable through the interface. Operators MUST be able to add keys for the whole instance in `recipe_publisher_keys`. Removing one there MUST end its trust after restart. (PRD FR-19)
- **FR-059**: Org admins MUST be able to list, add and remove keys for their own org, with a display name. Grafana MUST compute the key identifier from the key (first 16 hexadecimal characters of its SHA-256 fingerprint).
- **FR-060**: Keys MUST be independent between orgs: the same key can be added in several orgs, and a key in one org has no effect in and is not revealed to another.
- **FR-061**: The interface MUST always show whether a publisher is built in, added by the operator, or added by this org. An org MUST NOT be able to reuse the display name or key of a built-in or operator-added publisher.
- **FR-062**: Removing an org's publisher MUST cancel its recipes' remaining steps in that org.

#### Rollout, records and compatibility

- **FR-063**: New behaviour MUST be behind the `supportCenter` toggle: off in 13.4 nightly, on by default in 13.5, removed at GA in 13.6. With the toggle off, today's behaviour MUST be unchanged. (PRD §10)
- **FR-064**: Bundles from before the upgrade MUST be treated as instance-wide.
- **FR-065**: The "support bundles are deprecated and will be removed soon" notice on the current page MUST NOT be shown when the toggle is on.
- **FR-066**: One info line MUST be logged per bundle created, downloaded, shared or deleted, link revoked, recipe applied or stopped, log-level change started or ended, and publisher added or removed, with the relevant identifiers, org, user login and link label. Share-page downloads MUST be identified by link, since there is no user. User-supplied text MUST NOT be able to forge log entries. (PRD §11)
- **FR-067**: Usage statistics MUST count bundles per scope, collectors selected, links created, share downloads, and recipes applied per publisher type. Operational metrics MUST cover bundle build duration by scope and share downloads. (PRD §11)
- **FR-068**: The feature MUST work on single-node and high-availability installs on every supported database, with no new external dependency. Any replica MUST be able to serve any request.

### Collector classification

| Collector | About | Always included | On by default |
|---|---|---|---|
| `basic` | instance | yes | yes |
| `server-logs` (new) | instance, org-filtered per FR-028 | yes | yes |
| `settings` | instance | no | yes |
| `db` | instance | no | yes |
| `usage-stats` | instance | no | yes |
| `users` | instance | no | no |
| `auth-ldap`, `oauth-*` | instance | no | no |
| `plugins` | org | no | yes |
| `folder-stats` | org | no | yes |
| `connectivity` (new) | org | no | yes |

### External contract

These names are visible to customers and fixed by the PRD.

**Settings, `[support_bundles]`**: existing `enabled`, `server_admin_only`, `public_keys`; new `org_bundles_enabled` (true), `share_links_enabled` (true), `share_link_ttl` (168h), `server_log_lines` (2000), `connectivity_max_endpoints` (10), `recipe_publisher_keys` (empty). FR-023 adds an allow list and a deny list for endpoint destinations, both empty by default; planning picks their names.

**Roles and permissions**: `fixed:support.bundles:reader`, `fixed:support.bundles:writer` (gains `support.bundles:share`), `fixed:support.publishers:writer` (new, `support.publishers:write`).

| Route | Permission, in addition to FR-002 and FR-003 |
|---|---|
| `GET /api/support-bundles` | `support.bundles:read` |
| `POST /api/support-bundles` | `support.bundles:create` |
| `GET /api/support-bundles/collectors` | `support.bundles:create` |
| `GET /api/support-bundles/:uid` (download, path unchanged) | `support.bundles:read` |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` |
| `GET /api/support-bundles/:uid/files[/:path]` | `support.bundles:read` |
| `POST /api/support-bundles/:uid/shares`, `DELETE .../shares/:id` | `support.bundles:share` |
| `GET /support/shared/:token` (page), `GET /api/support/shared/:token[/files[/:path]]` | none, valid token |
| `POST /api/support/recipes/verify`, `/apply`, `/:id/stop` | `support.bundles:create`; `/apply` also `support.bundles:share` when the recipe creates a link |
| `GET`, `POST`, `DELETE /api/support/publishers` | `support.publishers:write` |

**Bundle files**: `basic.json`, the server log excerpt, `connectivity/summary.json`, `connectivity/<datasource-uid>.har`, `connectivity/endpoints.har`, plus existing collector files.

**Metrics**: `grafana_support_bundle_duration_seconds` (label `scope`), `grafana_support_share_downloads_total` (no labels).

**Recipe format**:

```json
{
  "recipe": {
    "id": "rcp_01JF8Q4Y3M",
    "title": "Loki data source timeouts — ticket 418223",
    "keyId": "9c41e0d27a5b6f13",
    "expiresAt": "2027-03-01T00:00:00Z",
    "steps": [
      {"type": "log_level", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240},
      {"type": "endpoint", "url": "https://loki-gw.internal.example:3100/ready"},
      {"type": "bundle", "afterMinutes": 240, "collectors": ["connectivity", "plugins"], "share": true}
    ]
  },
  "signature": "base64(ed25519(canonical-json(recipe)))"
}
```

### Key Entities *(include if feature involves data)*

- **Support bundle**: a point-in-time diagnostic archive. Has a state, creator, scope, owning org (none if instance-wide), requested collectors, creation and expiry times, size, whether it is encrypted, and the recipe run that created it, if any.
- **Collector**: a named source of one or more files. Declares its scope, whether it is always included and whether it is on by default.
- **Connectivity result**: the outcome for one data source or endpoint, with an optional recording of its exchanges.
- **Share link**: time-limited, revocable, signed-out access to one bundle. Has a token hash, label, creator, creation, expiry and revocation times, download count and last download. A bundle has at most 3 active.
- **Trusted publisher**: a public key with a display name whose recipes are accepted, either across the instance (built in or operator-added) or in one org.
- **Diagnostic recipe**: a signed, expiring document with ordered steps, from one publisher.
- **Recipe run**: one application of a recipe in an org or the instance. Has the publisher, the person, time applied, step states, and the resulting bundle.
- **Log-level change**: a temporary, server-wide increase in one logger's detail. Belongs to a recipe run and has an end time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server admin rights can go from opening the Support page to a finished default bundle in under 1 minute, for an org with up to 20 data sources and 2 extra endpoints.
- **SC-002**: The median time from support asking for a bundle to receiving it falls from 2.6 days to under 1 day within 6 months of GA.
- **SC-003**: Tickets where support's next message asks for logs fall from 61% to under 20%, and those asking for a manual connectivity test from 38% to under 10%, within 6 months of GA.
- **SC-004**: Applying a recipe and seeing debug output takes under 5 minutes with no restart or configuration change, and 100% of log-level changes end within 1 minute of their scheduled time.
- **SC-005**: In tests with several orgs, no org-scoped bundle, list, link, publisher or recipe run exposes another org's data to an org admin or link holder.
- **SC-006**: In tests seeding a unique secret into every supported data source authentication method and proxy setting, none of the secrets appear in any bundle, viewer page, copied command or server log.
- **SC-007**: A support engineer with no account can open a link and find a failing request in under 2 minutes, for bundles larger than the 25 MB attachment limit.
- **SC-008**: 100% of links stop working at expiry, revocation or bundle deletion, whether or not they were recently used.
- **SC-009**: Existing scripts that create, list, download and delete bundles as a server admin work without changes.

## Assumptions

### Where this specification departs from the PRD

Nobody was available to decide these. Each needs confirmation from the product and engineering leads.

- **Credentials in recordings are masked (FR-018, FR-034).** The PRD wants requests recorded "exactly as the plugin sent it", after authentication. That would put live data source credentials in files that org admins, who cannot otherwise read stored secrets, and anyone with a link could open. The PRD's masking rule (FR-11) covers setting names and would not catch them. Grafana's existing traffic capture for diagnostics records everything unmasked, and is documented as acceptable only because it is experimental and limited to server admins. *Cost*: a copied command needs credentials filled in before it runs.
- **The log excerpt is filtered by org on multi-org instances (FR-028).** The PRD includes the full server log in every bundle. On Kestrel's instances that would show each customer the activity of others. *Cost*: background and startup lines are missing from those bundles, so support may still need a server admin for server-level problems. Single-org instances, including Cloud stacks with one org, are unaffected.
- **Org-added publishers cannot change log levels (FR-050).** The PRD lets org admins trust any key and lets any trusted recipe change logging. Together these would let one org's admin sign their own recipe and change logging for the whole server. *Cost*: for Ravi's team to use log-level steps, Kestrel must add its key to the server configuration once, on instances Kestrel already runs.
- **Links last a fixed 7 days (FR-037).** PRD §6.4 extends a link by 7 days at each download, which contradicts Goal 4 and FR-17 and could keep a link alive indefinitely. The goal was followed. For longer cases, create another link while the bundle still exists.
- **Endpoint checks cannot reach loopback, link-local or metadata addresses by default (FR-022).** The PRD sets no limit. Without one, an org admin could read internal server endpoints and cloud credentials through the recorded response. Private networks stay reachable because the PRD's own examples need them. Operators of shared instances should consider denying private ranges they do not want tenants to reach.
- **Access by identifier is checked against the org (FR-002).** The PRD says the download check is unchanged. Today's check looks only at the permission, which was sufficient when only server admins held it. Download addresses do not change.
- **Existing collectors are limited in org-scoped bundles (FR-009).** The PRD says existing output does not change, but also classes as "org" a collector that reports on all orgs.
- **Publisher keys are unique per org, not globally (FR-060).** A global rule would let one org block, or detect, another's key.
- **A recipe's link is shown when applied (FR-054).** The PRD shows it once the bundle is built, but only a hash is stored and nobody may be present hours later.

### PRD open questions

- Recorded bodies are shown as text only in this version.
- The log excerpt defaults to 2,000 lines everywhere, Cloud included. Operators can change it.
- Archives stay `.tar.gz`. A zip option is out of scope.
- A CPU or memory profile step is out of scope and is left to 13.7.

### Other defaults

- Limits not set by the PRD are starting points: 1 build and 20 stored bundles per org, 60 seconds for all connectivity work, 20 recipe steps, and 1,440 minutes for a delayed bundle.
- "Anyone with the bundle" (PRD FR-12) means users with read access in the owning org, server admins and link holders.
- The download count covers archive downloads, not opening single files.
- A recipe is not tied to one customer. Any org trusting the publisher can apply it until it expires.
- The PRD writes both `loki` and `tsdb.loki` for one logger. Recipes use the same names as `[log] filters`.
- Operators are told in the release notes that org admins gain bundle access by default in 13.5, and how to turn it off.

### Out of scope

Remote sessions or impersonation, automatic upload to the support portal (13.7), continuous log shipping, new content in existing collectors, and a tool for writing or signing recipes.

### Dependencies

- Grafana Labs Support must supply its public key, keep the private key secure, and have a way to sign recipes before the 2027-02-10 milestone. Rotating the built-in key needs a Grafana release.
- Recording depends on each plugin. Plugins that run as separate processes must support traffic capture for their health checks. Where they do not, only the summary is available.
- Documentation covers sharing, masking limits, endpoint restrictions and publisher trust.
- Milestones: org-scoped bundles 2026-12-16; connectivity, log excerpt and viewer 2027-01-13; links 2027-01-27; recipes and publishers 2027-02-10; public preview in 13.5 2027-02-23; GA in 13.6 2027-04-20. The first date had passed when this was written.

### Design input for planning

The PRD's system design (§6, §7) is input for `/speckit-plan`, not a requirement. This specification wins where they differ.

- Suggested locations: bundles, routes and links in `pkg/services/supportbundles/supportbundlesimpl`; collector scope in `bundleregistry`; new `connectivity` and `recipes` packages beside them; log memory and level changes in `pkg/infra/log`; interface in `public/app/features/support-bundles`.
- Bundle records stay in the existing key-value namespace `supportbundle` (org 0), adding `orgId`, `scope`, `creatorUserId`, `collectors` and `recipeId`.
- Suggested tables: `support_bundle_share` (`bundle_uid`, `token_hash` unique, `label`, `created_by`, `created_at`, `expires_at`, `revoked_at`, `download_count`, `last_download_at`); `support_recipe_publisher` (`org_id`, 0 for instance, `key_id`, `display_name`, `public_key`, `created_by`, `created_at`; unique on org and key, not key alone); `support_recipe_run` (`org_id`, `recipe_id`, `publisher_id`, `applied_by`, `applied_at`, `steps_json`, `state`, `bundle_uid`).
- Found in the current code:
  - Masking is part of how settings are read (`setting.RedactedValue`). There is no shared step that every bundle file passes through, so FR-030 is new work.
  - `pkg/infra/httpclient/harcapture` already records traffic for data source queries, unmasked and without size limits. It is a candidate for reuse but does not cover health checks.
  - The request log writes the full path, which would include link tokens (FR-042).
  - The bundle cleanup loop runs once at startup and once a day later, then stops (FR-013).
  - A search did not find the "`kvstore`-backed settings poller" that the PRD relies on to copy log levels between replicas. Planning should confirm it or choose another way.
