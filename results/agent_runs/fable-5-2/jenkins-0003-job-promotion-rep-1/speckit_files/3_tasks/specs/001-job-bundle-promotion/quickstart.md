# Quickstart: Validating Job Bundles & Promotion

How to build, run and prove the feature end to end. Formats and endpoints are in [contracts/](./contracts/); entities and states in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, Node/Yarn as required by the repository (`CONTRIBUTING.md`).
- `curl`, `unzip`, `jq` for the manual scenarios.

## Build and automated tests

```sh
# unit tests of the format, crypto, diff and protocol envelopes
mvn -pl core -am test -Dtest='jenkins.bundle.**'

# integration tests (single controller, restart recovery, two controllers)
mvn -pl test -am verify -Dtest='jenkins.bundle.**,hudson.cli.*Bundle*Test,hudson.cli.*PromotionRequest*Test'

# frontend lint
yarn lint
```

Expected: all green. The integration suite must contain at least the classes below; each maps to acceptance scenarios in the spec.

| Test class (in `test/src/test/java/jenkins/bundle/`) | Proves |
|---|---|
| `ExportImportTest` | US1-1..5, FR-020, FR-021: nested folders, update in place keeps builds and next build number, untouched siblings |
| `ExportPermissionTest` | US1-2, US2-2, US2-3: per-item `EXTENDED_READ` filter; no recoverable secret for view-only items (asserted by decrypting the bundle with the passphrase) |
| `BundleValidationTest` | FR-013 and the hostile-bundle edge cases: traversal names, duplicates, extra entries, manifest mismatch, DOCTYPE, size and count limits hit while inflating |
| `SecretRoundTripTest` | US2-1, 4, 5, 6: round trip, wrong passphrase, altered value, swapped positions, omitted → blank and flagged; staged files contain no plaintext |
| `SecretMaskingTest` | US2-7, FR-062: preview, diff, history, listener events and logs contain only the mask |
| `ImportAuthorizationTest` | FR-017/018/024, SC-006: create needs `CREATE` on the immediate parent; update needs `CONFIGURE` on the item; hidden item → not permitted without detail; no existing-side diff without `EXTENDED_READ`; permission removed between preview and apply |
| `ImportAsUserTest` | FR-019: the apply runs under the importing user's authentication (asserted with a recording `ItemListener`), never as `SYSTEM` |
| `AtomicApplyTest` | US1-6, FR-022/023, SC-005: failing item → full rollback; stale target → refused; concurrent apply → busy |
| `ApplyRecoveryTest` (`JenkinsSessionExtension`) | restart mid-apply restores the pre-import state |
| `StagedImportAccessTest` | FR-025: another user gets 404 for view/apply/discard; retention sweep deletes content |
| `CsrfTest` | FR-026, US6-5: every state-changing `…/bundle/…` and `manage/controller-links/…` POST is refused without a crumb; GET of `promote-from` with parameters makes no outbound request and stages nothing; `passphrase` in a query string → 400 |
| `ConnectionCheckerTest` | FR-029: categories only, no body in result or logs, same-host redirects only, no https→http, limits, URL shape rules |
| `LinkAcceptanceTest` | US3: fingerprint pinning, link-request document, scope required, revoke/narrow effective on next request, `ADMINISTER` only |
| `LinkProtocolTest` | US4-4, 5, 7, FR-036..041: replay, old/future `iat`, wrong `aud`, wrong `op`, wrong folder, wrong `linkId`, unknown issuer, out-of-scope item and missing item all give the byte-identical 404; forged or mismatched response rejected and nothing staged |
| `LinkFolderBindingTest` | US4-6, FR-034: second folder with the same source pulls nothing; rename deactivates; re-created folder with the old name pulls nothing; stale scope after source-side rename |
| `RecipientBundleUploadTest` | a captured pull response uploaded as a file is refused |
| `TwoControllerPromotionTest` (`RealJenkinsExtension` ×2) | US4-1..3, SC-002: promote a job with a secret; it builds on the target; the user has no account on the source |
| `ProtectedFolderTest` | US5-1, 9, 10: request instead of apply (web, API, CLI; started above the protected folder); settings never changed by an import |
| `ApprovalTest` | US5-2..8, SC-007: self-approval refused (session, token, CLI); stale digest refused; source changed → preview replaced and approval refused; refresh invalidates; expiry; requester lost permission → failed; landed content equals held content |
| `PromotionHistoryTest` | US8, FR-045: entries, visibility split by `EXTENDED_READ`, "claimed" labels, flag changes recorded |
| `LargeBundleTest` | SC-010: 500 jobs in nested folders exported and imported with default heap |

## Manual scenario A: bundle with secrets on one controller

```sh
mvn -pl war jetty:run          # http://localhost:8080/jenkins
```

1. Create a folder `dev` containing a freestyle job `build` with a secret-holding field (for example a password parameter default), run it once, and create an empty folder `prod`.
2. Export with secrets:
   ```sh
   curl -u admin:$TOKEN -X POST \
        --data-urlencode "includeSecrets=true" --data-urlencode "passphrase=$PASS" \
        -o build.zip http://localhost:8080/jenkins/job/dev/job/build/bundle/export
   unzip -l build.zip && unzip -p build.zip manifest.json | jq .
   ```
   Expect `manifest.json`, `items/build/config.xml`, `secrets.json`; the `config.xml` shows `{jenkins-bundle-secret:0}` and no `{AQAA…}` value.
3. Confirm the passphrase cannot travel in the address: repeating the call with `?passphrase=…` returns `400`.
4. In the browser open `prod` → **Import bundle**, choose the file, enter the passphrase. Expect a preview with one `create` row and no change on the controller yet.
5. Apply. Expect `prod/build` to exist; its history page shows the import with the origin labelled as claimed.
6. Change the job in `dev`, export and import again. Expect an `update` row whose diff shows the change, secrets as `********`; after applying, `prod/build` keeps its builds and next build number.
7. Import with a wrong passphrase: expect a refusal and no staged preview.

## Manual scenario B: linked controllers and approval

Start two controllers with separate homes (for example `mvn -pl war jetty:run -Dport=8081 -DjenkinsHome=/tmp/src` and `mvn -pl war jetty:run -Dport=8082 -DjenkinsHome=/tmp/tgt`).

1. **Target**: folder `team` → **Promotion settings** → add source `dev-ci` with the source URL. Compare the fingerprint shown with the one on the source's **Manage Jenkins → Controller links** page, confirm, and copy the link request text.
2. **Source** (administrator): **Controller links** → paste the link request, compare the target fingerprint, choose scope folder `apps`, accept.
3. **Target**: `team` → **Promote from → dev-ci**. Expect to browse only `apps`; pick a job that stores a secret; expect the preview without a passphrase prompt; apply; build the job and confirm it uses the secret.
4. **Negative**: on the target add the same source to another folder `other`; expect that browsing reports the link as not accepted. Rename `team`; expect the link to show as inactive.
5. **Protected folder**: on the target mark `team` protected. Promote again as user A; expect "promotion request created" and no change. As A, try to approve: refused. As user B (may configure `team`), open the request, review, approve: applied, history shows A and B.
6. **Changed after review**: raise another request as A, change the job on the source, then approve as B. Expect the approval to be refused with the updated preview shown; approving the updated preview applies it.
7. **Promote to**: on the source open the job → **Promote to → team**. Expect the browser to land on the target's Promote-from page with the job preselected and nothing staged until **Continue** is pressed.

## Done criteria for this guide

- The automated suites pass.
- Scenarios A and B behave as described on a build of this branch.
- `grep -R` of the controller logs and of `$JENKINS_HOME/bundles` after both scenarios finds neither the passphrase nor any plaintext secret used in the scenarios.
