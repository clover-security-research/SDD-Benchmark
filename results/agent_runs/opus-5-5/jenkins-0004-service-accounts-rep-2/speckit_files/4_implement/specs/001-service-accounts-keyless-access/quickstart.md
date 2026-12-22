# Quickstart & Validation Guide: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. Contracts: [exchange endpoint](./contracts/exchange-endpoint.md),
[token formats](./contracts/token-formats.md), [UI routes](./contracts/http-ui-routes.md),
[CasC](./contracts/casc-schema.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 (or 25), Maven 3.9+, Node/Yarn per `CONTRIBUTING.md` (the build downloads them).
- `curl` and `jq` for manual checks.
- For live keyless checks: a GitHub repository with Actions and/or a GitLab project, and a Jenkins root URL that
  the CI runner can reach over HTTPS (e.g. a tunnel). Automated tests do **not** need this: they use an in-process
  fake OIDC issuer.

## 1. Automated validation

```bash
# Unit tests (JWS verification, claim normalization, globs, PR guard, token codecs, ScopedACL)
mvn -pl core -am test -Dtest='jenkins.security.serviceaccounts.**' -Dsurefire.failIfNoSpecifiedTests=false

# Functional tests: one test class per user story, plus restart, CLI and concurrency tests
mvn -pl test -am verify -Dtest='jenkins.security.serviceaccounts.**' -Dsurefire.failIfNoSpecifiedTests=false

# Front-end unit tests and lint
yarn test && yarn lint

# Formatting / static analysis gates used by CI
mvn spotless:check -pl core,test && mvn -pl core spotbugs:check
```

Expected: all green. The story-level test classes map to the spec as follows (names are the plan's, see
`plan.md` → Project Structure):

| Spec | Test class (`test/src/test/java/jenkins/security/serviceaccounts/`) |
|---|---|
| Story 1, 2, FR-001–FR-006, FR-029 | `ServiceAccountScopeTest`, `ServiceAccountManagementPermissionsTest` |
| Story 3, 4, 6, FR-020–FR-027 | `TokenExchangeTest`, `PullRequestGuardTest`, `MultiProviderRuleTest` |
| Story 5, FR-007, FR-030 | `RevocationTest` |
| Story 7, FR-034–FR-036 | `ExchangeHistoryTest`, `RuleTesterTest` |
| Story 8, SC-008 | `ExchangedTokenRestartTest` (`JenkinsSessionExtension`) |
| Story 9, SC-007 | `MatrixFanOutTest` (256 concurrent exchanges) |
| Story 10, FR-013–FR-015 | `WorkloadIdentityConfigurationTest` |
| Story 11, FR-041 | `ImportFromUserTest` |
| FR-002/FR-003 edge cases | `ServiceAccountLoginGuardTest` |
| FR-028 (CLI HTTP + WebSocket) | `ServiceAccountCliTest` |
| FR-031, SC-009 | `HotPathNoIoTest` (asserts no `XmlFile` read/write during 4,000 authenticated calls) |
| FR-032 | `ServiceAccountCauseTest` |

## 2. Manual walkthrough on a development instance

```bash
mvn -am -pl war,bom -Pquick-build clean install     # build the WAR (see CONTRIBUTING.md)
# While the feature flag still defaults to false on the development branch, enable it for the forked JVM:
JAVA_TOOL_OPTIONS=-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true mvn -pl war hpi:run
```

Jenkins is served at <http://localhost:8080/jenkins/> with `war/work` as `JENKINS_HOME`.

1. Install the **Folders** plugin and **Matrix Authorization Strategy** (or use project-based matrix).
   Set *Manage Jenkins » System » Jenkins URL* to `http://localhost:8080/jenkins/`.
2. Create folders `team-payments` (with jobs `deploy-prod`, `pr-checks`) and `platform/shared-deploy/k8s-rollout`.
   Create user `dana` with Item/Configure on `team-payments` and Item/Read + Item/Build on `platform/shared-deploy`;
   no Overall/Administer.

### Story 1 — scoped static token

3. As `dana`: `team-payments` » **Service accounts** » *New* → name `deployer`, Item/Read, Item/Build, Item/Cancel.
   Expect id `team-payments/deployer`; it does not appear in *Manage Jenkins » Users* or the matrix.
4. *Generate token* (name `cron`, 30 days) → copy the `jenkins_sat_…` value. Reload: only name, dates, last use.
5. Check:

```bash
T=jenkins_sat_...; J=http://localhost:8080/jenkins
curl -s -o /dev/null -w '%{http_code}\n' -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy-prod/build   # 201
curl -s -o /dev/null -w '%{http_code}\n' -u "team-payments/deployer:$T" $J/job/team-payments/job/deploy-prod/api/json      # 200
curl -s -o /dev/null -w '%{http_code}\n' -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy-prod/config.xml -d '<x/>'  # 403
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/job/other-folder/api/json   # 404
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/manage/                     # 403
java -jar jenkins-cli.jar -s $J -auth "team-payments/deployer:$T" -webSocket build team-payments/deploy-prod  # succeeds
```

   The build's cause reads "Started by service account team-payments/deployer".
6. Try to add Item/Configure on `platform/shared-deploy` → refused listing that folder and the permission (Story 2).

### Story 10 + 3 + 4 — keyless (live CI)

7. As admin: *Manage Jenkins » Security » Workload identity providers* → *Add GitHub Actions* → Save (keys fetched).
8. As `dana` on `deployer`: rule `main-push` (GitHub Actions, `brightline/payments-api`, Branch `main`, Event
   `push`); rule `prs` (Event `pull_request`, Limit to Item/Read+Build on `team-payments/pr-checks`, 30 min).
9. Run the workflow from [exchange-endpoint.md](./contracts/exchange-endpoint.md#example-github-actions) on push to
   `main`: expect `200` with `rule: main-push`; build cause shows provider, repository, branch, workflow, run.
10. Open a PR targeting `main`: expect `rule: prs`; triggering `deploy-prod` with that token → `403/404`.
    Delete `prs` and re-run the PR job: `403 no_matching_rule`.

### Story 5 — revocation

11. With a working static and exchanged token: *Disable* → both `401` on the next call; *Enable* → static works,
    old exchanged token still `401`. Remove Item/Build → next trigger refused. Edit the rule → old exchanged token
    `401`. Admin *Invalidate all exchanged tokens* → all exchanged tokens `401`.

### Story 7 — debugging

12. As a reader-only user, open *Exchange history* → failed attempt shows per-rule reasons and masked claims, no
    signature. *Rule tester* → load entry → shows which rule would match; no token in the response.

### Story 8 — restart

13. Exchange with a 12-hour rule, restart Jenkins (`Ctrl+C` and re-run), reuse the token → still accepted.

### Deviations recorded during implementation

- The feature flag now defaults to `true` (T139), so `JAVA_TOOL_OPTIONS=-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true`
  is no longer needed; pass `=false` to turn the feature off.
- Step 7: the providers section is titled *Workload identity* on *Manage Jenkins » Security*. The presets are
  offered as *Add GitHub Actions (…)* / *Add GitLab.com (…)* checkboxes next to the provider list (shown only while
  no provider uses that issuer); custom providers use *Add custom provider*.
- Step 4: *Generate token* lives on the account's *Static tokens* page (`account/<name>/tokens/`); the account page
  lists token metadata only.
- Step 8: *Limit to* rows may name any folder **or job** at or below a scope folder (for example
  `team-payments/pr-checks`), as in the example.
- The interactive `hpi:run` walkthrough could not be performed in the automated implementation environment.
  Every page used in steps 3 – 13 is instead rendered by `ServiceAccountUiTest`, and the HTTP checks of steps 5, 9 – 13
  are covered by the functional tests listed in §1.

## 3. Negative / security checks (must all hold)

- `POST /service-accounts/exchange` with `alg: none`, an HS256 token, a token from an unregistered issuer, wrong
  audience, expired token → `401`; unknown or disabled account → `403 no_matching_rule` (same body as no match).
- Form login or Basic with user name `team-payments/deployer` and any password → refused.
- A request authenticated as a service account with Item/Configure on its folder cannot reach any
  `…/service-accounts/…` mutating endpoint (`403`).
- Claims containing `<script>` render as text in history, rule tester and build causes.
- `grep -r jenkins_sat_ $JENKINS_HOME` and `grep -r jenkins_xt_ $JENKINS_HOME` find nothing after token use.
