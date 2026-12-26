# Quickstart: Validating Shared Build Links

Proves the feature end to end. Expected responses are in [contracts/](contracts/), states and limits in [data-model.md](data-model.md).

## Prerequisites

- JDK 21 or 25 and Maven. The Maven build installs Node and Yarn.
- Plugins on the test controller: JUnit, Mailer, Folders, Matrix Authorization, Pipeline.

## Build and automated tests

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core test -Dtest='jenkins.share.**'
mvn -am -pl test test -Dtest='jenkins.share.**,CreateShareLinkCommandTest' -Dsurefire.failIfNoSpecifiedTests=false
yarn test && yarn lint
mvn spotless:check
```

`quick-build` skips compiling tests, so run the test commands without that profile.

## Manual setup

1. Start: `mvn -pl war hpi:run`. Jenkins is at <http://localhost:8080/jenkins/> with `war/work` as `JENKINS_HOME`.
2. Set the Jenkins URL. Remove all anonymous permissions.
3. Under **Manage Jenkins → Security**, check that sharing is on for the new installation.
4. Create users `alice` (read, build), `bob` (read) and `owner` (configure).
5. Create a parameterized job `firmware` with a string, a choice and a password parameter, that archives a file of about 100 MB and publishes JUnit results. Let it trigger `scan`, and `scan` trigger `deploy`. Create an unrelated job `secret`.

Use a private window without a session as the link holder.

## Scenarios

| # | Story | Do | Expect |
|---|---|---|---|
| 1 | US1 | `alice` shares with Console, 7 days | URL and Copy button. The holder sees Summary and Console only, with no login link, sidebar or search |
| 2 | US1 | Holder opens `/tests/`, `/artifacts/`, `/related/`, `/rerun`, `/api/json?depth=5`, `/console/../../../job/secret/` | 404 for sections; JSON has only summary and console; nothing about `secret` |
| 3 | US1 | Two links to the build, opened alternately | Each shows its own label and sections |
| 4 | US2 | Revoke after viewing, then reload | 410 at once, without build details |
| 5 | US2 | Turn sharing off for the job, folder and controller in turn, then on | 410 each time, working again afterwards |
| 6 | US2 | Create a 20-day link, lower the maximum to 7, then raise it to 30 | Expiry becomes 7 days after creation and stays there. Refusal after expiry is covered by automated tests with a controlled clock |
| 7 | US3 | Limit 1: `curl --limit-rate 5M -OJ`, stop it halfway, repeat with `-C -` | Completes, one download used. A new request gets 403 with the message |
| 8 | US3 | Limit 1: two full downloads at once; then on a new link, all but the last byte twice | One succeeds, the other gets 403; the second repeat gets 403 |
| 9 | US3 | Restart Jenkins after a used-up limit | Still used up |
| 10 | US4 | Link on `firmware` with Related builds | `scan` and `deploy` reachable. `/related/secret/1/` and `/related/nothing/1/` give identical responses |
| 11 | US4 | Share `scan`, where `firmware` also triggered a second job | The second job is neither listed nor reachable |
| 12 | US5 | Holder changes the choice and runs again | One new build with the shared-link cause; the password value never appears in the page source |
| 13 | US5 | `curl` POST with an invalid choice, and with `param.<password name>` | 400, nothing queued. `GET /rerun` never queues |
| 14 | US5 | `bob` creates a link with `rerun` by dialog, REST and CLI | Unavailable, 403, exit code 6 |
| 15 | US6 | Send test to an unapproved host, and to an approved one that redirects elsewhere | No request to the first. The redirect is not followed and is reported |
| 16 | US6 | **Send when finished**, then abort the build | Delivered. After revoking first instead, nothing is sent |
| 17 | US7 | Create by REST with an API token and by CLI | URL returned; same limits as the dialog |

REST and CLI examples:

```bash
curl -u alice:$TOKEN -d label=Acme -d section=console -d days=7 "$JENKINS/job/firmware/1/share/create"
java -jar jenkins-cli.jar -s "$JENKINS" -auth alice:$TOKEN create-share-link firmware 1 -label Acme -section console -days 7
```

## Secrets check

After the scenarios, with a link's id in `$ID` and a webhook address in `$HOOK`:

```bash
grep -rF -e "$ID" -e "$HOOK" "$JENKINS_HOME"
```

Expect no matches, including in log files. A pending delivery holds both only in encrypted form.

## Resource root URL

Set a resource root URL on a second host name and repeat scenarios 1, 7 and 12. New links use the second host, and the same id works on both. Other Jenkins addresses on the second host still give 404.

## Load (SC-008)

40 links to one finished build with a 10 MB log, each polling `/api/json` every 30 seconds for an hour while builds run. Expect 95% of responses within 1 second, at most 64 MB of cached content, and at most 2% lower build throughput than without polling.
