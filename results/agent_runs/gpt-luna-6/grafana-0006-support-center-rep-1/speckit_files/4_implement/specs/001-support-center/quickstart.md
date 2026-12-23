# Support Center Quickstart Validation

This guide describes validation scenarios for the implementation. See [data-model.md](data-model.md) for entity rules and [contracts/support-center-api.yaml](contracts/support-center-api.yaml) for the API contract.

## Prerequisites

- A Grafana development environment with the repository’s supported Go and Node.js toolchains installed.
- A Grafana instance configured with two organizations, an organization admin in each, and a server admin.
- At least one data source in each organization. Include a reachable target and an unreachable target for connectivity checks.
- The Support Center rollout toggle enabled and Support Center configuration set to the defaults from the specification.
- A trusted test Ed25519 key pair and a valid signed recipe fixture for recipe scenarios.

Start the development server from the repository root with make run. Set local configuration through the normal Grafana configuration mechanism before startup; use a disposable development instance because the scenarios create and remove bundles, shares, publishers, and recipe runs.

## Organization bundle and isolation

1. Sign in as the organization admin for the first organization and open Support Center from the Help navigation.
2. Create a bundle with the default organization collectors and Connectivity selected.
3. Confirm the list shows pending state and then completion, organization scope, creator, size, expiry, and sharing status.
4. Open the completed bundle. Confirm the file list, environment information, recent log excerpt with source replica identity, supported text/JSON viewer, and connectivity summary are available. Download the tar.gz and verify the archive contains only the first organization’s selected diagnostics.
5. Inspect the collector list and confirm instance-only collectors are absent. Attempt an API create request containing an instance-only collector and confirm it is rejected.
6. Sign in to the second organization and confirm the first organization’s bundle is neither listed nor readable by changing its UID in a request.
7. Confirm an encrypted bundle is downloadable but has no browser file list or viewer.

Expected result: an organization admin can create and review only organization-scoped diagnostics; server-level data is not disclosed.

## Connectivity and logs

1. Select one reachable and one unreachable organization data source by UID, then add one reachable and one unreachable HTTP(S) endpoint.
2. Verify each target has an independent pass/fail outcome, status, DNS result, resolved address, latency, and TLS expiry when present.
3. Verify captured exchanges show method, URL, sanitized headers, response status, timing, TLS chain, and no more than the first 64 KB of response content. Follow the Copy as cURL action and confirm credential-bearing headers are omitted.
4. Confirm redirects stop at the configured limit and each target is bounded by the 15-second timeout.
5. Confirm an endpoint failure does not prevent the other checks or bundle completion. Inspect the included server log excerpt and verify it contains the most recent configured lines, defaulting to 2,000.

Expected result: healthy and failing targets are represented independently, content is bounded and inert, and the required server log excerpt is included.

## Share lifecycle

1. Create a share for a completed unencrypted bundle and copy the returned URL.
2. Open it in a private browser session with no Grafana login. Confirm the file list, supported viewers, and archive download are available.
3. Download the archive and confirm download count, last-download time, and expiry update. Confirm a view without a download does not extend expiry.
4. Create two more active shares and verify a fourth active share is rejected. Revoke one link and verify it stops working immediately.
5. Delete the bundle and verify all its share links stop working. Repeat with an encrypted bundle and confirm the share allows only archive download.

Expected result: share access is limited to the referenced bundle and becomes unavailable after revocation, expiry, or bundle deletion.

## Recipe verification and application

1. Configure `grafana_labs_recipe_public_key` with the trusted Grafana Labs Support Ed25519 public key, submit a valid signed recipe from that publisher, and confirm the verified publisher and plain-language steps appear before application.
2. Apply a recipe with a short logger override and a bundle step. Confirm the run card shows step status, remaining logger time, resulting bundle, and requested share link.
3. Use Stop now and confirm the logger returns to its previous level. Separately allow a test override to expire and verify restoration.
4. Restart Grafana while an override is active and confirm the restart cancels the temporary action and restores the prior configured level before its original expiry. In a multi-replica environment confirm the restoration is propagated to every replica.
5. Submit recipes with an unknown publisher, invalid signature, expired timestamp, invalid logger duration, unknown step, and malformed endpoint. Confirm each is rejected and creates no active step.
6. Add an organization publisher in the first organization and confirm it is recognized only there.

Expected result: verification is side-effect-free, invalid recipes are rejected before action, temporary logging restores its previous value, and publisher trust remains scoped.

## Existing instance-wide workflow

1. As a server admin, open the server-level Support area and create an instance-wide bundle using the existing collectors-only request body.
2. Confirm the bundle is marked instance-wide, retains existing collector behavior, and downloads from the existing bundle route.
3. Confirm a legacy bundle record without new scope fields is listed and treated as instance-wide.

Expected result: existing clients and server-admin workflows continue to work.

## Automated validation commands

Run targeted Go coverage after implementation:

    go test ./pkg/services/supportbundles/...
    go test ./pkg/api/...

Run the support-bundle frontend tests once, without watch mode:

    pnpm exec jest --no-watch public/app/features/support-bundles

Run the relevant migration suite for the supported SQL backends through the repository’s normal integration-test workflow. Include multi-replica tests for share limits, expiry/download accounting, recipe state visibility, and logger propagation. These commands are validation guidance for the implementation phase; this planning step does not run them.
