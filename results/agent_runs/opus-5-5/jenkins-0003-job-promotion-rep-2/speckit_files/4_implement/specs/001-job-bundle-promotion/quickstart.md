# Quickstart: Validating Job Bundles & Promotion

**Feature**: `001-job-bundle-promotion` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. Endpoints: [contracts/http-api.md](./contracts/http-api.md);
CLI: [contracts/cli.md](./contracts/cli.md); protocol: [contracts/source-protocol.md](./contracts/source-protocol.md);
format: [contracts/bundle-format.md](./contracts/bundle-format.md); entities: [data-model.md](./data-model.md).

## Prerequisites

- JDK 21, Maven 3.9+, Node/Yarn per `CONTRIBUTING.md`.
- Build: `mvn -am -pl war,bom -Pquick-build clean install`
- Two dev controllers (A = "dev", B = "prod"), e.g. in two shells:
  - `JENKINS_HOME=/tmp/jh-a mvn -pl war hpi:run -Dport=8081`
  - `JENKINS_HOME=/tmp/jh-b mvn -pl war hpi:run -Dport=8082`
  - Install the **Folders** plugin on both, set the root URL (`http://localhost:808x/jenkins/`), enable security with
    users `dana` (Configure on `mobile/`), `eli` (ExtendedRead only on `mobile/`), `rel` (Create+Configure on `payments/`),
    `rev` (Configure on `release/`), `admin`.
  - Because both run on localhost, the admin of B adds `127.0.0.1/32` to **Allowed internal addresses** (R-14).

## Automated tests

```bash
# unit tests (bundle format, crypto, validation, diff, fingerprint, signing)
mvn -pl core test -Dtest='jenkins.promotion.**.*Test'
# integration & security tests (JenkinsRule, two-controller tests, CLI, CSRF)
mvn -pl test test -Dtest='jenkins.promotion.**.*Test'
# frontend
yarn lint && yarn test
mvn spotless:check && mvn -pl core spotbugs:check
```

Expected: all green. Test classes to exist (names indicative): `BundleWriterReaderTest`, `SecretsEnvelopeTest`,
`BundleLimitsTest` (zip bomb, traversal, duplicates), `ContentFingerprintTest`, `ConfigDiffTest`,
`ExportPermissionTest`, `ImportPermissionTest`, `ImportUpdateInPlaceTest`, `AtomicApplyTest`,
`ApplyJournalRecoveryTest`, `ImportCsrfTest`, `SourceProtocolTest` (two `JenkinsRule`s), `AddressGuardTest`,
`PromotionRequestTest`, `PromotionHistoryTest`, `PromotionCliTest`.

## Manual scenarios

| # | Scenario (spec) | Steps | Expected |
|---|-----------------|-------|----------|
| 1 | Export/import with secrets (US1, SC-002) | On B as `dana` create `mobile/ios-nightly` with a password parameter default and a secret in config; **Export bundle**, passphrase `correct horse battery`. On A, `sandbox/` → **Import bundle** → preview → **Apply**; run a build echoing masked secret length | preview row `create`; job at `sandbox/mobile/ios-nightly`; build sees the secret; history entry shows `dana` + file SHA-256 |
| 2 | ExtendedRead-only export (D1) | As `eli` export the same job | export succeeds; confirmation and `bundle-inspect` list omitted secrets; import preview: "secret not included – will be empty" |
| 3 | Wrong passphrase / tampering | Import with wrong passphrase; then edit one byte of `items/.../config.xml` in the ZIP and import | "passphrase does not match this bundle"; "bundle was modified after export"; nothing staged (`$JENKINS_HOME/promotion/staging` empty) |
| 4 | Update in place (US2, SC-003) | Run 3 builds of a job on A, change it on B, export, import on A | row `update` + diff; builds #1–#3, next build number and workspace unchanged |
| 5 | Atomicity (US2-4, SC-006) | Import a folder bundle where one item references a class from an uninstalled plugin | apply fails naming that item/plugin; all other items byte-identical to before (compare `config.xml` hashes) |
| 6 | Crash rollback | Start an apply of a large folder, kill the JVM mid-apply (debugger breakpoint in `ImportApplier`), restart | items restored; history shows "rolled back"; journal dir empty |
| 7 | Link + scoped pull (US3, SC-001, SC-008) | On B `payments/` → Sources → add `dev-ci` = A's URL; compare fingerprints; on A admin accepts B's fingerprint with scope `payments → payments`; on B as `rel` **Promote from… → dev-ci**, pick `settlement-batch`, Apply | tree shows only A's `payments/`; job lands; < 2 min; no passphrase |
| 8 | Out of scope / replay / revoke | From B request tree of `signalling/`, or pull into `mobile/`; resend a captured signed body; revoke trust on A then pull | `not covered by the trust granted by dev-ci`; `replayed`; `revoked` — immediately |
| 9 | SSRF guard (D4) | Add source URL `http://169.254.169.254/`, and one that redirects to a login page | `addressNotAllowed`; `signInPage` with status/final URL; no response body anywhere |
| 10 | Protected folder (US4) | Mark `release/` protected; as `rel` import into `release/` (UI and `curl … apply=true` with API token) | request created (HTTP 202 with id); nothing changed; `rel` cannot approve; `rev` approves; history shows both |
| 11 | Changed after approval (D5) | Raise linked request, change the job on A, `rev` approves | request back to `open` with new preview; nothing applied |
| 12 | CSRF (US5-2, D3) | From a page on another origin auto-submit a form POST to `B/job/sandbox/promotion/import` with `apply=true` while signed in | 403 (no crumb); no staged import, no request |
| 13 | Handoff (US5) | On A open a job, **Promote to… → prod-ci**, sign in on B, choose destination | preview shown, nothing applied until Apply |
| 14 | CLI & scale (US6, SC-004) | Create 312 jobs in nested folders (Groovy script console); `(echo $PASS) \| java -jar jenkins-cli.jar -s A export-bundle games/arcade > a.jbundle`; `(echo $PASS; cat a.jbundle) \| java -jar jenkins-cli.jar -s B import-bundle / -apply` as admin | completes < 10 min; all 312 jobs at relative paths; `list-promotion-requests`, `approve-promotion-request`, `bundle-inspect` behave per contract |

## HTTP smoke test (API token)

```bash
curl -u rel:$TOKEN -F bundle=@job.jbundle -F passphrase="$PASS" -F apply=true \
  http://localhost:8082/jenkins/job/payments/promotion/import --header 'Accept: application/json'
# expect 200 {"applied":true,...}  or 202 {"requestId":"PR-..."} for protected folders
curl -u rel:$TOKEN 'http://localhost:8082/jenkins/job/payments/promotion/import?passphrase=x' -X POST
# expect 400 passphraseInUrl
```

## Done when

All automated tests pass and scenarios 1–14 give the expected results; metrics at `/manage/promotion/api/json` reflect
the operations performed; no secret or passphrase appears in `$JENKINS_HOME/logs`, history files or staging files
(`grep -r "$PASS"` and the secret values return nothing).

## Deviations recorded during implementation

- The administration page is `/manage/job-promotion/` (not `/manage/promotion/`), and the metrics endpoint is
  `/manage/job-promotion/api/json`: `/manage/<token>` falls back to the root object, where `/promotion/` is the root
  promotion page.
- Automated test commands: with Surefire, `-Dtest='jenkins.promotion.**.*Test'` only matches sub-packages in the
  `test` module; use `-Dtest='jenkins/promotion/*Test,jenkins/promotion/*/*Test'`. With `-Pquick-build` add
  `-Dmaven.test.skip=false -DskipTests=false`. Frontend tests live in `src/test/js/promotion-*.test.js` (the vitest
  configuration only collects `src/test/js/`).
- Results in this implementation run: core unit tests 72/72, integration tests 85/85, vitest 10/10, eslint/prettier/
  stylelint clean, `spotless:apply` and `spotbugs:check` on `core` clean.
- "Two-controller" scenarios (7, 8, 11, 13) are automated with a single controller that trusts itself and links to its
  own URL (one Jenkins per test JVM); the manual scenarios against two `hpi:run` controllers and the HTTP smoke test
  were not executed in this run, because the environment has no second controller.
- Approving a linked request applies it as the approver with the normal permission checks, so the approver needs
  Item/Create on the destination when the request creates items.
- An anonymous user opening `/promotion/receive` is sent to the sign-in page (HTTP 200 login page, via the standard
  Jenkins redirect), not a 403.
