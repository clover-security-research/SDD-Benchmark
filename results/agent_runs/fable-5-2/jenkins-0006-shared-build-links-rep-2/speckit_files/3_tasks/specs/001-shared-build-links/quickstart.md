# Quickstart: building, running and validating Shared Build Links

**Feature**: `001-shared-build-links` | Interfaces: [contracts/](./contracts/) | Entities: [data-model.md](./data-model.md)

This is a run-and-verify guide. It contains no implementation; class and test names are the ones planned in [plan.md](./plan.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+ (see `CONTRIBUTING.md`). Node and Yarn are downloaded by the Maven build.
- All commands run from the repository root.

## Build and start a development controller

```sh
# WAR with frontend bundles, no tests
mvn -am -pl war,bom -Pquick-build clean install

# Start on http://localhost:8080/jenkins/ with JENKINS_HOME=war/work
mvn -pl war hpi:run -Djenkins.share.SharedBuildLinks.AVAILABLE=true
```

If the property does not reach the forked JVM, set it in `MAVEN_OPTS` or `war/work/init.groovy.d` as for any other Jenkins system property. Because `war/work` is a new home, the feature starts **enabled**; on an existing home it starts disabled and is switched on at **Manage Jenkins → Shared Build Links**.

While editing scripts or styles, run `yarn start` in a second terminal (see `CONTRIBUTING.md`).

## Automated checks

```sh
# Unit tests for the feature (core module)
mvn -pl core test -Dtest='jenkins.share.**'

# Functional tests for the feature (test module; needs test classes compiled, so no quick-build)
mvn -pl test test -Dtest='jenkins.share.**,CreateShareLinkCommandTest'

# Frontend
yarn test
yarn lint

# Java formatting and style
mvn spotless:check checkstyle:check -pl core,test
```

### Which test proves which promise

| Promise | Planned test (in `test/src/test/java/jenkins/share` unless noted) | Covers |
|---------|------------------------------------------------------|--------|
| Holder sees Summary + chosen sections, no login | `HolderViewTest` | US1 #2, #6; FR-015 – FR-020 |
| Sections not included are 404 in page, download and JSON form, identical to an unknown path | `HolderSectionScopeTest` | US1 #3; FR-023; SC-003 |
| Nothing else on the controller is reachable below a link (crawl of every Stapler-routable name, plus `api/xml`, `tree=`, `depth=`) | `HolderSurfaceTest` | FR-020, FR-024; SC-003 |
| Anonymous cannot create, extend, revoke or send, even with `anonymous` granted read and Run/Share | `AnonymousCannotShareTest` | US1 #7; FR-003 |
| Revoke / expiry / job switch / folder switch / feature off answer 410 on the next request, including right after a served page | `LinkEndingTest` | US2 #1 – #4; FR-027, FR-030; SC-004 |
| Unknown identifier is 404 | `LinkEndingTest#unknownIdentifier` | US2 #7 |
| Link works after its sharer's account is deleted | `SharerGoneTest` | US2 #5; FR-032 |
| Lifetime above the maximum is refused by dialog, REST, CLI; lowering the maximum suspends older links | `LifetimeTest`, `core`: `LinkValidityTest` | US2 #6, US4 #5; FR-028, FR-029; SC-005 |
| Stored files and logs never contain the identifier | `IdentifierSecrecyTest` (greps `JENKINS_HOME` and captured log records after create, view, deliver, revoke) | FR-010, FR-067 |
| Two links to one build with different sections never see each other's content, opened back to back | `SectionCacheIsolationTest` | FR-025 |
| Sharer cannot grant Artifacts or Re-run they do not hold, by any route | `SectionGrantTest` | US3 #5, US6 #4; FR-007 |
| Download limit: resume uses one download; parallel, ranged and cut-short requests never exceed the limit; refusal happens before the first byte | `DownloadLimitTest`, `core`: `DownloadAccountingTest` (property-style over random request sequences) | US3 #1 – #4; FR-034 – FR-039; SC-006 |
| No zip bundle with a limit | `DownloadLimitTest#noBundle` | FR-038 |
| Artifacts are served as attachments with user-content protections; pages carry no-store / no-referrer / noindex | `HolderHeadersTest` | FR-026 |
| With a resource root URL configured, link addresses use it and pages render there | `HolderResourceDomainTest` | FR-011 |
| Build deleted → 404; job renamed or moved → same address still works | `LifecycleTest` | FR-033 |
| Job tab lists and revokes; non-owner sees details but no address and no Revoke | `JobSharedLinksTest` | US4 #1, #2; FR-061, FR-062 |
| Administration page: filters, bulk revoke, settings ranges, section off applies to existing links | `AdministrationTest` | US4 #3, #4; FR-063 – FR-065 |
| Extend up to the maximum from today, re-checks section rules; Share again makes an independent link | `ExtendAndDuplicateTest` | US4 #6; FR-013, FR-014 |
| Related: A→B→C reachable; later downstream appears; unrelated D is 404 identical to a non-existent job; unconfirmed job and sharing-off job hidden; no Artifacts or Run again on related pages; lists capped | `RelatedBuildsTest`, `core`: `RelatedWalkTest` | US5; FR-040 – FR-046 |
| Cause naming a job the sharer could not see reveals no name | `SummaryCausesTest` | FR-016 |
| Run again: GET never queues; text and choice editable; invalid choice refused; sensitive and other types never shown; cause text; one at a time; daily cap; disabled job | `RerunTest`, `core`: `RerunParametersTest` | US6; FR-047 – FR-054 |
| Webhook: permitted host receives; non-permitted host and redirect to one are never contacted; response shown truncated as plain text; rate limit; own last five only | `WebhookDeliveryTest` (local HTTPS stub servers), `core`: `PermittedDestinationTest` | US7 #1 – #3, #6; FR-056, FR-057, FR-059, FR-060; SC-008 |
| Email through the mailer SPI; not offered without it | `EmailDeliveryTest` | US7 #4; FR-055 |
| Send when finished fires on any result including aborted; retries at 1, 5, 15 minutes; final failure listed | `SendWhenFinishedTest` (injected clock) | US7 #5; FR-058 |
| REST and CLI create with identical rules and errors | `ShareRestApiTest`, `hudson/cli/CreateShareLinkCommandTest` | US8; FR-012 |
| Tests section through the provider SPI, this build only | `TestsSectionTest` (junit-plugin-backed test provider) | FR-018 |
| Default enabled on new home, disabled on upgraded home | `DefaultsTest` | FR-064 |
| Listener receives events without identifier | `ListenerTest` | FR-067 |
| Telemetry contains aggregates only | `SharedBuildLinksTelemetryTest` | FR-069 |
| Console polling stops when the build finishes; dialog greys out inapplicable sections | `src/test/js/shared-build-console.test.js`, `share-dialog.test.js` | FR-019, FR-006 |

## Manual walkthrough

Use two browsers: **A** signed in to Jenkins, **B** a private window with no Jenkins session.

### 1. Share and open (US1)

1. In A, create a freestyle job `demo` that echoes some lines and archives a file; build it.
2. Open build #1 → **Share**. Enter a label, tick **Console**, keep 7 days, confirm.
   - Expect: the link address with **Copy**; the link in the build's list. Tests is greyed out (no results).
3. Paste the address into B.
   - Expect: label as title, Summary and Console; no header, search, sidebar or login.
4. In B, append `artifacts/`, `tests/`, `rerun/`, `related/demo/1/` to the address in turn.
   - Expect: the same not-found page each time.
5. In B, open `<link>api/json`, then `<link>api/json?tree=*&depth=3`.
   - Expect: identical output; no `artifacts` key.

### 2. End a link (US2)

1. In A, **Revoke** the link. In B, reload the page, `console/text` and `api/json`.
   - Expect: "This link is no longer available." (410) for all three.
2. Create another link. In A, job **Configure** → tick **Don't allow sharing builds of this job** → save. Reload in B → 410. Untick → works again.
3. **Manage Jenkins → Shared Build Links** → switch the feature off → 410 in B and no **Share** on the build in A.
4. Open `<base>/share/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/` → ordinary 404.

### 3. Download limit (US3)

Archive a large file (for example `dd if=/dev/urandom of=big.bin bs=1M count=200` in the build). Share with **Artifacts**, limit 1.

```sh
L='<link address from the dialog>'
curl -sS --limit-rate 20M --max-time 3 -o big.bin "${L}artifacts/file/big.bin"   # cut off part-way
curl -sS -C - -o big.bin "${L}artifacts/file/big.bin"                             # resume to the end
curl -sS -o again.bin -w '%{http_code}\n' "${L}artifacts/file/big.bin"            # expect 403
curl -sS -o /dev/null -w '%{http_code}\n' "${L}artifacts/all.zip"                 # expect 404
```

- Expect: `big.bin` matches the archived file's checksum; the build's link list shows 1 of 1 downloads used; the third request returns the "downloads have been used" message and no file bytes; the link's Summary still opens.
- Parallel check: with a fresh limit-1 link, start eight `curl` processes at once; at most one complete copy results.

### 4. Oversight (US4)

As a second user create a link on another build of `demo`. As a user with Configure on the job, open the job's **Shared links** tab: both links, with Revoke. As administrator, filter the administration page by the second user, select all, **Revoke**. Lower the maximum lifetime to 1 day and check that the dialog offers only the 1-day preset.

### 5. Related builds (US5)

Create `up` → triggers `mid` → triggers `down` (post-build "Build other projects"), plus an unconnected `other`. Build `up`, wait for the chain. Share `mid` #1 with **Related builds** and **Console**.

- In B: the page lists `up #1` upstream and `down #1` downstream; both open with Summary and Console.
- `<link>related/other/1/` and `<link>related/nosuchjob/1/` give the same not-found answer.
- `<link>related/down/1/artifacts/` → not found.

### 6. Run again (US6)

Give `demo` a String parameter, a Choice parameter and a Password parameter; build with values; share with **Re-run**.

- In B: **Run again** shows the string and choice values only. Change both, submit.
- In A: a new build of `demo` with the changed values, the original password value, and the cause "Started through shared link '<label>' (created by <you>)".
- In B: the page shows the new build's number and result; submitting again while it runs is refused; `curl "${L}rerun/submit"` (GET) queues nothing.

### 7. Delivery (US7)

On the administration page add `localhost:8443` as a permitted destination (Slack format) and run any local HTTPS endpoint that prints requests.

- **Send test** with `https://localhost:8443/hook` → status and response text shown in the dialog.
- **Send test** with `https://127.0.0.1:9999/x` or `http://localhost:8443/hook` → "destination is not permitted"; the endpoint logs nothing.
- Create the link → the endpoint receives a message containing label, build, result and the link.
- Reopen the dialog → the address is offered under recent destinations; another user does not see it.

### 8. Automation (US8)

```sh
curl -sS -u alice:<api-token> -X POST \
  --data-urlencode 'label=Release 1.4 for audit' -d sections=console -d days=7 \
  http://localhost:8080/jenkins/job/demo/1/share/create

java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth alice:<api-token> \
  create-share-link demo 1 --label 'Release 1.4 for audit' --section console --days 7
```

- Expect: a JSON body with `url` (REST) and a single line with the address (CLI); both links listed on the build.
- With `-d days=45` / `--days 45` and a 30-day maximum: refused, message states the maximum. Without credentials: refused.

## Checking the performance goal (SC-007)

1. Create 40 links (loop over the REST request above) on one finished build with Console and Tests.
2. Poll each link's page and `api/json` every 30 seconds for 15 minutes (any HTTP load tool) while a reference build with a known duration runs repeatedly on the controller.
3. Expect: reference build duration within normal run-to-run variation of the same builds without polling; holder responses under 1 second; controller log shows no bulk build loading triggered by `/share/` requests.

## Where to look when something is off

- Logger `jenkins.share` (Manage Jenkins → System Log): create / extend / revoke / deliver / re-run lines with the link **reference**.
- `war/work/shared-build-links/links/<reference>.xml`: the stored record (no address in it, by design).
- A link that answers 410 unexpectedly: the build's link list shows the state and the reason for a suspended link.
