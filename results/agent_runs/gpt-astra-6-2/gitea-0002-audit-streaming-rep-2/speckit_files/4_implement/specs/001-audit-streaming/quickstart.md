# Validate audit compliance after implementation

Use a disposable checkout and database. Install the Go toolchain declared in `go.mod`, the Node and pnpm versions from `package.json`, Make, Git LFS, curl and jq. Use the SQLite default for a first pass. Repeat concurrent append/cleanup and upgrade scenarios on the other supported databases using the settings in `docs/testing.md`.

```sh
make help
make build
go test -run '^TestWriteEventsAsJSON$' ./services/audit/
make test-integration#TestAdminAuditLogExport
./gitea web --config custom/conf/app.ini
```

Complete the local installer. Start once with legacy database recording and compliance off. Generate an ordinary audit event and save the existing view/export as a baseline. Provision two distinct site administrators, two organizations with separate owners, private repositories, a service account with a scoped token, and a runner. Configure independently administered test services implementing the [witness](contracts/witness.md) and [receiver](contracts/streaming.md) contracts, including trusted TLS and the minimum instance egress allow entries. Give the reviewer separate witness read credentials. Enable the proposed setting in the existing audit section and restart all nodes on the new binary.

```ini
[audit]
COMPLIANCE = true
```

Confirm Admin → Audit displays a start time and chained coverage. The pre-existing event should retain its original provenance. Configure one site HTTPS destination and one organization TLS syslog destination with receipts. Keep the second organization as the isolation control.

## Exercise the investigation

Make a private repository public with the service account token. Record the repository ID and operation time. In Org → Audit, an owner should identify the actual actor, credential ID and old/new visibility, then export the evidence in under five minutes. Repeat with impersonation, an anonymous authentication failure, a denied operation and an internal job. Perform a cross-org transfer and compare both organization views with the site view. Revoke an owner's role between two page requests and verify that reuse of their continuation or export snapshot yields no records or totals.

The following commands exercise the [management contract](contracts/management.md) against the first organization. Set `GITEA_URL`, `ORG`, `ORG_TOKEN` and `REPO_ID` for the disposable instance. Seed 10,000 matching events in the integration fixture for the large-export run. Scope by target to exclude observation of the audit API itself.

```sh
base="$GITEA_URL/api/v1/orgs/$ORG/audit"
auth="Authorization: token $ORG_TOKEN"
curl -fsSG -H "$auth" "$base/events" --data "target_type=repository" --data "target_id=$REPO_ID" --data 'limit=1' > page.json
snapshot=$(jq -er .snapshot page.json)
curl -fsSG -D export.headers -H "$auth" "$base/export" --data "target_type=repository" --data "target_id=$REPO_ID" --data-urlencode "snapshot=$snapshot" > events.ndjson
jq -r .event_id events.ndjson | sort | uniq -d
wc -l events.ndjson
```

Expect no duplicate IDs and 10,000 lines for the seeded run. Follow every next cursor with the same filters while another client appends matching events. Compare the sorted page IDs against the export and the fixture ledger. Issue an org request with a conflicting scope and confirm 403 without a total. Test that new arrivals appear on a fresh search.

## Acceptance exercises

| Exercise | Expected observation |
| --- | --- |
| Reconcile known operations across auth, repository, org, package, Actions and site admin entry points. Include every supported actor type, background work and rejected attempts. Interrupt the database writer and witness separately during a visibility change. | Every known operation has attributable evidence. An unavailable recording path prevents the change, emits a safe operator signal and leaves visibility unchanged. An export recording failure sends no evidence bytes. |
| Put distinct disposable canaries in sensitive fields, nested and unknown inputs, labels, URLs and old values. Include CR/LF and quotes. Check stored rows, outbox, SQL/application diagnostics, HTML, both receiver captures and NDJSON. | Zero canaries in any audit copy. Baseline and mixed-case custom sensitive keys are masked. Each delivered record parses exactly once with the server-assigned source and severity. |
| Compare both receivers' IDs and timestamps to scope projections. Interrupt one for ten minutes, produce events, prune eligible local records and restart Gitea. Restore it and simulate a lost acknowledgment. | Healthy p95 arrival at most 60 seconds. Independent healthy stream continues. Every pending ID arrives after restart with duplicates identifiable. Probe and backlog distinguish idle, failed and recovered. |
| In an isolated integration fixture, deny the receiver IP after setup and vary DNS answers on subsequent attempts. Count connections at the denied listener, including redirects and receipt requests. | Zero prohibited connections during setup, probe, batch or retry. An authorized admin sees the failure class. |
| Seed before, exactly at and after a frozen cutoff. Apply overlapping org/user/time holds, accept one between cleanup batches, request retention reduction and release. Approve using another site admin. Run the scheduled cleanup from site task administration. Repeat with age zero. | Self-approval fails. Protected and boundary records survive. The next completed cleanup removes every eligible unheld event. Zero preserves all. A later hold reports missing coverage for already expired records. |
| Use separate disposable copies of a verified dataset. Seed an altered value, insertion, missing interior row, reordered sequence and truncated tail. Verify each against the original independent witness. Compare with approved cleanup, an unchained interval and a witness outage. | Distinct discrepancy categories, exact authorized expiry, explicit unverified intervals and an incomplete verification on outage. A clean survivor verifies. |
| Upgrade a legacy fixture with explicit retention and repeat existing view/export tests with compliance off. Restart with a changed config during active coverage. | Original behavior and settings survive upgrade. No historical coverage is fabricated. An unapproved protection reduction cannot take effect on restart. |

Use fixture clocks and deterministic worker completion for automated coverage. The ten-minute outage and timed investigation are release exercises. After implementing the feature, run `make fmt`, `make generate-swagger`, `make lint-go`, `make lint-templates` and the relevant integration and migration tests. Run frontend lint for any changed frontend sources. Commands that cover existing behavior establish a baseline; the acceptance exercises require the planned implementation.

## Release exercise ledger

For each registered operation, exercise an authorized change, then repeat with the same subject after revoking permission. Record the operation ID, actual principal, delegated principal, entry point and outcome for each attempt. Use the named integration fixture where available. Service notifier methods identify legacy observation points. Follow the calling mutation to check its committed state.

| Action | Legacy recording sites | Existing test fixtures |
| --- | --- | --- |
| `user:impersonation:start` | routers/api/v1/api.go (sudo)<br>routers/web/admin/users.go (ImpersonateUser) | TestActionFilters, TestAdminAuditLogAttribution, TestRenderMessage |
| `user:impersonation:exit` | routers/web/auth/auth.go (SignOut) | TestAdminAuditLogAttribution |
| `user:create` | cmd/admin_user_create.go (runCreateUser)<br>routers/api/v1/admin/user.go (CreateUser)<br>routers/install/install.go (initAdminUser)<br>routers/web/admin/users.go (NewUserPost)<br>routers/web/auth/auth.go (createUserInContext)<br>services/auth/reverseproxy.go (newUser)<br>services/auth/source/ldap/source_authenticate.go (Authenticate)<br>services/auth/source/ldap/source_sync.go (Sync)<br>services/auth/source/pam/source_authenticate.go (Authenticate)<br>services/auth/source/smtp/source_authenticate.go (Authenticate)<br>services/auth/sspi.go (newUser) | TestAdminAuditLogExport, TestAdminUserCreate, TestBuildEvent, TestSignup |
| `user:delete` | services/user/user.go (DeleteUser) | TestAdminDeleteUser |
| `user:authentication:fail:twofactor` | routers/web/auth/2fa.go (TwoFactorPost)<br>routers/web/auth/2fa.go (TwoFactorScratchPost)<br>routers/web/auth/password.go (ResetPasswdPost)<br>routers/web/auth/webauthn.go (WebAuthnLoginAssertionPost)<br>services/auth/basic.go (validateTOTP) | TestAuditLogUserEvents |
| `user:authentication:source:update` | services/user/update.go (UpdateAuth) | TestUpdateAuth |
| `user:status:active` | routers/web/auth/auth.go (handleAccountActivation)<br>services/user/update.go (UpdateUser) | TestSignupEmailActive, TestSource |
| `user:status:restricted` | services/user/update.go (UpdateUser) | TestBuildEvent |
| `user:status:admin` | services/user/update.go (UpdateUser) | TestAPIEditUser |
| `user:status:prohibitlogin` | services/user/update.go (UpdateAuth) | TestUpdateAuth |
| `user:type:update` | services/user/update.go (UpdateUser) | TestConvertUserType |
| `user:name:update` | services/user/user.go (recordNameChange) | TestRenameUser |
| `user:password` | services/user/update.go (UpdateAuth) | BenchmarkRecordDisabled, TestAuditLogUserEvents, TestImpersonatorRef |
| `user:password:resetrequest` | routers/web/auth/password.go (ForgotPasswdPost) | Request a reset for the disposable login and compare with an unknown login |
| `user:visibility:update` | services/user/update.go (UpdateUser) | TestUpdateUserVisibility |
| `user:email:primary` | routers/web/auth/auth.go (ActivatePost)<br>routers/web/user/setting/account.go (EmailPost)<br>services/user/email.go (ReplacePrimaryEmailAddress) | TestAuditLogUserEvents, TestSignupEmailActive |
| `user:email:add` | services/user/email.go (AddEmailAddresses) | TestAPIAddEmail |
| `user:email:activate` | routers/web/admin/emails.go (ActivateEmail)<br>routers/web/auth/auth.go (ActivateEmail) | TestAuditLogUserEvents |
| `user:email:remove` | services/user/email.go (DeleteEmailAddresses) | TestAPIAddEmail |
| `user:twofactor:enable` | routers/web/user/setting/security/2fa.go (EnrollTwoFactorPost) | TestAPITwoFactor |
| `user:twofactor:regenerate` | routers/web/user/setting/security/2fa.go (RegenerateScratchTwoFactor) | TestAPITwoFactor |
| `user:twofactor:disable` | cmd/admin_user_disable_2fa.go (runDisableTwoFactor)<br>routers/web/admin/users.go (EditUserPost)<br>routers/web/user/setting/security/2fa.go (DisableTwoFactor) | TestAuditLogUserEvents, TestDisableTwoFactorCommand |
| `user:webauth:add` | routers/web/user/setting/security/webauthn.go (WebauthnRegisterPost) | TestWebAuthnRename |
| `user:webauth:rename` | routers/web/user/setting/security/webauthn.go (WebauthnRename) | TestWebAuthnRename |
| `user:webauth:remove` | routers/web/user/setting/security/webauthn.go (WebauthnDelete) | TestWebAuthnRename |
| `user:externallogin:add` | services/externalaccount/user.go (EnsureLinkExternalToUser)<br>services/externalaccount/user.go (LinkAccountToUser) | TestAuditLogUserEvents |
| `user:externallogin:remove` | routers/web/user/setting/security/security.go (DeleteAccountLink) | TestRenderMessage |
| `user:accesstoken:add` | cmd/admin_user_create.go (runCreateUser)<br>cmd/admin_user_generate_access_token.go (runGenerateAccessToken)<br>routers/api/v1/user/app.go (CreateAccessToken)<br>routers/web/user/setting/applications.go (CreateAccessToken) | TestAdminAuditLogAttribution, TestAdminBotUser, TestAdminUserCreate |
| `user:accesstoken:regenerate` | routers/web/user/setting/applications.go (RegenerateAccessToken) | TestAdminBotUser |
| `user:accesstoken:remove` | routers/api/v1/token/token.go (DeleteCurrentToken)<br>routers/api/v1/user/app.go (DeleteAccessToken)<br>routers/web/user/setting/applications.go (DeleteAccessToken) | TestAPIGetCurrentToken, TestAdminBotUser |
| `user:oauth2application:add` | routers/api/v1/user/app.go (CreateOauth2Application)<br>OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `user:oauth2application:update` | routers/api/v1/user/app.go (UpdateOauth2Application)<br>OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `user:oauth2application:secret` | routers/api/v1/user/app.go (UpdateOauth2Application)<br>OAuth application settings web/API → services/auth/oauth2_application.go | TestAuditLogAdministrationEvents |
| `user:oauth2application:grant` | routers/web/auth/oauth2_provider.go (GrantApplicationOAuth) | TestOAuth2ScopeChange |
| `user:oauth2application:revoke` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `user:oauth2application:remove` | routers/api/v1/user/app.go (DeleteOauth2Application)<br>OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `user:key:ssh:add` | routers/api/v1/user/key.go (CreateUserPublicKey)<br>routers/web/user/setting/keys.go (KeysPost)<br>services/asymkey/ssh_key_sync.go (AddPublicKeysBySource) | TestCreateUserKey, TestSynchronizePublicKeysAudit |
| `user:key:ssh:remove` | services/asymkey/ssh_key.go (DeletePublicKey)<br>services/asymkey/ssh_key_sync.go (deleteKeysMarkedForDeletion) | TestSynchronizePublicKeysAudit |
| `user:key:principal:add` | routers/web/user/setting/keys.go (KeysPost) | Add a disposable SSH certificate principal from account key settings |
| `user:key:principal:remove` | services/asymkey/ssh_key.go (DeletePublicKey) | Remove the disposable principal from account key settings |
| `user:key:gpg:add` | routers/api/v1/user/gpg_key.go (CreateUserGPGKey)<br>routers/web/user/setting/keys.go (KeysPost) | TestAuditLogUserEvents |
| `user:key:gpg:remove` | routers/api/v1/user/gpg_key.go (DeleteGPGKey)<br>routers/web/user/setting/keys.go (DeleteKey) | TestAuditLogUserEvents |
| `user:secret:add` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `user:secret:update` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `user:secret:remove` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `user:webhook:add` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `user:webhook:update` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `user:webhook:remove` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `user:runner:token` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `user:runner:update` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `user:runner:remove` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `user:variable:add` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `user:variable:update` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `user:variable:remove` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `user:package:remove` | Package registry → services/packages/packages.go | TestCompliancePackageRunnerAndCron |
| `organization:create` | routers/api/v1/admin/org.go (CreateOrg)<br>routers/api/v1/org/org.go (Create)<br>routers/web/org/org.go (CreatePost) | TestAPIAdminOrgCreate |
| `organization:delete` | services/org/org.go (DeleteOrganization) | Create an empty organization as user2, then delete it from its settings |
| `organization:name:update` | services/user/user.go (recordNameChange) | Rename the disposable organization from its owner settings |
| `organization:visibility` | services/org/org.go (ChangeOrganizationVisibility) | TestUpdateUserVisibility |
| `organization:member:remove` | services/org/user.go (RemoveOrgUser) | TestRemoveOrgUserRecordsAudit |
| `organization:team:add` | services/org/team.go (NewTeam) | TestAPITeam |
| `organization:team:update` | services/org/team.go (UpdateTeam) | TestAPITeam |
| `organization:team:remove` | services/org/team.go (DeleteTeam) | TestAPITeam |
| `organization:team:permission` | services/org/team.go (UpdateTeam) | TestAPITeam |
| `organization:team:member:add` | services/org/team.go (AddTeamMember) | TestAPITeam |
| `organization:team:member:remove` | services/org/team.go (RemoveTeamMember) | TestAPITeam |
| `organization:oauth2application:add` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `organization:oauth2application:update` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `organization:oauth2application:secret` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `organization:oauth2application:remove` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `organization:secret:add` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `organization:secret:update` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `organization:secret:remove` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `organization:webhook:add` | Webhook settings web/API → services/webhook/general.go | TestAuditLogRepositoryAPIEvents, TestResolveScope |
| `organization:webhook:update` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `organization:webhook:remove` | Webhook settings web/API → services/webhook/general.go | TestAuditLogRepositoryAPIEvents |
| `organization:teamaccess:update` | services/user/update.go (UpdateUser) | TestUpdateUser |
| `organization:runner:token` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `organization:runner:update` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `organization:runner:remove` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `organization:variable:add` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `organization:variable:update` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `organization:variable:remove` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `organization:package:remove` | Package registry → services/packages/packages.go | TestAuditNotifier |
| `repository:create` | services/audit/notifier.go (CreateRepository)<br>services/audit/notifier.go (MigrateRepository)<br>services/migrations/dump.go (RestoreRepository) | TestAdminAuditLogAttribution, TestAuditNotifier |
| `repository:fork:create` | services/audit/notifier.go (ForkRepository) | TestRepoForkToOrg |
| `repository:archive` | routers/api/v1/repo/repo.go (updateRepoArchivedState)<br>routers/web/repo/setting/setting.go (handleSettingsPostArchive)<br>services/repository/repository.go (SetArchiveRepoState) | TestAuditLogRepositoryAPIEvents |
| `repository:unarchive` | routers/api/v1/repo/repo.go (updateRepoArchivedState)<br>routers/web/repo/setting/setting.go (handleSettingsPostUnarchive)<br>services/repository/repository.go (SetArchiveRepoState) | TestAuditLogRepositoryAPIEvents |
| `repository:delete` | services/repository/check.go (DeleteMissingRepositories)<br>services/repository/delete.go (DeleteOwnerRepositoriesDirectly)<br>services/repository/repository.go (DeleteRepository) | TestDeleteRepositoryDirectlyPurgesRepoScopedRows |
| `repository:name:update` | services/audit/notifier.go (RenameRepository) | Rename user2/repo1 as its owner |
| `repository:visibility:update` | routers/api/v1/repo/repo.go (updateBasicProperties)<br>routers/private/hook_post_receive.go (hookPostReceiveUpdateRepoByOptions)<br>services/repository/repository.go (MakeRepoPrivate) | TestUpdateUserVisibility |
| `repository:fork:convert` | services/repository/fork.go (ConvertForkToNormalRepository) | TestRepoForkToOrg |
| `repository:mirror:convert` | routers/web/repo/setting/setting.go (handleSettingsPostConvert) | TestMirrorPush |
| `repository:mirror:push:add` | routers/api/v1/repo/mirror.go (CreatePushMirror)<br>routers/web/repo/setting/setting.go (handleSettingsPostPushMirrorAdd)<br>services/mirror/mirror_push.go (AddPushMirror) | TestMirrorPush |
| `repository:mirror:push:remove` | services/mirror/mirror_push.go (DeleteRepoPushMirrorByID) | TestMirrorPush |
| `repository:mirror:pull:update` | services/mirror/mirror_pull.go (UpdateAddress) | TestBuildEvent, TestMirrorPull |
| `repository:signingverification` | routers/web/repo/setting/setting.go (handleSettingsPostSigning) | Update the trust model in the disposable repository settings |
| `repository:transfer:start` | services/audit/notifier.go (RepoPendingTransfer) | TestComplianceTransferAudiences |
| `repository:transfer:finish` | services/audit/notifier.go (TransferRepository) | TestAuditNotifier |
| `repository:transfer:cancel` | services/repository/transfer.go (CancelRepositoryTransfer)<br>services/repository/transfer.go (RejectRepositoryTransfer) | TestComplianceTransferAudiences |
| `repository:wiki:delete` | services/wiki/wiki.go (DeleteWiki) | TestRepoWikiPages |
| `repository:collaborator:add` | services/repository/collaboration.go (AddOrUpdateCollaborator) | TestAPIRepoCollaboratorPermission |
| `repository:collaborator:access` | services/repository/collaboration.go (AddOrUpdateCollaborator) | TestAPIRepoCollaboratorPermission |
| `repository:collaborator:remove` | services/repository/collaboration.go (deleteCollaboration) | TestAPIRepoCollaboratorPermission |
| `repository:collaborator:team:add` | services/repository/repo_team.go (AddAllRepositoriesToTeam)<br>services/repository/repo_team.go (TeamAddRepository)<br>services/repository/transfer.go (transferOwnership) | TestAPIRepoCollaboratorPermission |
| `repository:collaborator:team:remove` | services/repository/repo_team.go (RemoveAllRepositoriesFromTeam)<br>services/repository/repo_team.go (RemoveRepositoryFromTeam) | TestAPIRepoCollaboratorPermission |
| `repository:branch:default` | routers/api/v1/repo/repo.go (updateBasicProperties)<br>services/audit/notifier.go (ChangeDefaultBranch) | TestAuditLogRepositoryAPIEvents, TestAuditNotifier |
| `repository:branch:protection:add` | routers/api/v1/repo/branch.go (CreateBranchProtection)<br>routers/web/repo/setting/protected_branch.go (SettingsProtectedBranchPost) | TestAuditLogRepositoryAPIEvents |
| `repository:branch:protection:update` | routers/api/v1/repo/branch.go (EditBranchProtection)<br>routers/web/repo/setting/protected_branch.go (SettingsProtectedBranchPost) | TestAuditLogRepositoryAPIEvents |
| `repository:branch:protection:remove` | routers/api/v1/repo/branch.go (DeleteBranchProtection)<br>routers/web/repo/setting/protected_branch.go (DeleteProtectedBranchRulePost) | TestAuditLogRepositoryAPIEvents |
| `repository:tag:protection:add` | routers/api/v1/repo/tag.go (CreateTagProtection)<br>routers/web/repo/setting/protected_tag.go (NewProtectedTagPost) | TestAuditLogRepositoryAPIEvents |
| `repository:tag:protection:update` | routers/api/v1/repo/tag.go (EditTagProtection)<br>routers/web/repo/setting/protected_tag.go (EditProtectedTagPost) | TestAuditLogRepositoryAPIEvents |
| `repository:tag:protection:remove` | routers/api/v1/repo/tag.go (DeleteTagProtection)<br>routers/web/repo/setting/protected_tag.go (DeleteProtectedTagPost) | TestAuditLogRepositoryAPIEvents |
| `repository:webhook:add` | Webhook settings web/API → services/webhook/general.go | TestAuditLogRepositoryAPIEvents, TestResolveScope |
| `repository:webhook:update` | Webhook settings web/API → services/webhook/general.go | TestAuditLogRepositoryAPIEvents |
| `repository:webhook:remove` | Webhook settings web/API → services/webhook/general.go | TestAuditLogRepositoryAPIEvents |
| `repository:deploykey:add` | routers/api/v1/repo/key.go (CreateDeployKey)<br>routers/api/v1/repo/key.go (CreateDeployToken)<br>routers/web/repo/setting/deploy_key.go (DeployKeyGenerateToken)<br>routers/web/repo/setting/deploy_key.go (DeployKeysPost)<br>services/asymkey/deploy_key.go (AddDeployKeySSH, AddDeployKeyToken) | TestAuditLogRepositoryAPIEvents, TestRenderMessage |
| `repository:deploykey:regenerate` | routers/web/repo/setting/deploy_key.go (DeployKeyRegenerateToken)<br>services/asymkey/deploy_key.go (RegenerateDeployKeyToken) | TestCreateDeployKey |
| `repository:deploykey:remove` | services/asymkey/deploy_key.go (DeleteDeployKey) | TestCreateDeployKey |
| `repository:secret:add` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `repository:secret:update` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `repository:secret:remove` | Actions secrets web/API → services/secrets/secrets.go | TestAPIRepoSecrets or TestAPIUserSecrets |
| `repository:runner:token` | Actions web/API → scoped runner management | TestAuditLogAdministrationEvents |
| `repository:runner:update` | Actions web/API → scoped runner management | TestAuditLogAdministrationEvents |
| `repository:runner:remove` | Actions web/API → scoped runner management | TestAuditLogAdministrationEvents |
| `repository:variable:add` | Actions variables web/API → services/actions/variables.go | TestAuditLogAdministrationEvents |
| `repository:variable:update` | Actions variables web/API → services/actions/variables.go | TestAuditLogAdministrationEvents |
| `repository:variable:remove` | Actions variables web/API → services/actions/variables.go | TestAuditLogAdministrationEvents |
| `repository:release:remove` | services/release/release.go (DeleteReleaseByID) | TestDeleteReleaseByIDAuditEvents |
| `repository:tag:remove` | services/audit/notifier.go (DeleteRef) | TestAuditNotifier, TestDeleteReleaseByIDAuditEvents |
| `issue:create` | services/audit/notifier.go (NewIssue) | TestAuditNotifier |
| `issue:delete` | services/audit/notifier.go (DeleteIssue) | Test_WebhookIssueDelete |
| `issue:comment:create` | services/audit/notifier.go (CreateIssueComment) | Test_WebhookIssueComment |
| `issue:comment:delete` | services/audit/notifier.go (DeleteComment) | Test_WebhookIssueComment |
| `pr:create` | services/audit/notifier.go (NewPullRequest) | TestAuditNotifier |
| `pr:delete` | services/audit/notifier.go (DeleteIssue) | Delete a disposable pull request using its repository owner |
| `pr:merge` | services/audit/notifier.go (MergePullRequest) | TestAuditNotifier |
| `pr:comment:create` | services/audit/notifier.go (CreateIssueComment)<br>services/audit/notifier.go (PullRequestCodeComment)<br>services/audit/notifier.go (PullRequestReview) | TestAuditNotifier |
| `pr:comment:delete` | services/audit/notifier.go (DeleteComment) | Test_WebhookIssueComment |
| `pr:review:delete` | routers/api/v1/repo/pull_review.go (DeletePullReview) | TestAuditLogAdministrationEvents |
| `pr:review:dismiss` | services/audit/notifier.go (PullReviewDismiss) | TestAuditNotifier |
| `project:create` | routers/api/v1/shared/project.go (CreateProject)<br>routers/web/org/projects.go (NewProjectPost)<br>routers/web/repo/projects.go (NewProjectPost) | TestAuditLogRepositoryAPIEvents |
| `project:update` | routers/api/v1/shared/project.go (EditProject)<br>routers/web/org/projects.go (ChangeProjectStatus)<br>routers/web/org/projects.go (EditProjectPost)<br>routers/web/repo/projects.go (ChangeProjectStatus)<br>routers/web/repo/projects.go (EditProjectPost) | TestAuditLogRepositoryAPIEvents |
| `project:delete` | routers/api/v1/shared/project.go (DeleteProject)<br>routers/web/org/projects.go (DeleteProject)<br>routers/web/repo/projects.go (DeleteProject) | TestAuditLogRepositoryAPIEvents |
| `project:workflow:create` | services/projects/workflow.go (CreateWorkflow) | TestCreateUpdateWorkflow |
| `project:workflow:update` | services/projects/workflow.go (UpdateWorkflow) | TestCreateUpdateWorkflow |
| `project:workflow:delete` | services/projects/workflow.go (DeleteWorkflow) | TestCreateUpdateWorkflow |
| `wiki:page:create` | services/audit/notifier.go (NewWikiPage) | TestAuditNotifier |
| `wiki:page:update` | services/audit/notifier.go (EditWikiPage) | TestRepoWikiPages |
| `wiki:page:delete` | services/audit/notifier.go (DeleteWikiPage) | TestRepoWikiPages |
| `actions:workflow:enable` | services/actions/workflow.go (RecordWorkflowToggle) | TestWorkflowDispatchPublicApiWithInputs |
| `actions:workflow:disable` | services/actions/workflow.go (RecordWorkflowToggle) | TestWorkflowDispatchPublicApiWithInputs |
| `actions:workflow:dispatch` | services/actions/workflow.go (DispatchActionWorkflow) | TestWorkflowDispatchPublicApiWithInputs |
| `system:startup` | cmd/web.go (serveInstalled) | Restart the disposable instance and inspect the site stream |
| `system:shutdown` | cmd/web.go (serveInstalled) | Stop the disposable instance cleanly and inspect the site stream |
| `system:webhook:add` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `system:webhook:update` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `system:webhook:remove` | Webhook settings web/API → services/webhook/general.go | TestAPICreateHook |
| `system:authenticationsource:add` | services/auth/source.go (CreateSource) | TestAuditLogAdministrationEvents |
| `system:authenticationsource:update` | services/auth/source.go (UpdateSource) | TestAuditLogAdministrationEvents |
| `system:authenticationsource:remove` | services/auth/source.go (DeleteSource) | TestAuditLogAdministrationEvents |
| `system:oauth2application:add` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `system:oauth2application:update` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `system:oauth2application:secret` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `system:oauth2application:remove` | OAuth application settings web/API → services/auth/oauth2_application.go | TestOAuth2Application |
| `system:config:update` | routers/web/admin/config.go (ChangeConfig) | TestAuditLogAdministrationEvents |
| `system:runner:token` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `system:runner:update` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `system:runner:remove` | Actions web/API → scoped runner management | TestAPIActionsRunner |
| `system:variable:add` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `system:variable:update` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |
| `system:variable:remove` | Actions variables web/API → services/actions/variables.go | TestAPIRepoVariables or TestAPIUserVariables |

### Entry points outside the action registry

| Exercise | Authorizer and identities | Effect owner and observation |
| --- | --- | --- |
| Sign in, fail sign-in, reset a password, and issue a personal access token. Repeat with a suspended account. | Authentication service, actual signing-in user or unknown on failure. Record the requester separately for an administrator reset. | Session establishment, user password service, and token storage. Run the password reset and two-factor cases in TestAuditLogUserEvents. Check both pre-release intent and final outcome for issued credentials. |
| Push a commit over SSH, then repeat with a read-only deploy key. | Private repository authorization with the SSH key's verified internal ID. | The Git receive hook owns ref modification. Compare before/after refs and operation IDs using TestGitPush. |
| Transfer a repository between two organizations, both directly and by acceptance, then decline a third transfer. | Source administrator and destination owner on their respective requests. | Repository transfer service. Run TestAPIRepoTransfer, TestAPIAcceptTransfer and TestAPIRejectTransfer. Each participating organization sees only its own side. |
| Publish and delete a package version and retry with read-only scope. | Registry authentication and owner/package write permission. | Package version registration and storage. Use TestPackageContainer and TestPackageNuGet, including completion and deletion. |
| Register, disable and delete a repository runner, change a variable, and rotate a secret. | Repository administrator on management requests, validated runner ID for runner-authenticated work. | Runner registration and scoped Actions services. Run TestAuditLogAdministrationEvents and repeat each write using a read-only repository token. |
| Create a user from the CLI and from admin web/API, then change its type. | Local operator for CLI, authenticated site administrator for HTTP. Inspect the actual administrator during impersonation. | User service and CLI command. Run TestAdminUserCreate, then repeat with an existing login to exercise rejection. |
| Trigger cleanup_packages and sync_external_users manually, then from the scheduler. | Admin on manual invocation, internal identity on scheduled invocation. | Package cleanup and authentication source sync. Compare known version and account IDs before and after each run. |
| Read and export audit evidence, configure a receiver, probe it, create a hold, and approve a release. | Site admin or current organization owner as permitted by route. Compare self-approval and independent approval. | Management service, delivery generation, policy revision, and independent witness. Use the acceptance fixtures above with site, owner, former owner and public-only credentials. |

### Compliance actions

| Action | Entry point and authorizer | Effect and reconciliation |
| --- | --- | --- |
| `user:authentication:success`, `user:authentication:denied` | Interactive sign-in, noninteractive session establishment and the authentication middleware. Use the verified account for success and an unknown principal for unmatched credentials. | Compare issued sessions with witnessed intentions and outcomes. Interrupt the witness before issuance and restart with a pending intention in TestOperationRecovery. |
| `user:security:update`, `system:privileged_access:denied` | Account settings and site, organization or repository role middleware. | Compare the changed flags with the stored old/new values. Run TestComplianceDelegatedCredential for attribution and TestComplianceSearchAuthorization after revoking access. |
| `repository:git:push` | Git HTTP receive-pack and SSH serv for code and wiki repositories. The pre-receive hook checks write access to the proposed refs. | Verify that an accepted ref and its post-receive outcome share the original operation ID. TestComplianceGitPush exercises an actual HTTP push. Private SSH authorization uses the verified key. |
| `actions:runner:register`, `package:version:publish` | Runner registration RPC and package registry upload completion. | Compare the assigned runner or package ID with the registration token or package publisher. Use TestVerifyRunnerToken and the publication and removal flows in TestPackageContainer. |
| `system:cron:run` | Scheduled job or manual site administration. | Compare the durable intention, scheduler result and final outcome. Interrupt the task between admission and completion and inspect unresolved operations. |
| `audit:events:search`, `audit:events:export` | Site administrators and current organization owners through the audit API and web views. | Compare every page with its bound export in TestComplianceSnapshotExport, then revoke permission in TestComplianceSearchAuthorization. |
| `audit:destination:update`, `audit:destination:probe` | Destination API and settings for the authorized site or organization. | Compare configuration revision, generation, probe and outstanding delivery count in TestComplianceStreamConfiguration. |
| `audit:policy:update`, `audit:decision:approve`, `audit:hold:update`, `audit:verification:run` | Site audit administration, separate proposer and approver for reduced protection. | Reconcile decision event IDs, hold coverage and independent checkpoints using TestComplianceRetentionApproval, TestWitnessedExpiryPreservesHold and TestWitnessedCoverageTransition. |

### Provision the reference witness

Build with `go build -o audit-witness ./contrib/audit-witness`. On the independent host, initialize a new private store once with `audit-witness -init -store receipts.db -instance INSTANCE`. Preserve that store across restarts. Issue separate client certificates for the Gitea writer, reviewer and adjudicator. Supply the SHA-256 fingerprints of their DER certificates as lowercase hex.

```sh
audit-witness -store receipts.db -instance "$INSTANCE" -listen :8443 \
  -cert server.pem -key server.key -ca clients.pem \
  -writer "$WRITER_FP" -reader "$READER_FP" -adjudicator "$OPERATOR_FP"
```

Set the instance ID, HTTPS URL, trusted server CA and writer certificate/key under `[audit]`. Keep the reviewer and adjudicator keys on independent systems. Stop every older web, SSH, CLI and job writer and fence its database credentials before setting `FLEET_DRAINED = true` for first activation.

### Resolve a frozen head

Stop privileged writers. Compare the independent head with the local operation ID, sequence and stored material. A committed matching prepare can be confirmed by restarting the compatible binary. An operator investigating an orphan must preserve the store and record the disposition. With the independent adjudicator certificate, submit the outstanding prepare's operation, digest, epoch and sequence as an `adjudicate` entry. Set its expected position and previous commitment to the outstanding head. Restart the writer to seal that epoch and open its successor. The adjudication remains visible in verification.

### Manage retention and receivers

Use Admin → Audit to set an indefinite retention period with zero days, place a hold, or request a change. A different current site administrator must approve reduced protection. Check the hold's prior removals and historical gap before treating its coverage as complete. Run verification and retain its independent checkpoint with the report.

During a delivery outage, compare the pending count, oldest pending event, and last accepted delivery for each destination. Repair credentials on the same receiver while events are queued. A replacement receiver or removal requires an empty queue. Configure the HTTPS collector to acknowledge after durable ingestion. Configure a TLS syslog receiver with a same-host HTTPS receipt endpoint and acknowledge only the event IDs it has retained. Deduplicate retransmissions by event ID.

## Recorded release exercises

The disposable SQLite, PostgreSQL, MySQL and SQL Server installations passed the additive migration test and the HTTP checks for repository visibility, search authorization, retention approval and destination configuration. The concurrent exercise submitted eight witnessed mutations alongside cleanup and independently verified the resulting sequence. Times were 1.238 s on SQLite, 0.575 s on PostgreSQL, 0.630 s on MySQL and 3.184 s on SQL Server. The MySQL and SQL Server integration fixtures used local test storage and indexing.

The tied-timestamp fixture reconciled all 10,000 matching IDs across the paged search and snapshot export after a concurrent arrival. The live HTTPS and TLS syslog collectors received 43 healthy records with p95 latency of 1.45 s. An automated investigator identified the actor and credential on a private-to-public repository change and exported its matching event in 4.55 s. The human investigator pilot remains outstanding.

After ten minutes offline and a Gitea restart, the site collector reconciled all 35 expected event IDs. Five deliveries were pending at restart. The organization stream drained independently during the site outage. Both receiver captures passed the seeded credential check.

The HTTP fixtures also verified separate incoming and outgoing organization transfer projections, attribution to the administrator acting as another user, Git push intent completion, and OAuth client-secret exclusion.

### Outstanding release evidence

The registry inventory covers 188 action names. Some rows still identify a legacy notification or an existing behavior test. Those rows need a witnessed failure exercise at the owning write before they count toward SC-001. Open examples include mirror conversion, privileged workflow operations and compound administrative edits. A transaction requesting two independent witness preparations currently fails closed.

The canary checks exercised stored envelopes, operator diagnostics, search and export, and both collectors on representative flows. Exhaustive reconciliation of every action and output copy and the human investigator pilot are still pending.
