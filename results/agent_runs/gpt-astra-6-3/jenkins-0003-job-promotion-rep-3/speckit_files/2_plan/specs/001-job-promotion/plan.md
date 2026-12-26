# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch** `001-job-promotion` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Feature specification](spec.md)

## Summary

Build one controller-side promotion service for offline and linked selections. Separate intake, read-only comparison, review and reversible commit. Jelly, Stapler and CLI callers pass their authenticated identity through the same policy checks. Enable by default.

## Technical Context

- **Language and platform** Java 21 baseline, Maven reactor, Jenkins servlet controller, CI on JDK 21 and 25.
- **Dependencies** Stapler, Jelly, localized Messages, Jenkins ACL and extension APIs, JDK ZIP, secure XML streaming, JCA and Jenkins JSON support. No new runtime plugin dependency.
- **Storage** Item config.xml plus controller-local promotion records and encrypted staging. No external database.
- **Testing** JUnit unit tests and JenkinsRule integration, restart and two-controller tests. See [validation](quickstart.md).
- **Scale and goals** Stream 312 jobs plus folders with bounded buffers and disk staging. Median under two minutes separately for single jobs and team folders excluding approval wait. Defaults are 200 MB, 24 hours and seven days.

## Constitution Check

Before research, .specify/memory/constitution.md contains only template placeholders. No ratified gates apply. Use the specification's manual permission, deliberate consent, confidentiality and all-or-restore requirements as design checks.

After design, all entry points converge on the same authorization and commit boundary. The [contracts](contracts/interfaces.md) separate preview from consent and the [model](data-model.md) separates local policy from portable state. Recovery and disclosure tests are release gates. No design exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-promotion/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/{bundle,interfaces}.md
  quickstart.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/       service, adapters, stores, actions, CLI
core/src/main/java/hudson/model/           AbstractItem, ItemGroupMixIn, Items
core/src/main/resources/jenkins/promotion/ Jelly views, Messages.properties
core/src/test/java/jenkins/promotion/      codec, policy and state tests
test/src/test/java/jenkins/promotion/      controller and plugin integration
test/src/test/resources/jenkins/promotion/ fixtures
docs/promotion/                            AsciiDoc operator guides
```

Keep commands in core like existing server commands. Use TransientActionFactory for items, RootAction for controller routes and GlobalConfiguration for System settings. Render escaped, localized views with permission-filtered navigation.

## Implementation sequence

1. **Portability (FR-01–04)** Implement [bundle v1](contracts/bundle.md), streaming export, restricted inspection and provider adapters. Discover plugin versions from XML and installed owners. Exclude controller state. Test round trips across different local keys.
2. **Preview (FR-05–06)** Map roots below the selected destination. Check collisions against all local children internally without revealing hidden names. Compare portable fields only. Index plugins and node labels once per preview. Validate XML without running plugin constructors during preview. Block unsupported types, incompatible parents, unsafe fields and known unloadable configurations. Warn on missing or older dependencies, unavailable credential IDs and unmatched label expressions. Recheck loadability during commit.
3. **Commit (FR-07–08)** Coordinate promotions and ordinary saves, XML updates, creates, moves, renames and deletes with a shared mutation barrier. Acquire affected groups and items in stable full-name order before revalidation. Include policy revisions and absent children. Check Jenkins.checkGoodName, naming strategy, descriptor applicability, ACL.checkCreatePermission and parent permissions, including newly created parents before descendants. Keep caller authentication. Journal before touching live state. Apply parent-first through guarded XML creation and in-place update, preserving local policy and child collections. Defer triggers, events and dependency rebuilds until commit. Follow [recovery rules](data-model.md). Block providers unable to participate safely.
4. **Links (FR-09–13)** Add scoped enrollment and signed discovery and retrieval. Use the same codec and preview service for pulls. Browser handoff selects a verified link only.
5. **Review (FR-14–17)** Route every change through ancestor policy evaluation under the barrier. Persist protected batches before responding. Fetch linked content outside locks, then revalidate request revision, trust, membership, permissions and target snapshot inside. Never use cached content on retrieval failure.
6. **Delivery (FR-18–22)** Expose [interfaces](contracts/interfaces.md), committed history and an ExtensionPoint for audit consumers. Add settings, AsyncPeriodicWork cleanup, sanitized log recorders and admin metrics. Publish cross-controller, format and Job Import migration guides with worked examples, permissions and failure recovery. Cover mapping an existing manual import to preview, review and verified history without migrating credentials.

## Complexity Tracking

No constitution violations. [Research](research.md) explains why batch recovery requires shared core changes.
