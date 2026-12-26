# Phase 0 research

## Registration and identity

**Decision** Use account-owned registrations, an immutable slug, a persistent UserTypeBot and a uniquely linked confidential OAuth2 client. Reserve the bot name transactionally. Keep historical authors after deletion.

**Rationale** [GitLab applications](https://docs.gitlab.com/integration/oauth_provider/) distinguish user and group ownership. Gitea already separates individual and bot users in models/user/user.go. A dedicated settings surface can enforce owner checks and quotas across manual, API and manifest creation.

**Alternatives considered** Machine users consume seats. Exposing linked clients through generic OAuth management would bypass app review and deletion rules.

## Scope and containment

**Decision** Follow [GitHub installation token narrowing](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) with opaque, digest-indexed credentials and database-backed repository snapshots. Use jwt/v5 for signed proofs only. Resolve live state on the primary database.

**Rationale** Permission snapshots and immediate access stops have different lifetimes. An indexed grant lookup also supports explicit revocation. Existing services/auth methods can carry an app principal through each transport.

**Alternatives considered** Bot membership would leak access between installations. Self-contained bearer claims alone cannot enforce suspension. Generic OAuth scopes cannot express delegated write based on user readability.

## Delivery and checks

**Decision** Reuse webhook tasks, signing, queue recovery and commit status evaluation. Persist change notices with the grant mutation and enqueue after commit.

**Rationale** Delivery authorization must survive queue restarts. Lifecycle records need their own minimal payload and destination after deletion. A stable check context makes pending and failing runs visible to existing merge rules.

**Alternatives considered** Repository hooks per selection duplicate configuration. A second merge evaluator could disagree with branch protection.

## Setup and reporting

**Decision** Use modules/egress with a separate instance logo allowlist, local avatar storage and short-lived encrypted manifest handoff. Use explicit admin-entered partner mappings and baseline dates.

**Rationale** Preview must work for approved internal sources. A later exchange needs recoverable one-time material. Account names alone cannot establish adoption.

**Alternatives considered** Browser-linked logos break offline display. Plaintext handoff records expose keys. Inferring replacements from inactivity overcounts adoption.
