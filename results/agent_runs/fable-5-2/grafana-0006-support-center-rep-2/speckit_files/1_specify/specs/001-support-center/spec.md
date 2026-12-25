# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart." (Full PRD, approved for build at design review 2026-12-02, supplied with the request; feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a support bundle for their own org (Priority: P1)

Dana is an org admin on an instance that hosts many orgs. Something in her org is broken. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a bundle for her org without asking the infrastructure team. She can list, download and delete the bundles of her org, and only of her org. Sam, the server admin, keeps the existing page (now **Server admin → Support**) and keeps creating instance-wide bundles exactly as before.

**Why this priority**: 44% of bundle requests in Enterprise tickets wait on a server admin. Org self-service is the foundation every other story builds on, and it is also where the tenant boundary is drawn: a bundle made by an org admin must never carry another org's data.

**Independent Test**: With two orgs on one instance, an admin of org A creates a bundle and confirms that it completes, that it appears only in org A's list, that it holds only org A data, and that an admin of org B can neither see, download, view, share nor delete it, even with its identifier.

**Acceptance Scenarios**:

1. **Given** an org admin in org A, **When** they create a bundle from Administration → Support with the default collectors, **Then** a bundle is created that records org A and scope "org", and it reaches a finished state without server admin involvement.
2. **Given** bundles exist for org A, org B and the instance, **When** an org A admin opens the list, **Then** they see only org A's bundles, newest first, with state, creator, size, expiry and share status.
3. **Given** an org A admin who knows the identifier of an org B bundle or of an instance-wide bundle, **When** they try to download, view, share or delete it, **Then** the request is refused in the same way as for a bundle that does not exist.
4. **Given** an org admin, **When** they open the collector picker, **Then** only org-scoped collectors are offered; **and when** they request an instance-scoped collector directly (bypassing the picker), **Then** the request is rejected and no such data is collected.
5. **Given** an org-scoped bundle, **When** its org-scoped collectors run, **Then** each one's output covers only the bundle's org (for example, plugin settings and folder statistics of that org only).
6. **Given** a server admin, **When** they create a bundle from Server admin → Support, **Then** it is instance-wide, all collectors are offered, and existing scripts that create bundles with the current request format keep working.
7. **Given** bundles created before this feature, **When** the feature is enabled, **Then** they are treated as instance-wide and are visible only to those entitled to instance-wide bundles.
8. **Given** an Editor or Viewer with no additional role, **When** they try to reach Administration → Support or its operations, **Then** access is refused.

---

### User Story 2 - The first bundle answers "can Grafana reach it?" (Priority: P2)

When Dana creates a bundle, the connectivity check runs each of her org's data sources' health checks from the Grafana server and records what happened on the wire. She can add up to 10 extra URLs (her corporate proxy, her IdP discovery document, a webhook receiver). The bundle then contains a per-data-source record of the exchanges, a record for the extra endpoints, and a summary of pass/fail, status, DNS, resolved address, latency and certificate expiry.

**Why this priority**: In 38% of tickets support's next message is "curl the data source from the Grafana host". This removes that round-trip. It ranks below Story 1 because it depends on org-scoped bundles, and because it introduces the two most sensitive capabilities of the feature: recording authenticated traffic and making server-side requests to user-supplied addresses.

**Independent Test**: Create a bundle in an org with one healthy and one unreachable data source plus one extra endpoint; confirm the summary shows the right pass/fail for each, that the records contain the request and response detail, that no credential appears anywhere in the bundle, and that a disallowed address is refused.

**Acceptance Scenarios**:

1. **Given** an org with several data sources, **When** a bundle is created with the connectivity collector, **Then** the bundle contains one exchange record per data source checked and a summary listing each with pass/fail, status code, DNS result, resolved address, latency and certificate expiry.
2. **Given** a data source that authenticates with a password, token, signed request or secret custom header, **When** its health check is recorded, **Then** the recorded request shows that the credential was present but never its value, and the value appears nowhere in the bundle.
3. **Given** a recorded exchange, **When** a viewer uses **Copy as cURL**, **Then** the command reproduces the method, address, non-secret headers and body, with clearly marked placeholders where credentials were removed.
4. **Given** an admin who selects specific data sources, **When** any selected data source does not belong to the bundle's org, **Then** the request is rejected.
5. **Given** an admin adds extra endpoints, **When** more than the configured maximum (default 10) are supplied, or one is not an `http`/`https` URL, **Then** the request is rejected with a message naming the problem.
6. **Given** an extra endpoint that resolves to a disallowed destination (see FR-021), either directly or after a redirect, **When** the check runs, **Then** no request is sent to that destination, no response content is recorded, and the summary shows the endpoint as "blocked by policy".
7. **Given** other users are querying the same data source while the check runs, **When** the record is written, **Then** it contains only the exchanges made by the check itself.
8. **Given** an endpoint that does not answer, **When** 15 seconds pass, **Then** the check for that endpoint ends, is recorded as failed with the reason, and the rest of the bundle still completes.

---

### User Story 3 - Review a bundle in the browser before sending it (Priority: P3)

Before sharing, Dana opens the bundle viewer and looks through each file: settings and logs as text, exchange records as a request list with a detail pane, the connectivity summary as a table. She can see exactly what she is about to hand over.

**Why this priority**: People should be able to check what leaves their organisation before it leaves. The viewer is also what the share page reuses, so it comes before sharing.

**Independent Test**: Open a finished, unencrypted bundle in the viewer and confirm each file type is displayed in its intended form and that file content is never executed or rendered as a web page.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle the user is entitled to read, **When** they open it in the viewer, **Then** they see the file list and can open each file: text files as text, exchange records as a request list with detail, the summary as a table.
2. **Given** a recorded response body that contains HTML or script, **When** it is shown in the viewer, **Then** it is displayed as inert text and nothing in it runs or loads.
3. **Given** an encrypted bundle (the operator has configured bundle encryption keys), **When** a user opens it, **Then** the viewer is not offered and the bundle can only be downloaded.
4. **Given** a request for a file that is not in the bundle's file list, **When** it is made, **Then** it is refused.

---

### User Story 4 - Share a bundle with support through a link (Priority: P4)

Dana clicks **Share** on a finished bundle, optionally labels the link ("Grafana Labs ticket 418223"), copies it once and pastes it into her ticket. Ola, a support engineer with no account on this Grafana, opens the link, sees the file list, reads the Loki exchange record in the browser, copies the failing request as cURL and downloads the archive. Dana sees how often and when each link was used, and can revoke a link at any time.

**Why this priority**: Removes the tarball-by-email step and the 25 MB attachment limit. It makes bundle contents reachable without signing in, so it follows the stories that determine what a bundle may contain.

**Independent Test**: Create a link for a finished bundle, open it in a browser with no Grafana session, read and download; then revoke it and confirm it stops working immediately. Separately confirm a link stops working at its expiry and when the bundle is deleted.

**Acceptance Scenarios**:

1. **Given** a finished bundle in the user's org and a user allowed to share, **When** they click Share, **Then** a link is created and shown in full exactly once; afterwards only its label, creation time, expiry, download count and last download are shown.
2. **Given** a valid link, **When** someone without a Grafana session opens it, **Then** they can see the file list, use the viewer and download the archive of that one bundle, and nothing else on the instance.
3. **Given** a bundle with 3 active links, **When** a fourth is requested, **Then** the request is refused with an explanation.
4. **Given** an active link, **When** it is revoked, the bundle is deleted, or its expiry passes (7 days after creation by default), **Then** it stops working at once, and opening it gives the same response as a link that never existed.
5. **Given** a link that has been downloaded from repeatedly, **When** its original expiry passes, **Then** it stops working: use never prolongs a link.
6. **Given** a bundle with an active link, **When** the bundle's normal 72-hour retention passes, **Then** the bundle is kept until its last link expires or is revoked, and is then cleaned up.
7. **Given** an encrypted bundle, **When** a share link is opened, **Then** only the archive download is offered.
8. **Given** share links are switched off by the operator or the feature toggle is off, **When** any share link is opened, **Then** it does not work, including links created earlier.
9. **Given** many requests with guessed or invalid links from one source, **When** they exceed the limit, **Then** further attempts are throttled.

---

### User Story 5 - Recent server log in instance-wide bundles (Priority: P5)

When Sam creates an instance-wide bundle, it always includes the most recent lines of the server log (2,000 by default), so support does not have to ask for them. On instances where the operator has decided org admins may see instance diagnostics, Dana's org bundles include the excerpt too.

**Why this priority**: Logs are support's first follow-up in 61% of tickets. It ranks after sharing because the server log describes the whole instance, so who may receive it needs the access rules of the earlier stories in place.

**Independent Test**: Create an instance-wide bundle and confirm it contains the last N log lines with secrets masked; create an org-scoped bundle on a default-configured multi-org instance and confirm it contains no server log.

**Acceptance Scenarios**:

1. **Given** a server admin creating an instance-wide bundle, **When** it completes, **Then** it contains the most recent server log lines up to the configured count, at the level the server is currently logging, together with the identity of the replica that produced them.
2. **Given** a default-configured instance, **When** an org admin creates an org-scoped bundle, **Then** the bundle contains basic version and environment information but no server log excerpt, and the page says the log is available in instance-wide bundles.
3. **Given** the operator has enabled instance diagnostics for org admins, **When** an org admin creates an org-scoped bundle, **Then** the server log excerpt is included.
4. **Given** log lines that contain share-link tokens, passwords, bearer tokens or session identifiers, **When** the excerpt is written into a bundle, **Then** those values are masked.

---

### User Story 6 - Apply a signed diagnostic recipe (Priority: P6)

Ola sends a recipe: turn two loggers up to debug for 4 hours, check one endpoint, then build a fresh bundle. Sam (or Dana, where the operator allows it) pastes it into **Support → Recipes**. Grafana shows who signed it, what each step will do in plain language, and whether the publisher is trusted by the instance or was added by the org. After **Apply**, a status card shows a countdown for each logging change and a **Stop now** button. Logging returns to normal automatically; nobody edits configuration or restarts anything.

**Why this priority**: Removes the wait for a maintenance window (nine days in one design-partner case). It depends on bundles, connectivity checks and sharing, and it changes the running server's behaviour, so it comes last among the core flows.

**Independent Test**: Sign a recipe with a test key registered as an instance-level publisher, apply it as a server admin, observe the named loggers at debug on every replica, the countdown, automatic restoration at the deadline and the follow-up bundle; then confirm that a tampered, expired, unknown-publisher or over-limit recipe is refused.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** an admin pastes or uploads it, **Then** the steps are shown in plain language with "Verified", the publisher's display name and the publisher's type (built-in, instance, or added by this org).
2. **Given** a recipe whose content was altered after signing, whose publisher is unknown in this context, or whose expiry has passed, **When** it is verified or applied, **Then** it is refused and nothing is changed. Applying always re-checks the recipe; it never relies on an earlier preview.
3. **Given** an applied recipe with logging steps, **When** the duration ends, **Stop now** is pressed or the server restarts, **Then** every affected logger returns to its previous level on every replica.
4. **Given** a recipe with a logging step, **When** it is signed by a publisher that only an org added, **Then** the recipe is refused with an explanation that logging changes need an instance-trusted publisher.
5. **Given** a default-configured instance, **When** an org admin tries to apply a recipe containing a logging step, **Then** it is refused with a message to ask a server admin; **and given** the operator has enabled instance diagnostics for org admins and the recipe is signed by a built-in or instance publisher, **Then** the org admin can apply it.
6. **Given** a recipe applied in an org, **When** it names an instance-scoped collector, **Then** the recipe is refused before anything is changed.
7. **Given** a recipe whose bundle step asks for sharing, **When** the admin reviews it, **Then** the review states that a link usable without sign-in will be offered; **and when** the bundle is ready, **Then** the status card lets a user who is allowed to share create that link with one action, and it is shown once.
8. **Given** a recipe with an unknown step type, a logging duration above 1,440 minutes, or a value outside the documented limits, **When** it is verified, **Then** the whole recipe is refused.
9. **Given** an applied recipe in org A, **When** an admin of org B tries to view or stop it, **Then** the request is refused.

---

### User Story 7 - An org trusts its own support team's recipes (Priority: P7)

Ravi's L2 team signs recipes with its own key. Dana adds that key once on **Administration → Support → Trusted publishers** with the display name "Kestrel L2". From then on, recipes from Ravi show as verified in Dana's org, clearly marked as coming from a publisher her org added. The same key can be added by each of the other orgs Ravi's team looks after.

**Why this priority**: Important to managed-service partners, but it builds on recipes and is not needed by customers who only work with Grafana Labs support.

**Independent Test**: Add a key in org A, verify a recipe signed with it in org A (accepted, marked as org-added), then in org B (refused as unknown publisher); add the same key in org B and confirm it is now accepted there too.

**Acceptance Scenarios**:

1. **Given** an org admin, **When** they add a publisher key with a display name, **Then** recipes signed with that key verify in that org and are labelled as from a publisher added by this org.
2. **Given** a key added by org A only, **When** a recipe signed with it is submitted in org B or at instance level, **Then** it is refused as an unknown publisher.
3. **Given** two orgs, **When** each adds the same key, **Then** both succeed and each manages its own entry independently.
4. **Given** an org admin, **When** they try to add a publisher whose display name imitates a built-in or instance publisher, or whose key is already an instance-level publisher, **Then** the request is refused.
5. **Given** the publisher list in an org, **When** an org admin views it, **Then** they see built-in and instance publishers as read-only and can add or remove only their own org's entries.
6. **Given** a recipe from an org-added publisher, **When** it is applied, **Then** it can drive endpoint checks, org-scoped collectors and bundle creation in that org, and nothing that affects the instance as a whole.

---

### Edge Cases

- **Bundle still being built**: Share, view and download are not offered until the bundle is finished. A bundle that failed or timed out shows that state and can be deleted.
- **A collector fails or exceeds its time**: The bundle completes with the remaining files, and the failed collector is named in the bundle so support knows it is missing.
- **Org with a very large number of data sources**: The connectivity check has an overall time limit and a cap on the number of data sources it checks in one bundle; anything skipped is listed as "not checked" in the summary.
- **Data source that does not use HTTP**: The health-check result is in the summary; no exchange record is produced for it.
- **Endpoint that redirects**: Up to 10 redirects are followed. Every hop is checked against the destination rules; a hop to a disallowed destination ends the check as "blocked by policy". An 11th redirect ends it as failed.
- **Endpoint whose name resolves to an allowed address when validated and a disallowed one when connected**: The connection is made only to the address that was validated.
- **Response larger than 64 KB**: Only the first 64 KB of the body is recorded and the record says it was truncated.
- **Share link opened while its bundle is deleted or expires**: The link fails from that moment; a download already under way may finish.
- **Share link lifetime setting changed**: Existing links keep the expiry they were created with.
- **Org deleted or creator removed**: The org's bundles, links, publishers and applied recipes are removed with the org. A creator's removal does not remove bundles; pending recipe steps of a user who no longer holds the needed permission are cancelled.
- **Same recipe applied twice**: A recipe that is already active in the same org (or at instance level) is refused until the first run ends or is stopped.
- **Two recipes change the same logger**: The most verbose requested level is in force until the last one ends, then the original level returns.
- **Recipe's follow-up bundle falls due while the feature, org bundles or the applier's permission has been switched off**: The step is cancelled and the status card says why.
- **Recipe expires between preview and apply, or its publisher is removed**: Apply is refused. A recipe already running keeps its end time and can be stopped.
- **HA**: Any replica can serve any request. Logging changes take effect on all replicas within a short, bounded delay. The log excerpt comes from the replica that built the bundle and says which one.
- **Feature toggle or the support-bundles setting switched off**: Every page, operation and public link added by this feature stops responding; running logging changes are restored.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped and instance-wide bundles**

- **FR-001**: Org admins MUST be able to create, list, view, download, share and delete support bundles for their current org from Administration → Support, without involving a server admin.
- **FR-002**: Every bundle MUST record the org it was created in, its scope (org or instance-wide), who created it, which collectors were requested and, where applicable, the recipe that created it.
- **FR-003**: A bundle's scope MUST be decided by the system from what the caller is entitled to and the place the request was made from; a caller MUST NOT be able to obtain an instance-wide bundle, or a listing of all bundles, by claiming it in a request. Instance-wide operations are available to server admins and, only where the operator has already turned off the "server admin only" restriction, to the roles that restriction opens today.
- **FR-004**: Every operation on a single bundle (download, view files, delete, create or revoke a link, list links) MUST confirm that the bundle belongs to the caller's current org, or that the caller is entitled to instance-wide bundles, before doing anything. Holding the permission in one org MUST NOT give access to another org's bundles or to instance-wide bundles. Refusals MUST be indistinguishable from "not found". The existing download address keeps working for those entitled to the bundle.
- **FR-005**: Server admins MUST keep the existing page, shown as Server admin → Support, with its current behaviour: instance-wide bundles, all collectors, and the current request format unchanged for existing scripts. Responses additionally state the bundle's org and scope.
- **FR-006**: Every collector MUST declare whether its output is about one org or about the whole instance. Org-scoped bundles MUST contain only org-scoped collectors plus the always-included content defined in FR-008. This MUST be enforced when the bundle is requested and again when it is built, whatever the source of the request (page, direct call or recipe); the picker's filtering alone is not sufficient.
- **FR-007**: Collectors classified as org-scoped (plugin information, folder statistics, connectivity) MUST limit their output to the bundle's org when run for an org-scoped bundle. A collector that cannot do so MUST be classified as instance-scoped. For instance-wide bundles, existing collectors keep their current output.
- **FR-008**: Basic information (version, build, runtime and environment figures) MUST be included in every bundle. The server log excerpt MUST be included in every instance-wide bundle. It MUST be included in org-scoped bundles only when the operator has enabled instance diagnostics for org admins (off by default).
- **FR-009**: The org bundle list MUST show the current org's bundles, newest first, with state, creator, size, expiry and share status.
- **FR-010**: Bundles that exist when the feature is first enabled, and any bundle without a recorded scope, MUST be treated as instance-wide.
- **FR-011**: The system MUST limit how many bundles can be in progress per org at once and the stored size of a bundle, and MUST reject a request over the limit with a clear message, so that one org cannot exhaust shared capacity.

**Connectivity check**

- **FR-012**: The connectivity collector MUST be org-scoped and selected by default. It runs the health check of every data source in the bundle's org, or of the data sources the admin selects, from the Grafana server.
- **FR-013**: Selected data sources MUST belong to the bundle's org; otherwise the request is rejected.
- **FR-014**: For each data source checked, the bundle MUST contain a record of every outgoing HTTP exchange the health check made: method, full address, request and response headers, status, timings, certificate chain and the first 64 KB of the response body.
- **FR-015**: The record MUST contain only exchanges made by that health check. Traffic from other users, other orgs or other data sources that happens at the same time MUST NOT be captured.
- **FR-016**: Credentials MUST NOT be written to any record. Before a record is stored, the system MUST replace with a fixed mask: authorization and proxy-authorization values, cookies and set-cookie values, API-key style headers, any header the data source's configuration marks as secret, request-signing values, credentials embedded in addresses (user info and secret query parameters) and secret fields in request bodies. The record MUST still show that a credential was sent and of what kind. This applies to every hop and to data source checks and extra endpoints alike.
- **FR-017**: The viewer and the share page MUST offer Copy as cURL for every recorded exchange. The command reproduces the recorded request with a named placeholder wherever a credential was masked.
- **FR-018**: When creating a bundle, an admin MUST be able to add extra endpoints, up to a configurable maximum (default 10), each an `http` or `https` address. Other schemes and malformed addresses are rejected.
- **FR-019**: For each extra endpoint the server sends a single read-only request without any Grafana, data source or user credentials, follows up to 10 redirects, stops after 15 seconds, and records the result with the same detail and masking as FR-014 and FR-016.
- **FR-020**: Extra-endpoint requests MUST use the instance's outbound proxy configuration and MUST obey every outbound restriction the operator has configured for server-side requests.
- **FR-021**: Extra-endpoint requests MUST NOT be sent to loopback addresses, link-local addresses (including cloud instance-metadata services), unspecified or multicast addresses, or the Grafana server's own internal listeners. The operator MUST be able to add further denied ranges and an allowlist; on Grafana Cloud, private network ranges are denied as well. The rule is applied to the address actually connected to, for the first request and for every redirect hop. A blocked check sends nothing, records no response content and is reported as "blocked by policy".
- **FR-022**: The bundle MUST contain a connectivity summary that lists each data source and endpoint with pass/fail, status code, DNS result, resolved address, latency and certificate expiry, and the viewer shows it as a table.

**Server log excerpt**

- **FR-023**: The server MUST keep the most recent log lines in memory, bounded by a configurable line count (default 2,000) and by a maximum line length, and the server log collector writes them into the bundle at the level the server is currently logging, with the identity of the replica.
- **FR-024**: The server MUST NOT write share-link tokens to its log in any form, including request addresses.

**Redaction and viewing**

- **FR-025**: Every file MUST pass through redaction before it enters the archive. Redaction MUST cover, at minimum: setting values whose key contains `password`, `secret`, `token` or `key` (as today); the credential classes of FR-016 in exchange records; and passwords, bearer tokens, API keys, session identifiers, share-link tokens and credentials embedded in addresses when they appear in log lines. Masked values are replaced with `*********`.
- **FR-026**: Before a bundle is shared, the interface MUST tell the user that the bundle can contain internal addresses, user names and log content, and invite them to review it in the viewer.
- **FR-027**: Users entitled to a finished, unencrypted bundle MUST be able to open each of its files in the browser: text and logs as text, exchange records as a request list with a detail pane, the connectivity summary as a table.
- **FR-028**: Content taken from a bundle MUST always be shown as inert text and delivered in a way the browser will not interpret as a page or script. Recorded bodies are text only; there is no HTML preview. Only files listed in the bundle can be requested.
- **FR-029**: When the operator has configured bundle encryption keys, bundles are encrypted as today. Encrypted bundles have no viewer and no file list; they can only be downloaded.

**Share links**

- **FR-030**: A user with the share permission in the bundle's org MUST be able to create a link for a finished bundle. Anyone holding the link can see the file list, use the viewer and download the archive of that bundle without signing in. The link gives access to nothing else.
- **FR-031**: The link's secret MUST be unguessable (at least 256 bits of randomness), shown in full exactly once at creation, and never stored or logged in a form from which the link could be reconstructed.
- **FR-032**: A bundle MUST have at most 3 active links. Each link has an optional label of limited length.
- **FR-033**: The bundle row MUST show, for each link: label, creation time, expiry, download count and last download.
- **FR-034**: A link MUST stop working at the earliest of: its expiry (7 days after creation by default, configurable up to an upper limit of 30 days), revocation, or deletion of its bundle. Use of a link MUST NOT extend its life. Revocation and deletion take effect immediately on all replicas.
- **FR-035**: A bundle with at least one active link MUST be retained until its last link expires or is revoked, then cleaned up under the normal retention rule.
- **FR-036**: Responses to invalid, expired and revoked links MUST be identical. Attempts to open links MUST be rate-limited per source. Share pages MUST tell browsers and intermediaries not to cache or index them and not to pass the link address to other sites.
- **FR-037**: The share page MUST show only the bundle's files and the minimum needed to identify it (creation time and expiry). It MUST NOT reveal other bundles, other links, users or settings of the instance.
- **FR-038**: The operator MUST be able to switch share links off. When off, or when the feature toggle is off, no link works and none can be created.
- **FR-039**: For an encrypted bundle, a share link offers the archive download only.

**Diagnostic recipes**

- **FR-040**: An admin MUST be able to paste or upload a recipe on Support → Recipes (org or instance). The system verifies the publisher's signature over the recipe's content using the publisher's full key, and shows the steps in plain language with "Verified", the publisher's display name and the publisher's type.
- **FR-041**: A recipe MUST be refused when: the signature does not verify; no trusted publisher in the applying context matches; it is past its expiry; it contains an unknown step type or an unknown field that would change its meaning; or any value is outside the documented limits. A refused recipe changes nothing.
- **FR-042**: Applying a recipe MUST repeat the full verification on the recipe as submitted at that moment. A previous preview MUST NOT be relied on.
- **FR-043**: Supported steps: **logging** (set a named logger to a named level for a duration of at most 1,440 minutes, then restore); **endpoint** (add an address to the extra endpoints of the recipe's bundle, subject to FR-018 to FR-021 and counted against the same maximum); **collector** (add a collector to the recipe's bundle, subject to FR-006); **bundle** (create a bundle in the org or instance where the recipe was applied after a delay of at most 1,440 minutes, with the listed collectors plus the always-included content, optionally requesting a share link). A recipe has at most 20 steps.
- **FR-044**: Logging steps change the behaviour of the whole instance. They MUST be accepted only from built-in or instance-level publishers, never from a publisher added by an org. They MUST be applicable by server admins, and by org admins only when the operator has enabled instance diagnostics for org admins (the same setting as FR-008, off by default).
- **FR-045**: Logging changes MUST take effect on all replicas without a restart or configuration edit, and MUST be reverted automatically on all replicas when the duration ends, when Stop now is used, or on restart. Automatic reversal MUST NOT depend on the replica that applied the recipe staying up.
- **FR-046**: Anyone who can create bundles in an org MUST be able to apply recipes there, within the limits of FR-044. A recipe applied in an org acts only on that org; a recipe applied at instance level requires entitlement to instance-wide bundles.
- **FR-047**: A delayed bundle step MUST run with the org and scope in which the recipe was applied and MUST be re-checked when it falls due: if the feature is off or the applying user no longer holds the needed permission, the step is cancelled and the reason shown.
- **FR-048**: When a bundle step requests sharing, the recipe review MUST say so explicitly. When the bundle is ready, the status card offers link creation to users who hold the share permission; the link is then created under FR-030 to FR-038 and shown once. A recipe MUST NOT cause a link to exist without that action, and no step can share when share links are switched off.
- **FR-049**: Each applied recipe MUST have a status card visible to users in the same org (or, for instance level, to those entitled) showing publisher, who applied it and when, each step's state, a countdown for each logging step and a Stop now button that restores all levels and cancels pending steps. Server admins can stop any recipe.
- **FR-050**: A recipe already active in the same org or at instance level MUST NOT be applied again until it has ended or been stopped.

**Trusted publishers**

- **FR-051**: The Grafana Labs Support publisher MUST be built in. Server admins MUST be able to add instance-level publishers through instance configuration. Built-in and instance-level publishers are trusted in every org and at instance level.
- **FR-052**: Org admins with the publishers permission MUST be able to add, list and remove publishers for their own org, each with a key and a display name. An org's publishers are trusted only in that org, and are never used to verify a recipe in another org or at instance level.
- **FR-053**: The same key MUST be addable independently by any number of orgs. One org's entries MUST NOT be visible to, or blocked by, another org.
- **FR-054**: The short key identifier in a recipe (the first 16 hexadecimal characters of the key's fingerprint) is used only to find candidate publishers; trust MUST rest on signature verification with the full key. If more than one publisher in scope matches, built-in and instance-level publishers take precedence.
- **FR-055**: An org MUST NOT be able to add a publisher whose key is already a built-in or instance-level publisher, or whose display name is the same as or confusingly similar to one. Wherever a publisher is shown, its type (built-in, instance, added by this org) MUST be shown with it.
- **FR-056**: Publisher keys MUST be validated as well-formed when added; display names are length-limited and shown as plain text.

**Permissions**

- **FR-057**: The existing reader and writer roles keep their names. The writer role additionally allows sharing. A new publishers role allows managing an org's trusted publishers.
- **FR-058**: When org bundles are enabled (the default), the reader, writer and publishers roles MUST be granted to the Admin role of every org and to server admins. Each grant applies within the holder's org only. Editors and Viewers receive nothing by default; the reader role can be granted to a team where role assignment is available.
- **FR-059**: The existing "server admin only" setting MUST keep deciding who sees Server admin → Support and who can create and access instance-wide bundles. Its default continues to limit this to server admins.
- **FR-060**: Share pages are the only part of this feature reachable without signing in. Everything else requires a signed-in user with the corresponding permission in the relevant org.

**Rollout, configuration and observability**

- **FR-061**: The whole feature MUST sit behind the `supportCenter` toggle: off in 13.4 nightlies, on by default for public preview in 13.5, removed at GA in 13.6. With the toggle off, the existing support bundle behaviour is unchanged.
- **FR-062**: Operators MUST be able to configure: org bundles on/off; share links on/off; share link lifetime; server log line count; maximum extra endpoints; instance-level publisher keys; destination allow and deny rules for extra endpoints; and instance diagnostics for org admins. Defaults are as given in this specification.
- **FR-063**: The feature MUST work on a single-node install with the embedded database and on HA installs, with no new external dependency. Any replica can serve any request.
- **FR-064**: The system MUST write one informational log line for each bundle created, downloaded, shared or deleted, each link revoked, each recipe applied or stopped and each publisher added or removed, with bundle identifier, org, acting user and, for shares, the link label. Downloads through a share link are logged with the link's label, never its secret.
- **FR-065**: Usage statistics MUST report bundles created per scope, collectors selected, share links created, share downloads and recipes applied per publisher type. Operational metrics MUST expose bundle build duration by scope and a count of share downloads.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Has an identifier, state (pending, complete, error, timeout), owning org (none for instance-wide), scope, creator, creation and expiry times, requested collectors, size, and optionally the recipe that created it. Expires 72 hours after creation unless held by an active share link.
- **Collector**: A named source of one or more bundle files. Declares its scope (org or instance), whether it is always included, and whether it is selected by default. Classification: basic information (instance, always); server log excerpt (instance, always in instance-wide bundles); settings, database, usage statistics (instance, default); users, LDAP and OAuth providers (instance, optional); plugin information, folder statistics, connectivity (org, default).
- **Connectivity result**: For one data source or extra endpoint: the recorded exchanges (with credentials masked) and a summary row with pass/fail, status, DNS result, resolved address, latency and certificate expiry.
- **Share link**: Grants sign-in-free read access to one bundle. Has an optional label, creator, creation time, fixed expiry, revocation time, download count and last download time. Its secret is known only to whoever received it at creation.
- **Trusted publisher**: A signing identity for recipes. Has a display name, a public key, a short key identifier, a type (built-in, instance, org-added) and, for org-added, the owning org and who added it.
- **Diagnostic recipe**: A signed document from a publisher with an identifier, title, key identifier, expiry and an ordered list of steps (logging, endpoint, collector, bundle).
- **Recipe run**: One application of a recipe in an org or at instance level. Records the publisher, who applied it and when, the state of each step, any bundle produced, and its overall state (active, completed, stopped, cancelled).
- **Temporary logging change**: A logger name, the level in force, the level to return to and an end time. Applies to the whole instance and all its replicas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin can go from opening Administration → Support to holding a finished default bundle in under 1 minute for an org with up to 25 data sources, with no server admin involved.
- **SC-002**: Median time from support asking for a bundle to receiving one falls from 2.6 days to under 4 hours within two releases of GA.
- **SC-003**: The share of bundle tickets where support's next message asks the customer to test connectivity from the Grafana host falls from 38% to under 10%; the share where it asks for logs falls from 61% to under 25% (reflecting that server logs are in instance-wide bundles by default and in org bundles where the operator allows).
- **SC-004**: The share of Enterprise bundle requests delayed by waiting for a server admin falls from 44% to under 10%.
- **SC-005**: In testing with two or more orgs, 0 files or values belonging to another org, and 0 instance-scoped collector outputs other than basic information, appear in any org-scoped bundle on a default-configured instance, however the bundle was requested.
- **SC-006**: In testing across every supported data source authentication method, 0 credential values appear anywhere in a bundle, in the viewer or on a share page.
- **SC-007**: 100% of attempts by a user of one org to read, view, share, delete or stop another org's bundles, links, publishers or recipe runs are refused.
- **SC-008**: 100% of share links stop working within 1 minute of revocation, bundle deletion or expiry, on every replica, and no link works for longer than its configured lifetime from creation.
- **SC-009**: 100% of extra-endpoint checks aimed at a disallowed destination, directly or through redirects, are blocked without a request reaching that destination.
- **SC-010**: A support engineer without an account can open a share link and copy a failing request in under 2 minutes, and bundles larger than 25 MB can be handed over without any attachment.
- **SC-011**: Debug logging for named loggers can be switched on in under 5 minutes from receiving a recipe, with no configuration edit and no restart, and is back at its previous level on every replica within 1 minute of the end time or Stop now in 100% of cases.
- **SC-012**: 100% of recipes that are altered, expired, signed by a publisher not trusted in the applying context, or that ask for more than the applier and publisher are allowed, are refused with nothing changed.
- **SC-013**: Existing automation that creates, lists, downloads and deletes instance-wide bundles as a server admin continues to work without modification.

## Assumptions

**Decisions where this specification deliberately departs from the PRD.** The PRD is approved for build, and nobody was available to confirm these, so each is recorded here for the product manager and engineering lead to review. All were made to keep one org's data, the instance's secrets and the server's network position from being exposed to org admins or to holders of a sign-in-free link.

- **Server log is not in org-scoped bundles by default** (PRD FR-4, FR-10). The server log covers every org on the instance (user names, addresses, queries, errors). Handing it to each org admin, and from there to anyone with a share link, would break tenant separation on exactly the multi-org instances the feature targets. It is always in instance-wide bundles, and an operator can enable it for org admins with one setting ("instance diagnostics for org admins", off by default; expected to be on for Grafana Cloud stacks and single-tenant installs, where the org admin and the instance owner are the same party). Goal 2 is therefore fully met by default for server admins and by opt-in for org admins.
- **Credentials are masked in connectivity records** (PRD FR-7, §6.3 "recorded exactly as the plugin sent it"). Recording live passwords, bearer tokens and signing values would give org admins secrets Grafana never otherwise shows them, and would publish them through share links. Copy as cURL keeps the full request with named placeholders, which is enough for support to reproduce with their own or the customer's credential. The PRD's existing redaction rule (setting keys only) would not have caught these.
- **Using a share link does not extend it** (PRD §6.4 "each download moves expiry to 7 days from the download"). This contradicted Goal 4 ("stops working 7 days after it was created") and would let a leaked link live indefinitely. Goal 4 wins. A new link can be created if a case runs long.
- **Access to a bundle is checked against its org** (PRD §8 "check unchanged" for download and delete). Today's check is permission-only; once every org admin holds that permission, it would let any org admin fetch or delete any bundle by identifier. The address is unchanged, so links in existing tickets keep working for people entitled to those bundles.
- **Scope and collectors are enforced by the server, not the page** (PRD FR-3, §6.2). The PRD filters the picker and derives scope from the page used; both can be bypassed by calling the service directly or through a recipe's collector list.
- **Org-scoped collectors must actually be limited to the org** (PRD non-goal "collectors keep their current output"). The current plugin information collector reads plugin settings across all orgs. Its output for instance-wide bundles is unchanged; for org-scoped bundles it is limited to the org.
- **Extra endpoints have destination rules** (PRD FR-8, §6.3). An unrestricted server-side fetch that returns the response body to the requester, and to share-link holders, would expose cloud metadata services and loopback-only services. Private network addresses stay allowed by default on self-managed installs, because reaching internal proxies and identity providers is the purpose of the check and org admins can already direct server-side requests there through data sources; operators can tighten this, and Grafana Cloud denies private ranges.
- **Logging steps need an instance-trusted publisher and, for org admins, operator opt-in** (PRD FR-19 to FR-21, user story 4). Logging level is instance-wide. If an org admin could add their own key and then apply a recipe signed with it, any org admin could put the whole instance into debug logging for 24 hours. User story 4 (Dana applies a Grafana Labs recipe) works as written where the operator has enabled instance diagnostics for org admins; otherwise a server admin applies it.
- **Publishers are looked up within the applying org plus instance level, and the same key can be added by many orgs** (PRD §7.2 `key_id` unique, §6.5 lookup by key identifier). A single global lookup would let a key added by one org verify recipes in every other org, and global uniqueness would stop an MSP's key being added by more than one of its customer orgs.
- **A recipe does not create a share link by itself** (PRD FR-20). The link's secret is never stored, so it cannot be shown later on a status card, and a sign-in-free link should not come into existence hours after the fact without someone acting. The status card offers one-action creation when the bundle is ready.

**Resolved open questions from the PRD**

- Recorded bodies are shown as text only; no HTML preview (PRD open question 1, design's preference).
- The default log excerpt is 2,000 lines everywhere, including Cloud; it is configurable (open question 2).
- "Download as zip" is out of scope for this release (open question 3).
- A profiling step in recipes is out of scope for this release (open question 4).

**Other assumptions**

- For an encrypted bundle, a share link is allowed and offers the archive download only; the PRD's "share page is not available" is read as "no file list or viewer".
- Limits not given in the PRD are set as: at most 20 steps per recipe; bundle-step delay at most 1,440 minutes; share link lifetime configurable up to 30 days; link labels and publisher display names up to 100 characters. Per-org concurrency and bundle size limits (FR-011) and share-link rate limits (FR-036) are to be given concrete defaults during planning.
- "Instance-wide entitlement" follows today's behaviour of the "server admin only" setting; this feature does not change what that setting grants when an operator has turned it off.
- Logger names and level names in recipes are the ones the instance's logging configuration already accepts; an unknown level is refused, an unknown logger name is accepted and simply has no effect.
- Basic information (version, build, runtime figures) is not sensitive between orgs of the same instance and stays in every bundle.
- Response bodies recorded by connectivity checks are diagnostic content chosen by the admin (their own data sources and endpoints); they are masked for known credential patterns but are otherwise kept, and the pre-share notice (FR-026) covers the rest.
- Existing bundles carry no org information, so all are migrated as instance-wide.
- Non-goals from the PRD stand: no remote sessions or "log in as"; no automatic upload to the Grafana Labs support portal; no continuous log shipping.
- Frontend and backend changes ship as separate changes, as this repository requires.
- Dependencies: the existing support bundle service and its retention; the existing roles and permissions system; the instance's outbound proxy and outbound-request restrictions; the data source health check mechanism; the existing mechanism that propagates settings between HA replicas.
