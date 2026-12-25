# Validate Shared Build Links

Use these steps after implementation. See the [interface contract](contracts/interfaces.md) and [state model](data-model.md). Use a disposable controller, JDK 21, Maven, Git and curl. From repository root build and run the proposed tests and development WAR:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core -Dtest='SharedBuildLinks*Test' test
mvn -pl test -Dtest='SharedBuildLinks*Test' test
mvn -pl war hpi:run
```

Configure the Jenkins URL, enable sharing and deny anonymous read. Install matrix authorization, folders, JUnit and Mailer in the fixture. Create two folders, a reader, another creator, a job configurator and an administrator. In one folder run a parameterized freestyle job with a string, choice and protected value, masked output, a JUnit report and two large archived files. Connect a downstream job. Keep one run active during testing.

## Creation and evidence

Set BUILD_URL to the run URL ending in a slash. Set AUTH_FILE to a private curl netrc file for the reader with a Jenkins API token. Use jq to extract the URL.

```sh
LINK=$(curl -fsS --netrc-file "$AUTH_FILE" -H 'Content-Type: application/json' \
  --data '{"label":"Vendor","sections":["console","tests"]}' \
  "${BUILD_URL}share/create" | jq -er .url)
curl -fsS "${LINK}api/json" | jq .
```

Compare with a default sidebar link and a CLI-created link using the [contract example](contracts/interfaces.md). Check signed-out and signed-in parity, title, summary, absent optional keys and direct-route denial. Verify annotated masking and plain download, five-second updates stopping at completion, case details and no Jenkins navigation. Repeat on a configured resource domain and without optional plugins. Check all eight locales.

## Control and persistence

Switch to explicit grants and check reader denial then grant Share. Remove a creator account and verify holder access. Exercise owner, Configure and administrator boundaries, filtered bulk revocation and folder suspension. Move the job, restart and verify records and counts. With harness time advance through extension, maximum reduction, keep/unkeep and exact expiry. Expect 410 on next request for suspended, revoked and expired links. Delete and recreate the origin with identical names and numbers and expect 404. Test preview, fresh and upgrade defaults separately.

## Downloads

Create a three-download link. Copy a transfer-specific URL from its artifact list into FILE_URL. For a file larger than 1 MiB:

```sh
curl -fsS -r 0-1048575 "$FILE_URL" -o image.part
curl -fsS -C - "$FILE_URL" -o image.part
cmp image.part "$ORIGINAL_FILE"
```

Set ORIGINAL_FILE to the local original before comparison. Expect no charge after the first range and one after resume. Check original attachment filename. Interrupt another transfer and verify slot release. Complete a second file. Race two fresh handles for the final slot using a test barrier. Only one completes. Check exact exhaustion text and working Summary.

## Traversal, retry and delivery

Add a downstream run after creation. Follow folder paths and verify cycles terminate, unrelated and disabled nodes disappear and related pages omit quota, files and retry. Submit an edited choice, check unchanged protected values internally, cause text and progress through completion. Invalid choices, disabled jobs and queue vetoes must enqueue nothing.

Use mock chat and SMTP endpoints. Check inert test errors, per-user recent five, redirects, proxy, timeout and independent copy. Abort a deferred run, restart between attempts and advance time through 1, 5 and 15 minute waits. Verify one successful destination stays settled, terminal failure appears and revoked links stop sending. Inspect audit events, log levels and opt-in totals for privacy.

## Polling acceptance

In the harness create 40 links with differing selections. Issue one simultaneous JSON request per link every 30 seconds for 20 rounds. Between rounds revoke a subset and disable one section. Compare each response to its expected status and exact allowed fields, including the first round after each change. Require 800 correct responses.
