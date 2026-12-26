# Quickstart: validating Job Bundles & Promotion

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | Contracts: [REST](./contracts/rest-api.md), [CLI](./contracts/cli.md), [bundle format](./contracts/bundle-format.md), [peer protocol](./contracts/peer-protocol.md)

This guide says how to build, run and check the feature end to end. It contains no implementation.

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, as in `CONTRIBUTING.md`.
- Two free ports (examples use 8080 and 8081).
- A folder-providing plugin on both controllers for manual checks (`cloudbees-folder`), plus an authorization plugin (`matrix-auth`) to exercise personas. Automated tests use the copies already declared in `test/pom.xml` and `MockFolder`.

## Build

```sh
mvn -am -pl war,bom -Pquick-build clean install
```

## Automated checks

```sh
# unit tests: bundle codec/validation, secrets, crypto, envelope, address guard, diff, scope matching
mvn -pl core test -Dtest='jenkins.promotion.**'

# integration tests with a running controller (and two controllers for link scenarios)
mvn -pl test test -Dtest='jenkins.promotion.**,hudson.cli.*Bundle*Test,hudson.cli.*PromotionRequest*Test'

# frontend
yarn install && yarn lint:js && yarn lint:css && yarn test
```

Expected: all pass. The suites map to the spec as follows.

| Suite (in `test/src/test/java/jenkins/promotion/`) | Proves |
|---|---|
| `BundleExportTest` | US1 scenarios 1–3; FR-003, FR-004, FR-007, FR-008 |
| `BundleImportPreviewTest` | US1 scenarios 4, 7, 8; FR-013–FR-016, FR-021, FR-024 |
| `BundleImportApplyTest` | US1 scenarios 5–6; FR-018–FR-020, FR-022; SC-004, SC-005 |
| `UnsafeBundleTest` | FR-023 and the unsafe-contents edge case |
| `SourceLinkTest`, `SourceProbeTest` | US2 scenarios 1–3; FR-026–FR-029 |
| `PeerProtocolTest` | US2 scenarios 4–5, 7; FR-031, FR-033–FR-036 (replay, wrong audience, out-of-scope, uniform refusal) |
| `TwoControllerPromotionTest` (`RealJenkinsExtension`) | US2 scenario 6, US4; SC-002 |
| `ProtectedFolderTest`, `PromotionRequestTest` | US3 scenarios 1–7; FR-040–FR-045; SC-007 |
| `PromotionApiTest`, `hudson.cli.*` tests | US5; FR-017 |
| `PromotionHistoryTest` | US6; FR-046 |
| `PermissionMatrixTest` | SC-006: every persona × every action |
| `CrossSiteProtectionTest` | US4 scenario 4; FR-039 (every POST handler refuses a request without a crumb) |
| `LargeFolderTest` | SC-009 (312 jobs in nested folders) |

## Manual validation with two controllers

Start a **source** ("dev") and a **target** ("prod"):

```sh
mvn -pl war hpi:run -Dport=8080 -DjenkinsHome="$PWD/war/work-dev"     # dev:  http://localhost:8080/jenkins/
mvn -pl war hpi:run -Dport=8081 -DjenkinsHome="$PWD/war/work-prod"    # prod: http://localhost:8081/jenkins/
```

Both run on the same machine, so the outbound address rules would refuse `localhost`. For this local check only, start **prod** with `-Djenkins.promotion.SourceAddressGuard.allowLocal=true` (a development escape hatch; never set it on a real controller).

On each: finish setup, install `cloudbees-folder` and `matrix-auth`, create users `lead` (Item/Create, Configure, Read, ExtendedRead on the folders used), `dev` (Read, ExtendedRead only), `approver` (as `lead`) and an administrator.

### A. Bundle with preview (US1)

1. On dev, create folder `payments` with job `settlement-batch` that stores a secret (for example a build step or parameter of type password), and build it a few times on prod under the same path so prod has history.
2. On dev as `lead`: `payments` → **Export bundle**, tick secrets, enter a passphrase ≥ 12 characters. Expect a report page and a `payments.jbundle` download.
3. `unzip -p payments.jbundle manifest.json` — expect item paths, no secret values; `grep -c jbundle-secret` in the job's `config.xml` entry shows placeholders, not `{AQAAA…}` values.
4. On dev as `dev`: export the same folder. Expect the report to say secrets were omitted and why.
5. On prod as `lead`: a folder → **Import bundle**, upload, enter the passphrase. Expect a preview: rows create/update/unchanged, masked diff (`••••`), warnings; source shown as "claimed by the bundle". Check that nothing changed on prod yet.
6. Press **Apply**. Expect the job updated in place: same build history and next build number; a build runs without re-entering the secret.
7. Repeat the import with a wrong passphrase: refused, nothing staged.
8. Remove Item/Configure on the existing job from `lead`, import again: the row reads "not permitted" and **Apply** is refused for the whole import.

### B. Linked controllers (US2, US4)

1. On prod as `lead`: `payments` → **Promotion settings** → add source `dev-ci`, `http://localhost:8080/jenkins/`. Compare the fingerprint with dev's **Manage Jenkins → Promotion**, confirm. Expect "awaiting acceptance" with prod's fingerprint and `payments` to send.
2. Try an address that is not a controller (for example a site's sign-in page). Expect a one-line diagnosis and no remote content.
3. On prod: **Promote from… → dev-ci**. Expect "awaiting acceptance".
4. On dev as administrator: **Manage Jenkins → Promotion → Trusted controllers** → add prod's fingerprint, target folder `payments`, scope `payments`, with secrets, target URL `http://localhost:8081/jenkins/`. Read the statement of what this grants.
5. On prod as `lead`: **Promote from… → dev-ci**, browse (only `payments/…` is visible), pick `settlement-batch`, preview, **Apply**. No passphrase asked; the secret works.
6. On prod, add the same source to a different folder. Expect it to stay "awaiting acceptance" and browsing to be refused.
7. On dev, open `payments/settlement-batch` → **Promote to… → prod-ci**. Expect the browser to land on prod's promote page with the item pre-selected and nothing pulled until you confirm there.
8. On dev, remove the trusted controller. On prod, browse again: refused immediately.

### C. Protected folder (US3)

1. On prod as `lead`: mark `release` protected.
2. Import or promote into `release` (UI, then `apply=true` through the API, then the CLI with `--apply`). Expect no change and a request each time.
3. As `lead`, open the request: no way to approve it.
4. Change the job on dev. As `approver`, open the request for approval: expect the current source version and diff. Approve. Expect exactly that version to land and the history entry to name requester and approver.
5. Raise another request, change the target job by hand after the approver opened it, then approve: expect "content changed", request still open.

### D. Scripted release and CLI (US5)

```sh
# preview-and-apply with an API token; expect a JSON result listing each item
curl -sS -u lead:"$TOKEN" -H 'Accept: application/json' \
     -F bundle=@payments.jbundle --form-string passphrase="$BUNDLE_PASSPHRASE" -F apply=true \
     http://localhost:8081/jenkins/job/payments/promotion/import

# inspect without a passphrase; expect manifest and items, secrets shown only as counts
java -jar jenkins-cli.jar -s http://localhost:8081/jenkins/ -auth lead:"$TOKEN" inspect-bundle < payments.jbundle
```

Against the protected folder, expect HTTP 202 with a request id and no change.

### E. History (US6)

Open **Promotion history** on an imported job as `lead` (entries with diff, secrets as `••••`) and as a user with only Item/Read (entries without diff or manifest).

## Done when

- All automated suites above pass.
- Scenarios A–E behave as described on two controllers.
- `PermissionMatrixTest` and `CrossSiteProtectionTest` cover every handler listed in [contracts/rest-api.md](./contracts/rest-api.md).
