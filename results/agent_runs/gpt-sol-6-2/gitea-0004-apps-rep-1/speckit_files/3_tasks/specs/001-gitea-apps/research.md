# Research: Gitea Apps

## Identity and route boundaries

**Decision.** Give each app a stable bot principal and a linked OAuth client. Use RS256 app assertions with an app ID issuer and a key fingerprint selector, opaque installation tokens stored by digest, and the existing OAuth2 authorization-code flow for delegated users. Recognized app credentials fail closed when invalid or unsupported for the route. App OAuth access and refresh credentials use app-specific lifetime and consent checks.

**Rationale.** GitHub separates app authentication from installation credentials, while GitLab project access tokens associate automation with a scoped bot. Gitea can reuse principal attribution without granting ordinary account privileges to the bot. [GitHub Apps API](https://docs.github.com/en/rest/apps/apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

**Alternatives considered.** A PAT owned by a shared user couples access to that user's rights. A self-contained installation JWT still needs a current state lookup to meet revocation requirements.

## Authorization and lifecycle

**Decision.** Resolve the credential first, then evaluate a resource and explicit permission operation after resource lookup. Use token issuance snapshots intersected with live installation repository coverage for bot requests. Delegated requests resolve the covering installation from the resource owner and intersect the current installed permission with the current user permission. Unclassified routes deny app credentials. Advance revocation generations on suspend and invalidate the installation identity on uninstall. Serialize issuance and lifecycle changes against the same state, with conditional SQL writes or transactions suitable for all supported engines.

**Rationale.** A single request policy handles public and private repositories consistently across HTTP transports. Existing Gitea unit permissions still govern delegated access and branch policies still govern writes. Generation checks prevent old credentials from reviving after restore.

**Alternatives considered.** Mapping generic repository write to every app permission grants excessive authority. Issuance-time checks alone leave removals and suspension effective only at expiry.

## Grant updates

**Decision.** Store requested permissions and events on the app and approved versions per installation. Apply event removal directly, intersect permissions at delegated request and issuance, and compare revisions on approval. Require fresh approval if the reviewed configuration changed. Store a repository ID snapshot even for all-repository issuance and record whether issuance had all-repository coverage for account-level packages. Repository removal invalidates the affected portion of existing token grants even if that repository is later reselected.

**Rationale.** Renames preserve identity while transfers and deletion terminate current coverage. The last issuance defines the token's maximum reach, including when a repository is added later.

**Alternatives considered.** Using a live all-repository token predicate would expand old credentials. A single app-wide grant cannot represent independent approvals.

## Logos and conversion

**Decision.** Use Gitea's outbound policy and existing avatar/image and storage conventions. Restrict the full fetch to ten seconds, bound reads and image decoding, validate every redirect against site policy, and persist a normalized 256×256 image. Bind preview state to the signed-in owner, protect confirmation with CSRF, validate the conversion redirect at preview and confirmation, and return an opaque one-time code after commit. Encrypt the short-lived credential bundle at rest and consume the code atomically before returning secrets.

**Rationale.** This supports approved internal hosts and safe field diagnostics. A credential bundle is needed between confirmation and redemption because the key is generated at confirmation. [GitHub manifest endpoint](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest) · [GitLab outbound filtering](https://docs.gitlab.com/security/webhooks/)

**Alternatives considered.** Browser-only fetching leaves remote logos and site policy unenforced. Putting credentials in the redirect leaks them to URL handling and logs.

## Delivery, checks and reporting

**Decision.** Reuse webhook tasks, signing and delivery UI. Record routing identifiers alongside each task and evaluate eligibility again at send and replay. Use an explicit lifecycle class, queue after commit with durable task state, and deduplicate enqueue on mutation retry. Model check runs separately from commit statuses and extend required-check evaluation. Use existing metrics for aggregate health and durable audit data for hourly issuance and administrative history. Record design-partner baseline and confirmed replacements outside the product in the beta report.

**Rationale.** Ordinary payloads can outlive their approval while waiting in queues. Check runs have lifecycle and output fields distinct from commit status. Retirement requires confirmation by the account owner.

**Alternatives considered.** One webhook per repository multiplies configuration. Inferring retirement from inactivity cannot establish that an app replaced the machine user.

## Repository integration points

| Boundary | Existing entry point and design |
| --- | --- |
| REST | Apply explicit app operation checks after repository or organization assignment in `routers/api/v1/api.go`. Cover metadata, contents, issues, pull requests, statuses and checks, releases, packages and members individually |
| Git HTTP | In `routers/web/repo/githttp.go` check app scope on public reads and require contents write for receive-pack. Carry verified credential provenance through Git handoff using the existing user extension data mechanism |
| LFS and packages | In `services/lfs/server.go` and `services/packages/auth.go` carry the originating app credential ID through derived tokens, cap expiry and recheck live scope for each use. Include LFS locks and package upload finalization |
| OAuth and attribution | Link the app in `models/auth/oauth2.go`, reuse `routers/web/auth/oauth2_provider.go` and resolve the grant in `services/auth/oauth2.go`. Associate API-created commits with the app using repository ID and resulting SHA. Persist app attribution with other supported writes |
| Bots and settings | Reuse `UserTypeBot` with trusted provisioning for the reserved bracketed name. Protect password, PAT and SSH credential creation and prevent implicit memberships. Use an immutable slug and retain its reservation with the retired bot |
| Webhooks | Extend `services/webhook/notifier.go` and `PrepareWebhooks` independently of legacy hook presence. Recheck before `ReplayHookTask` and before outbound send in `services/webhook/deliver.go`. Map producer subtypes to approved event families. Carry event-time coverage for a repository deletion whose resource no longer exists |
| Protection and metrics | Use existing bot user-ID allowlists in `models/git/protected_branch.go` and `services/pull/protected_branch.go`. Combine producer-bound check runs with required-context evaluation in `services/pull/commit_status.go`. Use `services/audit` and `modules/metrics` |

**Additional decisions.** A transfer out invalidates the affected repository grant snapshot and a later transfer back requires fresh issuance. Drop removed approved capabilities from stored approval so re-adding requires review. Revalidate live access on refresh and resource use. Account OAuth consent can remain after an uninstall, but a later installation needs a newly issued delegated credential for that account. The browser install callback is distinct from OAuth redirect URIs and the webhook endpoint.
