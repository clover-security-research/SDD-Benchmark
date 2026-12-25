# Quickstart: Checking Shared Build Links

Needs JDK 21 or 25 and Maven 3.9.6+ (see `CONTRIBUTING.md`). Contracts: [holder](contracts/holder-http.md),
[signed-in](contracts/management-http.md), [CLI](contracts/cli-and-extensions.md).

## Automated checks

From the repository root:

```sh
mvn -am -pl war,bom -Pquick-build -Dmaven.test.skip=false -DskipTests clean install
mvn -pl core test -Dtest='jenkins/share/**'
mvn -pl test test -Dtest='jenkins/share/**,ResourceDomainTest,SuspiciousRequestFilterTest'
yarn test && yarn lint
mvn spotless:check
```

Expected: all pass.

## Run it

```sh
java -Djenkins.share.ShareLinks.enabled=true -jar war/target/jenkins.war --httpPort=8080
```

Turn on security, install the JUnit and Mailer plugins, and enable the feature in **Manage Jenkins → Shared Build Links**. Create a
freestyle job `firmware` that archives `fw.bin`, records a JUnit report, and has a string, a choice and a password parameter. Build it.

```sh
J=http://localhost:8080; A=admin:<api-token>
share() { curl -s -u "$A" -H 'Content-Type: application/json' -d "$1" "$J/job/firmware/1/share/create" | jq -r .url; }
```

## Scenarios

| # | Do | Expect |
|---|----|--------|
| 1 | `L=$(share '{"label":"QA","sections":["console"]}')`, open `$L` in a private window | Summary and Console; no login, sidebar or search. `${L}tests/`, `${L}artifacts/` and `${L}api/` return 404 |
| 2 | Make a second link without Console; request both in turn, page and `api/json` | The second never contains console text |
| 3 | `curl -d '{"label":"x"}' -H 'Content-Type: application/json' $J/job/firmware/1/share/create` without signing in | 403 |
| 4 | Revoke link 1 on the build page, reload it | 410, no build name |
| 5 | Share Artifacts with `"downloadLimit":1`; run `curl --limit-rate 1M -O "${L}artifacts/fw.bin"`, stop it, resume with `-C -` | Completes; one download used. A new download returns 403 with the message from the spec |
| 6 | With limit 1, start five downloads at once | One succeeds |
| 7 | Have `firmware` trigger `scan`; share Related builds; follow the link, then change the job or number in the URL | `scan` opens under the same link; other builds return 404 |
| 8 | Turn sharing off for `scan` | It disappears; its address returns 404 |
| 9 | Share Re-run; run with another choice, then POST a choice not in the list | First: new build with the cause text from FR-035. Second: 400, nothing queued |
| 10 | Send test to `http://127.0.0.1:8080/` | Refused; no request arrives |
| 11 | Restart Jenkins | Links, revocations and download counts unchanged |
| 12 | Search the Jenkins log and `share-links/` for the identifier in `$L` | Not found |
| 13 | Set a resource root URL and share again | URL uses it and is styled; `/job/firmware/` there returns 404 |

## Manual checks before release

- A Pipeline job using the `build` step appears in Related builds.
- Slack, Teams, Mattermost and Google Chat each show the card correctly, and a label with `@here` or `<!channel>` alerts nobody.
- A 3 GB file interrupted and resumed five times uses one download (SC-006).
- 40 links to one build, each polled every 30 seconds: 95% of responses under 1 second; `BuildContentCache` under 64 MB (SC-007).
- Holder pages with a keyboard, a screen reader, a narrow screen and dark mode.
