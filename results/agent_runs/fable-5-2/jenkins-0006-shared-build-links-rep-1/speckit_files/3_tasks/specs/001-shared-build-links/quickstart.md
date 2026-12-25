# Quickstart: Validating Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

How to build, run and check the feature end to end. Addresses, bodies and status codes are defined in the contracts and are not repeated here.

## Prerequisites

- JDK and Maven as required by this repository (see `CONTRIBUTING.md`); Node and Yarn are installed by the Maven build.
- `curl` for the unauthenticated checks.
- Optional: a second host name pointing at the controller, to exercise the resource root URL.

## Build and run

```bash
# Build core and the WAR (skips tests)
mvn -am -pl war,bom -Pquick-build clean install

# Run a development controller with the preview flag on
mvn -pl war hpi:run -Djenkins.share.SharedBuildLinks.PREVIEW=true

# Front-end changes while developing
yarn start
```

On a controller that was not created by this run of the setup wizard, turn the feature on at **Manage Jenkins → Shared Build Links**.

## Automated checks

```bash
# Pure-logic unit tests (expiry rules, destination policy, download ledger, reachability)
mvn -pl core test -Dtest='jenkins.share.**.*Test'

# Integration tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.share.**.*Test,CreateShareLinkCommandTest'

# Front-end
yarn test
yarn lint

# Formatting and static analysis
mvn spotless:apply
mvn -pl core spotbugs:check
```

Expected: all pass. The integration suite includes the requirement-named security tests listed in research R25.

## Manual scenarios

Set up once: security realm with users `alice` (Job/Read only), `bob` (Job/Read, Job/Build, Job/Configure), `admin`; **no anonymous permissions**. Create freestyle job `demo` with a string parameter `DEVICE`, a choice parameter `MODE`, a password parameter `TOKEN`, a shell step that prints output and sleeps, and "Archive the artifacts". Create `up` that triggers `demo`, and `down` triggered by `demo`. Run `up` once so all three have build 1.

### 1. Share and view (User Story 1)

1. As `bob`, open `demo #1` → **Share**. Label "Vendor check", tick Console, 7 days, confirm. Expect a URL with a Copy button.
2. In a private window (no session) open the URL. Expect the label as title, Summary and Console, and no header, sidebar, breadcrumb, search or login prompt.
3. `curl -i <link>tests/`, `<link>artifacts/`, `<link>related/`, `<link>rerun/` → each `404` with the fixed page.
4. `curl -i <root>/share/not-a-real-id/` → `404`, same page.
5. `curl -s <link>api/json` → has `console`, no `tests`/`artifacts`/`related`/`rerun` keys.
6. `curl -i <root>/job/demo/1/` → still requires login.
7. Create a second link with no sections. Open both in either order; the second never shows console content.

### 2. Stop a link (User Story 2)

1. Revoke the link from the build's link list; reload the private window → `410` "This link is no longer available."
2. Create a link, then tick "Don't allow sharing builds of this job" in `demo`'s configuration → link gives `410`, Share is not offered. Untick → link works again.
3. Turn the feature off in Manage Jenkins → every link `410`. Turn it back on.
4. `POST <build URL>/share/create` with `"days": 45` while the maximum is 30 → `400 lifetime-exceeds-maximum`.
5. Delete `bob`'s account (or disable it) → `bob`'s link still opens.
6. As `alice` (no Job/Build, and with the artifacts permission enabled but not granted) open the dialog → Re-run and Artifacts are greyed out; a REST request including `rerun` → `403 section-not-permitted`.
7. Grant anonymous Job/Read, then `curl -X POST <build URL>/share/create …` with no credentials → refused. Remove the grant.
8. Delete build `demo #1` → its links return `404`.

### 3. Download limit (User Story 3)

1. Share with Artifacts, limit 1. `curl -O <link>artifacts/file/<name>` → file downloads.
2. Repeat the download → `403` with the "downloads have been used" text; `<link>` and the Summary still load.
3. New link, limit 1: `curl -r 0-999 …`, then `curl -r 1000- …` → both succeed and together are the whole file; downloads used is 1.
4. Then `curl -r 0-999 …` again → `403`.
5. New link, limit 1: start five full downloads at once → exactly one completes.

### 4. Related builds (User Story 4)

1. Share `demo #1` with Related builds and Console. The page lists `up #1` upstream and `down #1` downstream. Open each: Summary and Console, its own related list, no artifacts or Run again.
2. Trigger `up` again later and reload a link to the new `demo` build → later downstream builds appear.
3. `curl -i <link>related/<unrelated job>/1/` and `<link>related/demo/9999/` → identical `404`.
4. Tick "Don't allow sharing" on `up` → `up #1` disappears from the list and its related address is `404`; the shared build still loads.

### 5. Run again (User Story 5)

1. Share `demo #1` with Re-run (as `bob`). In the private window press **Run again**: `DEVICE` and `MODE` are editable, `TOKEN` is not shown anywhere in the page source or JSON.
2. Change `DEVICE`, submit → the page shows the new build number and then its result. As `bob`, the new build's page shows "Started through shared link 'Vendor check' (created by bob)" and `TOKEN` kept the shared build's value.
3. `curl -X POST -d 'MODE=not-a-choice' <link>rerun` → `400`, nothing queued.
4. Disable `demo` → Run again is not offered; the POST gives `404`.

### 6. Delivery (User Story 6)

1. With a chat test webhook, press **Send test** → sample card arrives; the dialog shows the service's status and body as text.
2. Enter `http://…` (not HTTPS), `https://localhost/…`, and `https://internal-host/…` → "destination is not allowed"; nothing is sent (check with a local listener).
3. Add a self-hosted host to the administrator's allow list → it is accepted. Make it redirect to a non-listed host → delivery is reported failed.
4. On a running build tick **Send when finished**, then abort the build → the card is sent.
5. Sign in as another user → the first user's recent webhook URLs are not offered and delivery rows show only the service and host.

### 7. Automation (User Story 7)

1. `java -jar jenkins-cli.jar -s <root> -auth bob:<token> create-share-link demo 1 --label CI --sections console,artifacts --days 7` → prints a working URL.
2. Same with `--days 45` → exit code 3 and the same message as REST.
3. **Share again** on an existing link with a new label → a second URL; revoking one does not affect the other.

### 8. Resource root URL (FR-006)

Configure a resource root URL. New links start with it. An existing link on the main root URL answers `307` to the resource root URL and then opens. Pages on the resource domain are styled and the console refresh works.

## Where to look when something fails

- Logger `jenkins.share.SharedBuildLinks` (INFO for lifecycle and delivery, FINE for views and downloads). Entries show the link `ref`, never the address.
- Link records: `$JENKINS_HOME/shared-build-links/`.
