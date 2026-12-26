# Quickstart: Validating Job Promotion

## Prerequisites

- JDK 21 or 25 and Maven 3.9.6 or later (see `CONTRIBUTING.md`)
- For manual checks, the Folders, Credentials, Instance Identity and Matrix Authorization plugins on both controllers

## Build and test

```sh
# Build the war and install the modules
mvn -am -pl war,bom -Pquick-build -Dmaven.test.skip=false -DskipTests clean install

# Unit tests: format, encryption, XML, diff, addresses, protocol
mvn -pl core test -Dtest='jenkins/promotion/**/*Test'

# Integration tests
mvn -pl test test -Dtest='jenkins/promotion/**/*Test'

# Frontend and formatting
yarn lint && yarn test
mvn spotless:check
```

## Two controllers by hand

```sh
java -DJENKINS_HOME=/tmp/dev-ci  -jar war/target/jenkins.war --httpPort=8081
java -DJENKINS_HOME=/tmp/prod-ci -jar war/target/jenkins.war --httpPort=8082
```

Loopback addresses are refused by design. For this setup only, add `localhost` to **Permitted internal hosts** on both. Browsers share `localhost` cookies across ports, so use a separate browser profile for each, or two host names for the handoff check.

## Scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Export a job with a secret using a passphrase, import it on the other controller, run it | The build uses the secret | Story 1, SC-002 |
| 2 | Export it as a user with only Item/ExtendedRead | No secret; the omission is listed | FR-004 |
| 3 | Import over a job that has builds | Builds, workspace and next number are unchanged | SC-003 |
| 4 | Import with the wrong passphrase, then a bundle with an edited `config.xml` | Both refused; nothing changes | FR-005 |
| 5 | Import a 312-job folder with a failure injected at each stage; repeat, killing the process | The target is byte-for-byte as before | SC-009 |
| 6 | Link a source, accept it for `payments`, promote `settlement-batch` with no source account | Applied, secrets work | Story 2 |
| 7 | Request an unexposed item, a missing item and another destination | Identical refusals | FR-033 |
| 8 | Replay a captured request, including after a source restart | Refused | FR-034 |
| 9 | Point a link at a login page, `169.254.169.254` and a name that changes its address | Clear diagnosis, no page content, no connection to refused addresses | FR-028, FR-029 |
| 10 | Protect `release`, import into its parent, approve as the requester, then as another user | Request created; first approval refused, second applied | Story 3 |
| 11 | Change the source job, or only its secret, before approval | Returns to open with a new preview | FR-047 |
| 12 | Use **Promote to…** between two different sites | Preview opens, nothing applied | Story 4 |
| 13 | Submit a bundle to `import`, `receive` and `apply` from an unrelated page | No item or request changes | SC-008 |
| 14 | View history with Item/Read, then Item/ExtendedRead | Diff only for the second, secrets masked | Story 5 |
| 15 | Export 2,100 jobs while others use the controller | Pages stay responsive; memory does not grow with the bundle | SC-010 |

```sh
# Scenario 1 from the command line
printf '%s\n' "$PASS" | java -jar jenkins-cli.jar -s "$DEV" export-bundle payments/settlement-batch -passphrase-stdin > job.jbundle
{ printf '%s\n' "$PASS"; cat job.jbundle; } | java -jar jenkins-cli.jar -s "$PROD" import-bundle payments -passphrase-stdin -apply
```

## Release gates

These depend on plugin behaviour that could not be confirmed while planning:

1. **Script approval**: an administrator importing a job with an unapproved script leaves it pending ([research R11](research.md#r11-acting-user-and-script-approval)).
2. **Folder credentials**: exporting a folder leaves its credential store out, and updating a folder keeps it ([research R7](research.md#r7-folder-credential-stores)).
3. **Log search**: after the full test run, no log or file under `$JENKINS_HOME/promotion` contains a test passphrase or secret (FR-008).

## Results

Recorded on 2026-12-26 with Java 21 on Linux.

*By hand* means over HTTP and the command line between two running controllers with the Folders, Pipeline, Instance Identity and Matrix Authorization plugins. **No check was made in a real browser.** Pages were checked with HtmlUnit, and the window messages of scenario 12 with Vitest and jsdom.

| # | Result | By hand | Automated |
|---|---|---|---|
| 1 | Pass | Yes | `ApplyTest`, `ExportBundleCommandTest`, `ImportBundleCommandTest` |
| 2 | Pass | Yes | `ExportTest` |
| 3 | Pass | Yes | `ApplyTest` |
| 4 | Pass | Yes | `PreviewTest`, unit tests of `jenkins.promotion.bundle` |
| 5 | Pass | No | `ApplyRollbackTest`, `LargeRollbackTest`, `ApplyCrashRecoveryTest` |
| 6 | Pass | Yes | `LinkedPromotionTest`, with two controllers |
| 7 | Pass | Yes | `PromotionExchangeTest` |
| 8 | Pass | No | `LinkedPromotionTest`, including the restart |
| 9 | Pass | Only refused addresses | `SourceLinkTest`, unit tests of `jenkins.promotion.link` |
| 10 | Pass | Yes | `ProtectedFolderTest`, `ApprovalTest` |
| 11 | Pass | Yes, a changed secret | `LinkedApprovalTest` |
| 12 | Pass, but not tried in a browser between two sites | No | `HandoffTest`, `promotion-handoff.test.js` |
| 13 | Pass | Only `apply` without a crumb | `PromotionForgeryTest` |
| 14 | Pass | Only as an administrator | `PromotionHistoryTest` |
| 15 | Pass | No | `LargeBundleTest`, with a 512 MB heap |

| Release gate | Result | Evidence |
|---|---|---|
| 1. Script approval | Pass | `ScriptApprovalTest` |
| 2. Folder credentials | Pass | `FolderCredentialsTest` |
| 3. Log search | Pass | `PromotionSecretLeakTest`, and a search of both controllers after the checks by hand |

All existing tests were run as well, with the feature switched on:

- `core`: 21,710 tests. `LoadStatisticsTest` failed because the machine had no fonts, and passed once it had one. This run was made before `PromotionConfiguration/config.jelly` was added; the tests of this feature were repeated afterwards.
- `test`: 2,637 tests, 3 failures under heavy parallel load: `ComputerTest.computersCollected`, `SlaveComputerTest.startupShouldFailOnErrorOnlineListener` and `JobTest.interruptOnDelete`. Run on their own, they passed three times out of three, both with and without this feature.

An earlier run found that the System page of *Manage Jenkins* failed because `PromotionConfiguration` had no `config.jelly`. That is fixed and covered by `PromotionManagementTest.systemPageStillWorks`.
