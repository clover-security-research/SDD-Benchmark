# Quickstart: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-24
**Purpose**: Validation guide that proves the feature works end to end. Behaviour is defined in [spec.md](spec.md) and [contracts/](contracts/); this guide does not repeat it.

## Prerequisites

- JDK 21 or 25 (CONTRIBUTING.md).
- Maven, with network access to the Jenkins repositories.
- Two local controllers for the cross-controller scenarios: `ci-dev` on port 8081 and `ci-prod` on port 8082, each with its own `JENKINS_HOME`.
- An administrator account on each controller, a developer account on `ci-dev`, and a release lead account on `ci-prod`.
- A test job on `ci-dev` with a password parameter, a build history (at least build #412 or a seeded equivalent), and a folder `payments/`.

## Build

From the repository root (CONTRIBUTING.md):

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn spotless:apply
```

Run the feature tests (module `test`). The selector was confirmed in the implement step (T001):

```bash
mvn -B -pl test -Dtest='jenkins.bundle.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

The `test` module needs the `jenkins-war` artifact in the local repository, so run the war build first (`mvn -B -am -pl war,bom -Pquick-build install`). Its test dependencies are downloaded from the Jenkins repository, so do not use `-o` for the first run.

Expected: all `jenkins.bundle` tests pass. Each User Story maps to one test class in `test/src/test/java/jenkins/bundle/` (plan.md, Project Structure).

## Scenario 1: Core promotion keeps history and secrets (User Story 1, SC-002, SC-003)

1. Start `ci-dev` and `ci-prod` with `mvn -pl war hpi:run` (or the packaged WAR) on the configured ports.
2. On `ci-prod`, add a source to folder `payments/`: name `dev`, address `http://localhost:8081/`. Expected: the fingerprint of `ci-dev` is shown (no error page, since `ci-dev` returns a Jenkins identity page).
3. Copy `ci-prod`'s fingerprint from the link page. On `ci-dev`, open `/promotion/trust` as administrator, and accept `ci-prod` with the full-read confirmation.
4. On `ci-prod`, open `payments/`, choose "Promote from dev", pick the job.
5. Expected preview: one row, "update". Masked secret value shown. Build number and history unchanged on the page.
6. Before pressing Apply, confirm on `ci-prod` that `config.xml` and build directory listing are unchanged. (Spec Story 1, scenario 3.)
7. Press Apply. Expected: `config.xml` now matches `ci-dev`'s configuration, build #412 is still listed, `nextBuildNumber` is unchanged.
8. Trigger a build on `ci-prod` with the password parameter left blank for the secret. Expected: the build uses the stored secret, and no prompt asks for the secret (SC-003).
9. Grep the `ci-prod` log, the promotion history page, and the page URLs for the secret's plaintext. Expected: no match (SC-006).

## Scenario 2: Protected folder needs a second approver (User Story 2, SC-005)

1. On `ci-prod`, mark `release/` as protected as an administrator.
2. As the developer (user A), request a promotion into `release/` from `dev`. Expected: no item changes, and an open request appears with the preview.
3. As user A, try to approve the request. Expected: refused with 403 (contracts/controller-endpoints.md).
4. As a different user B with configure rights on `release/`, approve the request. Expected: request applies, history entry records A as requester and B as approver.
5. Change the job on `ci-dev`, then apply an approved request from before the change. Expected: the request returns to open with the new preview, and nothing lands until a second approval.
6. Let a request sit for the expiry period (shorten it with the administrator setting for the test). Expected: it moves to expired and cannot be approved.

## Scenario 3: Manual export and sandbox import with a passphrase (User Story 3)

1. On `ci-dev`, export the job with passphrase `correct horse battery` (typed in the form, not in the URL).
2. Inspect the downloaded ZIP with `unzip -l` and `unzip -p bundle.zip manifest.json`. Expected: manifest and item XML present. `secrets.enc` cannot be read as text.
3. On `ci-prod`, import into `sandbox/` with the wrong passphrase. Expected: "passphrase or bundle is invalid", no preview, no item created.
4. Import again with the correct passphrase. Expected: preview lists the job as "create" with secrets masked. Apply. Expected: job exists and its secrets work.

## Scenario 4: Handoff from dev to prod shows a preview only (User Story 4)

1. On `ci-dev`, open the job and choose "Promote to…" `ci-prod` (linked and trusted).
2. Expected: the browser lands on `ci-prod`'s preview page, showing the job as an item, and nothing has changed on `ci-prod` (check `config.xml` on disk).
3. Sign out of `ci-prod`, reload the handoff page. Expected: the page asks for sign-in before Apply is offered.
4. Sign in as the release lead and Apply. Expected: the apply requires the normal crumb-protected form and lands the change.
5. Submit a forged cross-site POST to the apply endpoint with no crumb. Expected: refused. Only the handoff preview endpoint is crumb-exempt (FR-022).

## Scenario 5: Large folder and unattended script (User Story 5, SC-004)

1. Create a folder `migrate/` with nested folder `nested/` and 312 jobs on `ci-dev`.
2. Export `migrate/` (the bundle must stay under 200 MB). Record time.
3. Preview on `ci-prod` under `sandbox/`. Expected: preview in under 10 minutes; every item present with its relative path (SC-004).
4. Apply via the unattended script endpoint with a service user that has create rights on `sandbox/`. Expected: applied in one call, history records the service user.
5. Attempt the same call against a protected folder. Expected: 403, pointing to the request flow.

## Scenario 6: Failure during apply rolls back (FR-013)

1. Prepare a bundle with 5 jobs where the fifth has a deliberately invalid configuration XML.
2. Apply. Expected: the import reports "failed", and jobs 1 to 4 are restored to their prior state (or absent if created). `builds/` directories are untouched.

## Scenario 7: Changed source identity (spec edge case)

1. Rebuild or reset `ci-dev`'s identity key.
2. From `ci-prod`, pull an item. Expected: refused, and the target reports that the link must be checked. The stored trust is not replaced.
3. Re-add the source and have the administrator accept the new fingerprint. Expected: pulls work again.

## Scenario 8: Stale and unsigned pulls are refused (FR-019)

1. Send a pull to `ci-dev` with a timestamp 6 minutes old (signed correctly). Expected: 408.
2. Send an unsigned pull. Expected: 401.
3. Send a pull signed with a key that is not a trusted controller. Expected: 403.

## Scenario 9: Audit and no plaintext in logs (SC-006)

1. Run Scenarios 1 to 4 with debug logging enabled for `jenkins.bundle`.
2. Search the logs, history pages, preview HTML, and request URLs for the test secret value. Expected: no match.
3. Confirm the audit listener recorded one event per completed import (FR-030).

## Cleanup

- Stop both controllers.
- Delete `$JENKINS_HOME/bundles/staging/` and `$JENKINS_HOME/promotion/` for test homes.

## Status of the scenarios (T082)

Run on: the implement step, one Jenkins test controller per JVM (`JenkinsRule` allows one per JVM). Two real controllers were not started. Each scenario is covered by the tests below. The HTTP parts run against the same controller acting as source and target.

| Scenario | Covered by | Result |
|----------|-----------|--------|
| 1 Core promotion, history and secrets | `LinkAndPullTest.theTargetsSecretsComeAcrossWithoutRetyping`, `BundleApplyRollbackTest` | Pass |
| 2 Protected folder needs a second approver | `PromotionRequestTest` | Pass |
| 3 Manual export and sandbox import | `BundleExportTest`, `BundleImportPreviewTest` | Pass |
| 4 Handoff shows a preview only | `HandoffCrumbExclusionTest` (crumb exemption only) | Partial: the signed handoff round trip (form, POST, preview) has no automated test |
| 5 Large folder and unattended script | `BundleFolderScaleTest`, `UnattendedApplyTest` | Pass |
| 6 Failure during apply rolls back | `BundleApplyRollbackTest.failureOnTheFifthItemRestoresTheFirstFourAndRemovesCreatedItems` | Pass |
| 7 Changed source identity | `LinkAndPullTest.changedIdentityStopsTheLinkAndKeepsTheStoredTrust` | Pass |
| 8 Stale and unsigned pulls refused | `LinkAndPullTest.pullEnforcementUnsignedUntrustedStaleAndReplayed` | Pass |
| 9 Audit and no plaintext in logs | `BundleSecurityTest.fineDiagnosticsNeverContainASecretValue` | Pass |

Manual two-controller run: not done. It needs two running controllers with separate `JENKINS_HOME` directories and a network path between them.

