# Implementation Plan: Job bundles and controller-to-controller promotion

**Feature** `001-job-bundle-promotion` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Implement one destination-side preview, review and apply service for offline bundles and verified controller pulls. The source exports only the configuration and embedded values its caller or scoped grant can transfer. The destination resolves relative paths, computes a masked diff and commits the complete selection in place. A protected descendant routes the entire selection through independent approval, including submissions from scripts.

## Technical Context

| Area | Choice |
|---|---|
| Platform | Jenkins 2.591-SNAPSHOT Maven reactor. Java 21 baseline with JDK 21/25 CI, Stapler actions, localized Jelly views, existing CLI transport and args4j commands. |
| Persistence | Controller-private files under JENKINS_HOME/promotion for policy, trust, staging, requests, journals and masked history. Use atomic replacement and restrictive permissions. Existing item roots remain authoritative for job configuration. |
| Dependencies | Core Item/ItemGroup, descriptors, XStream2/XmlFile, Secret, instance identity, ProxyConfiguration, JCA, streaming ZIP and JSON. Optional plugin adapters handle typed fields and visibility-sensitive lookups. |
| Verification | Unit tests in core, JenkinsRule and restart/two-controller integration in test, CLI and web tests through real entry points. Include Windows path and case rules. |
| Scale and defaults | Stream the 312-job nested folder fixture. Enforce the 200 MB default during ingestion and expansion. Default staging TTL 24 hours, request TTL seven days. Measure linked selection-to-completion separately from preview-to-apply. |
| Release | Permission-visible actions by default. Target 2 March 2027 freeze, 9 March weekly and June LTS. No transfer of builds, workspaces or controller-global state. |

## Constitution Check

Before research, .specify/memory/constitution.md contained only the unratified template, with no enforceable project gates. After design, the architecture uses the repository's reactor, item APIs and test harness. The design preserves the specification's authority boundaries, reviewed-upload identity and selection-wide recovery requirements. No constitutional exception is required.

## Project Structure

| Repository-relative location | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/model/promotion/ | Bundle codec, policy, trust, requests, history, mutation coordinator, extension contracts and Stapler actions |
| core/src/main/java/hudson/model/ and hudson/model's item group helpers | Integrate shared mutation fencing, detached validation, in-place load and delayed notification with ordinary item lifecycle |
| core/src/main/java/hudson/cli/ and cli/src/main/java/hudson/cli/ | Server commands and client-side confidential inputs/offline inspection |
| core/src/main/resources/jenkins/model/promotion/ | Localized side-panel, browse, preview, protected review, history and system configuration views |
| core/src/test/java/ and test/src/test/java/ | Codec, permission matrices, fault injection, restart and integration fixtures |
| docs/ | AsciiDoc guides “Promoting jobs between controllers”, “Bundle format reference” and “Migrating from Job Import plugin” |
| specs/001-job-bundle-promotion/ | [Research](research.md), [data model](data-model.md), [bundle contract](contracts/bundle.md), [interface contract](contracts/interfaces.md) and [validation guide](quickstart.md) |

## Design and integration sequence

1. **Offline transfer and preview (FR-001–007).** Walk readable selections using the caller's identity. Authorize each descendant before emitting its name. Stream portable XML, manifest and protected slots. Stage and validate incoming bytes before constructing detached candidates with installed descriptors. Compare normalized XML and typed secret values inside the controller, masking both sides before serialization. Ignore controller-local ciphertext randomness when deciding whether a value changed. Merge redacted fields on update, require authorized provisioning for unresolved required values on create. Summarize plugin version differences, credential resolution and unmatched label expressions. Previewing has no item side effects.
2. **Atomic item lifecycle (FR-007–008).** Introduce a controller-local mutation fence shared by normal saves, creates, moves, renames, deletes and promotion. Serialize commits initially. Under the fence check item identities, config digests, absence, parent naming/applicability, current ACLs and protection. Validate all rows before first write. Record durable before-images, including the row being loaded. Update existing objects in place and publish new parents before children. Keep target-only children and destination-local policy. Never rewrite unchanged rows. Gate affected config reads, builds and item discovery during commit so partial state cannot escape. Defer callbacks, indexing and graph rebuild until commit. On failure restore live state and files and remove transaction-owned creations child first. Recover unfinished journals before serving requests or scheduling builds. Require a transaction-safe adapter for types with irreversible load side effects, otherwise reject at preview.
3. **Durable independent review (FR-014–018).** Allow Create-authorized proposals, keeping target details subject to read permissions. Resolve every affected protected ancestor at submission and apply. Check descriptor-level Create on each creation parent and Configure on each updated item for the applying actor. Recheck requester proposal authority too. Preserve revision, identities and both masked snapshots. Show reviewers that linked approval covers the latest content at the reviewed paths. Use revision-checked transitions and the journal to couple item changes to final disposition.
4. **Controller links and browser handoff (FR-009–013).** Add folder source settings and a source-admin trust page. Verify identity through proxy-aware, bounded requests with explicit redirect handling, checking administrator network policy even after resolution. Display fingerprint and sanitized HTTP status/body excerpt (2 KB maximum). Recheck active binding, grant and audience for each tree or transfer request. Handoff lands at a target-authenticated preview and inherits the target's submission policy.
5. **Operations and rollout (FR-019–022).** Route UI, remote and CLI calls to the same actor-aware service. Add Overall/Administer settings and periodic expiry/recovery using Jenkins periodic work. Count successful exports, created/updated items, pulls and requests opened/approved/expired at durable state transitions. Record durations to report median preview-to-apply. Emit a post-commit masked audit extension event with a stable event ID and retry delivery. FINE logs carry correlation IDs, step and outcome. Document passphrase entry, independent inspection, linking, approvals, automation and migration boundaries.

## Acceptance evidence

Run the [validation guide](quickstart.md) against the implemented weekly. Require functional secrets on the first target build, next build #413 after updating #412, all 312 fixture jobs accounted for, zero residual changes after injected failure and distinct authorized reviewers for protected changes. Time representative linked promotions after setup and verify a median below two minutes. For SC-002 compare equal-duration rates for secrets/lost-after-copy tickets over the two quarters after the target LTS with 54/year baseline (target at most 10.8/year). Assign this follow-up to release triage since it cannot be measured at freeze.
