# Quickstart: Job Bundles & Controller-to-Controller Promotion

**Feature**: 001-job-bundle-promotion | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This is a validation and run guide. It shows how to prove the feature works end to end. Implementation detail lives in [tasks.md](tasks.md) (created by the tasks step) and in the contracts.

## Prerequisites

- The JDK and Maven versions the repository's parent POM requires (not yet verified in this planning step).
- Git checkout of this repository on branch `001-job-bundle-promotion`.
- Two local controllers for the linked scenarios: `dev` on port 8081 and `prod` on port 8082, each with its own `JENKINS_HOME`.
- A user `alice` with an API token on both controllers, and a folder `payments` on each.

## 1. Build and unit-test the core

From the repository root:

```bash
mvn -pl core -am -DskipTests install
mvn -pl core test -Dtest='jenkins.bundle.*Test,hudson.cli.*Bundle*Test'
```

Expected: the bundle, crypto, preview, apply, and protocol tests pass. The `-Dtest` filter names are the packages defined in [plan.md](plan.md) (Project Structure).

Formatting and style must also pass:

```bash
mvn -pl core spotless:check
mvn -pl core checkstyle:check
```

## 2. Start the two controllers

```bash
java -DJENKINS_HOME=/tmp/jh-dev  -Djenkins.install.runSetupWizard=false -jar core/target/jenkins-core-*.jar --httpPort=8081 &
java -DJENKINS_HOME=/tmp/jh-prod -Djenkins.install.runSetupWizard=false -jar core/target/jenkins-core-*.jar --httpPort=8082 &
```

Create the `payments` folder and a job `payments/settlement-batch` on `dev` (any simple freestyle job with a password parameter default is enough, so secret preservation can be checked).

## 3. Export and import with a passphrase (User Story 1)

```bash
# export from dev
java -jar jenkins-cli.jar -s http://localhost:8081/ -auth alice:TOKEN export-bundle \
  -passphrase-file /tmp/pass.txt payments/settlement-batch > /tmp/settlement.zip

# inspect without the passphrase (manifest and items only)
java -jar jenkins-cli.jar -s http://localhost:8082/ -auth alice:TOKEN bundle-inspect < /tmp/settlement.zip

# preview on prod (nothing changes)
java -jar jenkins-cli.jar -s http://localhost:8082/ -auth alice:TOKEN import-bundle \
  -passphrase-file /tmp/pass.txt payments < /tmp/settlement.zip
```

Expected:
- The preview lists `payments/settlement-batch` as `create`, with secret values shown as `********`.
- `prod` has no `payments/settlement-batch` item yet (check with `list-jobs` or the UI). This verifies SC-004.

Then apply:

```bash
java -jar jenkins-cli.jar -s http://localhost:8082/ -auth alice:TOKEN import-bundle \
  -apply -passphrase-file /tmp/pass.txt payments < /tmp/settlement.zip
```

Expected: `created: ["payments/settlement-batch"]`. Open the password parameter's default on `prod`: it is usable without re-entering it (SC-002).

Negative check: repeat with a wrong passphrase file. Expected exit code `6` for `bundle-inspect`, and `400 bad-passphrase` for import, with no item changed (User Story 1, scenario 4).

## 4. Update in place keeps history (User Story 2)

1. On `prod`, run a build of `payments/settlement-batch` so it has build `#1`.
2. Change the job on `dev`, export again, and import with `-apply` on `prod`.

Expected: the preview shows `update`. After apply, the configuration matches `dev`, the build `#1` still exists, and the next build number is `2` (SC-003).

## 5. Linked promotion (User Story 3)

1. On `prod`, as a folder owner, add link `dev-ci` to `payments` with address `http://localhost:8081/`. The form shows the fingerprint.
2. On `dev`, as a full administrator, accept the trust request with the `prod` fingerprint (`POST /bundle/trust` on `dev`, see [contracts/controller-protocol.md](contracts/controller-protocol.md)).
3. On `prod`, run the connection test. Expected: the link is `accepted`.
4. Browse the tree and pull `payments/settlement-batch`. Expected: the preview equals the one from step 3, and no account on `dev` was used by the folder owner.

Negative checks:
- Give `prod` an address that redirects to a login page. Expected: `422` showing the HTTP status and the start of the content (FR-021).
- Remove `prod` from `dev`'s trusted list and retry. Expected: `403 source-untrusted`.

## 6. Protected folder and approval (User Story 5)

1. On `prod`, mark `payments` protected (`POST /payments/bundle/protect`).
2. Import the bundle into `payments` as `alice`. Expected: `202 Accepted` with a request; no item changed.
3. Approve as `alice` (the requester). Expected: `403 forbidden`.
4. Approve as a second user with configure rights. Expected: the request applies and the item lands.

## 7. Promote to (User Story 4)

On `dev`, open `payments/settlement-batch` and choose **Promote to… → prod-ci**. Expected: the browser opens `prod`'s preview page under `alice`'s session. Clicking **Apply** requires the crumbed POST (see [contracts/http-api.md](contracts/http-api.md), Handoff). A user without create rights on `payments` on `prod` sees no apply action.

## 8. Large tree (User Story 7, SC-007)

Create 300 jobs in nested folders under `games/arcade` on `dev`, then:

```bash
java -jar jenkins-cli.jar -s http://localhost:8081/ -auth alice:TOKEN export-bundle \
  -passphrase-file /tmp/pass.txt games/arcade > /tmp/arcade.zip
```

Expected: exit code `0`, the bundle lists all 300 items and the nested folders. Import with `-apply` onto an empty folder on `prod`. Expected: `created` contains every item and no item is missing.

## Cleanup

Stop both controllers and remove `/tmp/jh-dev`, `/tmp/jh-prod`, and the temporary bundles.
