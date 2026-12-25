# Quickstart validation

Run these scenarios on the implemented weekly build. Use disposable controller homes and synthetic job secrets. For archive inventory checks, install an unzip utility. The build prerequisites are JDK 21 or 25 and Maven 3.9.6 or later.

## Build and start two controllers

Run from the checkout root with JAVA_HOME set to the build JDK and its standard cacerts password. The first command compiles the reactor and runs the planned promotion tests. The second produces the executable WAR.

```sh
mvn -pl test -am -Dtest='*Promotion*Test,*Bundle*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -am -pl war,bom -Pquick-build clean install
promotion_lab=$(mktemp -d)
# Disposable loopback TLS certificate. Each home still has its own Jenkins instance identity.
keytool -genkeypair -alias loopback -keyalg RSA -dname CN=localhost \
  -ext SAN=dns:localhost,ip:127.0.0.1 -validity 7 -storetype PKCS12 \
  -keystore "$promotion_lab/loopback.p12" -storepass changeit
keytool -exportcert -alias loopback -keystore "$promotion_lab/loopback.p12" \
  -storepass changeit -rfc -file "$promotion_lab/loopback.pem"
keytool -importkeystore -noprompt -srckeystore "$JAVA_HOME/lib/security/cacerts" \
  -srcstorepass changeit -destkeystore "$promotion_lab/trust.p12" \
  -deststoretype PKCS12 -deststorepass changeit
keytool -importcert -noprompt -alias loopback -file "$promotion_lab/loopback.pem" \
  -keystore "$promotion_lab/trust.p12" -storetype PKCS12 -storepass changeit
for port in 18080 18081; do
  JENKINS_HOME="$promotion_lab/$port" java -Djavax.net.ssl.trustStore="$promotion_lab/trust.p12" -Djavax.net.ssl.trustStorePassword=changeit -jar war/target/jenkins.war \
    --httpPort=-1 --httpsListenAddress=127.0.0.1 --httpsPort="$port" \
    --httpsKeyStore="$promotion_lab/loopback.p12" --httpsKeyStorePassword=changeit >"$promotion_lab/$port.log" 2>&1 &
done
```

Use separate browser profiles for the two localhost sessions. Trust the generated loopback certificate in both profiles. Finish setup at `https://127.0.0.1:18080/` (dev) and `https://127.0.0.1:18081/` (production). Set each controller URL accordingly. Permit these two test destinations in the administrator's network policy. Install Folders and equivalent Pipeline and fixture plugins on both instances. Give a release lead destination Create and Configure on the test items. Give a separate reviewer Configure on protected folders and appropriate ordinary apply rights. Create a dev account limited to ExtendedRead and a release automation token owned by the lead.

## Offline sandbox

1. On dev, create `ios-nightly` with a synthetic embedded password whose use a test build verifies without printing it. Export as a user with disclosure authority and set a passphrase through the confidential prompt. Inspect the downloaded archive with `unzip -l ios-nightly.jbundle` and `unzip -p ios-nightly.jbundle manifest.json`. Compare the inventory with the [bundle contract](contracts/bundle.md). Check that config XML can be inspected independently and that no readable file or diff contains the password.
2. On the destination sandbox folder, select **Import bundle**, upload the archive and enter the passphrase once. Preview should show one create. Leave the preview, verify that the job is absent, then repeat and apply. Run the new job and verify successful use of the password.
3. Export again as the ExtendedRead user and save the file as `ios-nightly-redacted.jbundle`. Confirm restricted fields are redacted and inaccessible descendants are absent, including their names. Import over the configured job and verify its working password survives. Preview in an empty folder and check that values requiring provisioning are identified.

## Linked release

1. On production, add dev under **payments → Promotion → Sources**, compare the displayed fingerprint with dev through an independent channel, then confirm. On dev, accept production's independently verified identity under **Trusted controllers** and grant access to the fixture subtree and its authorized secrets.
2. Create matching `settlement-batch` jobs. Record the last production build number, a run URL and a workspace file. Change the dev Jenkinsfile path and embedded password. As the lead, use **Promote from…** on production to preview. Verify one update, the path diff and a masked secret change. Apply, build and check the next consecutive number, old run, workspace file and password use. Repeat with unmodified content and verify unchanged rows and unchanged config file modification times.
3. Start the equivalent **Promote to…** flow on dev in a browser signed out of production. Authenticate on production. Check that arrival only preloads the preview and that applying needs a distinct authorized target submission.

## Protected review and automation

1. Protect a nested destination folder. Start an import at its parent that changes both a protected child and an ordinary sibling. Submit as the lead, including once through the token-authenticated import operation with `apply=true`. Each submission must yield an open request covering the entire selection with the token owner or signed-in user recorded. Verify that the sibling and child are unchanged and self-approval is denied.
2. For a linked request, edit a dev job, refresh as the requester and verify the same request ID and revised preview. Restart production against the same home. Approve as the separate reviewer. Check the original expiry, approval-time diff, applied diff and both identities against [the request model](data-model.md). Repeat approval and verify a single apply. Repeat with dev offline at approval, and with selection membership changed. Verify failure without mutation or a requirement for renewed review, respectively.
3. For an uploaded request, allow disposable staging to expire while the request remains open. Approve and verify the uploaded content by digest. Reduce the request lifetime for a fresh test request and verify expiry prevents apply.
4. Compare the CLI help and actual results with the [operation contract](contracts/interfaces.md). Use owner-only auth files containing `user:token`. For example, with `TARGET_AUTH` set to the target auth file path, run the following commands.

```sh
curl --cacert "$promotion_lab/loopback.pem" -fsS https://127.0.0.1:18081/jnlpJars/jenkins-cli.jar -o "$promotion_lab/jenkins-cli.jar"
java -Djavax.net.ssl.trustStore="$promotion_lab/trust.p12" -Djavax.net.ssl.trustStorePassword=changeit -jar "$promotion_lab/jenkins-cli.jar" -s https://127.0.0.1:18081/ -auth "@$TARGET_AUTH" help import-bundle
java -Djavax.net.ssl.trustStore="$promotion_lab/trust.p12" -Djavax.net.ssl.trustStorePassword=changeit -jar "$promotion_lab/jenkins-cli.jar" -s https://127.0.0.1:18081/ -auth "@$TARGET_AUTH" list-promotion-requests payments
# Use the redacted archive from the offline exercise for this passphrase-free call.
java -Djavax.net.ssl.trustStore="$promotion_lab/trust.p12" -Djavax.net.ssl.trustStorePassword=changeit -jar "$promotion_lab/jenkins-cli.jar" -s https://127.0.0.1:18081/ -auth "@$TARGET_AUTH" import-bundle payments --apply < ios-nightly-redacted.jbundle
```

## Scale, rollback and visibility

Use the integration fixture containing 312 jobs in nested folders with views and properties. Select a parent and one of its children. Verify each path appears once, existing runs and folder settings survive, and a target-only sibling remains. Capture item configuration digests and directory inventory before applying. Exercise a wrong passphrase, over-limit upload, load failure after an earlier write and an intervening configure by another user. Compare the resulting inventory and digests with the baseline, including the independently committed edit in the concurrency case.

Check masked audit entries and counters against the successful creates, updates, pulls and request outcomes. Remove read access to one item and verify that history no longer reveals it. Time repeated ordinary linked releases from selection to completion and compare their median with the two-minute target. The ticket-rate criterion requires post-release measurement over the two-quarter observation period.
