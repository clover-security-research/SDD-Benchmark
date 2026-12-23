# Quickstart: Job Bundles and Controller Promotion

Use this guide after the feature is implemented. It validates bundle portability, preview safety, update-in-place behavior, protected-folder approval, and rollback through the normal Jenkins test and CLI paths.

## Prerequisites

- A JDK supported by the Jenkins parent POM and Maven available on `PATH`.
- A Jenkins checkout with the promotion implementation built.
- For the controller-to-controller scenario: two HTTPS Jenkins controllers on supported versions; a destination user with folder create/configure rights; an administrator on the source; a verified source link on the destination; and the source administrator’s acceptance of the destination controller identity.
- A test folder containing at least one job with a `hudson.util.Secret` configuration value, one credential-ID reference, and one node label expression. Use disposable controllers and test credentials.
- The destination bundle size, staging retention, and request expiry settings at their defaults (200 MB, 24 hours, and seven days).

Check the local toolchain:

```sh
mvn -version
```

## Automated validation

Run the core codec, preview, permission, and transaction tests:

```sh
mvn -pl core -am \
  -Dtest=BundleCodecTest,PromotionServiceTest,PromotionTransactionTest \
  -Dsurefire.failIfNoSpecifiedTests=false test
```

Run Jenkins Test Harness workflows for folders, HTTP, approval, and CLI:

```sh
mvn -pl test -am \
  -Dtest=PromotionWorkflowTest,PromotionCliTest \
  -Dsurefire.failIfNoSpecifiedTests=false test
```

The test scenarios must establish these outcomes:

1. Export a nested folder bundle and inspect its manifest. Relative paths, item types, provenance, and plugin references are present; private key material and clear secret text are absent.
2. Import the bundle to a separate controller. The preview shows create/update/unchanged/conflict for every selected item, redacted differences, missing plugin/credential/label warnings, and no mutations before apply.
3. Apply an update to an existing job. Its Java object remains the same; its history, next build number, and workspace are retained. A newly created job receives destination-local numbering.
4. Submit a bundle with a wrong passphrase, invalid signature, expired/replayed request, malformed archive, traversal path, and over-limit expanded size. Each is rejected before item mutation.
5. Cause a later item in a multi-item apply to fail. The earlier updates are restored and created items are removed; no applied promotion history or audit event is emitted.
6. Protect a folder. A request remains unapplied, the requester cannot approve it, a second authorized user can approve it, a changed approved item set fails closed, and an unapproved request expires by its configured deadline.
7. Exercise `EXTENDED_READ` and `CONFIGURE` separately: the former yields only masked/redacted secret fields; portable secret transfer requires `CONFIGURE` and the destination can use the imported value.

## Portable bundle CLI flow

Export from the source controller using an account authorized to inspect and configure the secret-bearing job. Supply the passphrase over stdin so it is not part of the process argument list:

```sh
java -jar jenkins-cli.jar -s https://dev.example/ -auth lead:API_TOKEN \
  job-bundle-export team/build --output team-build.zip --passphrase-stdin \
  < passphrase.txt
```

Inspect the bundle before import:

```sh
java -jar jenkins-cli.jar -s https://prod.example/ -auth releaser:API_TOKEN \
  job-bundle-inspect team-build.zip --passphrase-stdin --format json \
  < passphrase.txt
```

Create a destination preview. Confirm that each item action, compatibility warning, and masked difference is expected, then apply that exact staged preview:

```sh
java -jar jenkins-cli.jar -s https://prod.example/ -auth releaser:API_TOKEN \
  job-bundle-import team-build.zip --into teams/payments --passphrase-stdin \
  < passphrase.txt

java -jar jenkins-cli.jar -s https://prod.example/ -auth releaser:API_TOKEN \
  promotion-preview-apply PREVIEW_ID
```

Expected result: a structured applied transaction identifies created and updated paths. Updated jobs retain destination build state. The imported secret works on the destination, while preview output and item history contain only a mask.

For release automation that intentionally requests preview and apply in one authenticated call, use the API import operation with `mode: "PREVIEW_AND_APPLY"` or the CLI import command’s `--apply` option. This path still creates and evaluates a preview internally and returns its redacted change summary with the result.

## Linked controller promotion and protected folder flow

1. On the destination folder, create a source link to the source controller and compare the reported instance identity fingerprint with the source administrator’s fingerprint. Retest the link and confirm the response is Jenkins identity metadata, not a login page.
2. On the source controller, have an administrator accept the destination identity. Confirm the accepted fingerprint appears in trusted controllers.
3. Browse source items from the destination folder and select one job. The source tree contains only items the destination actor is allowed to view at the destination; a pull is authenticated as the trusted controller and is rejected if its signature is older than five minutes.
4. If the destination folder is unprotected, review the preview and apply it. If it is protected, submit the preview as a request and verify the destination remains unchanged.
5. Sign in as a different authorized reviewer, approve the request, and verify the currently fetched source content matches the approved item list before apply.
6. Open the destination item’s promotion history and verify actor, source identity, manifest digest, masked differences, and requester/approver where applicable.

## HTTP and audit validation

Use `POST /promotion/api/v1/bundles` to stage a preview and `POST /promotion/api/v1/previews/{previewId}/apply` to apply it. Verify that a protected destination returns a request rather than mutating items; a stale target returns `STALE_PREVIEW`; a conflicting type returns `CONFLICT`; and a missing plugin/label remains a warning. Read `/promotion/api/v1/history/{itemPath}` as an item reader and `/promotion/api/v1/statistics` as a controller manager. Confirm the statistics increment for exports, creates/updates, pulls, requests, approvals/expiry, and preview-to-apply duration. Verify an installed audit listener receives only applied, redacted events.
