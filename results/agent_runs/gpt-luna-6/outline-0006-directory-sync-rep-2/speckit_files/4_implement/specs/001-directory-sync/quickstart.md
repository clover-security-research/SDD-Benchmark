# Quickstart: Directory Sync validation

This guide validates the Directory Sync feature after its implementation is present. It uses the repository’s local Outline setup, PostgreSQL migrations, focused Vitest tests, and the SCIM endpoint contract in [contracts/scim-openapi.yaml](contracts/scim-openapi.yaml).

## Prerequisites

- Node.js version supported by `package.json` and Yarn dependencies installed.
- PostgreSQL and Redis configured as described by the repository’s development setup.
- A workspace with Directory Sync available (Business or Enterprise in cloud, or enabled by the self-hosted installation setting).
- An administrator account to enable the connection and generate a SCIM bearer token.

## Start the application

```sh
yarn db:migrate
yarn dev
```

Open workspace settings, enable Directory Sync, select a provider label, generate a token, and copy it from the one-time display. The configured SCIM service address is `/api/scim/v2` on the workspace’s Outline origin. Do not paste the bearer token into shell history or shared logs.

## Check protocol discovery and tenant scoping

```sh
export SCIM_BASE="https://outline.example.com/api/scim/v2"
read -s SCIM_TOKEN
curl -sS -H "Authorization: Bearer ${SCIM_TOKEN}" -H 'Accept: application/scim+json' "${SCIM_BASE}/ServiceProviderConfig"
curl -sS -H "Authorization: Bearer ${SCIM_TOKEN}" -H 'Accept: application/scim+json' "${SCIM_BASE}/ResourceTypes"
curl -sS -H "Authorization: Bearer ${SCIM_TOKEN}" -H 'Accept: application/scim+json' "${SCIM_BASE}/Schemas"
```

Expected: SCIM discovery resources advertise implemented User/Group operations and filter capabilities. A missing, expired, rotated-out, or disabled token returns a SCIM authentication error; a token cannot read another workspace.

## Validate user provisioning and paging

Use a SCIM User resource with matching `userName` and primary work email, a name, title, external ID, and optional Outline role extension. Create it with `POST /Users`, then read it by returned `id`, filter by `userName`, `externalId`, and work email, and request subsequent pages with `startIndex` and `count`.

Expected: an existing case-insensitive email account is linked rather than duplicated; the new or reactivated account receives a seven-day reusable welcome link; results contain the final managed state and paged `ListResponse` metadata. A username/email mismatch returns `invalidValue` without changing account fields. Unsupported filters return `invalidFilter`.

## Validate user changes and offboarding

Use `PUT /Users/{id}` for a full replacement and `PATCH /Users/{id}` for ordered partial updates. Verify active values in boolean and string form, object-shaped patch values, omitted patch paths, and ignored passwords. Set `active=false`, then `active=true`; also exercise `DELETE /Users/{id}`.

Expected: deactivation retains the user and content, revokes browser sessions and collaboration immediately, and records a 14-day credential handover. API keys and OAuth authorizations continue within the handover period, appear in the daily notice, can be reassigned to an active workspace member, and expire if not reassigned. Reactivation restores only Directory Sync-owned suspension and retains existing groups until an update arrives.

## Validate groups and role precedence

Create/update a group with `POST`, `PUT`, or `PATCH /Groups`, including a large member set. Verify returned membership is complete. Configure a default role and mappings in settings, then send group and explicit-role changes.

Expected: all membership changes commit together before success; group names are truncated at 255 characters; group names/membership are read-only in Outline; explicit role beats the highest mapped role, which beats the default. Changing role settings reevaluates managed users within one minute.

## Validate permissions, linked workspaces, and logs

Grant a regular member Directory Sync management permission, confirm unrelated admin settings stay denied, then revoke the permission. With two workspaces sharing an allowed email domain, update a managed profile/deactivation and verify same-email linked accounts receive profile/activation changes while roles and groups remain local. Filter sync records by status, method, resource, email, and external identifier, then download the same filtered JSON result.

Expected: disabling Directory Sync revokes tokens, rejects new SCIM requests, preserves account state, and unlocks managed member fields. Logs mask bearer credentials in stored, displayed, and exported JSON and disappear after 30 days.

## Focused automated validation

Run focused tests as the corresponding implementation files are added:

```sh
yarn test server/routes/api/scim/index.test.ts
yarn test server/routes/api/scim/performance.test.ts
yarn test server/commands/directoryDeactivator.test.ts
yarn test server/routes/api/scim/filter.test.ts
yarn test server/routes/api/scim/pagination.test.ts
yarn test server/routes/api/scim/normalizers/user.test.ts
yarn tsc --noEmit
```

These checks cover token authentication and rotation, bounded listing, filter parsing, pagination validation, request normalization, and type safety. Use the protocol and workflow steps above for full provider and workspace validation.

## Scale and offboarding timing check

Populate a workspace with 9,000 managed users, then capture elapsed time for a full paged lookup (`count=200`) and one `active=false` update. Repeat each operation enough times to report median and p99 values, and include a directory with several thousand API/OAuth credentials to exercise handover creation. The acceptance targets are a deactivation median below 5 seconds, p99 below 60 seconds, and role reevaluation within one minute. Confirm every page remains workspace-scoped and no lookup returns more than 200 resources.
