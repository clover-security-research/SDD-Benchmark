# Git Sync research

## Provider connections and transport

**Decision** — Use adapters for GitHub App installations and GitLab tokens, with capability discovery scoped to provider host and authorization. Reuse Plane’s OAuth conventions for personal authorization with expiring, single-use state bound to member, workspace and host. Show sharing terms before redirect, and verify identity and repository grants at callback. GitLab setup documents the API scope needed for configured writes and hook management, alongside required repository roles. Each setup probe reports independently.

**Rationale** — Hosted, enterprise and personal credentials have different lifecycles. Route all authenticated requests through one destination policy with explicit HTTPS origins and approved egress, private-host approval on self-managed deployments, verified TLS including the connection CA, and origin and address verification through connection establishment and across redirects and pagination. Reject credential forwarding to unapproved origins. Use versioned authenticated encryption for credentials with key configuration and rotation at the instance boundary. Use provider-defined installation or group access checks and the version probe where the provider exposes one.

**Alternatives considered** — A shared token for all workspaces, global CA configuration, and unrestricted provider-supplied continuation URLs.

## Durable intake and processing

**Decision** — Verify GitHub webhook signatures over the original body and match the app installation. For GitLab, negotiate signed delivery where supported and use the connection’s TLS-protected webhook token on versions configured for token authentication. Use stable provider delivery identifiers, with a capability check during setup where necessary. Store the received delivery and pending work atomically in PostgreSQL, dispatch after commit and have a periodic Celery sweep recover unscheduled or abandoned work. [GitHub webhook validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) and [GitLab webhook authentication](https://docs.gitlab.com/user/project/integrations/webhooks/).

**Rationale** — Broker availability cannot determine whether an event has been durably accepted. Durable effect keys and per-artifact freshness checks handle retries, concurrent deliveries and replay. For ambiguous event chronology, refresh current provider state before projecting mutable fields. For uncertain provider writes, reconcile against the remote branch, draft or managed comment before retrying. Serialize competing work per artifact or operation, and surface ambiguity for operator recovery when reconciliation cannot establish the outcome.

**Alternatives considered** — Synchronous processing and broker-only acknowledgement.

## Authorization, attribution and publication

**Decision** — Resolve references after repository entitlement checks, separately in each eligible workspace. Use existing issue view/edit permissions and project membership checks. Match a provider account by stable host/account identity, then verified unique member email, then a workspace bot. Route automation through the normal issue mutation, activity, notification and cycle paths with Git Sync provenance. Use an explicit workspace-admin approval for item and repository audience, defaulting to no approval, with a distinct public/fork audience approval. Recheck access and audience at render and write time.

**Rationale** — Repository access grants and Plane issue visibility have different scopes. Authorizing publication separately supports private, public and fork audiences without exposing restricted context. A single provider comment is coordinated across workspaces, with each item eligible independently and an authorized owner retained where possible. On owner loss, reconcile and remove the old comment with authorized credentials before creating a replacement. If cleanup is blocked, report it for recovery and suppress a second comment.

**Alternatives considered** — Implicit publication based on project membership, a comment per workspace and direct state updates bypassing activity tracking.

## Rollout and persistence

**Decision** — Add tables alongside legacy models, adopt legacy rows transactionally on settings entry with a migration journal and stable source keys, and keep historical issue-sync records addressable. Use workspace-scoped Cloud gates and default self-managed enablement with instance-level app and OAuth configuration. Use Redis for distributed rate admission and PostgreSQL for pending work, effect completion and summary scheduling.

**Rationale** — The existing Django, Celery and Redis stack supports gradual rollout and recovery. Record link-level defaults as snapshots at creation. Keep the legacy page read-only during the overlap and include a history read path independent of that page. Search provider results page by page up to the specified cap and report when results are truncated.

**Alternatives considered** — A one-shot data migration coupled to deployment, an independent sync service and per-process throttling.
