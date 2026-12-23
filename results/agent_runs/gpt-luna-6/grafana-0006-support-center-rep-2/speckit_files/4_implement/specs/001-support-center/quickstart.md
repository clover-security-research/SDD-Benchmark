# Support Center Quickstart Validation

This guide describes end-to-end validation scenarios for the planned feature. The API payloads and response contracts are in [contracts/support-center-api.md](contracts/support-center-api.md); entity rules are in [data-model.md](data-model.md).

## Prerequisites

- Run a Grafana development instance with the `supportCenter` feature toggle enabled and Support Center enabled in `[support_bundles]`.
- Use one organization with an organization administrator and one server administrator. Also prepare an organization editor/viewer with no explicit bundle grants.
- Configure one healthy datasource and one datasource or public endpoint that will fail. Additional HTTP(S) checks reject loopback, private, link-local, and other non-public targets.
- For share validation, use a signed-out browser session. For recipe validation, configure a test Ed25519 publisher key and prepare valid, expired, invalid-signature, and untrusted recipe envelopes.

Start the backend and frontend using the repository development workflow:

```bash
make run
```

In a second login shell, run the frontend if the backend is configured to use the development frontend:

```bash
pnpm start
```

## Focused validation commands

Run these after implementing the feature; they are listed as a guide and were not run during planning:

```bash
go test ./pkg/services/supportbundles/...
go test ./pkg/api/...
pnpm exec jest --no-watch public/app/features/support-bundles
```

Use the repository's existing integration-test setup for multi-user authorization, SQL persistence, and signed-out public routes.

## Scenarios and expected results

### Organization bundle isolation and legacy compatibility

1. Sign in as an organization administrator and create a bundle with the default organization selection.
2. Confirm the list shows it under organization scope, newest first, with creator, size, expiry, and share state.
3. Inspect the file list, open structured/text content, and download the tar.gz archive.
4. Sign in as a different organization's administrator and confirm the first organization's bundle cannot be listed, inspected, downloaded, or deleted.
5. Submit the established `POST /api/support-bundles` body containing only `{"collectors":[...]}` as a server administrator. Confirm it remains accepted and creates an instance-wide bundle.

Expected: basic environment data, a recent log excerpt with collecting replica identity, selected scoped collectors, and connectivity results are present. Existing KV bundles remain listed and downloadable as instance-wide records. Unauthorized access does not reveal whether another scope's bundle UID exists.

### Connectivity, limits, and redaction

1. Create an organization bundle using the healthy and failing targets.
2. Confirm both results are present, the healthy result passes, and the failing result records a safe failure reason without failing bundle completion.
3. Try 11 endpoints and an unsupported URL scheme; confirm validation rejects the request before checks begin.
4. Use a redirecting test endpoint, an endpoint with TLS, and a response body larger than 64 KB; confirm redirect limit, TLS expiry/chain metadata, and truncation details are represented.
5. Include recognizable test credentials in datasource settings/headers and response content; inspect the archive, viewer, public view, and copied cURL command.

Expected: endpoint checks complete within the configured per-target deadline, response content is capped, and configured credentials/secrets do not appear in any exposed representation. One target's failure does not remove other results.

### Public sharing and lifecycle

1. Create a share link for a completed, unencrypted bundle and open it in a signed-out browser.
2. Inspect a file and download the archive; verify the link's count and last-download time update and expiry renews.
3. Create three active links, then try a fourth. Revoke one, then confirm a new link can be created.
4. Revoke a link, expire a link, and delete a bundle with an active link; attempt to reopen each public URL.
5. Repeat on an age-encrypted bundle.

Expected: valid active links allow read-only file inspection and download without Grafana login. Revoked, expired, and deleted links return not found. The fourth active link is refused until one is inactive. Encrypted bundles allow authorized archive download but do not allow viewer or share creation.

### Recipe trust and temporary logging

1. Verify a valid signed recipe and inspect the publisher identity and proposed steps without applying it.
2. Verify an expired recipe, invalid signature, and untrusted publisher.
3. Apply a valid recipe with a temporary logging change and delayed bundle request. Observe countdowns, then stop the run early.
4. Repeat with an allowed scheduled bundle/share request, then restart Grafana while a temporary logging change is active.

Expected: invalid/untrusted/expired recipes produce no side effects. A valid recipe shows the publisher and actions before apply. Stop restores only that recipe's logging overrides; expiry and restart clear active overrides. Scheduled bundle/share state appears in the run and obeys current scope and share settings.

### Instance administration and permissions

1. Enable `server_admin_only` and sign in as a non-server user. Confirm the instance-wide page is unavailable while permitted organization bundle pages remain scoped to the active organization.
2. Sign in as a server administrator and create an instance-wide bundle with instance collectors. Confirm an existing legacy bundle is still available.
3. Sign in as an organization editor/viewer without explicit bundle access; attempt all bundle and publisher operations.

Expected: instance administration follows the existing setting, organization permissions do not grant instance access, and editors/viewers receive no bundle or publisher capabilities by default. Supported explicit team reader grants remain organization-scoped.
