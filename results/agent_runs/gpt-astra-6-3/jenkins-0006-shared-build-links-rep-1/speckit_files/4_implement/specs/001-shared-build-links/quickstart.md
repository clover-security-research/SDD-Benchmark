# Validation after implementation

Use an isolated checkout with JDK 21 or 25, Maven and the repository frontend prerequisites in CONTRIBUTING.md. From the repository root run the proposed tests and development controller.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='SharedBuildLink*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Set the controller URL. Disable anonymous read. Prepare two folders with jobs, two sharers, a job manager and administrator. Configure a parameterized build with string, choice and protected inputs, masked output, failed JUnit report, archived image and upstream cause. Use disposable local delivery fixtures and configured Mailer. Repeat without optional plugins.

## Vendor and management

1. Confirm fresh and upgrade defaults using separate homes. Check inherited permissions with read implication on and off. Create Summary only and a second Artifacts link capped at three. Compare dialog, CLI and REST using the [contract](contracts/shared-links.md). Set ROOT to the Jenkins context URL, AUTH to test user and API token, and use a job named release with build 1.

```sh
printf '%s\n' '{"label":"Vendor A","days":7,"sections":["artifacts"],"downloadLimit":3}' > request.json
curl -fsS -u "$AUTH" -H 'Content-Type: application/json' --data-binary @request.json "$ROOT/job/release/1/shared-links/create"
curl -fsS "$ROOT/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
java -jar jenkins-cli.jar -s "$ROOT" -auth "$AUTH" share-build release 1 < request.json
```

2. Open both links signed out on each supported origin. Check HTML, JSON and child URLs in alternating order. Verify localized labels in all eight locales and fallback. Set FILE to the returned artifact URL for a 1–3 GB fixture.

```sh
curl -fsS --range 0-1048575 "$FILE" -o image.bin
curl -fsS -C - "$FILE" -o image.bin
sha256sum image.bin
```

Compare with source checksum. Expect zero then one used. Complete another file and race two full requests for the last slot. Expect exactly three total, the specified exhaustion message and continued Summary access. Repeat with interrupted clients, restart and independent links.

3. Extend, duplicate, mark and unmark retention, lower maximum and advance test clock through exact expiry. Restart, move and rename jobs, remove creator and delete/recreate a build. Check [state transitions](data-model.md). Disable one ancestor and individual sections, bulk revoke filtered entries and re-enable. Verify immediate 410 for withdrawn links, 404 for deleted bindings and unaffected sibling access.

## QA, audit and support

- Follow running masked output and plain download. Verify five-second refresh stops at completion. Open failed case and explicitly retry with changed choice. Check unchanged protected values, queue refusal, removed choices, creator authority loss, cause text, assigned number and final result without new evidence access.
- Add downstream evidence after creation and a cyclic fixture. Check fresh deduplicated navigation, disabled intermediates and absence of related files and retries including direct requests.
- Exercise each provider, exact inert test errors, proxy, redirects, timeout, private recent history and mixed recipient success. Finish and abort deferred builds. Advance clock through 1/5/15-minute retries, restart and revoke during backoff. Verify no duplicate successful sends, correct list status, redacted audit events and weekly statistics only with consent.
- Run 40 isolated clients polling differently scoped links every 30 seconds for ten minutes (800 observations). Compare each projection against selected flags and withdraw during the run. Require zero excess fields and immediate denial on next request.
- Record partner results separately from automated checks. Require all five partners to finish unauthenticated workflows. At day 90 measure ≥30% removal of anonymous read in the consenting baseline cohort and median first vendor view under five minutes from availability. Count fewer than ten support tickets in the first LTS quarter.

## Implementation validation record (2026-12-24)

- SC-005 passed on an isolated local Jenkins 2.591 controller with the feature classes installed, anonymous read disabled and no optional plugins. An interrupted 1 GiB archive fetch left usage at zero. Resuming at 1 MiB returned 206, a second fetch returned 200 and two concurrent final-slot requests returned 200 and 409. All three completed copies matched the source SHA-256. A subsequent request returned 403 and the saved count was three.
- SC-006 remains unobserved. No partner responses were available. Record confirmation from each of the five partners independently of the automated trials.
- At 90 days after rollout, review SC-001 and SC-002 using the consenting baseline and partner timings. At the end of the first LTS quarter, review the support ticket count for SC-003. These measures require post-release data.
- JDK 25 checks on the built WAR with JUnit, CloudBees Folder and Mailer installed covered resource-domain access, encoded nested upstream navigation, a new downstream build, denial of related artifacts and retry, escaped failed cases, eight locales and fallback. Retry returned 202, replay returned 403, progress from another link returned 404 and the assigned build finished UNSTABLE.
- A separate JDK 25 controller with no optional plugins enabled sharing on first startup. Build, job, controller and security pages rendered. Creation, extension, duplication and revocation succeeded. Restart preserved the active and revoked rows. Job suspension returned 410, re-enabling restored 200 and an out-of-scope bulk selection had no effect. Matching bulk revocation returned 410 on the next holder request.
- SC-004 passed on the isolated JDK 21 controller. Forty clients checked four different section selections on one release in 20 waves spaced 30 seconds apart. All 760 pre-withdrawal JSON projections had precisely their expected keys. After global withdrawal, all 40 next requests returned 410. Total observations were 800, with zero excess fields.
- On JDK 25 the reactor WAR also passed the 1 GiB transfer trial. An explicit continuation survived a job rename and controller restart. The resumed file matched the source checksum and used exactly one allowance.
- The final reactor WAR was also started twice against a fresh home on JDK 21. A downstream build kept its original upstream cause after the parent job was renamed. After restarting, that cause resolved to the renamed job.
- Both Maven runs passed all 28 focused tests without skips or failures. JDK 25 used the repository test module. JDK 21 used an isolated copy of that module with the focused sources and the installed reactor artifacts. Both Vitest cases passed, and the changed Java and JavaScript sources passed Checkstyle and ESLint.
