# Implementation Plan: Job Bundle Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Add a Jenkins core promotion subsystem for exporting jobs and nested item groups, previewing portable or linked imports, applying them safely, and tracking protected-folder requests and history. A shared service layer will serve Stapler UI/HTTP operations and server-side CLI commands. It will use Jenkins item and ACL APIs, a versioned bundle format with separately encrypted secret payloads, destination-native item creation and in-place XML updates, persisted request/history records, and extension contracts for folder implementations. Existing destination items are updated in place so build records, next build number, and workspace remain destination-owned.

## Technical Context

**Language/Version**: Java 21 (Jenkins core Java baseline in this checkout); JavaScript/Jelly only for the existing web UI conventions.

**Primary Dependencies**: Jenkins core extension, item, ACL, Stapler, CLI, XStream2, and `hudson.util.Secret` APIs; Java cryptography APIs; existing `ProxyConfiguration` HTTP client. No new runtime dependency is planned.

**Storage**: Item configuration remains in each item's existing `config.xml`. Instance settings and link metadata use Jenkins `GlobalConfiguration`/JENKINS_HOME persistence. Request snapshots remain encrypted in a bounded staging area under JENKINS_HOME until apply or retention expiry. Promotion history is stored as per-item feature data or an item action/property using a stable item identity and rename/delete lifecycle listeners.

**Testing**: Existing Maven multi-module build and Jenkins test harness (`JenkinsRule`); core Java tests, Stapler endpoint tests, CLI command tests, and module integration tests. This plan does not execute tests.

**Target Platform**: Jenkins controller JVM on supported platforms, including controllers behind configured HTTP proxies and under non-root context paths.

**Project Type**: Jenkins core server feature with browser UI, HTTP API, and server-side CLI operations.

**Performance Goals**: A typical single-job linked promotion should meet the spec's two-minute completion target. Enforce the configurable 200 MB default bundle limit before staging and while streaming; keep preview responsive by bounding decompression, item count, diff size, remote response time, and concurrent apply work.

**Constraints**: Never change destination items before preview/apply validation; preserve existing item's runtime data; enforce permissions on every item and request operation; never include managed credential values; encrypt transferred `Secret` values and re-encode them with destination-local Jenkins secret handling; retain no plaintext passphrase; roll back all changed item configurations on apply failure; do not follow untrusted remote redirects; support context paths and configured proxy behavior; do not depend on a concrete folder plugin class.

**Scale/Scope**: Job and folder/item-group trees within the configured bundle limit; instance-wide trust, request, retention, and metrics settings; one-way promotions with no continuous synchronization.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template: its principles, constraints, workflow rules, and governance fields are placeholders rather than ratified requirements. There are no operative constitution gates to fail. The design follows the repository's existing Java core, Jenkins extension points, item lifecycle, Stapler, CLI, and Maven test conventions.

**Pre-research gate**: PASS — no ratified constitutional requirement conflicts with the feature; security and data-integrity constraints are captured above.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── promotion-api.yaml
    └── promotion-cli.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── bundle/                 # Manifest, archive codec, validation, secret envelope
├── model/                  # Link, preview, request, history, and settings models
├── security/               # Secret codecs, peer authentication, permission checks
├── service/                # Export, preview, apply, rollback, approval, and history
├── transport/              # Outbound client and source-controller protocol
├── web/                    # Stapler actions and HTTP contract implementation
└── cli/                    # CLICommand implementations backed by shared services

core/src/main/resources/jenkins/promotion/  # Jelly views and messages
core/src/test/java/jenkins/promotion/       # Unit, JenkinsRule, web, and CLI tests
core/src/test/resources/jenkins/promotion/  # Bundle fixtures and test configurations
```

**Structure Decision**: Implement server behavior in Jenkins core under `jenkins.promotion`, keeping UI, HTTP, and CLI as thin adapters over one service API. The service operates on generic `Item`/`ItemGroup` capabilities and uses item-group creation APIs and `AbstractItem.updateByXml` for lifecycle-safe writes. Core defines a promotion-container capability contract for nested groups that need folder-scoped link/protection settings; concrete folder plugins implement that contract without adding a core dependency on a plugin class. Per-instance configuration follows `GlobalConfiguration`; per-item history follows existing item actions/properties and lifecycle listeners. Do not put the feature in `cli/`: that module contains the CLI client protocol, while command implementations are server extensions in core.

## Implementation Design

1. **Bundle/export boundary**: Walk `ItemGroup` children with source read checks; emit a versioned ZIP containing a manifest, relative-path item configs, and an encrypted secret payload. Record source/export identity, time, item type/path, and plugin versions. Reject unsafe archive paths, duplicate paths, unsupported item types, oversized compressed or expanded payloads, and malformed manifests before import.
2. **Secret handling**: Use a registry/converter for Jenkins `Secret` values. Keep credential-store values out of bundles and include only credential IDs referenced by item configuration. For file bundles, encrypt secret values using a passphrase-derived key and authenticated encryption (versioned KDF/cipher parameters, random salt and nonce). For a linked transfer, use the authenticated, explicitly accepted controller link; in both cases construct destination `Secret` values and persist them through Jenkins' normal configuration serialization. Keep only masked placeholders in the human-readable manifest and preview.
3. **Linked source trust**: Establish a mutually accepted controller relationship that displays both controller identities and is stored securely. The source administrator scopes the link to permitted source roots; the destination retrieves only fixed promotion protocol endpoints over normal TLS validation and its configured proxy. Reject URL credentials, unsupported schemes, untrusted identities, redirects, oversized responses, and stale/revoked links. Show actionable identity, context-path, authentication, and reachability diagnostics.
4. **Preview/apply**: Normalize all source records into staged item configurations; compare them with destination items and calculate create/update/unchanged results, redacted diffs, missing plugin/credential findings, and unmatched labels. Bind a preview to a content digest, selected item list, destination and expiry. Recheck `Item.CREATE`/`Item.CONFIGURE` and relevant read permissions immediately before apply. For updates use the existing object's XML update mechanism; for creates use the destination group API. Never copy source item directories.
5. **All-or-restore apply**: Preflight every item and retain protected before-state for changed destination configs. Acquire per-destination locks in stable path order, revalidate the preview digest and permissions, then apply the change set. On failure restore updated item configurations and remove newly created items; preserve all destination-only items. Do not report success or write history until all configuration mutations finish. Isolate extension callbacks and surface any rollback failure as a failed transaction requiring operator attention.
6. **Protected requests**: Resolve protection at the destination and all ancestors through the promotion-container contract. Requests hold the review digest, source/item selection, encrypted bundle snapshot or linked-source reference, requester, approver, and expiry. Approval requires a different user with permission to configure the protected container. For linked requests, retrieve latest content for the approved item list and compare the list digest before applying; if the list changed, clear approval and require renewed review. Make state transitions synchronized/atomic and expire OPEN requests after the configured duration.
7. **History, audit, metrics, and settings**: Append a history record for every item created/updated, including requester, source, manifest digest, reviewed change result, and optional approver. Expose records only to users with item read access. Emit an audit extension event after commit and counters/durations specified by FR-021. Persist limits (200 MB, 24 hours, seven days by default) as administrator settings and schedule staging cleanup.
8. **Adapters**: Implement permission-checked, POST-protected Stapler operations for browser/API clients; use the Jenkins crumb and API-token behavior. Implement server-side `CLICommand`s for export/import/inspect/request listing/approval, delegating to the same service methods and permission checks. Keep UI actions available on supported item groups through the core promotion-container capability; no separate permission bypass for automation.

## Constitution Re-check (Post-design)

**Gate**: PASS — no operative constitution principles exist in the template. The design preserves Jenkins' established item lifecycle and extension architecture, and explicitly guards secret transfer, destination authorization, linked-controller trust, staging retention, and rollback. No unjustified structural violation was identified. The required folder capability adapter is a plugin integration dependency because Jenkins core does not ship concrete folder implementations.

## Complexity Tracking

No constitution violation requires an exception. The additional bundle, trust, transaction, and approval components are required by the feature's independent scenarios and are shared by UI, API, and CLI adapters.
