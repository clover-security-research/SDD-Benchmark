# Quickstart: Validating Job Promotion

Contracts: [HTTP](./contracts/http-api.md), [CLI](./contracts/cli.md), [protocol](./contracts/controller-protocol.md), [bundle](./contracts/bundle-format.md).

## Prerequisites

JDK 21 or 25, Maven as required by the root `pom.xml`, `curl`, `unzip`. Run commands from the repository root.

## Automated checks

```sh
mvn -am -pl war,bom -Pquick-build clean install          # WAR
mvn -pl core test -Dtest='jenkins.promotion.*Test'       # unit tests
mvn -am -pl war,bom -Dmaven.test.skip=false -DskipTests install
mvn -pl test test -Dtest='jenkins.promotion.*Test'       # one and two controller tests
yarn lint && yarn test                                   # front end
mvn spotless:check
```

All must pass. The two-controller and crash tests use `RealJenkinsExtension` and set the loopback test property.

## Two controllers by hand

```sh
LB="-Djenkins.promotion.OutboundAddressPolicy.allowLoopback=true -Dhudson.security.ExtendedReadPermission=true"
JENKINS_HOME=/tmp/dev  java $LB -jar war/target/jenkins.war --httpPort=8081 --prefix=/dev
JENKINS_HOME=/tmp/prod java $LB -jar war/target/jenkins.war --httpPort=8082 --prefix=/prod
```

Item/ExtendedRead is off by default in Jenkins; the second property enables it. Without it, only users with Item/Configure can export.

Install the Folder, Credentials, Instance Identity and Matrix Authorization plugins on both. Set each root URL. Use different host names for the two (for example `localhost` and `127.0.0.1`), because cookies are shared between ports of one host. On prod create folder `payments`, and users `lead` (Create on `payments`, Configure on its jobs), `approver` (Configure and Create on `payments` and `payments/release`) and `viewer` (Read only).

| # | Do | Expect |
|---|---|---|
| 1 | On dev, export a freestyle job that has a password parameter, with a 14-character passphrase. `unzip -p job.jbundle` | No password and no `{AQ…}` value in the output |
| 2 | Import into prod's `payments`, then leave the preview | No item created |
| 3 | Import again and apply; build | Build gets the password |
| 4 | Change the job on dev, import and apply again | Same build history, next number and workspace; history page has two entries |
| 5 | Export as a user with ExtendedRead only | Secrets withheld and the item is named; updating prod keeps its password |
| 6 | Change one byte of a config inside the zip; use a wrong passphrase | Both refused |
| 7 | Import a job over an existing one as a user with Create but not Configure | Row not permitted; apply refused |
| 8 | On prod add source `dev-ci`; accept on dev with scope one folder | Only that folder can be browsed. After revoking, the next pull is refused |
| 9 | **Promote from… → dev-ci**, preview, then edit the job on prod, then apply | Nothing applied; new preview |
| 10 | On dev **Promote to… → prod-ci** while signed out of prod | Sign-in, then the preview; nothing changed until Apply |
| 11 | From a page on another origin, POST a form to `payments/promotion/import` with `apply=true` | 403; no item and no request |
| 12 | Protect `payments/release`; import at `payments` with one item under `release` as an administrator | Whole import becomes a request; that administrator cannot approve it |
| 13 | Change only the password on dev, then approve | Not applied; request open with a new preview; second approval applies it |
| 14 | Add a source with URL `http://169.254.169.254/` | Refused; no content shown |

## Failure and scale

- **Restart**: `ImportCrashTest` halts the controller after each step of an apply and restarts it. The item tree and every `config.xml` must equal the earlier state, or the complete new state once committed.
- **Scale**: `LargeFolderTest` exports and imports 312 nested jobs and polls another page meanwhile. The trees must match and the page must keep responding.
- **Permissions**: `PromotionPermissionTest` runs each address and command as every persona. It fails if a new web method is not in its table.
