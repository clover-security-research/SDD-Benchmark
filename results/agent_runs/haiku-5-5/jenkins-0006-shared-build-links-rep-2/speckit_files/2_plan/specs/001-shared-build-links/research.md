# Phase 0 Research: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves the technical choices behind the plan. Each entry gives the decision, the rationale, and the alternatives considered. Facts about the repository were checked against the source tree. Items that need confirmation during implementation are marked **Verify in tasks**.

## Repository facts used

- Jenkins core, `pom.xml` revision `2.591-SNAPSHOT`. Parent POM `org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`.
- CI builds on JDK 21 and 25 (`Jenkinsfile`, `jdks: [21, 25]`).
- Unit tests are JUnit 5 (`org.junit.jupiter`) with Mockito (`mockito-junit-jupiter`). Integration tests live in the `test/` module.
- Existing building blocks found in the source tree:
  - `hudson.model.UnprotectedRootAction` (anonymous root actions)
  - `hudson.security.csrf.CrumbExclusion`
  - `hudson.model.listeners.RunListener`, `hudson.model.listeners.ItemListener`
  - `hudson.model.PeriodicWork`, `jenkins.util.Timer`
  - `hudson.XmlFile`, `hudson.model.Saveable`
  - `hudson.model.ManagementLink`
  - `jenkins.model.TransientActionFactory`
  - `jenkins.model.ParameterizedJobMixIn` (`scheduleBuild2`)
  - `hudson.model.Cause.UpstreamCause`
  - `hudson.security.ACL.SYSTEM2`
  - `hudson.ProxyConfiguration`, `Jenkins.getProxy()`
  - `hudson.console.ConsoleAnnotator`, `ConsoleNote`
  - `jenkins.security.ExtendedReadRedaction`
  - `jenkins.install.InstallState`
  - Guava `com.google.common.cache` (used in `hudson.model.Queue` and `jenkins.security.UserDetailsCache`)
  - `hudson.model.Run` permissions (`Run.DELETE`, `Run.UPDATE`, `Run.ARTIFACTS` in the `Run.PERMISSIONS` group)
- Not found in core source: a Mailer class (`hudson.tasks.Mailer` or equivalent), SMTP settings, and a QR-code or theme-header component. Email therefore needs the Mailer plugin (Decision 9).

---

## Decision 1: Target release and the default on/off rule

**Unknown**: The spec's default rule is "off for upgraded controllers and on for new installations from release 2.545" (FR-048). The repository is at `2.591-SNAPSHOT`, so 2.545 is an earlier release than the code being written.

**Decision**: Implement the rule as specified, without hard-coding a version number. New installs default to on. Upgraded controllers default to off. Install state is detected with `jenkins.install.InstallState` (**Verify in tasks**: confirm which state value reports a first install, and that the value is kept in the controller's own data, not in a plugin). The release number is recorded only in documentation.

**Rationale**: A version check would silently be wrong for this code base, since 2.545 is already released. Detecting install state (fresh versus upgraded) meets the actual intent: existing controllers must not gain a new externally reachable endpoint without an administrator's choice.

**Alternatives considered**:
- *Compare `Jenkins.VERSION` with 2.545*: rejected. It is wrong for this checkout, and it ties the default to a version number that may move.
- *Always off until an administrator enables it*: rejected. FR-048 says on for new installs.

**Action for the user**: The PM should confirm the release number that ships this feature. The spec's "2.545" does not match this checkout.

---

## Decision 2: Where links are stored

**Unknown**: Per-build storage or one global store?

**Decision**: One controller-wide XML store, `$JENKINS_HOME/share-links.xml`, read and written through `hudson.XmlFile` as a `Saveable`. Each link holds the full job name and build number it points to. The store is indexed by link ID in memory and is loaded at startup.

**Rationale**:
- Holder requests look up a link by ID, which must be fast on controllers with many builds (SC-007).
- Revocation, expiry and the switches must take effect on the next request (SC-004). A single store lets each check read the link directly.
- `XmlFile` writes atomically and matches how core persists its own global configuration.
- FR-053 (survival across restart) is met by the file itself.

**Alternatives considered**:
- *Store links in each build's directory*: rejected. Lookup by ID would scan every build (or need its own index), and deleting the build would not remove the index entry without extra work. Job rename and move would also move data the index must track.
- *Store in a database*: rejected. Core has no database layer, and a new dependency is out of scope.

**Consistency**: Listeners keep the store in step with the controller:
- `ItemListener.onDeleted` for jobs, and build deletion, remove the links (FR-051).
- `ItemListener.onRenamed` and `onLocationChanged` update the job's full name in links, which keeps them working (FR-052).
- Build deletion is handled by the same listener path for runs. **Verify in tasks**: the hook that fires when a single build is deleted (`Run.delete` or `RunListener.onDeleted`).

**Concurrency**: Mutations take one lock on the store. Saves are done after each mutation, batched within a request. Download reservations are kept in memory and written with the store only when a download is committed (see Decision 6).

---

## Decision 3: How holder pages are served and authenticated

**Unknown**: How do anonymous holders reach a read-only page without seeing the rest of the controller?

**Decision**: `ShareLinkRootAction` implements `UnprotectedRootAction` with URL name `share`. Its `getDynamic(id)` returns a `ShareLinkPage` for the matching link. Every holder request runs under `ACL.as(ACL.SYSTEM2)`, so the controller's content is readable regardless of the caller's account. Holder pages render only the link's own sections through holder-specific Jelly views. No standard Jenkins build, job or console page is ever rendered for a holder, and no link to one is included.

**Rationale**:
- FR-040 and FR-043 require that holders need no account and that the link keeps working when the sharer's account is gone. Running as the controller's system identity is what gives both properties.
- Rendering only from holder views (not the standard pages) keeps FR-009 (no sidebar, breadcrumb or search box) and FR-042 (no other content) enforceable in one place.
- `UnprotectedRootAction` is the core extension point for anonymous root URLs and matches the `/share` root.

**Alternatives considered**:
- *Anonymous read through the Jenkins authorization strategy (`Anonymous: Job/Read`)*: rejected. It exposes the whole job to anonymous users, which the spec wants to remove (G5, SC-009).
- *A guest account per link*: rejected. The spec excludes new kinds of user.
- *Standard build pages with a sidebar hidden by CSS*: rejected. It still exposes other content and links, and it fails FR-042 and SC-003.

**Security checks in the holder path**:
- `ShareLinkAccess` runs first on every request. It returns NOT_FOUND for an unknown ID (FR-041), and GONE for a revoked, expired, switched-off or feature-off link (FR-041).
- Section checks are repeated when rendering. A section not on the link is not rendered, even if a URL for it is requested (SC-003).
- The JSON representation (`api/json`) uses the same `ShareLinkPage` model as the HTML page (FR-011), so the two cannot disagree.

**Verify in tasks**: whether Stapler's `getDynamic` on an `UnprotectedRootAction` runs before any default authorization check on the root, and whether `ACL.as(SYSTEM2)` inside a Stapler request needs `SecurityContext` handling as other core code does.

---

## Decision 4: Run again and crumb handling

**Unknown**: A holder must POST "Run again" without a Jenkins account, crumb or API token (FR-044). Core normally requires a crumb for POST.

**Decision**: `ShareLinkCrumbExclusion extends CrumbExclusion` matches only the holder's Run again POST path under `/share/<id>/run-again/`. It exempts nothing else. The POST handler checks, in order:
1. the link is live, the feature is on, and the job and folder allow sharing (`ShareLinkAccess`)
2. the link includes Re-run
3. the job is enabled and can be built (FR-027)
4. the parameter edits are limited to string and choice parameters, with all other values taken from the shared build (FR-024)

Only then does it queue the build, under `ACL.SYSTEM2`, with a `ShareLinkCause` (FR-025).

**Rationale**: The exemption is narrow, and the link ID is the only credential. FR-044 says the POST must be accepted without a crumb and be limited to what the spec describes. Keeping the server-side checks inside the handler means the exemption cannot widen the action.

**Alternatives considered**:
- *Exempt all of `/share/`*: rejected. It would exempt every holder path, not just the one POST that needs it.
- *Make Run again a GET*: rejected. It changes state, and GET requests are cacheable and prefetchable.

**Verify in tasks**: the exact CrumbExclusion path-matching API in `hudson.security.csrf.CrumbExclusion`.

---

## Decision 5: Permission model for Run/Share

**Unknown**: The spec says Run/Share is implied by Job/Read and can be removed in global security (FR-045), and that anonymous users cannot create links (spec Assumptions).

**Decision**:
- Add `public static final Permission SHARE` to `hudson.model.Run` beside `ARTIFACTS`, in the `Run.PERMISSIONS` group, with scope `PermissionScope.RUN`. This makes it visible in the matrix and folder authorization strategies.
- The implication from Job/Read is applied in `ShareLinkPermissions`, not in the Permission graph. A user can share a build if they have `Run.SHARE`, or if the implication is enabled and they have `Item.READ`. The implication is controlled by a global setting, so an administrator can remove it.
- Anonymous users (`User.current() == null` or the anonymous principal) can never create, extend, share again or revoke a link, even if Job/Read is granted to anonymous (spec Assumptions, pending PM confirmation).

**Rationale**: `Permission.impliedBy` is fixed at class load, so it cannot be switched off by an administrator. Applying the implication in code keeps FR-045's "administrators can remove the implication" and still shows Run/Share in the matrix. The anonymous exclusion is a code check, because a permission granted to anonymous would otherwise pass.

**Alternatives considered**:
- *`Run.SHARE` with `impliedBy = Item.READ`*: rejected. It cannot be removed by configuration (FR-045), and it lets anonymous Job/Read create links.
- *A new permission with no implication*: rejected. FR-045 says the implication must exist by default.

**Authorization on each action** (see contracts/sharer-and-admin-api.md):
- Create and share-again need Run/Share on the build.
- Extend and revoke a link need to be its creator (who still holds Run/Share, per spec edge case) or to have the relevant job right: Job/Configure for job owners (FR-038), or Overall/Administer for administrators.
- Sharers who lose Run/Share keep their links working but cannot create, extend or share-again (spec edge case).

---

## Decision 6: Download counting, resume and the limit

**Unknown**: How to count a download exactly once, how to recognise a resumed download, and how to keep concurrent downloads from exceeding the limit (FR-021, FR-022, SC-005).

**Decision**: Reservation model in `ShareLinkDownloads`:

1. A download starts when a request for an artifact arrives with no byte range, or with a range that does not continue an open session. The class then **reserves** one use on the link, but only if `completedCount + activeReservations < limit`. Otherwise it returns 403 with "This link's downloads have been used. Ask the sender for a new link." (FR-022).
2. A request with a byte range that continues an open session (same link and artifact path, and range start equal to the bytes already delivered) is part of that same download. It does not reserve again, so a resumed download counts once in total (FR-021).
3. When the final byte of the file is delivered, the reservation is **committed**: `completedCount` increases by one and the reservation is removed (FR-021). Uncommitted reservations are not counted (FR-021, abandoned downloads).
4. A session that goes idle for 10 minutes, or ends in an I/O error before its final byte, has its reservation **released**. The count does not change (spec User Story 9, scenario 3).
5. Once the limit is met, Artifacts and artifact downloads show the stated message. Console, Tests and Summary keep working until the link expires (FR-022, spec User Story 9 scenario 4).

**Rationale**: Reserving at start is the only way to enforce the limit under concurrent downloads (SC-005) without letting the count exceed N. Matching a resume by the session's last delivered offset, not by a cookie, avoids depending on the holder's browser keeping cookies. A file whose download is resumed on a different connection still continues the same session when the offset matches.

**Note on the spec's tension**: The spec's assumption text says "a file's completion counts once per link". User Story 9's independent test downloads one 1 GB file three times and expects three counted downloads, and FR-021 says each download counts when its final byte is delivered. This plan follows FR-021 and the test. Each completed download counts, and a resumed download counts once in total. Flagged in plan.md, Decisions recorded, item 3.

**Alternatives considered**:
- *Count at completion only, with no reservation*: rejected. Two concurrent downloads of a last-remaining use could both finish, which breaks SC-005.
- *Match resumes by a cookie*: rejected. Holders may use download managers that do not keep cookies.

**Verify in tasks**: that the served response for an artifact supports single-range `bytes=N-` requests, and whether Stapler's `serveFile` helper or `ArtifactManager` open-stream path is the one to use. The reservation logic does not depend on the answer.

---

## Decision 7: Related builds walk

**Unknown**: How to compute the upstream chain and downstream builds (FR-014, FR-018) without cycles and without storing anything.

**Decision**: `ShareLinkRelatedBuilds` walks upstream through `Cause.UpstreamCause` on each build's causes, recursively, and downstream by finding builds whose `UpstreamCause` names this build. Both walks keep a visited set of (job full name, build number) pairs, so each related build is listed once and cycles stop the walk (spec Edge cases). The result is computed each time the page is shown (FR-018). Related builds in a job with sharing switched off are filtered out (spec User Story 6, scenario 5).

**Rationale**: FR-018 forbids storing the relation, and the existing cause model already records upstream builds.

**Performance note**: The downstream search over all builds is the expensive part. It is cached per page view only. The 10-minute cache (Decision 8) covers finished builds, and running builds are never cached.

**Verify in tasks**: whether core has an index of downstream builds (for example `ReverseBuildTrigger`'s data) that avoids scanning all builds. If it does, use it. If not, scan only the jobs the holder can see through the link, which is the controller's own list of items and is bounded by the link's build.

---

## Decision 8: Caching of finished-build output

**Unknown**: How to meet FR-058 (10-minute cache for finished builds, shared by all links to that build) and FR-059 (no slowdown of builds).

**Decision**: `ShareLinkCache` is a Guava `Cache` with `expireAfterWrite(10, MINUTES)`, keyed by (job full name, build number, section set, format: HTML or JSON, build finished marker). Running builds are never written to the cache (FR-058). The section set is part of the key because two links with different sections produce different pages (FR-016).

**Rationale**: Guava is already used by core (`hudson.model.Queue`, `jenkins.security.UserDetailsCache`). The key includes the section set so a link cannot receive another link's sections.

**Alternatives considered**:
- *Cache by link ID*: rejected. Several links to the same build would each render the same content, which FR-058 avoids sharing.
- *No cache*: rejected. It fails FR-058 and risks SC-007 under 40 pollers.

---

## Decision 9: Email delivery

**Unknown**: "Using the mail settings of the controller" (FR-028), but core source has no SMTP configuration.

**Decision**: `ShareLinkEmailSender` sends through the Mailer plugin's configured SMTP settings, used through its public API. The Mailer plugin is bundled with the controller distribution. **Verify in tasks**: whether the Mailer plugin is in the bundled plugin list for this build, and the exact public method to send through the configured mail settings. If mail is not configured, the dialog says so and never reports a successful send (FR-028). Core must not gain its own SMTP settings.

**Rationale**: One set of mail settings for the whole controller. The spec says "the mail settings of the controller", which is what the Mailer plugin provides.

**Alternatives considered**:
- *SMTP settings in core*: rejected. It duplicates the Mailer plugin's settings.
- *An optional dependency with a fallback that skips sending silently*: rejected. FR-028 requires the dialog to say so.

**Risk**: If the Mailer plugin is not bundled, email must be added as a declared dependency in `war` or `core/pom.xml`. This is a task, not a design change. Chat delivery is not affected.

---

## Decision 10: Chat webhook delivery

**Unknown**: How to post to Slack, Microsoft Teams, Mattermost and Google Chat, with redirects, proxy and a 30-second timeout (FR-029, FR-030, FR-034), and show the service's response unchanged (FR-030, SC-008).

**Decision**: `ShareLinkChatSender` uses `java.net.http.HttpClient` with:
- `Redirect.NORMAL`, so redirects to a regional endpoint are followed to the final destination (spec edge case)
- a `ProxySelector` built from `Jenkins.getProxy()` (`hudson.ProxyConfiguration`), so the controller's outbound proxy is used (FR-034)
- a 30-second request timeout for each post (FR-034)

The response status and body are returned to the dialog exactly as received (FR-030, SC-008). A sample card is posted by "Send test". Payload formats are in contracts/delivery-payloads.md. Only `https` webhook URLs are accepted. Recent webhook URLs are kept per user (FR-031, Decision 12).

**Rationale**: `java.net.http` gives redirect and timeout control. Using the controller's proxy keeps outbound traffic consistent with the rest of the controller (FR-034). Returning the body unchanged is required by SC-008.

**Alternatives considered**:
- *Apache HttpClient*: not used by new core code in this area. The JDK client covers the need.
- *Plugin per chat service*: rejected. The spec names four services with a small fixed set of payloads, and each post is one HTTP request.

**Verify in tasks**: whether `ProxyConfiguration.createProxy` gives a `java.net.Proxy` that `ProxySelector` can use directly, and how core handles proxy credentials for `java.net.http`.

---

## Decision 11: Retry schedule and failure visibility

**Unknown**: How to retry at 1, 5 and 15 minutes after the first failure and keep state across restarts (FR-033, FR-053, spec edge case).

**Decision**: Each delivery attempt is a `DeliveryRecord` in the store (see data-model.md). A failed attempt sets `nextAttemptAt` to 1 minute, then 5 minutes, then 15 minutes after the **first** failure, and records the failure on the link. `ShareLinkDeliveryWork extends PeriodicWork` runs about every 30 seconds and sends any due attempt. After the third retry fails, the record is marked FAILED and stays visible in the build's link list. The link itself is unaffected (spec edge case).

**Rationale**: Storing next-attempt times in the same store means a restart does not lose or repeat deliveries. A periodic worker is the standard core pattern for this kind of work.

**Alternatives considered**:
- *An in-memory `Timer` task per delivery*: rejected. Pending retries would be lost on restart, which breaks FR-053.

---

## Decision 12: Recent webhook URLs per user

**Unknown**: How to store each sharer's five most recent webhook URLs, private to that user (FR-031, FR-054).

**Decision**: `ShareLinkRecentDestinations` is stored as a `UserProperty` on each user, so it lives in that user's data and is only read for that user. It keeps the last five distinct webhook URLs, most recent first, and is offered in a dropdown in the share dialog.

**Rationale**: A user property is private to the user by construction and follows the existing user data layout.

**Alternatives considered**:
- *A list in the global store*: rejected. Other users could read it, which FR-054 forbids.

---

## Decision 13: Run listener for "Send when finished"

**Unknown**: How to post or email exactly once when a build completes or is aborted (FR-032, spec Open question 1).

**Decision**: `ShareLinkListeners` (a `RunListener`) handles completion. A link created for a running build with "Send when finished" ticked has its delivery record in a WAITING state. The listener's finalisation hook moves it to PENDING, which the retry worker then sends. Aborted builds also finalise, so the same delivery happens (spec Open question 1). Each record is sent once: the state change is made under the store lock.

**Verify in tasks**: which `RunListener` hook fires for aborted builds (it should be the one called after the result is final), so an aborted build is not skipped.

---

## Decision 14: Usage statistics, audit events and counters

**Unknown**: How to meet FR-055 (logs and audit events), FR-056 (view and download counts) and FR-057 (opt-in usage statistics, no identifying data).

**Decision**:
- FR-055: `ShareLinkService` logs at INFO with the link ID, job, build, sharer and sections, and publishes a `ShareLinkEvent` through a `ShareLinkListener` extension point so audit extensions can subscribe.
- FR-056: per-link view and download counters are kept in the store. They are shown on the build's link list. Detailed log output is at FINE.
- FR-057: report through the existing opt-in usage statistics mechanism only. **Verify in tasks**: the extension point used for usage statistics in core. Send only the weekly link count, section mix, delivery type, and the share of links opened at least once. No user, job or controller identifiers.

---

## Decision 15: Testing approach

**Unknown**: Which tests prove the acceptance scenarios and the success criteria?

**Decision**:
- Pure logic goes in `core/src/test/java/jenkins/share/` as JUnit 5 tests: access decisions (ShareLinkAccessTest), lifetime and section policy (ShareLinkServiceTest), download reservations under concurrency (ShareLinkDownloadsTest, SC-005), the related-build walk with cycles (ShareLinkRelatedBuildsTest), store survival across restart (ShareLinkStoreTest), cache TTL (ShareLinkCacheTest), retry schedule (ShareLinkDeliveryServiceTest), and chat response handling (ShareLinkChatSenderTest, SC-008).
- Controller behaviour goes in `test/src/test/java/jenkins/share/` as integration tests with `JenkinsRule` and `WebClient`. They cover anonymous access and the section whitelist (SC-002, SC-003), revocation, expiry and switches (SC-004), holder re-run and the crumb exclusion scope (FR-023 to FR-027, FR-044), resumed downloads and limits (FR-019 to FR-022), delivery (FR-028 to FR-033), and admin and job-tab permissions (FR-036, FR-037).
- Performance (SC-007) is a manual benchmark step in quickstart.md, not a unit test, because it needs a running controller under load.

**Rationale**: It follows the existing split in core: unit tests in `core/src/test` and integration tests in `test/src/test`.

---

## Open points carried to implementation

| Point | Where it is decided | Owner |
|-------|---------------------|-------|
| Release number and default-on rule (Decision 1) | Implementation uses install state; PM confirms the release number | PM (user) |
| Anonymous Job/Read and Run/Share (Decision 5) | Anonymous cannot create links; spec Assumptions say PM must confirm | PM |
| Download counting wording (Decision 6) | FR-021 and the User Story 9 test win | PM to confirm the tension note |
| Mailer plugin availability (Decision 9) | Task in implementation | Implementer |
| Verify-in-tasks items above | Each is a small API check during implementation | Implementer |
