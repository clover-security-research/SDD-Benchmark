# Quickstart: Validating Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24

A run guide for proving the feature works. Interfaces are defined in [contracts/](contracts/);
entities in [data-model.md](data-model.md). No implementation is described here.

## Prerequisites

- JDK 21 or 25, Maven 3.9+, Node/Yarn as required by `CONTRIBUTING.md`.
- A folder type on the controller. Core has none: automated tests use `MockFolder` from the test
  harness; for manual runs install the Folders plugin in the development instance.
- For manual keyless tests without a real CI platform: any HTTPS host you control that serves
  `/.well-known/openid-configuration` and a JWKS (automated tests use a local test issuer instead).

## Build and automated checks

```bash
# build everything once
mvn -am -pl war,bom -Pquick-build clean install

# unit tests of the feature (no Jenkins instance)
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'

# functional tests of the feature
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**'

# regression: existing authentication suites must pass unmodified (SC-014)
mvn -pl test test -Dtest='ApiTokenPropertyTest,BasicHeaderProcessorTest,BasicHeaderApiTokenAuthenticatorTest,ApiCrumbExclusionTest,jenkins.security.apitoken.**,hudson.cli.**'

# style gates used by the repository
mvn spotless:apply && yarn lint
```

Expected: all green; no existing test file modified.

## Manual run

```bash
mvn -pl war hpi:run        # http://localhost:8080/jenkins/
```

Set *Manage Jenkins » System » Jenkins URL*, enable a security realm with two users
(`dana` = folder owner, `priya` = read only) and an authorization strategy that gives `dana`
Item/Read, Build, Cancel, Configure on folder `team-payments` and nothing on folder `other`.

### Scenario A — static token, least privilege (US1, SC-001, SC-002)

1. As `dana`: `team-payments` → *Service accounts* → *New* → name `deployer`, tick Item/Read,
   Item/Build, Item/Cancel → save. Create token "cron", 30 days; copy the value (`jsa_s1_…`).
2. Check:

   | Call (with `Authorization: Bearer $T`) | Expected |
   |---|---|
   | `POST job/team-payments/job/app/build` | 201, build cause "Started by service account team-payments/deployer" |
   | `POST job/team-payments/job/app/config.xml` | 403 |
   | `GET job/other/api/json` | 404/403 |
   | `GET manage/`, `GET computer/api/json`, `POST script` | 403 |
   | `GET api/json` | 200, lists only `team-payments` |
   | same build call with Basic `team-payments/deployer:$T`; CLI `-auth` with `build team-payments/app` | succeed |
   | `POST job/team-payments/service-accounts/create` with the token | 403 |

3. Reload the token page: the value is not shown. No user `team-payments/deployer` exists under *People*.
4. As `dana`, try adding Item/Delete → rejected, naming `team-payments → Item/Delete`.
5. As `priya`: pages are visible, every change is 403.

### Scenario B — keyless exchange and pull-request isolation (US2, US3, SC-004, SC-005)

1. As administrator: *Manage Jenkins » Security » Workload identity providers* → add the provider
   (preset, or your test issuer). Keys are listed as fetched.
2. As `dana`: add rule `main-deploys` — provider, Repository `brightline/payments-api`, Branch `main`.
3. Exchange (see [contracts/exchange-endpoint.md](contracts/exchange-endpoint.md)):

   | Identity token | Expected |
   |---|---|
   | push on `main` of the repository, audience = root URL | 200 with `token`, `expires_at`, `account`, `rule` |
   | same token again | 200 |
   | wrong audience / expired / bad signature / `alg: none` / `HS256` / unknown issuer | 401 `invalid_identity_token` |
   | other repository or branch; tag run | 403 `no matching rule` |
   | pull request targeting `main` | 403 `no matching rule` |
   | account name that does not exist (valid token) | 403 `no matching rule`; (invalid token) 401 |

4. Add rule `pr-checks` — Event `pull_request`, *Limit to* Item/Read + Item/Build on
   `team-payments/pr-checks`, lifetime 30 min. A pull-request token now exchanges, gets a **different**
   token from the `main` one, can build `pr-checks` and gets 403 on every other job.
5. Start a build with the exchanged token: the build page names account, provider, repository,
   branch, workflow and run id.

### Scenario C — immediate shut-off and restart (US4, US9, SC-006, SC-010)

1. Hold one static and one exchanged token. Click *Disable*. Next request with either: 401.
   New exchange: 403.
2. Re-enable: static token works; the earlier exchanged token does not; a new exchange works.
3. Remove Item/Build from the scope: next build call with an existing exchanged token is 403.
4. Edit a rule's Branch: tokens issued through it are refused. Delete the account and recreate the
   same name: old tokens are refused.
5. Issue a token, restart the controller (`Ctrl-C`, `mvn -pl war hpi:run`): the token still works;
   an account disabled before the restart is still refused.
6. Lower the maximum lifetime below a token's age: it is refused.

### Scenario D — debugging without an administrator (US5, SC-011, SC-012)

1. Cause a `no matching rule`. As `priya`, open *Exchange history*: the entry shows claims,
   normalized values and the failed condition per rule; no token or signature anywhere.
2. *Test again* → still no match; after `dana` fixes the rule → match shown; no token issued
   (active tokens panel unchanged).
3. Paste an expired identity token into the *Rule tester*: "expired" is reported and the rule
   evaluation is still displayed.
4. Search `$JENKINS_HOME` and the log for `jsa_` and for the identity token's signature segment:
   no hits.

### Scenario E — shared folder, restricted sub-folder (US6, SC-003)

Give `dana` Read+Build on `platform/shared-deploy`, but no access to `platform/shared-deploy/secret`.

1. *Add folder* lists `platform/shared-deploy`, not folders `dana` cannot read. Tick Read + Build → saved.
2. Ticking Configure there → rejected, naming folder and permission. Posting a hidden folder's
   name → same message as a non-existent folder.
3. Token: builds `platform/shared-deploy/k8s-rollout`; 403/404 on `…/secret/*`; can reach the
   granted folder through `job/platform/` but cannot build or configure anything in `platform` itself.
4. An owner of `platform/shared-deploy` sees `team-payments/deployer` on their tab and removes the
   grant; the token loses that access at once.
5. Rename `team-payments` → accounts appear under the new id and keep working (Bearer); delete the
   folder and create a new one with the same name → no accounts, old tokens refused.

### Scenario F — providers, limits, mirrored repository (US7, US8)

1. Adding an `http://` issuer, a duplicate, an unreachable host, or one whose metadata names
   another issuer is rejected with the reason.
2. With maximum 12 h: rule lifetime 13 h or 10 min is rejected.
3. One rule listing two providers issues tokens for both; a third registered provider with the
   same repository name gets `no matching rule`.
4. Remove a provider: its exchanges fail and tokens issued through it are refused.
5. Switch the feature off: every service-account token and exchange is refused; human logins and
   user API tokens are unaffected.

### Scenario G — load shape (US9, SC-007 – SC-009)

Covered by automated tests (`ExchangeLoadTest`, `TokenCheckNoIoTest`): 256 exchanges for one run
within a minute all succeed and yield one token; a second run gets another; exchange p95 < 150 ms
with warm keys; token checks perform no file access (asserted by counting `XmlFile` reads/writes
and by a read-only `$JENKINS_HOME/jobs` during the check loop).

### Scenario H — import a bot user (US11)

*Manage Jenkins » Service Accounts » Import from user*: pick a user with Build+Read in a folder and
Overall/Administer → proposed scope contains only the item permissions; nothing exists until
confirmed; the user is unchanged and the reminder to revoke its tokens is shown.

## Done when

Every scenario above behaves as stated, the feature's unit and functional tests pass, and the
regression command passes with no existing test modified.
