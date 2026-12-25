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
