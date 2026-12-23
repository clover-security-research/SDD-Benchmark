# Implementation Plan: Job Bundles and Controller Promotion

**Branch**: `001-job-promotion-bundles` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-promotion-bundles/spec.md`

## Summary

Add a Jenkins core promotion service that exports and imports bounded, versioned job/folder bundles; produces a redacted preview; applies changes atomically with rollback; supports trusted controller pulls and passphrase-protected files; and records protected-folder requests and item-level history. Keep the implementation inside Jenkins’ existing Java/Maven modules. Use `AbstractItem.updateByXml` for same-type updates so the item instance, build history, next build number, and workspace remain in place. Create a coordinator around Jenkins item APIs for staged validation, snapshots, ordered apply, and reverse rollback.

## Technical Context

**Language/Version**: Java, using the Java baseline and compiler settings managed by this repository’s Maven parent; do not raise the baseline for this feature.

**Primary Dependencies**: Jenkins core item, permission, Stapler, extension, CLI, XStream, and secret APIs; Java ZIP and cryptography APIs. No new runtime dependency is planned.

**Storage**: Jenkins item configuration remains in its existing `config.xml`; global trust, request, and staging metadata lives below `JENKINS_HOME`; item-scoped link/protection settings and promotion history use a promotion sidecar in the item root directory, with a folder-support extension point for item groups with custom storage.

**Testing**: Existing JUnit 5 tests in `core/src/test/java`; Jenkins Test Harness / `JenkinsRule` integration tests in `test/src/test/java`; CLI command tests follow existing `hudson.cli` conventions.

**Target Platform**: Jenkins controller JVM on supported operating systems; source and destination controllers communicate over HTTPS.

**Project Type**: Jenkins core server feature spanning core services, built-in UI, HTTP endpoints, and CLI commands.

**Performance Goals**: Support the specified default 200 MB bundle cap without buffering the whole archive in memory; stream upload, validation, and export through bounded temporary staging. Preview and apply time are measured for the requested counters; the spec sets no latency threshold beyond the two-minute user workflow success criterion.

**Constraints**: Enforce the configured size limit before item mutation; default staging retention is 24 hours and request expiry is seven days. Secret text must not enter previews, history, logs, or clear bundle payloads. Preserve existing authorization boundaries, controller context paths, and plugin-provided item types. Apply must leave no partial item configuration changes after a recoverable failure.

**Scale/Scope**: One bundle operation may contain multiple jobs and folders up to 200 MB by default. This is a core feature; global Jenkins configuration, agents, clouds, credentials themselves, build records, artifacts, and workspaces are excluded.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only template placeholders and no ratified principles or gates. The feature specification also records this. No constitution-specific violation can be identified; proceed using established Jenkins core conventions and the security/compatibility constraints below.

**Pre-research gate**: PASS — no ratified constitution gate is available to fail. The planned approach uses existing core APIs and introduces no runtime dependency.

**Post-design gate**: PASS — the design keeps bundle behavior in core, delegates folder-specific persistence through an extension point, and adds no project/module boundary beyond existing `core`, `war`, `cli` conventions. Multi-item rollback is required by the specification and is justified by the absence of a Jenkins multi-item transaction API.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-promotion-bundles/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── promotion-api.md
└── tasks.md                 # Created by the separate Spec Kit tasks step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/model/promotion/       # Bundle, preview, request, store, crypto, import coordinator
core/src/main/java/jenkins/model/promotion/api/   # Stapler root action and HTTP request/response DTOs
core/src/main/java/hudson/cli/                    # Bundle and promotion request CLICommand implementations
core/src/main/resources/jenkins/model/promotion/  # Jelly pages/forms for source links, preview, requests, history
core/src/test/java/jenkins/model/promotion/       # Codec, diff, access, and transaction unit tests
test/src/test/java/jenkins/model/promotion/       # JenkinsRule workflows and folder-plugin integration tests
```

**Structure Decision**: Put orchestration and persisted model types in a new `jenkins.model.promotion` core package. Register HTTP behavior as a core `RootAction` at `/promotion`; use Stapler-bound DTOs rather than creating a separate web service. Add CLI commands beside existing `hudson.cli` commands, while leaving the `cli/` module as the client transport. Put core-rendered pages in core resources. Exercise folder interoperability in the `test` module, which already has the CloudBees Folder plugin as a test dependency; core production code must depend only on generic `ItemGroup`/`AbstractItem` capabilities or a new extension point.

## Design Decisions

- Treat a preview as an immutable, expiring staged record containing destination/source identity, selected item list, configuration fingerprints, masked diff, warnings, and requested target. Recheck permissions, trust, target fingerprints, and the approved item list at apply time; stale previews require refresh.
- Use a versioned ZIP bundle with a readable JSON manifest and one XML configuration entry per relative item path. Stream entries through bounded buffers; count actual compressed and expanded bytes, reject duplicate/unsafe names and unreasonable entry counts, and map accepted entries to generated staging paths rather than extracting archive-controlled paths. Reject unsupported schema versions, malformed XML, and invalid authentication before mutation.
- Encrypt portable secret fields with AES-GCM using a random bundle content key, unique 12-byte nonces, 128-bit tags, and authenticated data bound to the bundle ID, item path, and field path. For file bundles, wrap the content key with a PBKDF2-HMAC-SHA-256 key derived from the supplied passphrase using a random salt of at least 128 bits and a bounded, versioned work factor. For linked transfer, wrap the content key with RSA-OAEP-SHA-256 to the verified destination controller identity. Unwrap secrets only in memory on the destination and let Jenkins serialize them with its own local key. Provide an extension point for plugin-specific secret fields; the core handler covers `hudson.util.Secret`.
- Resolve configuration comparisons from normalized XML and secret-aware field handling. Show each changed field with secret values replaced by a constant mask. Missing plugins, credential IDs, and unmatched labels are warnings; item type/path conflicts block that item until resolved.
- Validate all selected items before commit. Under a promotion coordinator lock, snapshot existing item config XML and target existence, apply parent-first, update same-type items through `AbstractItem.updateByXml`, create new items through `ItemGroup`/`ItemGroupMixIn`, and roll back in reverse order on failure. Keep snapshots limited to config; Jenkins already keeps build records and workspace outside `config.xml`.
- Record a promotion history entry only after the full apply commits. If rollback itself fails, preserve a redacted recovery journal and report the affected paths; never write secret values to diagnostics.
- Store global trusted-controller identities, request/staging metadata, limits, and counters in a core global configuration and promotion data directory. Store folder-scoped links/protection and item history beside the owning item’s config through a `PromotionFolderSupport` extension; supply an adapter for standard `AbstractItem`-backed `ItemGroup` implementations.
- Keep current-user checks on destination operations: `EXTENDED_READ` permits redacted export, while extraction/transfer of portable secret values requires `Item.CONFIGURE`, matching Jenkins’ existing `AbstractItem.writeConfigDotXml` redaction boundary. Creation checks `Item.CREATE` on each target parent; updates check `Item.CONFIGURE` on each existing target. Source identity trust never substitutes for destination permissions.
- Use Jenkins instance identity certificates for controller authentication and a timestamp plus one-time nonce for signed pull requests. Sign canonical request data with the sender’s instance identity, require the explicitly trusted fingerprint, validate the signature and context path, and reject requests older than five minutes or replayed nonces.
- Expose counters through a core `PromotionStatistics` endpoint and applied-change events through a `PromotionAuditListener` extension point, allowing installed auditing integrations to subscribe without coupling core to a particular audit plugin.

## Complexity Tracking

None. The constitution check identified no ratified principles or violations to justify. The transaction coordinator and folder support are feature requirements documented in the design decisions above.
