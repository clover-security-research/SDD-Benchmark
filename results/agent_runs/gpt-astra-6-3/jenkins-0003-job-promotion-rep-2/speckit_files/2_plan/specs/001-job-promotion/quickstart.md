# Validate job promotion after implementation

Use JDK 21, Maven and the frontend prerequisites in CONTRIBUTING.md. From the repository root build the controller and run the planned promotion tests.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='*Promotion*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

For paired trials run the built WAR in separate terminals with disposable homes. Configure distinct HTTPS reverse proxy roots and Jenkins URLs, instance identities, Folders, Credentials and matching job plugins. Create an admin, release lead, reader, independent reviewer and automation account. Use synthetic secrets.

```sh
JENKINS_HOME="$PWD/target/dev" java -jar war/target/jenkins.war --httpPort=8081
JENKINS_HOME="$PWD/target/prod" java -jar war/target/jenkins.war --httpPort=8082
```

1. In production configure a folder source, compare both fingerprints independently and accept the target and scope in development. Test proxy and permitted redirects. Verify bad identity diagnostics are bounded and redacted. Rotate a key and confirm pulls stop until renewed acceptance.
2. Promote settlement-batch with a changed script path and password. Check masked differences before confirming. Compare build 412, next number and workspace marker before and after. Repeat for unchanged rows and no new history. Check importer attribution and audit event.
3. Export arcade with 312 jobs and nested views using full authority. Import offline with one passphrase. Check hierarchy, working secrets, unresolved ID, older plugin and unmatched label warnings. Repeat as ExtendedRead only and verify omissions preserve existing secrets. Reject corrupt, oversized and wrong-password inputs. Inject last-row failure and restart via harness. Compare full inventory and original XML per [recovery rules](data-model.md).
4. Protect a child and import through its ancestor. Submit as reader, reject self-approval, refresh twice, change source content and race two reviewers. Expect one commit with both versions. Repeat with changed membership, target edit, expiry and disconnected source. Expect no writes. Verify staged cleanup preserves pending uploads.
5. Start Promote to signed out and signed in. Require target login where needed and stop at preview. Exercise [script and CLI routes](contracts/promotion.md) with authorized and denied users. With PROD set to the target URL and AUTH_FILE pointing to a private user:token file and NETRC_FILE pointing to a private curl netrc for the same account, use a redacted fixture with no required secrets.

```sh
curl -fsS "$PROD/jnlpJars/jenkins-cli.jar" -o target/jenkins-cli.jar
java -jar target/jenkins-cli.jar -s "$PROD" -auth "@$AUTH_FILE" promotion-inspect < demo.jbundle
java -jar target/jenkins-cli.jar -s "$PROD" -auth "@$AUTH_FILE" promotion-import sandbox < demo.jbundle
curl -fsS --netrc-file "$NETRC_FILE" -F bundle=@demo.jbundle -F apply=true "$PROD/job/sandbox/promotion/import"
```

Expect preview only from CLI import and an attributed commit from the script. Repeat the script against a protected folder for a pending ID. Check counters, filtered history and logs for accidental disclosure.

Record median linked selection-to-completion under two minutes and at least four of five leads independently completing and interpreting review. Require zero partial writes or unrelated changes and distinct authorized participants for every protected apply. Compare lost-secret tickets for the two quarters following LTS with the preceding two quarters for an 80% reduction.
