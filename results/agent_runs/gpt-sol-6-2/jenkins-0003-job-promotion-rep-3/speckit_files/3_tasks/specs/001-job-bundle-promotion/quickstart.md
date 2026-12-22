# Validation quickstart

Run these checks after implementing the planned interfaces. Use JDK 21 or 25 and Maven 3.9.6+, with two isolated controller homes. Install compatible Folder, Credentials and Instance Identity plugins and the authorization strategy needed to assign item permissions. Use existing test plugin dependencies as the starting compatibility set.

```sh
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME="$PWD/war/target/promotion-dev" java -jar war/target/jenkins.war --httpPort=8081
```

In a second terminal, start the target.

```sh
JENKINS_HOME="$PWD/war/target/promotion-target" java -jar war/target/jenkins.war --httpPort=8082
```

Configure approved HTTPS roots for linked checks using TLS frontends for the test controllers. Create source and target folders, a release lead, a distinct reviewer and an automation user with an API token. Include an existing target job with at least one completed build and a recorded workspace and next build number. Use disposable test secrets and protected passphrase input. Command names and results follow the [interface contract](contracts/interfaces.md).

```sh
curl -fsS http://localhost:8081/jnlpJars/jenkins-cli.jar -o /tmp/promotion-cli.jar
java -jar /tmp/promotion-cli.jar -s http://localhost:8081/ -auth @source-auth export-job-bundle dev/example > /tmp/example.jbundle
java -jar /tmp/promotion-cli.jar bundle-inspect /tmp/example.jbundle
java -jar /tmp/promotion-cli.jar -s http://localhost:8082/ -auth @target-auth import-job-bundle sandbox < /tmp/example.jbundle
```

Use local permission-restricted auth files containing the test user and token. The last command returns a preview ID. Apply it with `apply-job-bundle sandbox PREVIEW_ID`. Repeat with `--apply` on import using the automation user.

| Scenario | Expected result |
|---|---|
| Linked pull | Verify source fingerprint, accept a constrained source grant and select an allowed job with **Promote from…**. Preview shows masked comparison, then apply retains the target build, next number and workspace. Out-of-scope paths remain undisclosed. Revoke trust and verify further pulls and outstanding linked applies fail. |
| Nested migration | Export and import 312 authorized nested jobs in one bundle. Include a hidden descendant, supported embedded secret and credential ID. Confirm hierarchy and redaction, authorized offline inspection, target secret usability, missing credential warning and preservation of existing omitted target secret values. |
| Protected review | Protect nested destination ancestors. Request apply from UI and CLI or remote automation. Verify no change before review, denial for self-approval and partial reviewer rights, and success for a distinct reviewer authorized on all protected folders. Edit linked configuration without changing names and confirm fresh review is required. Exercise expiry and restart while a request is pending. |
| Handoff | Choose **Promote to…** from the source and open the handoff in a signed-out target session. Confirm access checks and explicit POST before preview, with no destination changes until apply. Verify replay fails. |
| Automation and audit | Apply as automation in an unprotected folder and inspect history and counters. Deny an account missing Create or Configure. Verify history hides restricted source and configuration details and attributes successful changes to automation and reviewers. |
| Failure and concurrency | Exercise invalid or oversized archives, wrong passphrase, missing type, invalid paths and expired artifacts. Inject an item-load failure after earlier writes, including a failed item with live changes. Verify exact restoration and absence of committed audit. Race an edit, overlapping apply and duplicate approval. Restart with an interrupted apply and verify journal recovery. |

Run the affected reactor test suites without the quick-build profile.

```sh
mvn -pl cli,core,test -am test
```

Capture routine promotion timings from action open to completion and verify the median is below two minutes. Observe five representative release leads and record whether at least four complete the linked workflow on their first attempt. Record the pre-release quarterly average for `secrets/lost-after-copy` support tickets and compare it with the quarterly rate after two LTS quarters against the 80% reduction target.
