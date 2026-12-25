# Quickstart: Validating Shared Build Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide proves the feature works end to end. It covers how to build and run the controller, the automated tests, and the manual walk-through of the spec's independent tests. It does not restate the design; follow the links for details.

## 1. Prerequisites

- JDK 21 or 25, and Maven, as in `CONTRIBUTING.md`.
- A clean working tree on the feature branch, with the feature implemented.
- For delivery checks: a Slack, Teams, Mattermost or Google Chat incoming-webhook URL that posts to a test channel. Do not use a production channel.
- For email checks: a mail sender installed on the controller (the mail plugin provides one; see [research.md](research.md) R-8). Without one, the Email option must show as unavailable with the reason.

## 2. Build the WAR

Fast build, no tests (as in `CONTRIBUTING.md`):

```sh
mvn -am -pl war,bom -Pquick-build clean install
```

Output: `war/target/jenkins.war`.

Full build with lint (checkstyle, spotless, eslint, prettier and stylelint run as part of the Maven build when not using `quick-build`):

```sh
mvn -am -pl war,bom -DskipTests clean install
```

Format backend code before committing:

```sh
mvn spotless:apply
```

## 3. Run the controller

```sh
java -jar war/target/jenkins.war --httpPort=8080
```

Use a scratch `JENKINS_HOME` for validation so no real data is touched. Open `http://localhost:8080/`, complete setup, then create a freestyle job and a pipeline job for the scenarios below.

## 4. Automated tests

Unit tests, in `core/src/test/java/jenkins/share/`:

```sh
mvn -pl core -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false test
```

Integration tests (`JenkinsRule`), in `test/src/test/java/jenkins/share/`. The `test` module depends on the built core, so install it first:

```sh
mvn -am -pl test -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false -DfailIfNoTests=false test
```

Expected: all `jenkins.share` tests pass. The integration tests cover, at minimum:

| Test area | What it proves | Spec |
|-----------|----------------|------|
| Holder routes unauthenticated | `/share/<id>/` works with no session, and no other route is reachable | US1, FR-040, FR-044 |
| Unknown identifier | 404, with no difference from other not-found responses | FR-037 |
| Revoke, expiry, sharing off | 410 on the next request | US2, FR-034, SC-003 |
| Lowering the maximum | Expiry is shortened; no content after expiry | US8, SC-004 |
| Download counting | Interrupted and resumed download counts once; limit refuses new downloads only | US3, FR-016, SC-006 |
| Range edge cases | Out-of-range and malformed ranges return 416 and count nothing | Edge cases |
| Related builds | Upstream chain and downstream builds, including a downstream started after link creation | US6, FR-009, FR-013 |
| Related page reach | Job with sharing off is not listed or reachable | Assumptions |
| Run again | Changed string and choice values; boolean unchanged; cause text; password not editable | US7, FR-019, FR-020 |
| Deletion and rename | Build or job delete removes links; rename keeps them working | FR-043 |
| Permissions | Run/Share implied by Job/Read; administrator can remove it; non-sharers cannot revoke | US4, FR-030 |
| Delivery | Retries at 1, 5 and 15 minutes; failure on link list; test shows status and body exactly | US5, FR-026, FR-023 |
| Feature default | Upgraded controller off; new installation on (version rule) | US8, FR-047 |
| Audit | Every sharing action emits a log line and a listener event | FR-041 |

## 5. Manual walk-through

Run these in the scratch controller, as the user named in each step. Expected results are in the right-hand column of each table.

### 5.1 Share a build with an outsider (US1)

1. As a user with Run/Share, open a finished build and choose Share.
2. Enter label `Acme CM - Dec firmware`, tick Console only, choose 7 days, and press Create.
3. Expected: the dialog shows the link address with a Copy button, and the link appears on the build page. Summary is always included.
4. Open the link in a private browser window with no session.
5. Expected: Summary and full console output. No login prompt, sidebar, breadcrumb or search box. Tests, Artifacts, Related builds and Re-run are absent.
6. Change the address to another build or job, or to `/share/<id>/artifact/...` for an artifact the link does not include.
7. Expected: 404 or 410, and no content from outside the link.

Contract: [holder-web.md](contracts/holder-web.md), [sharer-api-and-cli.md](contracts/sharer-api-and-cli.md).

### 5.2 Expiry and revocation (US2)

1. Create a link with a 1-day lifetime. Open it: expected 200.
2. Revoke it as the sharer. Open it again: expected 410 with a short explanatory page. The build's link list shows the revoker and time.
3. Create another link, then turn on "Don't allow sharing builds of this job" on the job. Open the link: expected 410. Turn the setting off: expected 200 again.
4. Disable the sharer's account. Open a live link: expected 200 until it expires.

### 5.3 Artifacts and download limit (US3)

1. Archive a file of about 1 GB. Create a link with Artifacts and a download limit of 3.
2. Download it, interrupt at about 40%, and resume with a range request until it completes.
3. Expected: one download counted (the build's link list shows 1).
4. Complete two more full downloads, then start a fourth.
5. Expected: the fourth shows "This link's downloads have been used. Ask the sender for a new link." Console and Tests still work.

### 5.4 Managing links (US4)

1. As two sharers, create three links across two jobs.
2. Expected: each build page lists only its own links. The job owner's Shared links tab lists the job's links, with Revoke.
3. As an administrator, open Manage Jenkins → Shared Build Links. Expected: all three; filters work; bulk revoke works.
4. As a user who is neither sharer, owner nor administrator, look at the links: expected no Revoke and no Extend.

### 5.5 Delivery (US5)

1. Configure a chat webhook URL and press Send test. Expected: the sample message appears in the channel, and the dialog shows the response status and body exactly as returned.
2. Enter an invalid webhook URL and press Send test. Expected: the dialog shows the service's error text.
3. Create a link on a running build with Send when finished ticked. Expected: one message after the build completes, including if it is aborted.
4. Force a failure. Expected: retries at about 1, 5 and 15 minutes; the failure is shown on the link list.
5. With no mail sender installed, expected: Email is unavailable and the dialog says why.

### 5.6 Related builds (US6)

1. Build a three-stage chain: release → compliance scan → deploy, with upstream causes.
2. Share the release build with Related builds on.
3. Expected: the link lists the scan and the deploy. Open the scan at `/share/<id>/related/<job>/<number>/`: Summary, Console and Tests only, with its own Related builds list.
4. Start a further downstream build after creating the link, then reload the link. Expected: it appears.

### 5.7 Run again (US7)

1. Share a build with a string parameter, a choice parameter, a boolean parameter and a password parameter, with Re-run on.
2. Change the string and choice values and press Run again.
3. Expected: a new build starts with the changed values; the boolean is unchanged; the password is not shown and not editable.
4. Expected: the cause on the new build reads "Started through shared link '<label>' (created by <sharer>)".
5. Expected: the holder's page shows the new build's number and result as it progresses.

### 5.8 Administrator controls (US8)

1. On an upgraded controller, check that Shared Build Links is off.
2. On a new installation, check that it is on.
3. Set the maximum lifetime to 7 days and turn off Artifacts. Expected: a 14-day lifetime and the Artifacts section cannot be selected.
4. Turn the feature off. Expected: every existing link returns 410. Turn it back on: links work again if not expired.

## 6. Expected outcomes checklist

- [ ] Automated `jenkins.share` unit and integration tests pass.
- [ ] `mvn spotless:apply` and the full build with lint produce no changes or errors.
- [ ] Manual walk-through 5.1 to 5.8 matches the expected results.
- [ ] Logs show one audit line per sharing action, with the identifier (contracts/audit-events.md).
- [ ] No holder page, route or response reveals content outside the link (SC-002).
- [ ] No webhook URL appears in any log line or holder response.

## 7. Known limits to check, not to fix

These come from the spec and research and are open for review:

- A download resumed after a controller restart counts again (research.md R-5).
- Related builds are reachable by holders regardless of the sharer's permissions, limited to jobs that allow sharing (spec Assumptions).
- Run again queues the build as the system identity (research.md R-7).
- Full link identifiers appear in controller logs (spec Assumptions).
