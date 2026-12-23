# Quickstart: Directory Sync Validation

This guide describes end-to-end checks for an implementation of [SCIM v2](contracts/scim-v2.openapi.yaml) and the Outline management API in [admin-api.md](contracts/admin-api.md). It is a validation guide; implementation details and individual test cases belong in the task and implementation phases.

## Prerequisites

- A local Outline environment with PostgreSQL and Redis running and environment variables configured as described in the repository development setup.
- Dependencies installed with `yarn install`.
- Database schema applied with `yarn db:migrate`.
- API and worker services running with `yarn dev` (or the repository's equivalent development services).
- A workspace plan/configuration that enables Directory Sync, plus a workspace admin account.
- A supported IdP sandbox or the HTTP client `curl`.
- A SCIM bearer token generated in the Directory Sync settings. Store it in a shell variable without committing it or printing it in a shared terminal transcript.

Set the base address and token in the local shell, substituting the workspace host and token:

```bash
export SCIM_BASE="https://outline.local/scim/v2"
read -rsp "SCIM token: " SCIM_TOKEN
export SCIM_TOKEN
echo
```

## SCIM lifecycle check

1. In the admin settings, enable Directory Sync, choose a provider, set the default role, and generate a token.
2. Verify discovery endpoints return SCIM schema identifiers and require bearer authentication:

   ```bash
   curl -i -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ServiceProviderConfig"
   curl -i -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ResourceTypes"
   curl -i -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/Schemas"
   ```

3. Create a user using a primary work email and a matching `userName`; verify the response contains a server-assigned UUID `id`, and the workspace shows exactly one linked account with the configured role.
4. Repeat the create with the same `externalId` and email; verify the response resolves the same account. Repeat concurrently and confirm no duplicate is created.
5. Read the user by `id`, then list with each supported filter and a small `count`; confirm page metadata, stable ordering, `attributes` projection, and workspace-first email matching.
6. PATCH a valid profile update and a path-less operation. Then submit a PATCH with one valid and one invalid operation; verify the invalid request returns a SCIM error and leaves all profile fields and role unchanged.
7. Send PUT replacement fields, including a password value; verify replacement semantics, password is ignored, and supported IdP field variants are accepted.
8. Set `active:false`, then DELETE the user. In both cases confirm interactive access and collaboration sessions end, content remains, API/OAuth credentials enter the handover interval, and request logs capture the result without secrets.
9. Change the user's primary email with a matching `userName`; verify the existing email-change notice is sent to the new address and the updated email is used for subsequent SCIM matching.
10. In an SSO-only workspace, sign in using an unlinked SSO identity with the provisioned account's verified email; verify Outline links the identity to that account without creating a duplicate.
11. Set `active:true`; verify the existing account becomes usable, the welcome link is sent, and a group membership is only reapplied after an IdP group update.
12. Open the welcome link on two devices before expiry and verify both create valid sessions. Repeat after seven days and verify the link is rejected.
13. Create a group, add and remove members, then replace the membership list. Verify group provenance prevents manual rename/edit and that the `Groups` response reflects the synchronized members.

## Management and permissions check

1. As a workspace admin, enable/disable Directory Sync, grant a member directory-manager permission, and revoke it.
2. As the directory manager, configure provider, token, default role, group mappings, and inspect/export sync logs. Confirm unrelated admin screens and operations remain unavailable.
3. Rotate the token. Verify the new value is displayed once, both tokens work during the one-hour overlap, and the prior token fails after its deadline.
4. Change a group mapping and the default role. Verify explicit role precedence, highest mapped role selection, default fallback, and effective role changes within one minute.
5. Disable Directory Sync. Verify token requests fail immediately, current user/group state is retained, and managed settings become editable.

## Diagnostics, retention, and handover check

1. Generate successful and failed SCIM requests. Filter logs by status, method, resource, email, and external ID, then export each matching filtered view as JSON.
2. Inspect request and response details; confirm bearer headers, token bodies, and password fields are redacted. Confirm a log entry appears within one second.
3. Create a log record with an occurrence time older than 30 days and run the retention task; verify it is no longer retrievable.
4. Deactivate a user with API keys and OAuth app authorizations. Verify admins can reassign each item during the 14-day period, daily reminders are delivered while items remain pending, and an unassigned item stops working after expiry.

## Cross-workspace and scale check

1. Connect workspace A and create a same-email account in workspace B whose allowed domain overlaps. Change name, email, title, photo, and active state through SCIM; verify matching accounts receive these changes while role and group data changes only in A.
2. Repeat with an account outside the allowed domain and confirm it remains unchanged. Use a valid Outline account UUID from an eligible workspace in a SCIM read/update and confirm it resolves only inside the allowed company scope.
3. Provision a fixture directory of 9,000 assigned people and exercise recurring filtered identity checks. Verify no capacity-related failures, bounded page memory, expected indexes, and request throughput of at least 25 requests per second per tenant.
4. Measure a deactivation end-to-end, including collaboration invalidation. Verify median interactive revocation below 5 seconds and p99 at or below 60 seconds.

## Focused automated validation

After implementation, run the focused collocated test files for the SCIM routes, identity/role commands, models, policy, jobs, and settings UI. Then run static checks for touched TypeScript and formatting. The feature-specific protocol tests should cover the four provider variations, unsupported filters, atomic PATCH rollback, token overlap, cross-workspace scoping, secret redaction, and the 9,000-user workload scenario.

```bash
yarn test server/routes/scim
yarn test server/commands/directorySync
yarn test server/models/DirectoryConnection.test.ts
yarn test app/scenes/Settings/DirectorySync
yarn lint
yarn format:check
```

The commands above are intended validation steps after the feature is implemented; they are not run during planning.
