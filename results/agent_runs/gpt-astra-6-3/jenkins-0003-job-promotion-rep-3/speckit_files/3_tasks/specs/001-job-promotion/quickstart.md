# Validation after implementation

Use JDK 21, Maven, the repository frontend prerequisites and disposable Jenkins homes. From the repository root run the planned suites and build the WAR.

```sh
mvn -pl core -am -Dtest='Promotion*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl test -am -Dtest='Promotion*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war -am -DskipTests package
export JENKINS_HOME="$(mktemp -d)"
java -jar war/target/jenkins.war --httpPort=8080
```

Repeat the last two commands in another shell on port 8081. Configure separate HTTPS roots through a test proxy and permit both roots in outbound policy. Install compatible Folders, Instance Identity, Credentials and Pipeline plugins. Use distinct admin, lead and reviewer accounts. Use synthetic secrets only.

1. On dev create settlement-batch with a changed pipeline path and one embedded secret. On prod seed its counterpart with build 412, next number 413 and a workspace sentinel. Give lead prod Create and Configure only. Add dev-ci in prod folder Sources, compare fingerprints and accept on dev with scoped secret sharing. Follow [linked flow](contracts/interfaces.md). Verify a single masked update, unchanged files before confirmation, usable secret afterward and preserved local state. Repeat for unchanged and no extra history.
2. Export a nested folder fixture with 312 jobs. Run `unzip -p team.jbundle manifest.json` and compare with [bundle layout](contracts/bundle.md). Import below another parent with one passphrase. Verify paths, folder views, new numbering, unrelated siblings and every secret via test consumers. Repeat with ExtendedRead only, missing plugins, inaccessible credentials and unmatched labels. Verify omissions and warnings without disclosure.
3. Protect an ancestor. Submit as Create-only lead, reject self-approval, restart and advance harness clock past temporary cleanup. Refresh twice, then change source content. Approve concurrently as authorized reviewer. Expect one commit with both versions and actors. Repeat with changed membership, expired deadline, lost rights and stale target. Verify [state rules](data-model.md) and zero writes.
4. Start Promote to… signed in and signed out. Verify login, denial and preview-only handoff. Exercise token upload and pull with default and explicit apply on ordinary and protected paths. Compare CLI JSON and token attribution. Check audit events, metrics and logs for disclosure.
5. In harness tests inject late onLoad failure and restart during commit. Compare live and disk state for every touched item including the failing one. Require zero partial imports and no success event. Test bad passphrase, modified slots, invalid paths, expansion limits, replay, blocked redirects and rotated identity.

Measure selection-to-confirmed-apply medians separately for jobs and folders excluding approval wait. Require both below two minutes and at least four of five leads to interpret changes and finish independently. After LTS compare quarterly lost-secret tickets against 13.5, targeting at most 2.7 by the second quarter.
