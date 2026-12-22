# Quickstart & Validation Guide: Job Bundles & Controller-to-Controller Promotion

This guide proves the feature end to end. Endpoint details are in [contracts/http-api.md](./contracts/http-api.md), [contracts/source-protocol.md](./contracts/source-protocol.md) and [contracts/cli.md](./contracts/cli.md). Entities and states are in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21, Maven 3.9+, and Node/Yarn as installed by the build (see `CONTRIBUTING.md`).
- Build once: `mvn -am -pl war,bom -Pquick-build clean install`.

## Automated validation

```bash
# Unit tests (crypto, bundle hardening, diff, signatures, nonce cache, request state machine)
mvn -pl core test -Dtest='jenkins.promotion.**.*Test'

# Functional tests (JenkinsRule + MockFolder; RealJenkinsExtension for two controllers)
mvn -pl test test -Dtest='jenkins.promotion.**.*Test'

# Formatting / static analysis gates
mvn spotless:apply && mvn -pl core -am verify -DskipTests
```

All of these must pass. The functional test classes map to the scenarios below. The scenario IDs are referenced in `tasks.md`.

| ID | Scenario (spec reference) | Expected outcome |
|---|---|---|
| S1 | Export with passphrase, import into `sandbox/` on a second instance (US1-1) | Preview has 1 `CREATE` with the secret shown as `••••`; after apply, the decrypted secret equals the original |
| S2 | Update an existing job that has 412 builds (US1-2, SC-003) | Config equals the bundle; build records, `nextBuildNumber` and workspace unchanged |
| S3 | 312 jobs in nested folders (US1-3, SC-004) | All are created; preview is returned in ≤ 60 s |
| S4 | One item fails to load (US1-4, SC-007) | No item created or changed; failing item named. Repeat with a fault injected after the k-th write for every k |
| S5 | Warnings (US1-5) | Missing plugin, missing credential ID and dead label each shown on the affected row, without blocking |
| S6 | ExtendedRead-only exporter (US1-6, FR-003) | Bundle contains `********`; import preview shows "secrets not included" |
| S7 | API `apply=true` with API token (US1-7) | One call returns per-item results |
| S8 | Wrong passphrase (US1-8) | `400 passphrase does not match`; staging directory empty |
| S9 | Link + pull with history kept (US2-1..3) | Fingerprints shown on both sides; browse limited to scope; update keeps build #412 |
| S10 | Folder outside target scope (US2-4) | "this controller has not been authorised to pull into this folder" |
| S11 | Item outside source scope (US2-5) | `403 not authorised`; nothing returned |
| S12 | Identity fetch errors (US2-6) | Categorised error; no remote body in the response (assert a marker string served by a stub is absent) |
| S13 | Source key rotated (US2-7) | "source identity changed" until re-confirmed |
| S14 | Protected folder request flow (US3-1..3, SC-006) | Request created and nothing changed; self-approval refused through UI, API token and CLI; second user's approval applies; history records requester and approver |
| S15 | Source changed after approval (US3-4) | Request returns to `open`, approval cleared, nothing applied |
| S16 | Refresh / expiry / parent bypass / protected flag kept (US3-5..8) | As in the spec |
| S17 | Hand-off (US4-1..4) | Lands on the staged preview; nothing applied; a forged cross-site POST with `apply=true` only stages; anonymous user goes through login and claim |
| S18 | History visibility (US5-1..3) | Read sees the summary only; ExtendedRead sees the manifest and masked diff; a test `PromotionListener` receives the events |
| S-SEC-1 | Bundle hardening (FR-015) | `..`, absolute paths, symlink entries, zip bomb, 10,001 entries, invalid names, missing manifest: all rejected before staging |
| S-SEC-2 | CSRF | `POST {folder}/promotion/import` without a crumb and without an API token → 403; only `/promotion/handoff` and `/promotion-source/{browse,pull}` are exempt |
| S-SEC-3 | Staging isolation (FR-016) | User B gets 404 on user A's staged import |
| S-SEC-4 | Replay (FR-022) | Re-sending a captured signed pull → 403; a 6-minute-old timestamp → 403 |
| S-SEC-5 | No secret leakage (FR-004/017/039) | With a capturing log handler at `ALL`, no record, response, staging file, history file or request file contains the plaintext secret or the passphrase |
| S-SEC-6 | Escalation matrix (SC-005, Decisions 1/2/5) | A user with Create but not Configure cannot update an existing job; a user without Administer cannot import a changed `*AuthorizationMatrixProperty`; a root import without Administer is refused |
| S-REC | Restart during apply (edge case) | Kill a `RealJenkinsExtension` instance after the journal is written. On restart, items match their pre-import state, or an administrative monitor shows the retained copy |

## Manual smoke test (two local controllers)

1. Start a source on port 8080 (`mvn -pl war hpi:run`). Start a target from a second checkout or a WAR copy with a different `JENKINS_HOME` on port 8081 (`java -jar war/target/jenkins.war --httpPort=8081`). Install `cloudbees-folder` on both.
2. **Export/import**: on the source, create `mobile/ios-nightly` with a password parameter, then open **Export bundle**, enter a 12+ character passphrase and download the file. On the target, open `sandbox` → **Import bundle**, upload the file and enter the passphrase. Check that the preview shows the `CREATE` row and the masked diff, then click **Apply**. Expected: the job exists and the password parameter's default works in a build.
3. **Link**: on the target, open `payments` → **Linked sources** → add `http://localhost:8080/` and compare fingerprints. On the source, open **Manage Jenkins → Trusted controllers** → accept the target fingerprint with source scope `payments` and target scope `payments`. On the target, use **Promote from… → dev-ci**, pick a job, then **Apply**. Expected: the job is updated in place and promotion history shows the entry.
4. **Protection**: on the target, mark `payments` protected and repeat step 3 as user A. Expected: a request is created and nothing is applied. Approving as A is refused; approving as user B applies the change.
5. **Hand-off**: on the source, open a job → **Promote to… → target → payments**. Expected: the browser lands on the target's staged preview and nothing is applied until you click.

Expected outcome: every step behaves as described. Any deviation is a defect against the referenced FR or SC.
