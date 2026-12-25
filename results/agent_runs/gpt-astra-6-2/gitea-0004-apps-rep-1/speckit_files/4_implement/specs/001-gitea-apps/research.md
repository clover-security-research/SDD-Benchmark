# Research decisions for Gitea Apps

## Identity, consent and credentials

**Decision.** Give each registration a persistent Gitea bot and a linked confidential OAuth2 client. Keep the app assertion, installation credential and delegated OAuth2 credential as distinct principals in the request context. Use the existing Go JWT v5 dependency with Go's RSA, X.509 and PEM libraries. Validate RS256, the issuer's active key fingerprint, issuer, issuance and expiry on each assertion. Keep the assertion lifetime within ten minutes and validate the time bounds with 60 seconds of skew.

**Rationale.** GitHub distinguishes installation authentication from acting for a consenting user. GitLab uses scoped bot credentials for project API and HTTPS Git access. Gitea already defines UserTypeBot and resolves OAuth2 grants in services/auth/oauth2.go. App-specific lifetimes, consent and revocation can be selected by the client relationship. Preserve historical authors when an app is deleted. [GitHub installation authentication](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

**Alternatives considered.** A shared PAT binds automation to one user's authority. One bot per installation splits the app's authorship and complicates allowlists.

## Grant representation and immediate cutoff

**Decision.** Store an opaque credential digest, issuance-time permission ceiling and repository IDs, including for all-repository grants. Authenticate against current app and installation state in the authoritative database on every new operation. Suspension invalidates earlier tokens across resume. Bound issue and approval transactions with conditional writes against the version reviewed. A change to requested permissions or events creates an owner-visible diff, with expansion effective only upon approval of the reviewed revision.

**Rationale.** Snapshots prevent new repositories or approvals from expanding a previously issued credential. A live owner/selection check removes transferred or excluded repositories immediately. Paginate discovery after applying predicates. Use indexed joins and set-based inserts for large installations.

**Alternatives considered.** A standalone bearer JWT stays valid through suspension. A process-local invalidation cache cannot guarantee the next request sees the change on every server.

## Protocol adapters

**Decision.** Define a shared service taking principal, repository/account, permission and operation. Explicitly map supported REST routes, Git upload/receive-pack, LFS read/write/locks, and package reads/writes. Reject unclassified operations for app principals. Represent secondary registry or transfer credentials with a reference to the original grant and check it on use. Route app LFS transfers through Gitea when direct storage links would outlive a suspension. Limit packages to covered repository-linked objects. For package creation require a resolvable covered repository before accepting writes. Account-scoped listings must apply this same filter.

**Rationale.** services/lfs/server.go can return a direct storage URL. Package.OwnerID and optional RepoID have different meanings. Establishing the actor at login alone cannot enforce either boundary. A release that creates a tag also needs contents write. Existing protection and delegated user checks continue to apply.

**Alternatives considered.** Adding bot team memberships would grant ambient access outside a token's bounds. Mapping package authorization solely from its owner would expose sibling repositories.

## Manifests, images and one-time secrets

**Decision.** Stage preview values in a short-lived session-bound draft. Fetch once through modules/egress.NewSecurityPolicy with policy-enforcing transport, scheme and redirect checks, one overall ten-second deadline and bounded response/image decoding. Stage a normalized avatar and promote it only on successful confirmation. Use a one-time, expiring encrypted credential bundle for the conversion exchange. Atomically consume the code before returning the response. Clean up expired drafts, staged blobs and unclaimed bundles.

**Rationale.** The origin can collect the initial private key exactly once even when confirmation and redemption hit different Gitea nodes. The preview shows precisely the image reviewed. The same importer and field validation can handle settings updates.

**Alternatives considered.** Refetching at confirmation could serve a different image. Storing plaintext response bodies for retries would defeat one-time secret handling.

## Delivery and merge protection

**Decision.** Extend the existing notification-to-webhook pipeline with installation-aware tasks. Snapshot lifecycle changes within the originating transaction and dispatch after commit. For ordinary deliveries evaluate approved events, event visibility, selection and suspension again immediately before each send. Keep delivery history in the existing hook task flow. Extend required check evaluation with an app identity and check name bound to the tested commit.

**Rationale.** services/webhook/deliver.go already sets X-Gitea-Signature. services/pull/commit_status.go currently evaluates status contexts. Binding a requirement to its producer prevents a same-named result from another actor satisfying the app's check. Existing unqualified status requirements retain their meaning.

**Alternatives considered.** Copying hooks onto repositories complicates subscription changes and retries. Comparing only the displayed context loses producer identity.

## Rollout and measurement

**Decision.** Introduce additive v29 migrations and instance settings. Use services/audit for durable security events and bounded aggregate metrics for adoption and delivery. Record a partner baseline and an explicitly confirmed app-to-retired-account match. Count distinct deactivated baseline accounts per partner. Review with partners on 19 January 2027, freeze on 5 February and target 12 March delivery.

**Rationale.** The success measure requires partner confirmation. Token use or bot creation alone cannot identify a retired machine user. Admin-only reports can aggregate without publishing customer installation counts.

**Alternatives considered.** Inferring retirement from inactivity counts unused active credentials. A separate metrics service would duplicate the existing application and administration layers.
