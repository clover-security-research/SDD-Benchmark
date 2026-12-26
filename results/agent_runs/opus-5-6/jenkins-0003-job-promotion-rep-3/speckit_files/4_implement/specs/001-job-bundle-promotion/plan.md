# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Teams can move jobs and folders between controllers as one bundle, with secrets, through a preview of the exact changes. Bundles arrive by upload, from a linked controller, or from a browser handoff. All three use the same path:

```text
upload ─┐
link   ─┼─▶ validate ─▶ stage ─▶ preview ─┬─▶ apply (all or nothing) ─▶ history
handoff─┘                                 └─▶ request ─▶ approve ─▶ apply
                                              (protected folders)
```

The feature is a new package in `core`, `jenkins.promotion`, built on existing item, secret, identity and queue APIs. Reasoning is in [research.md](research.md).

### Decisions to review first

| Decision | Why | Research |
|---|---|---|
| Code goes in core, not a plugin | This repository has no plugin modules, and the identity API is restricted to core | R1 |
| Protection and links are stored beside `config.xml`, not in it | No bundle or `config.xml` update can alter them | R2 |
| **Promote to…** passes the bundle between browser windows instead of a cross-site form POST | Jenkins' `SameSite=Lax` cookies would drop the user's session. It also removes the need for a user-facing forgery exemption | R15 |
| "Secret changed or unchanged" is hidden from users without Item/Configure on the target item | It would otherwise let them test guesses at a secret. Narrows FR-017 | R8 |
| Direct connections to sources use a small purpose-built HTTP client | The JDK client cannot guarantee which address it contacts | R14 |

## Technical Context

**Language/Version**: Java 21 (CI also runs 25); JavaScript and SCSS built with webpack

**Primary Dependencies**: Existing only: Stapler, Jelly, XStream, Spring Security, json-lib, args4j, commons-fileupload2, JDK cryptography. No new runtime dependency. Folders, Credentials and Instance Identity plugins are optional at run time

**Storage**: Files under `$JENKINS_HOME`, using `XmlFile` and `AtomicFileWriter`. See [data-model.md](data-model.md)

**Testing**: JUnit 5, Hamcrest and Mockito in `core`; `JenkinsRule` and `RealJenkinsExtension` in `test`; Vitest for JavaScript

**Target Platform**: Jenkins controller on Linux and Windows

**Project Type**: Server-rendered web application with HTTP API and CLI, in a Maven multi-module build

**Performance Goals**: A 312-job folder exports, previews and applies in one operation. A 2,100-job export leaves the controller responsive. Median promotion under 2 minutes, including the user's own steps

**Constraints**: Memory does not grow with bundle size. Every apply is all-or-nothing, including after a crash. Secrets are never readable outside memory. Must work in FIPS mode

**Scale/Scope**: 200 MB bundles, 1 GB expanded, 5,000 items (all configurable). 58 functional requirements, 5 user stories, 5 CLI commands

No clarifications remain open.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's own rules are used instead.

| Gate | Before research | After design |
|---|---|---|
| Compatible API: nothing removed or changed; new API marked `@since TODO` and `Beta` or `NoExternalUse` | Pass | Pass: one restricted method added to `Secret` |
| No new core runtime dependency | Pass | Pass: diff and HTTP client are small internal classes |
| State changes use `@RequirePOST` and a permission check | Pass | Pass: see [http-api.md](contracts/http-api.md) |
| Text in `Messages.properties` or Jelly properties; no inline scripts | Pass | Pass |
| Checkstyle, Spotless, SpotBugs, ESLint, Prettier and Stylelint clean | Pass | Checked during implementation |
| Tests accompany each change | Pass | Pass: see Testing |

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md
│   ├── http-api.md
│   ├── controller-exchange.md
│   └── cli-and-extensions.md
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/util/Secret.java                  # add fromPlainText (restricted)
├── hudson/cli/                              # five commands
└── jenkins/promotion/
    ├── PromotionConfiguration.java          # limits and allowed hosts
    ├── PromotionListener.java               # Beta extension point
    ├── PromotionContext.java                # Beta: isApplying()
    ├── PromotionStatistics.java, PromotionCleanup.java
    ├── bundle/                              # format, reader, writer, encryption, secrets, XML, content filter
    ├── export/                              # item selection and permissions
    ├── preview/                             # builder, rows, digest, reference checks, per-viewer masking
    ├── apply/                               # transaction, journal, recovery, queue guard, rollback monitor
    ├── link/                                # source links, transport, address rules, exchange endpoint,
    │                                        # trusted controllers, single-use values, pull audit
    ├── request/                             # protection, requests, approval
    ├── history/
    ├── diff/
    └── ui/                                  # item, folder, root and management actions
core/src/main/resources/
├── jenkins/promotion/                       # Messages.properties, Jelly views, help
└── hudson/cli/Messages.properties
core/src/test/java/jenkins/promotion/        # unit tests
test/src/test/java/jenkins/promotion/        # integration tests
test/src/test/java/hudson/cli/               # command tests
test/pom.xml                                 # script-security as a test dependency
src/main/js/pages/promotion/                 # preview, source browser, handoff
src/main/scss/pages/_promotion.scss          # plus _index.scss
src/test/js/                                 # handoff messages
webpack.config.js                            # new entries
docs/
├── job-promotion.adoc
├── job-bundle-format.adoc
└── migrating-from-job-import.adoc
```

**Structure Decision**: The feature stays in the existing `core`, `test`, frontend and `docs` layout. Sub-packages follow the flow above. `bundle`, `diff` and `link`'s transport do not depend on the UI, so they can be unit tested alone.

## Design

### Shared rules

These hold for every entry point and are enforced in the service classes, not in the UI, HTTP or CLI code.

1. **One import path.** All origins end in `PreviewBuilder` and `PromotionTransaction`. No caller can skip validation.
2. **Two permission checks.** Once for the preview, again under the import lock. Core's own checks run as well, because changes are made as the acting user.
3. **Digest required.** Applying or approving names the exact preview seen.
4. **Protection decided last.** It is checked again under the lock, so protection enabled after a preview still applies.
5. **Views are reduced per viewer.** Stored previews are complete. `PreviewView` decides what each person may see.

### Integration with core

| Need | Existing API |
|---|---|
| Side-panel entries and URLs | `TransientActionFactory<AbstractItem>`, plus a `RootAction` for the controller root |
| Controller-to-controller endpoint | `UnprotectedRootAction` with a `CrumbExclusion` for its two paths only |
| Administration page | `ManagementLink`, `GlobalConfiguration` with `@Symbol` for JCasC |
| Create and update | `ModifiableTopLevelItemGroup.createProjectFromXML`, `AbstractItem.updateByXml` |
| Crash recovery before jobs load | `@Initializer(before = SYSTEM_CONFIG_ADAPTED)` |
| Holding builds during an apply | `QueueTaskDispatcher.canRun` |
| Exposures following renames | `ItemListener` |
| Expiry and cleanup | `AsyncPeriodicWork`, hourly |

Actions with nothing to offer the current user return no icon, so they do not appear. Each address still checks permissions itself.

### Delivery order

Each step can be tested and merged alone. Steps 1–3 complete Story 1.

| Step | Content | Requirements |
|---|---|---|
| 1. Bundles | Format, encryption, secrets, export, `export-bundle`, `bundle-inspect` | FR-001–010 |
| 2. Preview | Validation, staging, preview, diff, masking | FR-011–019, 021, 023, 024, 053, 054 |
| 3. Apply | Transaction, recovery, history storage, `import-bundle` | FR-013, 014, 020, 022, 025, 051 |
| 4. Links | Transport, exchange, trusted controllers, browsing, pull | FR-026–038 |
| 5. Protection | Requests, approval, refresh, expiry, commands | FR-042–050 |
| 6. Handoff | Promote to… and receiving page | FR-039–041 |
| 7. History page, counters, documentation | | FR-052, 055, 058 |

FR-056 and FR-057 (events, visibility) are part of every step. **Protection must ship in the same release as steps 3 and 4.** During development the feature stayed behind a system property, `jenkins.promotion.enabled`. All steps and release gates have passed, so the property is gone and the feature is on.

### Testing

| Level | Focus |
|---|---|
| Unit (`core`) | Bundle round trip and every refusal reason, secret tampering and relocation, XML 1.1, address rules including embedded IPv6 forms, HTTP parsing limits, protocol checks, digests, diff |
| Integration (`test`) | Permission matrix across UI, HTTP and CLI (SC-006); forged submissions (SC-008); failure injected at each apply step, and process kill with `RealJenkinsExtension` (SC-009); approval races (SC-007); folder credentials; script approval |
| Two controllers (`test`) | Link, pull, replay, revocation, identity change, handoff |
| JavaScript | Handoff messages: wrong origin, wrong window, repeated bundle |

[quickstart.md](quickstart.md) lists the end-to-end scenarios and release gates.

## Risks

| Risk | Response |
|---|---|
| Script Security may approve scripts when an administrator imports them (FR-014) | Release gate 1; `PromotionContext.isApplying()` gives the plugin a way to decline |
| Plugins act on item events before commit | Rollback sends matching events. Effects outside Jenkins cannot be undone; documented |
| Secrets held in plugin-specific formats | Omitted and reported, never sent in unusable form. Does not count against SC-002, which covers transportable secrets |
| The HTTP client mishandles unusual servers | Small fixed feature set, strict limits, unit tests, clear failure diagnosis |
| Administrators must allow-list sources reached through a proxy | Explained in the diagnosis message and documentation |
| Sign-on pages break the handoff window link | Receiving page offers the ordinary upload form |
| Product has not confirmed the spec's PRD changes | Listed in the spec. Most are isolated to one class; exposure scope and exact approval are not, so confirm those before steps 4 and 5 |

## Complexity Tracking

No constitution violations. Two choices add code that a reviewer may question:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Purpose-built HTTP client | FR-029 judges the address actually contacted | Checking DNS first and then using the JDK client can be defeated by changing the DNS answer |
| Journalled transaction | FR-022 covers a controller stop during apply | Undoing changes in memory is lost when the process ends |
