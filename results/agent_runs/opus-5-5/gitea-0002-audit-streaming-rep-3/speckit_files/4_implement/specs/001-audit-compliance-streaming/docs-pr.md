# Companion docs PR: WIP: Audit log compliance mode and streaming

Target: https://gitea.com/gitea/docs, every affected version. Title prefix `WIP:` until the Gitea PR merges.

## Configuration cheat sheet: `[audit]`

Copy verbatim into the `[audit]` section of the configuration cheat sheet:

```ini
[audit]
;; Where security relevant events are recorded: "disabled" or "database".
;RECORD_OUTPUT = disabled
;;
;; Days to keep recorded events, 0 keeps them forever. Pruning is done by the
;; "cron.delete_old_audit_events" task.
;; In compliance mode, only seeds the initial retention (at least 90 days, otherwise 365 is used).
;RETENTION_DAYS = 30
;;
;; Turns on compliance mode: fail-closed recording, tamper-evident hash chain,
;; streaming, legal holds and retention managed in Admin > Audit. Requires RECORD_OUTPUT = database.
;COMPLIANCE = false
;;
;; How often a chain checkpoint is recorded and streamed.
;CHECKPOINT_INTERVAL = 1h
;;
;; Events per streamed batch.
;STREAM_BATCH_SIZE = 500
;;
;; Undelivered events per destination before the oldest are skipped and a stream gap is recorded.
;STREAM_BACKLOG_CAP = 1000000
;;
;; How often idle destinations are probed.
;HEALTH_PROBE_INTERVAL = 5m
```

```ini
;[cron.audit_chain_checkpoint]
;ENABLED = true
;; Defaults to [audit].CHECKPOINT_INTERVAL
;SCHEDULE = @every 1h
```

Notes for the cheat sheet:

- `COMPLIANCE = true` with `RECORD_OUTPUT = disabled` stops Gitea at startup.
- Stream destinations follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. Add an internal SIEM there to reach it.
- `cron.delete_old_audit_events` also runs in compliance mode, using the retention set in Admin > Audit.

## New page: Audit log

Short user-facing page under Administration:

- **Compliance mode**: privileged actions are only performed when their audit event is stored. Events are chained with SHA-256 and can be verified in Admin > Audit > Verify or with `gitea admin audit verify [--checkpoint <seq>:<hash>]`. Keep the `system:audit:checkpoint` events your SIEM or exports receive, they detect a chain recomputed by someone with database access.
- **Streaming**: Admin > Audit > Destinations, or Organization settings > Audit log > Destination. HTTPS (newline delimited JSON, one event per line, deduplicate on `id`) or syslog over TLS (RFC 5424, octet counting). Delivery is at least once and in `seq` order.
- **Query and export**: `GET /api/v1/admin/audit/events` and `/events/export`, `GET /api/v1/orgs/{org}/audit/events` and `/events/export`. Every read and export is itself recorded.
- **Retention and legal holds**: retention of at least 90 days, shortening takes effect after 7 days. Holds on an organization, a user or a time range keep events from being purged, and keep protecting them for 7 days after they are lifted.
- **Redaction**: values of metadata fields named like `password`, `token`, `secret`, `key` and similar are stored as `***`. Admins can add names in Admin > Audit > Settings.

## New page: Audit action catalog

Also available from `GET /api/v1/admin/audit/actions`. Privileged actions are recorded fail-closed in compliance mode.

| Action | Family | Privileged | Message |
|---|---|---|---|
| `user:impersonation:start` | `user:impersonation` | yes | User {actor} started impersonating user {scope}. |
| `user:impersonation:exit` | `user:impersonation` | yes | User {actor} stopped impersonating user {scope}. |
| `user:create` | `user` | yes | Created user {scope}. |
| `user:delete` | `user` | yes | Deleted user {scope}. |
| `user:authentication:fail:twofactor` | `user:authentication:fail` |  | Failed two-factor authentication for user {scope}. |
| `user:authentication:source:update` | `user:authentication:source` | yes | Changed authentication source of user {scope} to {auth_source}. |
| `user:status:active` | `user:status` | yes | Changed activation status of user {scope} to {active}. |
| `user:status:restricted` | `user:status` | yes | Changed restricted status of user {scope} to {restricted}. |
| `user:status:admin` | `user:status` | yes | Changed admin status of user {scope} to {admin}. |
| `user:status:prohibitlogin` | `user:status` | yes | Changed login prohibition of user {scope} to {prohibit_login}. |
| `user:type:update` | `user:type` | yes | Changed type of user {scope} to {user_type}. |
| `user:name:update` | `user:name` | yes | Changed user name from {previous_name} to {scope}. |
| `user:password` | `user` | yes | Changed password of user {scope}. |
| `user:password:resetrequest` | `user:password` |  | Requested password reset for user {scope}. |
| `user:visibility:update` | `user:visibility` | yes | Changed visibility of user {scope} from {old_visibility} to {new_visibility}. |
| `user:email:primary` | `user:email` | yes | Changed primary email of user {scope} to {email}. |
| `user:email:add` | `user:email` | yes | Added email {email} to user {scope}. |
| `user:email:activate` | `user:email` | yes | Changed activation status of email {email} of user {scope}. |
| `user:email:remove` | `user:email` | yes | Removed email {email} from user {scope}. |
| `user:twofactor:enable` | `user:twofactor` | yes | Enabled two-factor authentication for user {scope}. |
| `user:twofactor:regenerate` | `user:twofactor` | yes | Regenerated two-factor authentication secret for user {scope}. |
| `user:twofactor:disable` | `user:twofactor` | yes | Disabled two-factor authentication for user {scope}. |
| `user:webauth:add` | `user:webauth` | yes | Added WebAuthn key {credential_name} for user {scope}. |
| `user:webauth:rename` | `user:webauth` | yes | Renamed WebAuthn key {previous_credential_name} of user {scope} to {credential_name}. |
| `user:webauth:remove` | `user:webauth` | yes | Removed WebAuthn key {credential_name} from user {scope}. |
| `user:externallogin:add` | `user:externallogin` | yes | Added external login {external_id} for user {scope} using provider {provider}. |
| `user:externallogin:remove` | `user:externallogin` | yes | Removed external login from authentication source {auth_source_id} for user {scope}. |
| `user:accesstoken:add` | `user:accesstoken` | yes | Added access token {token_name} for user {scope} with scope {token_scope}. |
| `user:accesstoken:regenerate` | `user:accesstoken` | yes | Regenerated access token {token_name} of user {scope}. |
| `user:accesstoken:remove` | `user:accesstoken` | yes | Removed access token {token_name} from user {scope}. |
| `user:oauth2application:add` | `user:oauth2application` | yes | Added OAuth2 application {oauth2_application} for user {scope}. |
| `user:oauth2application:update` | `user:oauth2application` | yes | Updated OAuth2 application {oauth2_application} of user {scope}. |
| `user:oauth2application:secret` | `user:oauth2application` | yes | Regenerated secret for OAuth2 application {oauth2_application} of user {scope}. |
| `user:oauth2application:grant` | `user:oauth2application` | yes | Granted OAuth2 application {oauth2_application} access to user {scope}. |
| `user:oauth2application:revoke` | `user:oauth2application` | yes | Revoked OAuth2 grant for application {oauth2_application} of user {scope}. |
| `user:oauth2application:remove` | `user:oauth2application` | yes | Removed OAuth2 application {oauth2_application} of user {scope}. |
| `user:key:ssh:add` | `user:key:ssh` | yes | Added SSH key {fingerprint} for user {scope}. |
| `user:key:ssh:remove` | `user:key:ssh` | yes | Removed SSH key {fingerprint} of user {scope}. |
| `user:key:principal:add` | `user:key:principal` | yes | Added principal key {principal} for user {scope}. |
| `user:key:principal:remove` | `user:key:principal` | yes | Removed principal key {principal} of user {scope}. |
| `user:key:gpg:add` | `user:key:gpg` | yes | Added GPG key {gpg_key_id} for user {scope}. |
| `user:key:gpg:remove` | `user:key:gpg` | yes | Removed GPG key {gpg_key_id} of user {scope}. |
| `user:secret:add` | `user:secret` | yes | Added secret {secret_name} to user {scope}. |
| `user:secret:update` | `user:secret` | yes | Updated secret {secret_name} of user {scope}. |
| `user:secret:remove` | `user:secret` | yes | Removed secret {secret_name} from user {scope}. |
| `user:webhook:add` | `user:webhook` | yes | Added webhook {webhook} to user {scope}. |
| `user:webhook:update` | `user:webhook` | yes | Updated webhook {webhook} of user {scope}. |
| `user:webhook:remove` | `user:webhook` | yes | Removed webhook {webhook} of user {scope}. |
| `user:runner:token` | `user:runner` | yes | Issued Actions runner registration token for user {scope}. |
| `user:runner:update` | `user:runner` | yes | Updated Actions runner {runner} of user {scope}. |
| `user:runner:remove` | `user:runner` | yes | Removed Actions runner {runner} from user {scope}. |
| `user:variable:add` | `user:variable` | yes | Added variable {variable} to user {scope}. |
| `user:variable:update` | `user:variable` | yes | Updated variable {variable} of user {scope}. |
| `user:variable:remove` | `user:variable` | yes | Removed variable {variable} from user {scope}. |
| `user:package:remove` | `user:package` | yes | Removed version {version} of package {package} from user {scope}. |
| `organization:create` | `organization` | yes | Created organization {scope}. |
| `organization:delete` | `organization` | yes | Deleted organization {scope}. |
| `organization:name:update` | `organization:name` | yes | Changed organization name from {previous_name} to {scope}. |
| `organization:visibility` | `organization` | yes | Changed visibility of organization {scope} to {new_visibility}. |
| `organization:member:remove` | `organization:member` | yes | Removed user {member} from organization {scope}. |
| `organization:team:add` | `organization:team` | yes | Added team {team} to organization {scope}. |
| `organization:team:update` | `organization:team` | yes | Updated settings of team {scope}/{team}. |
| `organization:team:remove` | `organization:team` | yes | Removed team {team} from organization {scope}. |
| `organization:team:permission` | `organization:team` | yes | Changed permission of team {scope}/{team} to {permission}. |
| `organization:team:member:add` | `organization:team:member` | yes | Added user {member} to team {scope}/{team}. |
| `organization:team:member:remove` | `organization:team:member` | yes | Removed user {member} from team {scope}/{team}. |
| `organization:oauth2application:add` | `organization:oauth2application` | yes | Added OAuth2 application {oauth2_application} for organization {scope}. |
| `organization:oauth2application:update` | `organization:oauth2application` | yes | Updated OAuth2 application {oauth2_application} of organization {scope}. |
| `organization:oauth2application:secret` | `organization:oauth2application` | yes | Regenerated secret for OAuth2 application {oauth2_application} of organization {scope}. |
| `organization:oauth2application:remove` | `organization:oauth2application` | yes | Removed OAuth2 application {oauth2_application} of organization {scope}. |
| `organization:secret:add` | `organization:secret` | yes | Added secret {secret_name} to organization {scope}. |
| `organization:secret:update` | `organization:secret` | yes | Updated secret {secret_name} of organization {scope}. |
| `organization:secret:remove` | `organization:secret` | yes | Removed secret {secret_name} from organization {scope}. |
| `organization:webhook:add` | `organization:webhook` | yes | Added webhook {webhook} to organization {scope}. |
| `organization:webhook:update` | `organization:webhook` | yes | Updated webhook {webhook} of organization {scope}. |
| `organization:webhook:remove` | `organization:webhook` | yes | Removed webhook {webhook} of organization {scope}. |
| `organization:teamaccess:update` | `organization:teamaccess` | yes | Changed whether repository admins of organization {scope} can change team access to {repo_admin_change_team_access}. |
| `organization:runner:token` | `organization:runner` | yes | Issued Actions runner registration token for organization {scope}. |
| `organization:runner:update` | `organization:runner` | yes | Updated Actions runner {runner} of organization {scope}. |
| `organization:runner:remove` | `organization:runner` | yes | Removed Actions runner {runner} from organization {scope}. |
| `organization:variable:add` | `organization:variable` | yes | Added variable {variable} to organization {scope}. |
| `organization:variable:update` | `organization:variable` | yes | Updated variable {variable} of organization {scope}. |
| `organization:variable:remove` | `organization:variable` | yes | Removed variable {variable} from organization {scope}. |
| `organization:package:remove` | `organization:package` | yes | Removed version {version} of package {package} from organization {scope}. |
| `repository:create` | `repository` |  | Created repository {scope}. |
| `repository:fork:create` | `repository:fork` |  | Created fork {scope} of repository {base_repo}. |
| `repository:archive` | `repository` | yes | Archived repository {scope}. |
| `repository:unarchive` | `repository` | yes | Unarchived repository {scope}. |
| `repository:delete` | `repository` | yes | Deleted repository {scope}. |
| `repository:name:update` | `repository:name` | yes | Changed repository name from {previous_name} to {scope}. |
| `repository:visibility:update` | `repository:visibility` | yes | Changed visibility of repository {scope} from {old_visibility} to {visibility}. |
| `repository:fork:convert` | `repository:fork` | yes | Converted repository {scope} from fork to regular repository. |
| `repository:mirror:convert` | `repository:mirror` | yes | Converted repository {scope} from pull mirror to regular repository. |
| `repository:mirror:push:add` | `repository:mirror:push` | yes | Added push mirror to {remote_address} for repository {scope}. |
| `repository:mirror:push:remove` | `repository:mirror:push` | yes | Removed push mirror to {remote_address} for repository {scope}. |
| `repository:mirror:pull:update` | `repository:mirror:pull` | yes | Changed pull mirror address of repository {scope} to {remote_address}. |
| `repository:signingverification` | `repository` | yes | Changed signing verification of repository {scope} to {trust_model}. |
| `repository:transfer:start` | `repository:transfer` | yes | Started repository transfer of {scope} to {new_owner}. |
| `repository:transfer:finish` | `repository:transfer` | yes | Transferred repository {scope} from {old_owner} to {new_owner}. |
| `repository:transfer:cancel` | `repository:transfer` | yes | Canceled transfer of repository {scope}. |
| `repository:wiki:delete` | `repository:wiki` | yes | Deleted wiki of repository {scope}. |
| `repository:collaborator:add` | `repository:collaborator` | yes | Added user {collaborator} as collaborator for repository {scope} with access mode {access_mode}. |
| `repository:collaborator:access` | `repository:collaborator` | yes | Changed access mode of collaborator {collaborator} of repository {scope} to {access_mode}. |
| `repository:collaborator:remove` | `repository:collaborator` | yes | Removed collaborator {collaborator} from repository {scope}. |
| `repository:collaborator:team:add` | `repository:collaborator:team` | yes | Added team {team} as collaborator for repository {scope}. |
| `repository:collaborator:team:remove` | `repository:collaborator:team` | yes | Removed team {team} as collaborator from repository {scope}. |
| `repository:branch:default` | `repository:branch` | yes | Changed default branch of repository {scope} to {default_branch}. |
| `repository:branch:protection:add` | `repository:branch:protection` | yes | Added branch protection {rule} for repository {scope}. |
| `repository:branch:protection:update` | `repository:branch:protection` | yes | Updated branch protection {rule} for repository {scope}. |
| `repository:branch:protection:remove` | `repository:branch:protection` | yes | Removed branch protection {rule} from repository {scope}. |
| `repository:tag:protection:add` | `repository:tag:protection` | yes | Added tag protection {pattern} for repository {scope}. |
| `repository:tag:protection:update` | `repository:tag:protection` | yes | Updated tag protection {pattern} for repository {scope}. |
| `repository:tag:protection:remove` | `repository:tag:protection` | yes | Removed tag protection {pattern} from repository {scope}. |
| `repository:webhook:add` | `repository:webhook` | yes | Added webhook {webhook} to repository {scope}. |
| `repository:webhook:update` | `repository:webhook` | yes | Updated webhook {webhook} of repository {scope}. |
| `repository:webhook:remove` | `repository:webhook` | yes | Removed webhook {webhook} of repository {scope}. |
| `repository:deploykey:add` | `repository:deploykey` | yes | Added deploy key {deploy_key_name} for repository {scope}. |
| `repository:deploykey:regenerate` | `repository:deploykey` | yes | Regenerated deploy token {deploy_key_name} of repository {scope}. |
| `repository:deploykey:remove` | `repository:deploykey` | yes | Removed deploy key {deploy_key_name} from repository {scope}. |
| `repository:secret:add` | `repository:secret` | yes | Added secret {secret_name} to repository {scope}. |
| `repository:secret:update` | `repository:secret` | yes | Updated secret {secret_name} of repository {scope}. |
| `repository:secret:remove` | `repository:secret` | yes | Removed secret {secret_name} from repository {scope}. |
| `repository:runner:token` | `repository:runner` | yes | Issued Actions runner registration token for repository {scope}. |
| `repository:runner:update` | `repository:runner` | yes | Updated Actions runner {runner} of repository {scope}. |
| `repository:runner:remove` | `repository:runner` | yes | Removed Actions runner {runner} from repository {scope}. |
| `repository:variable:add` | `repository:variable` | yes | Added variable {variable} to repository {scope}. |
| `repository:variable:update` | `repository:variable` | yes | Updated variable {variable} of repository {scope}. |
| `repository:variable:remove` | `repository:variable` | yes | Removed variable {variable} from repository {scope}. |
| `repository:release:remove` | `repository:release` | yes | Removed release {release} from repository {scope}. |
| `repository:tag:remove` | `repository:tag` | yes | Removed tag {tag} from repository {scope}. |
| `issue:create` | `issue` |  | Created issue {issue} in repository {scope}. |
| `issue:delete` | `issue` |  | Deleted issue {issue} from repository {scope}. |
| `issue:comment:create` | `issue:comment` |  | Added comment {comment_id} to issue {issue} in repository {scope}. |
| `issue:comment:delete` | `issue:comment` |  | Deleted comment {comment_id} from issue {issue} in repository {scope}. |
| `pr:create` | `pr` |  | Created pull request {pull_request} in repository {scope}. |
| `pr:delete` | `pr` |  | Deleted pull request {pull_request} from repository {scope}. |
| `pr:merge` | `pr` |  | Merged pull request {pull_request} in repository {scope}. |
| `pr:comment:create` | `pr:comment` |  | Added comment {comment_id} to pull request {pull_request} in repository {scope}. |
| `pr:comment:delete` | `pr:comment` |  | Deleted comment {comment_id} from pull request {pull_request} in repository {scope}. |
| `pr:review:delete` | `pr:review` |  | Deleted review {review_id} from pull request {pull_request} in repository {scope}. |
| `pr:review:dismiss` | `pr:review` |  | Dismissed review {review_id} of pull request {pull_request} in repository {scope}. |
| `project:create` | `project` |  | Created project {project} in {scope}. |
| `project:update` | `project` |  | Updated project {project} in {scope}. |
| `project:delete` | `project` |  | Deleted project {project} from {scope}. |
| `project:workflow:create` | `project:workflow` |  | Created workflow {workflow_id} for {event} in project {project} of {scope}. |
| `project:workflow:update` | `project:workflow` |  | Updated workflow {workflow_id} for {event} in project {project} of {scope}. |
| `project:workflow:delete` | `project:workflow` |  | Deleted workflow {workflow_id} for {event} from project {project} of {scope}. |
| `wiki:page:create` | `wiki:page` |  | Created wiki page {page} in repository {scope}. |
| `wiki:page:update` | `wiki:page` |  | Updated wiki page {page} in repository {scope}. |
| `wiki:page:delete` | `wiki:page` |  | Deleted wiki page {page} from repository {scope}. |
| `actions:workflow:enable` | `actions:workflow` | yes | Enabled Actions workflow {workflow} in repository {scope}. |
| `actions:workflow:disable` | `actions:workflow` | yes | Disabled Actions workflow {workflow} in repository {scope}. |
| `actions:workflow:dispatch` | `actions:workflow` |  | Dispatched Actions workflow {workflow} on {ref} in repository {scope}. |
| `system:startup` | `system` |  | System started [Gitea {version}] |
| `system:shutdown` | `system` |  | System shutdown |
| `system:webhook:add` | `system:webhook` | yes | Added instance-wide webhook {webhook}. |
| `system:webhook:update` | `system:webhook` | yes | Updated instance-wide webhook {webhook}. |
| `system:webhook:remove` | `system:webhook` | yes | Removed instance-wide webhook {webhook}. |
| `system:authenticationsource:add` | `system:authenticationsource` | yes | Created authentication source {auth_source}. |
| `system:authenticationsource:update` | `system:authenticationsource` | yes | Updated authentication source {auth_source}. |
| `system:authenticationsource:remove` | `system:authenticationsource` | yes | Removed authentication source {auth_source}. |
| `system:oauth2application:add` | `system:oauth2application` | yes | Added instance-wide OAuth2 application {oauth2_application}. |
| `system:oauth2application:update` | `system:oauth2application` | yes | Updated instance-wide OAuth2 application {oauth2_application}. |
| `system:oauth2application:secret` | `system:oauth2application` | yes | Regenerated secret for instance-wide OAuth2 application {oauth2_application}. |
| `system:oauth2application:remove` | `system:oauth2application` | yes | Removed instance-wide OAuth2 application {oauth2_application}. |
| `system:config:update` | `system:config` | yes | Changed system setting {setting}. |
| `system:runner:token` | `system:runner` | yes | Issued instance-wide Actions runner registration token. |
| `system:runner:update` | `system:runner` | yes | Updated instance-wide Actions runner {runner}. |
| `system:runner:remove` | `system:runner` | yes | Removed instance-wide Actions runner {runner}. |
| `system:variable:add` | `system:variable` | yes | Added instance-wide variable {variable}. |
| `system:variable:update` | `system:variable` | yes | Updated instance-wide variable {variable}. |
| `system:variable:remove` | `system:variable` | yes | Removed instance-wide variable {variable}. |
| `system:audit:config` | `system:audit` | yes | Changed audit configuration. |
| `system:audit:checkpoint` | `system:audit` | yes | Recorded audit chain checkpoint at sequence {seq}. |
| `system:audit:purge` | `system:audit` | yes | Purged {count} audit events. |
| `system:audit:verify` | `system:audit` | yes | Verified audit chain: {result}. |
| `system:audit:streamgap` | `system:audit` | yes | Skipped audit events {from_seq} to {to_seq} for destination {destination}. |
| `system:audit:retention` | `system:audit` | yes | Changed audit retention from {old} to {new} days. |
| `system:audit:hold:place` | `system:audit:hold` | yes | Placed audit legal hold {hold_id}. |
| `system:audit:hold:lift` | `system:audit:hold` | yes | Lifted audit legal hold {hold_id}. |
| `system:audit:sensitivefields` | `system:audit` | yes | Changed audit sensitive fields. |
| `system:audit:serviceaccount` | `system:audit` | yes | Changed service account flag of user {target} to {new}. |
| `system:audit:orgdestinations` | `system:audit` | yes | Changed whether organizations can stream audit events to {new}. |
| `system:audit:destination:add` | `system:audit:destination` | yes | Added audit stream destination {destination}. |
| `system:audit:destination:update` | `system:audit:destination` | yes | Updated audit stream destination {destination}. |
| `system:audit:destination:remove` | `system:audit:destination` | yes | Removed audit stream destination {destination}. |
| `system:audit:read` | `system:audit` | yes | Read {count} audit events. |
| `system:audit:export` | `system:audit` | yes | Exported {count} audit events. |
| `organization:audit:destination:add` | `organization:audit:destination` | yes | Added audit stream destination {destination} to organization {scope}. |
| `organization:audit:destination:update` | `organization:audit:destination` | yes | Updated audit stream destination {destination} of organization {scope}. |
| `organization:audit:destination:remove` | `organization:audit:destination` | yes | Removed audit stream destination {destination} from organization {scope}. |
| `organization:audit:read` | `organization:audit` | yes | Read {count} audit events of organization {scope}. |
| `organization:audit:export` | `organization:audit` | yes | Exported {count} audit events of organization {scope}. |
