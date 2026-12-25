# Quickstart: validating Job Bundles & Promotion

A run guide for proving the feature works end to end. Interfaces are in [contracts/](./contracts/), entities and permissions in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21, Maven, and the repository's front-end toolchain (see `CONTRIBUTING.md`).
- For manual checks: two local controllers, each with the Folders, Credentials, Matrix Authorization and Instance Identity plugins.

## Build and automated tests

```sh
# build core and the war quickly
mvn -am -pl war,bom -Pquick-build clean install

# unit tests for the bundle format, sealing, link envelopes, diff and probe
mvn -pl core test -Dtest='jenkins.promotion.**'

# integration tests
mvn -pl test test -Dtest='jenkins.promotion.**'

# static checks
mvn -pl core spotless:check checkstyle:check spotbugs:check
yarn lint
```

Expected: all pass. The integration suite is organised by user story, so one story can be validated alone, e.g. `-Dtest='jenkins.promotion.BundleImport*'`.

## Running two controllers by hand

```sh
JENKINS_HOME=/tmp/dev-ci  mvn -pl war hpi:run -Dport=8081   # "dev"
JENKINS_HOME=/tmp/prod-ci mvn -pl war hpi:run -Dport=8082   # "prod"
```

On each, create users `lead`, `dev`, `approver` and an administrator, and enable matrix authorization.

## Scenarios

### 1. Bundle, preview, in-place update (Story 1)

1. On dev, create `payments/settlement-batch` with a secret (for example a password parameter default). On prod, create the same path with a different configuration and run it a few times.
2. On dev as a user with Item/Configure: **Promotion → Export**, tick *Include secrets*, enter a 12+ character passphrase.
3. On prod as `lead`: open `payments`, **Promotion → Import**, upload, enter the passphrase.

Expect: preview row `UPDATE`, secrets as `••••` marked changed, nothing changed yet. After **Apply**: previous builds present, next build number continues, a build using the secret succeeds.

Negative checks, each expecting a refusal and no change: wrong passphrase; an 11-character passphrase at export; `?passphrase=` in any address; a user with Item/Create but no Item/Configure on the existing job (row `NOT_PERMITTED`); a job in the bundle where the target has a folder (row `CONFLICT`); a bundle edited to contain `items/../x/config.xml`, an extra entry, or a changed `config.xml`; an export by a user with only Item/ExtendedRead (preview lists omitted secrets).

Rollback: import a bundle of several items where one has an unloadable configuration; expect a rolled-back result naming it and every other item as it was.

### 2. Link and promote from (Story 2)

1. On prod as `lead`: `payments` → **Promotion → Sources → Add**, name `dev-ci`, address `http://localhost:8081/jenkins/`. Note both fingerprints shown.
2. On dev as administrator: **Manage Jenkins → Promotion → Add trusted controller** with prod's address and fingerprint, scope `payments` → `payments`.
3. On prod: **Test connection** shows active. **Promote from… → dev-ci**, pick `settlement-batch`, preview, **Apply**. No passphrase is asked.

Negative checks: source address pointing at a non-Jenkins page or a login page shows only an outcome and status; requesting an item outside `payments` is refused and appears in dev's pull records; revoke on dev, then browsing from prod is refused; replaying a captured request URL and header with `curl` returns the same empty `404` as an unknown caller.

### 3. Protected folder and approval (Story 3)

1. On prod as a user with Item/Configure on `release`: **Promotion → Settings → Protected**.
2. As `lead`, import or pull into `release` (and separately into an unprotected parent with an item landing in `release`). Expect a promotion request, nothing applied; with the API and `apply=true`, status `202`.
3. As `lead`, try to approve through the page, `POST …/approve` with an API token, and `approve-promotion-request`. All refused.
4. Change the job on dev. As `approver`, open the request: told the source changed, shown the new preview. Approve: applied content equals that preview.
5. Change the job on dev between opening and approving: approval answers that the preview changed, request stays open.

### 4. Promote to… (Story 4)

On dev, open the job → **Promotion → Promote to… → prod**. Expect to land on prod's confirmation page with the item named; dev's pull records show no new request and prod has no staged import until **Continue** is pressed. Submitting prod's import, pull, apply or approve addresses from a page on another origin does nothing.

### 5. Scripted (Story 5)

```sh
# preview only
curl -u lead:TOKEN -F bundle=@payments.jbundle -F passphrase=@pass.txt \
  http://localhost:8082/jenkins/job/payments/promotion/import
# preview and apply
curl -u lead:TOKEN -F bundle=@payments.jbundle -F passphrase=@pass.txt -F apply=true \
  http://localhost:8082/jenkins/job/payments/promotion/import
```

Expect the documents in [contracts/rest-api.md](./contracts/rest-api.md). CLI equivalents are in [contracts/cli.md](./contracts/cli.md).

### 6. History (Story 6)

Open the job's **Promotion → History** after scenarios 1 and 3: two entries with importer, time, source, and approver on the second. A user with Item/Read only sees the list and is denied the diff.

### 7. Scale (SC-010)

Generate 500 jobs in nested folders (the integration suite has a helper), export the top folder and import it on the other controller. Expect success, and the dashboard on both controllers answering normally during the operation.

## Where to look when something fails

- Loggers under `jenkins.promotion` at `FINE` (**Manage Jenkins → System Log**).
- `$JENKINS_HOME/promotion/` for staging, requests and pull records.
- **Manage Jenkins → Promotion** for counters and trusted controllers.
