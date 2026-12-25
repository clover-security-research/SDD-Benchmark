# Quickstart: validating Job Bundles & Promotion

## Prerequisites

- JDK 21 or 25, Maven as required by the root `pom.xml`, Node.js 24 or later with Corepack.
- For the manual scenarios: two controllers with `cloudbees-folder`, `credentials`, `matrix-auth` and `instance-identity`.

## Build and automated checks

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core -Dmaven.test.skip=false -Dtest='jenkins/promotion/**/*Test' test
mvn -pl test -Dmaven.test.skip=false -Dtest='jenkins/promotion/**/*Test' test
yarn install && yarn lint && yarn test && yarn build
mvn spotless:check
```

All commands succeed. Run the suites on both JDKs: `CheckedConnectionTest` covers the JDK assumptions in [research R10](research.md#r10-outgoing-connections-and-address-checks).

## Two local controllers

```bash
JENKINS_HOME=/tmp/dev-ci  java -jar war/target/jenkins.war --httpPort=8081 --prefix=/dev
JENKINS_HOME=/tmp/prod-ci java -jar war/target/jenkins.war --httpPort=8082 --prefix=/prod
```

Run each in its own terminal. Set the Jenkins URL on both. As loopback is refused by default, first confirm that adding the source fails with *forbidden address*, then allow `127.0.0.1` on prod-ci. Use different host names (for example two hosts-file entries) for scenario 4, since cookies are shared across ports.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Export a dev folder with nested jobs and a stored password; import on prod using the UI | Preview changes nothing; after apply, the job builds using the password |
| 1a | Change the job on dev and import again after several prod builds | One update; build history and next number kept |
| 1b | Alter one byte of the bundle, then use a wrong passphrase | Same rejection for both; no preview |
| 1c | Import several items, one of a type whose plugin is missing on prod | Preview warns; apply names the failed item and leaves none of the changes |
| 2 | Add dev-ci to `payments/`, accept prod's fingerprint on dev, share a folder, use **Promote from…** | Only shared items listed; the import completes |
| 2a | Use the API to pull an unshared item and a non-existent item | Identical responses |
| 3 | Protect `release/`; import as an administrator, then try to approve | A request is created; self-approval refused |
| 3a | Change the source job after review, then approve as a second user | Nothing lands; request reopens with a new preview |
| 4 | Sign out of prod, then use **Promote to…** on dev | Sign-in, then the preview |
| 5 | Run the CLI example in [cli.md](contracts/cli.md) with an API token | Per-item results; exit code 16 for a protected folder |
| 5a | POST an import using only a session cookie | 403 |
| 6 | View history with Item/Read, then with Item/ExtendedRead | Changes visible only to the second user |
| 7 | Kill the process during a large import, then restart | Every item matches its earlier state and none built |
| 8 | Export and import 312 jobs in nested folders | Completes; other pages stay responsive |

## Secret leak check

Use a distinctive password, for example `CANARY-7f3a-promotion`, through scenarios 1–3. It must not appear in exported files, logs, or `$JENKINS_HOME`:

```bash
unzip -p arcade.jbundle | grep -c 'CANARY-7f3a' ; grep -r 'CANARY-7f3a' /tmp/dev-ci /tmp/prod-ci
```

Expect a count of `0` and no other output. Exclude build logs if the test job prints its password itself.
