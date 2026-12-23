# Quickstart: Validate Shared Build Links

This guide is for a developer validating the implementation in a local Jenkins core checkout. Focused Java tests cover the model, registry, transfer validation, rerun records, holder response headers, and delivery-secret handling. Use the manual scenarios below for Jenkins-level behavior that needs a running controller. For record fields and lifecycle rules, see [data-model.md](data-model.md); for route and payload shapes, see [contracts/shared-build-links.md](contracts/shared-build-links.md).

## Prerequisites

- Use the JDK required by the repository's Jenkins parent POM and Node/Yarn versions configured by this checkout.
- Install Maven and the repository's pinned Yarn package manager; the Java suite requires the Jenkins core test dependencies and the browser test requires the lockfile dependencies.
- Build and run Jenkins from this checkout with an isolated `JENKINS_HOME` and a configured public root URL.
- Prepare two test jobs: one buildable parameterized job and one non-buildable/disabled job. Produce one finished build with a console log, test results, archived files, and upstream/downstream relationships; also run a build that remains in progress.
- Configure an email transport or local mail capture service for delivery checks. For webhook scenarios, use a controlled local test receiver permitted by the development test configuration.

## Build the core module

From the repository root:

```sh
mvn -pl core -am -DskipTests package
```

This checks that the feature compiles with Jenkins core and its dependent modules. It does not run the focused validation scenarios below.

## Focused Java validation

After the feature tests are added, run the targeted core tests:

```sh
mvn -pl core -Dtest=SharedBuildLinkTest,SharedBuildLinkRootActionTest,SharedBuildLinkManagerTest,SharedBuildLinkSectionsTest,SharedBuildLinkRerunTest,SharedBuildLinkManagementTest test
```

Expected: all targeted tests pass. The focused tests cover token hashing and lookup, transfer accounting across byte ranges, section and artifact-path validation, generic unavailable responses and cache/referrer headers, rerun-record transitions, and protected delivery destinations. The manual scenarios exercise controller persistence, permissions, delivery retries, and the full holder workflow.

Run the broader core suite before integration review:

```sh
mvn -pl core test
```

Expected: existing core tests continue to pass and new feature tests pass. If frontend interactions are changed, run `yarn test` from the repository root and confirm the share dialog's available/disabled sections and delivery result states.

## End-to-end scenarios

1. **Create and least-privilege access**: As a user with build read and share permission, create a link with Summary and Console only. Open it in a private browser with no Jenkins session. Verify summary and console render, while tests, artifact listing, related builds, rerun controls, controller navigation, and other build URLs do not appear. Request the JSON representation and compare its included data to the page.
2. **Expiry, revocation, and policy changes**: Set a short allowed expiry in a test fixture, then request the page before and after expiry. Revoke another link and request it again. Disable sharing globally, at the job, and through a folder policy provider; confirm the same unavailable response on the next request. Re-enable policy and confirm only still-active, unexpired links return.
3. **Running console**: Open a link with Console while its build is running. Confirm updates arrive every five seconds, stop after completion/abort, and finished content remains stable and masked/annotated as expected.
4. **Artifacts and resumable limits**: Create an Artifacts link capped at one download. Interrupt a ranged transfer and resume it to completion; verify one download is used. Attempt a second file download and confirm the exhausted message while other selected sections continue to work. Try traversal and absolute artifact paths and confirm rejection.
5. **Tests and related builds**: Share Tests and Related builds. Verify per-case result pages, current upstream/downstream relationships, and related-build navigation. Confirm related pages inherit Summary and selected Console/Tests only and never expose Artifacts or Re-run.
6. **Rerun**: On a buildable parameterized job, edit a string and choice value and queue a rerun. Verify other parameter types retain original values, the queue item records shared-link origin and creator snapshot, and progress is visible through the original share. Verify disabled and non-buildable jobs cannot be rerun.
7. **Delivery and durable retry**: Send email and each supported webhook format to controlled receivers; inspect test-send status/body. For a running build, request send-on-finish, complete and abort builds, and verify delivery attempts occur after the specified waits. Restart Jenkins during a pending retry and verify the durable schedule continues. Confirm delivery failure remains visible and does not invalidate the link.
8. **Management, lifecycle, and defaults**: Compare sharer, job-owner, and administrator link lists and revocation rights. Verify creator account removal does not affect access; job rename/move preserves association; build/job deletion removes links. Test fresh-install default enabled and upgraded-install default disabled, then save settings and restart to confirm configured values persist.

