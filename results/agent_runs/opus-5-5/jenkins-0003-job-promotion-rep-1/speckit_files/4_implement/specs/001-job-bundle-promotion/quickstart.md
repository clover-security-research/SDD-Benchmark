# Quickstart: Validating Job Bundles & Promotion

This guide proves the feature end to end. It covers the automated tests to run and a manual two-controller walk-through. Behaviour details are in [contracts/](./contracts/) and [data-model.md](./data-model.md). This guide only points to them.

## Prerequisites

- JDK 21 or 25, Maven 3.9+, and Node/Yarn as described in `CONTRIBUTING.md`.
- A build of this branch: `mvn -am -pl war,bom -Pquick-build clean install`.
- For the manual walk-through: two free ports (8080 and 8081) and `jq` and `unzip` on your path.

## 1. Automated validation

| What | Command | Expected |
|---|---|---|
| Unit tests: crypto, zip validation, signatures, SSRF classifier, diff, fingerprint, request state machine | `mvn -pl core test -Dtest='jenkins.promotion.*Test,jenkins.promotion.**.*Test'` | All green. Includes zip-slip, symlink, bomb and 10,001-entry fixtures (FR-008); a wrong-passphrase test (Story 1 scenario 7); stale, future, replay, wrong-audience and revoked cases (FR-020); and a log scan that asserts no passphrase or secret appears (FR-036). |
| Functional tests (single controller) | `mvn -pl test test -Dtest='jenkins.promotion.*Test,jenkins.promotion.security.*Test'` | Story 1 scenarios 1–8, Story 3 scenarios 1–7, Story 5 scenarios 1–3, and every edge case except the cross-controller ones. |
| Two-controller tests (`RealJenkinsRule`) | `mvn -pl test test -Dtest='jenkins.promotion.*TwoControllersTest'` | Story 2 scenarios 1–7 and Story 4 scenarios 1–5. |
| Restart during apply | `mvn -pl test test -Dtest=PromotionCrashRecoveryTest` | After the injected crash and restart, the target equals its pre-import state, and history shows `FAILED`. |
| Performance smoke (SC-004) | `mvn -pl test test -Dtest=PromotionScaleTest -Djenkins.promotion.scaleTest=true` | 312-job nested bundle: preview < 60 s, apply < 300 s. A forced failure on item 200 leaves the target unchanged. |
| Lint | `mvn spotless:check -pl core,test` and `yarn lint` | Clean. |

## 2. Manual walk-through (two controllers)

Start a **source (dev)** controller and a **target (prod)** controller from the built WAR, each with its own home:

```bash
JENKINS_HOME=/tmp/jh-dev  java -jar war/target/jenkins.war --httpPort=8080 &
JENKINS_HOME=/tmp/jh-prod java -jar war/target/jenkins.war --httpPort=8081 &
```

On both controllers:

- Finish setup.
- Install `cloudbees-folder` and `matrix-auth`.
- Create users `alice` (dev), `dana` and `lee` (prod), plus an admin on each.
- Set **Jenkins URL** to `http://localhost:8080/` and `http://localhost:8081/` respectively.
- Because both controllers use loopback, add `localhost` / `127.0.0.0/8` to **Manage Jenkins → Security → Promotion → Allowed private destinations** on both (FR-017).

### Story 1: export and import with secrets

1. On dev, create folder `mobile`, and in it the freestyle job `ios-nightly` with a password parameter whose default is `s3cret`.
2. As alice (who has Item/Configure), open `mobile` → **Export bundle**, enter a 12+ character passphrase, and download the file.
   - Check: `unzip -p x.jenkins-bundle.zip manifest.json | jq .secretsIncluded` gives `"ALL"`, and `unzip -p … 'items/*' | grep -c s3cret` gives `0` ([bundle-format §4](./contracts/bundle-format.md)).
3. As a user with only Item/ExtendedRead, export again.
   - Check: `secretsIncluded` is `"NONE"`, the configuration contains `{bundle-secret-omitted:`, and the UI says that secrets were left out.
4. On prod, create folder `sandbox` and give dana Item/Create on it. Open it → **Import bundle**, upload the file, and enter the passphrase. Try a wrong passphrase first.
   - Check: the wrong passphrase gives the "wrong passphrase" message and nothing is staged. The correct passphrase gives a preview with rows marked **create**. Nothing exists yet.
5. Press **Apply**, then build `sandbox/mobile/ios-nightly` a few times.
   - Check: the password default works.
6. On dev, change the job and export again. On prod, import it again.
   - Check: the row says **update**, the diff shows `••••` for the secret, and after apply the old builds remain and the next build number continues.
7. API (FR-014): `curl -u dana:$TOKEN -F bundle=@x.jenkins-bundle.zip -F passphrase=… -F apply=true http://localhost:8081/job/sandbox/promotion/import | jq .result.status` gives `"APPLIED"`.
8. CSRF (FR-024): from a page on another origin, submit a form POST to `/job/sandbox/promotion/import` while logged in as dana.
   - Check: 403 (crumb), and no stage under `/tmp/jh-prod/promotion/staging`.

### Story 2: link and pull

1. On prod, open `payments` → **Promotion** → **Add source** with name `dev-ci` and URL `http://localhost:8080/`. Note both fingerprints and confirm the dev fingerprint.
2. Add a source with URL `http://localhost:8080/login`.
   - Check: the result is `NOT_IDENTITY_PAGE` with the HTTP status only and no body. A URL pointing to `http://169.254.169.254/` without the allowlist gives `ADDRESS_NOT_ALLOWED`.
3. On dev, as admin, open **Manage Jenkins → Promotion → Accept target**. Paste prod's fingerprint and share the folder `payments` only.
4. On prod, as a user with Item/Create on `payments`, open **Promote from… → dev-ci**.
   - Check: only `payments/*` is browsable. Pick `settlement-batch`, preview, and apply.
   - Check: existing builds are kept and the changed secret works.
5. Replay check: capture one signed request in the FINE log for `jenkins.promotion` (the headers are logged without the body) and re-send it with curl.
   - Check: `403 REPLAYED_REQUEST`. A request with an edited body gives `BAD_SIGNATURE`. Pulling an item outside `payments` gives `ITEM_NOT_SHARED` ([source-protocol §2](./contracts/source-protocol.md)).

### Story 3: protected folder and second-person approval

1. On prod, mark `release` protected as lee. As dana, pull or import into `release`.
   - Check: the result is `REQUESTED` and nothing changed.
2. dana opens the request and presses **Approve**.
   - Check: `SELF_APPROVAL`.
3. lee approves.
   - Check: the item lands, and its Promotion history shows requester dana and approver lee.
4. As dana, raise a new request from `dev-ci`. Before lee approves it, change the job on dev, then have lee approve.
   - Check: the approval returns the request to **open** with the "source changed since approval" notice, and nothing is applied.
5. Import a bundle into `release` that contains a folder `config.xml` from dev's `release` (unprotected there).
   - Check: `release` stays protected (FR-013).

### Story 4: Promote to…

1. On dev, as admin, give the trusted target `prod-ci` the root URL `http://localhost:8081/`. As alice, open `signalling/interlock-tests` → **Promote to… → prod-ci**, with destination `signalling`.
   - Check: the browser lands on prod's login page, then on the staged preview as alice's prod user. Nothing is created until **Apply**.
2. Change the landing URL's `source=` to an unknown fingerprint.
   - Check: `HANDOFF_SOURCE_UNKNOWN`.

### Story 5: history and audit

- As a user with only Item/Read on `sandbox/mobile/ios-nightly`, open **Promotion history**.
  - Check: the entries are visible, but the manifest and diff are not (FR-033).
- `curl -u admin:$TOKEN http://localhost:8081/manage/promotion/api/json | jq .statistics` shows non-zero counters (FR-036).

### Limits and edge cases (spot checks)

- Upload a 201 MB file → `BUNDLE_TOO_LARGE`.
- Upload a bundle crafted with `items/../../x/config.xml` → `BUNDLE_PATH_REJECTED`.
- Run two imports of the same job at once with curl → one of them returns `409 ITEM_BUSY`.
- Kill the prod JVM during a large apply (set `-Djenkins.promotion.testing.slowApplyMillis=500` on a debug build), then restart.
  - Check: the items are restored and history shows the import as failed.

## 3. Done when

- Every row in §1 is green.
- The §2 checks behave as described.
- The SC-005 security list (no secret without Item/Configure, no update without Item/Configure, no create without Item/Create, no unshared source read, no cross-site apply, no unapproved protected change) is covered by named tests in `test/src/test/java/jenkins/promotion/security/`.
