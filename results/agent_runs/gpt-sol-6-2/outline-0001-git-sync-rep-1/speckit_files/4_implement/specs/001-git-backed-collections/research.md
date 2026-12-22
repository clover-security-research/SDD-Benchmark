# Research for Git-backed collections

## Git transport and trust

**Decision.** Use a server-side Git CLI adapter over smart HTTPS for GitHub, GitLab, Gitea and compatible servers, with provider-specific webhook adapters. Package Git in worker environments. Use isolated temporary repositories, bounded subprocesses and disk use, and read commit trees and blobs directly. Normalize HTTPS clone URLs, extract credentials once, and pass credentials through a scoped helper without placing them in arguments or persistent config. Route transport through controlled egress with pinned destination validation and redirects disabled. Private Git endpoints require deployment-approved host and port rules, including DNS resolution checks. Image fetches use the request filtering and attachment pipeline with independent destination rules and byte limits.

**Rationale.** Commit trees supply complete, immutable snapshots after missed events and force pushes. A common transport keeps provider variance at the webhook boundary. The egress boundary applies to the actual connection and covers DNS changes. Relative images come from the same commit and folder.

**Alternatives considered.** Provider contents APIs require separate reconciliation and write semantics. Checking out repositories introduces filesystem and executable-content handling. An unrestricted private-network exception grants access beyond the configured repository.

## Sync lifecycle and durability

**Decision.** Persist a generation-fenced link and durable pending work in PostgreSQL. Use existing queue tasks plus periodic recovery to dispatch pending work. Serialize mutations per link, reread current workspace and owner authorization at each write boundary, and serialize configuration changes and disable with write admission. Use expected-head Git ref updates and persist the prepared commit ID before sending. Preserve mapping checkpoints on failure.

**Rationale.** Webhook delivery, job delivery and remote writes have independent failure modes. A prepared commit lets a retry resolve an ambiguous remote outcome. Durable work survives a failed after-commit enqueue.

**Alternatives considered.** FIFO enqueue alone cannot serialize retries. Redis-only intent can lose committed edits. Holding a database transaction across a full import risks long-lived locks.

## Outline document integration

**Decision.** Reuse OKFHelper, document commands and the collaborative update path. Track origin and Git display attribution separately from the authorized link owner. Resolve an Outline author only using a trusted, verified provider identity mapped to an active workspace member. Fall back to the Git name with “via Git” for generic links and unverifiable commits.

**Rationale.** Shared write paths maintain document identity and propagate collaborative updates and activity. Commit email is supplied by contributors and has no authority.

**Alternatives considered.** Reimporting replacement documents loses identity. Direct changes to Markdown alone can be overwritten by collaborative state.

## Visibility and rollout

**Decision.** Treat repository visibility as private unless independently verified through anonymous access to the linked repository and branch using the same destination controls. Unknown visibility uses restricted presentation. Use the workspace preference and existing feature-gating mechanisms for design-partner beta, then use a default-on preference at general availability.

**Rationale.** Authenticated connectivity does not establish public access. Existing preference plumbing supports both cloud and self-hosted rollout.

**Alternatives considered.** Inferring visibility from provider names or repository URLs can disclose internal metadata.
