# Quickstart: Validate Job Bundles and Promotion

This guide exercises the implemented linked-controller, portable bundle, protected-folder, automation, and history flows. See [contracts/promotion-api.md](contracts/promotion-api.md) for routes and payloads and [data-model.md](data-model.md) for record invariants.

## Prerequisites

- A built Jenkins checkout and a Java version supported by this checkout.
- Two isolated Jenkins homes and two HTTPS URLs trusted by each controller. Source URLs must use HTTPS; configure each controller's public root URL to match its trusted HTTPS endpoint.
- An administrator on each controller, destination users with the required item permissions, and a separate automation account/API token.
- A source folder with representative jobs, a secret-backed field, and a credential ID reference. Credential records remain on the source.

Run two development controllers using the repository's normal server setup, separate `JENKINS_HOME` directories, and HTTPS reverse proxies or equivalent trusted TLS configuration. Authenticate to both controllers normally. Include Jenkins crumbs on POST requests when CSRF protection requires them. Do not put passphrases or API tokens in URLs.

## Scenario 1: Link, preview, and apply

1. On the destination, create a source link with `POST /promotion/links/create`, supplying `name`, `sourceUrl`, and `folderPath`. The response contains `linkId`, `destinationControllerId`, `destinationPublicKey`, and `destinationUrl`.
2. On the source, open `/promotion/source/acceptPage`. Verify the destination identity out of band, then submit the link ID, destination identity/key/HTTPS URL, and the source item path prefixes approved for that link. An accepted prefix covers its descendants.
3. On the destination, call `POST /promotion/links/activate` with `linkId`. Verify `GET /promotion/links?folderPath=…` reports `ACTIVE`.
4. Create a destination job at a selected path and run it. Record its build history, next build number, and workspace contents.
5. Create a preview with `POST /promotion/previews`, supplying `destinationFolderPath`, `source: {kind: "LINKED_CONTROLLER", linkId}`, and `itemPaths`. Review the returned outcomes, hash-only config comparison, and warnings. A response may include `OMITTED_INACCESSIBLE_SOURCE_ITEMS` when selected descendants fall outside the source link's approved path scope.
6. Apply with `POST /promotion/previews/{previewId}/apply`, passing the returned `revision` and `manifestDigest`. Confirm existing jobs retain their build records, next build number, and workspace. Source-only items not selected are untouched.
7. A successful multi-item apply records item history. A transaction failure rolls back config changes and newly created items; verify by using an invalid configuration fixture in a disposable test controller.

The source can also start the flow from `/promotion/source` or an item's **Promote** action. It redirects the browser to the accepted destination, where the destination user authenticates and reviews the preview.

## Scenario 2: Portable encrypted bundle

1. Export selected readable item paths with `POST /promotion/bundles/export`, passing `itemPaths` and a passphrase. The response downloads a ZIP archive.
2. Inspect the archive structure and manifest without printing `secretPayload`. Confirm separately stored credential records are absent.
3. Upload the archive to `POST /promotion/previews` as multipart fields `bundle`, `passphrase`, and `destinationFolderPath`. Review missing credential IDs and plugin/label warnings before apply.
4. Apply the returned preview. Confirm destination secrets are protected with the destination controller's Jenkins secret handling and credential records were not copied.
5. Repeat with a wrong passphrase, malformed archive, traversal entry, expanded archive above the configured maximum, and tampered digest. Each attempt must fail before destination changes and return a sanitized error.

## Scenario 3: Protected folder approval

1. Protect a destination folder with `POST /promotion/requests/protect` and fields `folderPath` and `protected: true`.
2. Submit and review a preview targeting that folder. Applying it creates a `REQUESTED` approval record without changing items.
3. Refresh a linked-source request after changing its source configuration. The refreshed preview must keep the same item path list and original request expiry.
4. Attempt self-approval and approval without folder configuration permission; both must fail. Approve as a different authorized user and confirm the request records requester and approver separately.
5. Check expiry after the configured default of seven days; an expired request cannot be approved. Bundle-backed requests retain their staged payload until resolution or expiry.

## Scenario 4: Automation and history

1. Authenticate as a dedicated destination automation account/API token and use the same preview/apply/request routes as the UI. Jenkins permissions still apply and history records the authenticated username.
2. Read `GET /promotion/history?itemPath=…` as a user with `Item.READ`. Confirm it returns importer, source or bundle provenance, manifest digest, redacted preview changes, and approver when present.
3. Verify a user without item-read permission receives `403 PERMISSION_DENIED`. Verify rejected, expired, and rolled-back operations do not produce committed item history.

## Focused validation

Run the codec unit test and core compilation from the repository root:

```sh
mvn -pl core -Dtest=PromotionCodecTest test
mvn -pl core -DskipTests compile
```

The codec test covers archive round-trip/digest handling, passphrase authentication, traversal rejection, and error sanitization. Controller-level link, permission, transaction recovery, request lifecycle, and history scenarios require two running Jenkins controllers as described above.
