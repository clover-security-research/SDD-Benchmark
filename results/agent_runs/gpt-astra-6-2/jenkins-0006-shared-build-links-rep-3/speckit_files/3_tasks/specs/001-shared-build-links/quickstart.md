# Validate shared build links

Run from the repository root after implementation. Use JDK 21 or 25, Maven 3.9.6+ and a disposable controller home. Build the WAR and run the planned focused Jenkins test harness suite:

```sh
mvn -am -pl war,bom -DskipTests install
mvn -am -pl test -Dtest='*ShareLink*Test' -Dsurefire.failIfNoSpecifiedTests=false test
JENKINS_HOME="$(mktemp -d)" java -Djenkins.share.ShareLinks.enabled=true -jar war/target/jenkins.war --httpPort=8080
```

Check the test module's Surefire report for executed cases. Complete setup, install Matrix Authorization Strategy, Folders, JUnit and Mailer. Configure the Jenkins root URL, disable anonymous reads and create an engineer with job read/build rights, an owner with Configure and a separate administrator. Prepare two private folders with a parameterized build that archives firmware, emits a masked console line and publishes a failed JUnit case. Trigger it from an upstream build. Configure test mail and webhook receivers. Use a clean signed-out browser for holder checks.

1. Create Summary-only from the build, then create a second grant through the CLI. Set CLI authentication in the usual Jenkins CLI environment and use the CLI JAR served by this controller:

   ```sh
   curl -fsS http://localhost:8080/jnlpJars/jenkins-cli.jar -o /tmp/jenkins-share-cli.jar
   java -jar /tmp/jenkins-share-cli.jar -s http://localhost:8080/ create-share-link vendors/release 1 --label Evidence --sections console,artifacts --days 7
   ```

   Substitute the fixture's job and build number. Open both URLs signed out and alternate HTML and api/json. Each exposes only the selected fields; ordinary job access still requires permission. Repeat using a configured independent resource hostname. Switch off the Read implication and verify creation requires explicit Share in folder and matrix ACLs.
2. Issue a three-download grant. Copy one file URL from the artifact list and use the same URL for disjoint ranges (fixture larger than 1 MiB):

   ```sh
   curl -fsS -r 0-1048575 "$FILE_URL" -o part1
   curl -fsS -r 1048576- "$FILE_URL" -o part2
   cat part1 part2 | cmp - "$ORIGINAL_FILE"
   ```

   Check the original download filename and one completion. Run two fresh full transfers concurrently. A fourth returns the exact exhaustion message and Summary still opens. In the harness also exercise overlapping ranges, suffix alone, disconnect, restart, empty file and simultaneous attempts at the last slot.
3. Select Tests, Console and Re-run. Open a failed case and masked plain output. Change an offered device choice and submit once. Verify cause text on the internal run, progress inside the holder page and zero additional queue items on refresh. Disable the job and repeat submission; the queue stays unchanged. Verify secrets never appear in forms, JSON or logs.
4. Enable Related, then finish a downstream deployment. Refresh and follow its folder-qualified address. Verify its result and enabled console/tests and deny file, queue and unrelated build URLs. Exercise cycles, missing runs, a newly unreadable-by-policy folder and an initially unreadable job.
5. Test both delivery channels, including two mail recipients, immediate delivery and deferred delivery for success, failure and abort. Verify provider responses render as text, private history stays private, failed attempts follow the retry schedule using a controlled clock, and revocation suppresses pending delivery. Verify Copy still works when a receiver is offline.
6. Remove the creator account, disable a single section, suspend and restore a folder, and revoke as owner. Check each nested route and API after every change against the [contract](contracts/shared-links.md). Restart, rename, move, delete and recreate the job with the same name and number; the deleted grant must return 404. Advance the fixture clock across expiry and keep/unkeep transitions. Verify admin filters, bulk revoke and ordinary-user denials.
7. Switch browser languages across English, French, German, Japanese, Korean, Brazilian Portuguese, Spanish and Simplified Chinese. Verify holder status, controls and error messages use Jenkins bundles with English fallback. Test fresh versus upgraded controller homes for rollout defaults and verify that audit events, usage payloads and request logs contain no usable link.
8. Poll 40 differently scoped links to one finished build every 30 seconds for 30 minutes, alternating JSON and HTML. Change section policy midway. Check every response against its grant and sample retained shared-content bytes after each round via heap profiling; require p99 below 64 MB. Record separate design-partner trials for manufacturer, lab and auditor, each unaided after delivery (SC-004/005).

For SC-001–003, follow a consenting partner cohort for 90 days after LTS. Record the fraction of initially anonymous-readable controllers removing that permission (target at least 30%), median time from starting the sharing workflow to first vendor view (under five minutes), and first-quarter sharing support tickets (fewer than ten). Collect trial timing and support counts separately from the controller's aggregate usage payload.
