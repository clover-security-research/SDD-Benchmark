# Research — Gitea Apps

## Identity and authorization

**Decision.** Create a persistent positive-ID bot using the existing UserTypeBot and a linked confidential OAuth2Application. Reserve the generated bot name through an app-specific creation path. Keep ordinary username validation in place. Use the existing JWT library and Go standard RSA primitives for the specified RS256 profile. Treat private key downloads and client-secret handoffs as one-time responses.

**Rationale.** Commit, release and permission records already refer to user IDs. The synthetic Actions identity in `models/user/user_system.go` represents a different principal. The OAuth2 provider already implements authorization codes, registered redirects and revocable grants. App-linked grants require explicit consent even when the registration belongs to the user.

**Alternatives considered.** Shared users require personal credentials. An ordinary OAuth2 client alone has no installation boundary. GitLab uses identifiable, scoped project bots. GitHub supports minting installation tokens with narrower repositories and permissions. [GitLab project tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/) · [GitHub installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)

## Grant lifetime and enforcement

**Decision.** Issue an opaque installation token with a server-side grant and explicit repository snapshot, including for all-repository installations. Resolve installation, app and current resource ownership on each protected operation. Permanently invalidate pre-suspension tokens on either suspension boundary. Synchronize issuance with grant mutations. Repository removal must invalidate the affected snapshot membership, including if the repository later returns. Use current approved permissions and the user's normal resource permissions for delegated requests.

**Rationale.** Membership in a bot team or a PAT scope cannot distinguish installations of the same app. A derived LFS or registry credential must retain its parent authority through subsequent data requests. An indexed repository-ID lookup supports checking a single target without enumerating the whole installation.

**Alternatives considered.** Recomputing only the current selection silently expands old tokens. A self-contained token with expiry alone misses revocation. Checking only the outer HTTP route misses resource-specific checks.

## Event routing and protected branches

**Decision.** Extend Gitea's notification fan-out and persistent HookTask queue with installation-aware filtering. Reuse the delivery signature/header and HTTP transport in `services/webhook/deliver.go`. Capture the lifecycle transition at commit so uninstall can reach the destination after installation removal. Recheck destination enablement before sending. Bind required app checks to the producing app, repository, head commit and context. Evaluate them alongside existing status requirements.

**Rationale.** One destination and delivery history per registration cover many accounts. App identity on a check prevents another publisher with the same context string from satisfying the requirement.

**Alternatives considered.** Copying a webhook onto each repository complicates transfer, redelivery and all-repository installs. Matching on status context alone loses provenance.

## Logo fetches and credential conversion

**Decision.** Validate each URL and redirect under the instance security policy in `modules/egress`, with a ten-second deadline for the entire operation and at most five redirects. Use a policy-checked connection for the destination. Where a proxy resolves the destination, require equivalent enforcement there or decline that fetch. Bound the bytes and decoded dimensions before resizing. Store only a locally re-encoded 256×256 image. A preview may stage an expiring logo but creates no identity. At confirmation, bind the preview to its authenticated owner and reviewed settings, then create the registration and an encrypted expiring handoff in one transaction.

**Rationale.** Preview, including diagnostics, is visible to a registrant. Show bounded, escaped plain text only when classified safe from a public source. Hide excerpts, credentials, internal addresses and raw network errors for private or ambiguous responses. A conversion code is sufficient to redeem, so keep its digest and redact the code from access logs and traces on the conversion route.

**Alternatives considered.** Fetching from the template exposes viewers to the remote site. Saving a downloadable private key in the app record exceeds the handoff lifetime. Returning credentials in the redirect exposes them to browser and server history.

## Change approval and measurement

**Decision.** Persist the requested and approved versions separately. Compare permission levels and event sets at edit time. Apply reductions according to the spec and notify each installing account's current owners through the notification and mail services after commit. Approval applies only to the reviewed revision. Use audit events for change history and hourly issuance. Count replacement adoption from explicit partner-confirmed matches against a dated baseline.

**Rationale.** Independent approvals preserve the installing owner's decision. An app name or activity drop cannot establish machine-user replacement.

**Alternatives considered.** Global automatic approval grants new privileges without consent. Per-token audit labels in metrics would expose identifiers and grow without bound. Use aggregate counters and scoped audit details instead.

## API scope and project gates

**Decision.** Use the management operation inventory in FR-020 to define the v1 contract. The checkout supplies the specification but no separate PRD §11 route table. The proposed routes are documented in the contract. Keep existing OAuth2 apps and ordinary webhook payloads compatible by applying extensions only to app-linked operations.

**Rationale.** The specification is sufficient to design and validate each externally visible operation. The available constitution contains template placeholders and no ratified principles. Repository guidance and feature acceptance criteria govern the design.

**Alternatives considered.** Guessing a separate PRD route table would give clients an unsupported compatibility promise. Introducing a new service would duplicate Gitea's account and repository ownership checks.
