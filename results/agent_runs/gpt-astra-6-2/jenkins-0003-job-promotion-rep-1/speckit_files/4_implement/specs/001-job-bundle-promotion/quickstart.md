# Validate job promotion

Run these scenarios against the implemented feature from the repository root. The two controllers need separate homes, controller identities and authenticated users. Install compatible folder, credentials and instance identity plugins on both and enable the extended-read permission for the redaction trial.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mkdir -p target/promotion-trial/{dev,prod}
JENKINS_HOME="$PWD/target/promotion-trial/dev" java -jar war/target/jenkins.war --httpPort=8081
# In a second terminal
JENKINS_HOME="$PWD/target/promotion-trial/prod" java -jar war/target/jenkins.war --httpPort=8082
```

For the linked trials, front each loopback port with a distinct HTTPS endpoint using certificates trusted by both controllers. Set the Jenkins root URLs to these endpoints. Complete setup on each controller. Create dev/payments/settlement-batch with a password parameter, an ordinary setting and a credential ID absent from prod. Create a corresponding production job, retain a successful build and workspace marker and record the exact next build number. Give the release lead create/configure rights and the reviewer configure rights on the protected folder. Use dedicated local test identities and configure the allowed peer destinations explicitly.

| Trial | Actions and expected observations |
| --- | --- |
| Disconnected transfer | Export once with recoverable-secret authority and a passphrase, once as an extended-read user. Run the inspection command, and use the archive commands below. Preview both under sandbox. Verify the credential warning and omission list. Apply the authorized file and validate the password in a build without printing it. Import the redacted copy over an existing value and verify that value survives. |
| Production pull | Add dev-ci on the target folder, test its URL and compare the displayed fingerprint out of band. On dev accept the target fingerprint, source subtree and secret-transfer scope. In prod choose Promote from…, select the job and inspect the ordinary and masked changes. Before applying, verify the old config. After apply, build at the recorded number, open the prior build and check the marker. Time from opening the action to completion across repeated trials. |
| Protected release | Protect the production ancestor. Submit from above that folder and confirm the whole batch stays pending. Try self-approval. Change a source secret and approve as reviewer. Expect a revised preview requiring another decision. Refresh the same request, verify original expiry, approve and retry approval. Verify one commit, both participants and reader-filtered history. Repeat with revoked requester rights and an expired request. |
| Browser handoff | Start Promote to… on dev, open the handoff signed out of prod and sign in as the lead. Confirm the selected path and destination. Leave the preview and verify no write. Reopen and deliberately apply. |
| Folder split | Import a generated fixture containing games/arcade, nested folder settings and 312 jobs. Count descendants and compare relative paths. Repeat with a harness-injected late load failure. Compare original item identities, configuration bytes and build records, then check that every created path is gone. Race a normal edit and a second apply against rollback and verify each acknowledged edit survives. |
| Script | Use the authenticated remote examples/fields in the [interface contract](contracts/interfaces.md) with an API token. Submit apply=true to open and protected destinations and verify applied versus pending results and the token owner. Remove configure rights on one batch member and check the operation denies the whole batch without returning its config. |

```sh
unzip -l trial.jbundle
unzip -p trial.jbundle manifest.json
# Run the planned promotion harness suite once implemented
mvn -pl test -am '-Dtest=*Promotion*Test,*Bundle*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Include harness cases for wrong passphrase, invalid entry names, duplicate destinations, changed peer identity, expired signed messages, refused redirect and unavailable fresh pull. Restart during a batch and during pending review. Verify recovery and staging expiry with a controlled clock. Inspect history, logs, diagnostics and audit events for accidental secret disclosure. For the wire-level fixtures and durable-state expectations see the [bundle contract](contracts/bundle.md) and [data model](data-model.md).
