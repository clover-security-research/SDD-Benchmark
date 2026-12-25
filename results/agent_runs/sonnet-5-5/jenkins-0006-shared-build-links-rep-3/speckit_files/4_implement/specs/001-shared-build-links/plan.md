# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

Add expiring, revocable, unguessable `/share/<id>/` links that let account-less holders see one build's Summary and
chosen sections (Console, Tests, Artifacts, Related builds, Run again). The link record is the only credential.
Implemented inside Jenkins core as a new package `jenkins.share` (model, persistence, root action, services), plus
a build-page action, a job property/folder-level switch, an admin `GlobalConfiguration`/management link, a CLI
command and REST endpoint. Security-critical decisions (see [research.md](research.md)): a state check (exists,
enabled, not revoked, not expired, sharing not off) runs on every request ahead of any cache; one allowlist-based
dispatcher serves only the link's own build and chain-verified related builds; downloads are counted by
cumulative distinct byte coverage under a per-link lock; webhooks go through an SSRF-safe sender that re-validates
every redirect after DNS resolution.

## Technical Context

**Language/Version**: Java 17 (Jenkins core baseline of this checkout, 2.591 line); Jelly views, JavaScript (ES modules, webpack) and SCSS for the dialog and holder page; Stapler for routing.

**Primary Dependencies**: Existing core facilities only: Stapler/Jelly, XStream (`XmlFile`), `hudson.util.Secret`, `ResourceDomainConfiguration`, `DirectoryBrowserSupport`, `CauseAction`/`ParametersAction`, `Queue`, `ItemListener`/`RunListener`, `CrumbExclusion`, `CLICommand`, `Telemetry`, `ProxyConfiguration`, `jenkins.security.csp`. Mail delivery via optional `Mailer` plugin through an optional `ExtensionPoint` bridge (no new hard dependency). No new third-party libraries.

**Storage**: One XML file per link under `$JENKINS_HOME/share-links/<ref>.xml` (`<ref>` is a non-secret hash of the id, never the id itself; secrets such as webhook URLs encrypted with `Secret`); global settings in `$JENKINS_HOME/jenkins.share.ShareLinks.xml` via `GlobalConfiguration`; per-user recent destinations as a `UserProperty`; per-job off switch as a `JobProperty` (folder switch via a folder-compatible `ItemGroup` property, see research R-9). In-memory index id-hash → link, rebuilt at startup.

**Testing**: JUnit 5 + `JenkinsRule` in `test/src/test/java/jenkins/share/` and `.../hudson/cli/`; plain unit tests in `core/src/test/java/jenkins/share/` for URL/range/limit/ SSRF logic; Vitest for the dialog JS (`src/test/js`). Test-first for the security-critical paths (state check, scope, download counting, SSRF).

**Target Platform**: Jenkins controller (Linux/Windows servlet container), modern browsers; holder page degrades without JS apart from auto-refresh and Copy.

**Project Type**: Single Maven multi-module project (core, test, war, cli); feature lives in `core`, with tests in `test`.

**Performance Goals**: SC-005: 40 links on one finished build, 10 holders polling JSON every 30 s, 95% of requests < 2 s, no build slowdown, < 64 MB p99 for link pages. Holder requests never take the build lock or load more than the shared run.

**Constraints**: State check first on every request; no cross-link cache sharing (cache key includes link ref + section set + settings version, or no cache); streaming for large console/artifacts (no buffering); range support; no link id or webhook URL in logs/audit/telemetry.

**Scale/Scope**: Thousands of links per controller; ~35 new classes, ~12 Jelly views, one JS module, ~30 message keys per localisable bundle, 8 user stories, 49 FRs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unmodified template (no ratified principles), so no formal gates exist. In their absence the plan applies the repository's own conventions as gates (from CONTRIBUTING.md and existing code):

| Gate | Status |
|------|--------|
| Follow existing structure (`jenkins.*` packages, `@Extension`, Jelly + `Messages.properties`, `@Restricted(NoExternalUse.class)` for internals) | Pass |
| Tests accompany changes (`JenkinsRule` tests, test-first for security paths) | Pass |
| No new hard plugin/library dependencies | Pass (Mailer optional) |
| Security review items: CSRF exemption minimal, CSP/resource-domain reuse, no secrets in logs | Pass (see research) |
| Complexity justified | Pass; see Complexity Tracking |

Post-design re-check (after Phase 1): still Pass. No gate violated.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   ├── rest-and-cli.md
│   └── extension-points.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/share/
├── ShareLinks.java                 # GlobalConfiguration: settings, store, index, state check entry point
├── ShareLink.java                  # persisted record (entity)
├── ShareSection.java               # enum of sections
├── ShareLinkStore.java             # XML persistence, lock striping, id-hash index
├── ShareLinkState.java             # enum: ACTIVE, GONE(reason)…; single place for FR-015/023
├── ShareRootAction.java            # UnprotectedRootAction "share": /share/<id>/…
├── ShareLinkView.java              # holder-facing request handler (summary, console, tests, JSON)
├── RelatedBuilds.java              # chain computation + membership check (FR-017–021)
├── ShareArtifactServer.java        # range serving + DownloadLedger
├── DownloadLedger.java             # cumulative byte-range coverage, per-link locking
├── RerunHandler.java               # Run again: param edit/validation, limits, CrumbExclusion
├── ShareLinkCause.java             # Cause "Started through shared link …"
├── ShareBuildAction.java           # build-page Share button, dialog, link list, create/extend/revoke
├── ShareJobAction.java             # "Shared links" job tab
├── ShareOffProperty.java           # per-job/folder "don't allow sharing"
├── ShareManagementLink.java        # Manage Jenkins → Shared Build Links
├── ShareLinkListener.java          # ExtensionPoint for audit plugins
├── ShareLifecycleListener.java     # ItemListener/RunListener: delete, rename/move, build-finished delivery
├── ShareTelemetry.java             # opt-in Telemetry
├── delivery/
│   ├── Delivery*.java              # record, scheduler (1/5/15 min retry), card formatters
│   ├── SafeWebhookSender.java      # HTTPS-only, SSRF checks per redirect, proxy, 30 s timeout
│   ├── DestinationPolicy.java
│   ├── RecentDestinations.java     # UserProperty (Secret-encrypted)
│   └── MailBridge.java             # optional Mailer
└── Messages.properties (+ locale files via translation flow)
core/src/main/resources/jenkins/share/   # Jelly: dialog, holder page, related, admin, job tab, build link list
core/src/main/java/hudson/cli/CreateShareLinkCommand.java
core/src/main/resources/hudson/cli/CreateShareLinkCommand/ (help)
core/src/main/resources/lib/… (only if a shared tag is needed)
src/main/js/share/                       # dialog + Copy + holder refresh (webpack entry)
src/main/scss/                           # holder page styles
test/src/test/java/jenkins/share/…       # JenkinsRule integration tests
core/src/test/java/jenkins/share/…       # unit tests (ledger, SSRF, id, expiry)
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java
src/test/js/share/…                      # Vitest
```

**Structure Decision**: Single feature package `jenkins.share` in `core`, mirroring how comparable features (`jenkins.security.ResourceDomain*`, `jenkins.telemetry`) are organised, with views under `core/src/main/resources/jenkins/share/`, CLI under `hudson.cli`, frontend in `src/main/js`, and integration tests in the `test` module. Delivery code is isolated in a subpackage so the SSRF-safe sender is unit-testable.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Dedicated per-request dispatcher rather than re-using `Run` UI via an impersonated system user | FR-013/014/016: holder must reach only allowlisted views | PRD §7.2's "serve with full permissions" exposes every address reachable via Stapler |
| Byte-coverage download ledger | FR-028/029: ranges must not evade the limit | Counting only last-byte responses is bypassable (spec Assumption) |
| Custom SSRF-safe HTTP sender | FR-040: redirects and DNS must be checked at each hop | Core `HttpClient` default follows redirects without per-hop checks |
