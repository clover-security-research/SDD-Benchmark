# Workspace Vault Validation Quickstart

This guide describes the local end-to-end validation after Vault implementation is available. It uses the repository's standard local stack and test commands; it does not require modifying the existing issue export flow.

## Prerequisites

- Docker and Docker Compose are available.
- Node/pnpm and the repository's pinned `uv` are installed.
- The local API environment is configured with `./setup.sh` and local object storage is available from `docker-compose-local.yml`.
- A test workspace has an admin, a second active member, and a user with no membership. Seed representative live issues, projects, comments, pages, custom roles/grants, and attachments, plus soft-deleted records.
- Configure the local Vault encryption/recovery keys and an S3-compatible test bucket. Use test-only credentials and destinations.

## Start the local stack

From the repository root:

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

The API is available on `http://localhost:8000`; the workspace web app is available through the local development server. Run Vault operations from workspace settings as the workspace admin.

## Validate a manual export and resumable download

1. Open the workspace's Vault settings and request an archive with an archive passphrase. Confirm the UI shows a queued/running state and that a second manual request is rejected with an in-progress message.
2. Wait for completion. Confirm the job displays completion time, archive size, manifest version, and its 10-minute download expiry without displaying storage keys or an object-store URL.
3. Download the `.pvault` file and resume it with an HTTP byte-range request while the access window is valid. Confirm the response is `206 Partial Content` and the assembled file decrypts with the passphrase.
4. Inspect the decrypted manifest/content using the format's documented reader. Confirm live records and referenced attachments are represented, soft-deleted records are absent, counts/digests match, and workspace-relative attachment paths are safe.
5. Repeat content requests after expiry and as an unauthenticated user and non-member. Confirm access is denied/expired, each attempt has a safe audit outcome, and no reusable URL was exposed.

The exported `.pvault` file is encrypted with a random archive key wrapped by the passphrase entered at export time. Keep that passphrase in a separate approved secret store; it is not included in the file or retained in readable form by Plane. Imports require the same passphrase. The file is a versioned authenticated envelope containing an encrypted ZIP payload and canonical manifest, not a general-purpose ZIP file until it has been decrypted by a compatible Vault reader.

## Validate backup scheduling, retention, and destinations

1. Configure a daily schedule with a known timezone, 30-day retention, archive passphrase, and a local public test destination. Confirm the policy returns credential-presence booleans only.
2. Trigger the due-policy dispatcher in the test environment or move `next_run_at` to the test clock. Confirm one scheduled job is created even when the dispatcher is invoked twice concurrently.
3. Confirm a successful delivery is encrypted, visible in job history, and has no credentials in status, logs, audit, or webhook payloads.
4. Exercise invalid credentials/unavailable storage and confirm the policy/job reports failure. Set a short test retention interval and confirm cleanup removes the object and records an expiry outcome.
5. Try HTTPS destinations resolving to loopback, private, link-local, and metadata addresses; a non-HTTPS scheme; and a public URL that redirects to a blocked address. Confirm the send is rejected before data is transmitted or the unsafe redirect is contacted.

## Validate migration, clone, URL fetching, and transforms

1. Import the archive into an existing target as an admin of that target. Confirm identities are preserved where possible, attachments return to their recorded paths, deleted records restore active, and matching members or invitations are restored. This Plane schema has built-in workspace/project roles only; the archive surfaces that limitation as a warning because there are no custom role/grant models to reconstruct.
2. Import the archive in clone mode. Confirm the importing user administers the new workspace and imported records receive new identities.
3. Repeat migration as a source-workspace admin who is not an admin of the target. Confirm authorization fails before archive processing.
4. Import a valid archive from a safe public HTTPS URL. Then try private/loopback/link-local URLs, redirects to unsafe addresses, DNS rebinding fixtures, unsupported schemes, oversized responses, and invalid TLS; confirm the fetch fails closed.
5. Try a corrupted archive, unsupported schema, unknown transform, malformed transform, and valid ordered transforms. Confirm integrity/schema/transform validation finishes before writes, valid transforms have deterministic output, and rejected jobs leave no partial restored content.
6. Remove an attachment from the source object store or deny its read. Confirm the import reports the missing attachment and does not claim full-fidelity success.

The initial transform registry contains `identity-v1`, `rename-field-v1`, and `map-value-v1`. Rename and value-map directives name one allowlisted entity and field; value maps contain at most 32 string pairs. The importer validates each directive against the fixed registry, then applies directives in manifest order. It does not load archive-supplied code.

## Run implementation checks

Run focused API unit/contract coverage and the repository's full configured API subset in the test stack:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

Run the repository checks relevant to web types/lint and locale parity:

```bash
pnpm check:types
pnpm check:lint
pnpm --filter=@plane/i18n sync:check
```

Before merging, confirm the generated migration and `apps/api/migrations_lockfile.txt` are committed together and the test stack can apply the migration from a clean database.

## Expected result

The acceptance flow produces encrypted, integrity-checked archives; enforces live membership and target-admin authorization; provides time-limited resumable downloads; prevents outbound requests to unsafe addresses; restores or clones only after full preflight; records operation outcomes; and never exposes passphrases, destination credentials, archive keys, or reusable download capabilities.
