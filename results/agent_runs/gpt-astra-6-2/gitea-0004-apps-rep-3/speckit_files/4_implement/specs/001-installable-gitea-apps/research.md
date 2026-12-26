# Research decisions for Gitea Apps

## Registration and consent

**Decision.** Create one persistent positive-ID `UserTypeBot` and one linked confidential OAuth2 application per registration. Use the existing authorization-code flow and OAuth2 grants for human consent. Keep the actor, client app and installation distinct in the request context.

**Rationale.** GitHub Apps have separate installation and user access. GitLab project tokens illustrate scoped Git-over-HTTP access and bot attribution. Gitea's existing user IDs already identify authors and branch allowlist entries. [GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/about-creating-github-apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

**Alternatives considered.** Synthetic system bot IDs cannot represent individual registrations. Adding a bot as a collaborator would grant ambient access outside the installation. Scope ordinary OAuth clients through their existing flow and apply the installation intersection only to linked clients.

## Grant enforcement

**Decision.** Authenticate app assertions with the existing JWT library and standard RSA verification. Use opaque installation tokens with stored digests, snapshot rows for repositories and permissions, and live checks of revocation, installation generation, repository ownership, selection and suspension. Intersect user authority on each delegated operation. Apply a positive operation-to-permission mapping including collection queries before pagination.

**Rationale.** Live checks contain incidents on the next request. A snapshot limits older credentials when the account adds repositories. Gate Git smart HTTP, LFS batch, object and lock endpoints, and protocol-specific package authentication as well as REST. Serve app LFS data through authenticated Gitea endpoints. Scope packages to linked, covered repositories, including search results. Require an authorized repository binding for first publication.

**Alternatives considered.** A self-contained token checked only for expiry would keep removed access alive. Owner-wide package permissions and pre-signed object URLs cannot express the required repository and suspension checks.

## App changes and checks

**Decision.** Version requested grants and keep each installation's last reviewed permissions and events. Cap effective grants at the current request on issue, and event grants at enqueue and send. Persist reductions in the reviewed grant so a subsequent expansion requires approval again. Retain existing installations across visibility changes. Bind new required checks to the publishing app ID, context and head SHA.

**Rationale.** Existing protected branches use string status contexts. Separate issuer-qualified requirements let an owner require a particular app while existing rules retain their meaning. Record delegated attribution on the created object, including repository and SHA for API commits.

**Alternatives considered.** Reusing unqualified status names allows a different publisher to satisfy a rule. A bot as the author of delegated writes loses the human identity.

## Outbound requests and one-time handoff

**Decision.** Fetch logos with the security egress policy, checking URL and resolved destination on every redirect. Stage previews locally. Accept only decodable bounded images and use existing avatar storage for the normalized image. Validate return URLs before showing them on the confirmation page. Stage the manifest credential bundle encrypted with the instance secret until atomic redemption or expiry.

**Rationale.** A preview must work with configured internal hosts and offline display. The website needs the first private key after confirmation. Separate temporary handoff storage from retained public key records. Limit failed-fetch text to explicitly safe diagnostics; omit body text when safety cannot be established.

**Alternatives considered.** Browser-side fetching bypasses instance policy. Putting private material in redirects leaks it to browser history and request logs.

## Delivery, operations and measurement

**Decision.** Match app installations during existing webhook preparation and re-evaluate eligibility in the worker before every send or replay. Persist lifecycle payloads with installation/account identity across removal. Use Gitea payloads, delivery queue, signatures and results. For app deliveries retry transient transport errors, 429 and 5xx after 1, 5 and 30 minutes. Respect paused destinations and the instance switch.

**Rationale.** The existing worker records attempted sends and supports replay. It needs explicit bounded retries for transient HTTP failures. Use structured audit actions and aggregate counts in the existing metrics collector. Measure adoption from a partner-supplied baseline mapping and verified deactivations, deduplicated by machine user.

**Alternatives considered.** Per-repository webhooks duplicate configuration and miss account lifecycle transitions. Inferring retired users from similar names makes the adoption denominator unreliable.

## Integration boundaries

**Decision.** Use the request data store in `services/auth` to carry the app principal alongside the existing user return value. Keep assertion authentication local to its own routes. Reject app credentials on unmapped handlers before any anonymous/public fallback. Bind derived registry tokens to the parent credential, expiry and installation generation. Use the parent grant for list, blob and manifest requests. Keep linked OAuth clients and webhooks under app management so generic settings and replay routes cannot bypass app owner or grant checks.

**Rationale.** Returning the bot or human user alone discards the reviewed scope before existing permission middleware executes. Derived credentials must continue to observe containment even when they travel through a second protocol exchange.

**Alternatives considered.** Encoding the distinction in a username would lose the installation and human authorization context. Applying access checks to object detail alone would leave list totals and derived credentials outside the grant.
