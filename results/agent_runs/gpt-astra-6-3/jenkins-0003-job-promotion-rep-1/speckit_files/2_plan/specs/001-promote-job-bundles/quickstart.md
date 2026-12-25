# Validation guide

Run after implementation from the repository root with JDK 21 or 25, Maven and the build prerequisites in CONTRIBUTING.md. Use isolated test homes and synthetic secrets. Proposed test names below correspond to the planned suites.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core -Dtest='jenkins.promotion.*Test' test
mvn -am -pl test -Dtest='jenkins.promotion.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Check Surefire reports for executed tests in both modules. For interactive trials start two copies of the built WAR in separate terminals with distinct empty homes.

```sh
JENKINS_HOME="$PWD/target/dev-ci" java -jar war/target/jenkins.war --httpPort=8081
JENKINS_HOME="$PWD/target/prod-ci" java -jar war/target/jenkins.war --httpPort=8082
```

Complete setup on both, supply trusted HTTPS reverse proxies and matching root URLs, allow the two test origins, install instance identity, Folder, Credentials and compatible job plugins. Create source and target admins, a target creator, independent configurator, reader and named token user. Use the [contract](contracts/promotion.md) and [state model](data-model.md) for expected responses.

1. **Linked release.** Seed dev settlement-batch with a changed script path and synthetic Secret. Seed prod payments/settlement-batch with build 412, next number 413 and a workspace marker. Test dev-ci in payments. Verify fingerprints appear and browse fails until dev admin accepts prod. As a target-only lead preview one update, one masked secret change and the path change. Confirm, verify 412 and marker, then run 413 using the synthetic value without printing it. Repeat starting on dev with and without a prod session. Neither handoff applies.
2. **Offline.** Export ios-nightly and import under sandbox with one passphrase entry. Check missing credential, plugin version and unmatched label warnings. Verify denied secret export and invisible branch omission. In the Folder fixture transfer arcade with 312 jobs, mixed existing paths, views, properties and target-only jobs. Compare all eligible paths, secret usability and retained build state. Inspect and compare two exports per [bundle format](contracts/bundle.md).
3. **Failure matrix.** Try wrong passphrase, edited slot, duplicate, escaping and oversized entries, wrong descriptor and manifest mismatch. Expect no writes. Change a destination or revoke rights after preview. Require fresh confirmation or denial. Inject last-job load failure and restart during writes. Compare original XML, live settings, registrations, history and notifications before and after recovery. No partial success is acceptable.
4. **Review.** Protect release and submit a mixed nested batch with Create alone. Reject self-approval. Refresh twice after source edits and compare ID and deadline. Break connectivity or rotate keys and verify stale state. Restore trust and refresh. Add a path before approval and require new review. Then change only values and approve concurrently as independent reviewers. Expect one commit and distinct reviewed and applied diffs. Advance the fixture clock past seven days on another request. Verify expiry, rejection and pending cleanup. Test uploaded approval after 24 hours with the source offline.
5. **Automation and audit.** Send the same archive to ordinary and protected destinations with a named token. Store credentials in a private netrc file and a newline-free passphrase in a private file. Set PROD to the target HTTPS root.

```sh
for destination in sandbox release; do
  curl --fail-with-body --netrc-file ./private.netrc \
    -F bundle=@ios-nightly.jbundle -F 'passphrase=<passphrase.txt' \
    -F "destination=$destination" -F apply=true "$PROD/promotion/import"
done
```

Expect applied counts then an open ID. Omit apply for preview only. Exercise all five CLI commands, compare authorization outcomes, and check reader history, successful audit events, counters and median. Search responses, logs and history for the synthetic plaintext. Expect zero matches. Verify unsigned, stale and replayed controller calls fail.

## Release measurements

Time single-job unprotected trials from selection through success and require median below two minutes. At least four of five leads must identify changes and warnings and finish unaided. Require zero partial failures and distinct authorized approvers in all protected trials. Compare lost-secret copy ticket counts for two quarters before and after LTS release using the same classification, targeting at least 80% reduction. Report raw counts if baseline is zero.
