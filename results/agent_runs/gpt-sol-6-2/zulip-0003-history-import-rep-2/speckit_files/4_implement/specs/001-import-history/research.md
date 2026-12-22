# History Import Research

## Converter and writer boundaries

**Decision** — Expose source metadata and deterministic message batches through adapters in `zerver/data_import/` for Slack, Mattermost and Teams. Reuse thread conversion and supported metadata transformations from `slack.py`, `mattermost.py`, `microsoft_teams.py` and `import_util.py`. Add an existing-realm writer using Zulip models and shared actions where their side effects fit.

**Rationale** — `zerver/lib/import_realm.py` imports a new realm and remaps exported IDs. The populated-realm path needs live mappings and access checks. Use the existing user creation, subscription, deactivation and direct-message recipient helpers with explicit historical-message behavior. Channel and account updates still need normal cache and client synchronization.

**Alternatives considered** — Import to a temporary organization and copy rows, or replay via send-message. Both complicate recipient identity, history visibility and suppression of notifications.

## Linked archive compatibility and identity

**Decision** — Use a bounded, seekable archive reader with a lossless indexed export packaging path for sources whose metadata cannot be read independently. Support selective ZIP member reads when metadata is independently accessible. For a large Mattermost export with metadata and posts in one compressed member, use a documented preparation workflow that produces a compatible indexed package with independently readable metadata, source IDs, counts and date bounds. Apply the same requirement to any Slack or Teams layout whose preview metrics would otherwise require scanning its full message body. Mark unavailable estimates explicitly if source index metadata cannot support them and require compatible packaging where needed to meet the preview contract.

**Rationale** — A range-capable endpoint alone does not provide random access inside a compressed member. Use a trusted storage object version or verified content manifest as the immutable identity, with length and index consistency checks. Bind preview reads to that identity and verify the freshly read content against it before destination mutation. URLs and cross-host ETag equality alone cannot establish identity. Fail closed when equivalence cannot be established. Pin this behavior with 118 GB Slack and 64 GB Mattermost representative linked exports.

**Alternatives considered** — Download every archive for preview, compare URLs or filenames, or assume a bounded prefix of Mattermost contains all preview metadata.

## Permission and access drift

**Decision** — Use a realm group setting defaulting to Administrators and current actor permissions on each action. Bind owner authorization to a versioned, canonical effects snapshot. Recompute from pinned source and live destination data before writing. Use conservative audience checks over source and Zulip history, including public discoverability, subscription state and access to preexisting messages. Require exclusion when equivalence or safe containment cannot be established. Source users lacking a real email use the established imported-placeholder identity convention when supported, with no sign-in via invented addresses. Ambiguous real email or channel matches require correction or eligible channel exclusion.

**Rationale** — Side effects can change independently of a schedule. Role hierarchy is explicit in the spec and differs from source defaults. Compare mapped participants as a set and retain the live account's settings and inactive status. Check the active-owner invariant after the entire proposed account change. Keep permission-sensitive writes and their checks synchronized with the corresponding realm mutations.

**Alternatives considered** — Trust a stored channel ID or preview timestamp, reactivate matching accounts, or downgrade a matched user to the source role.

## Scheduling and recovery

**Decision** — Use PostgreSQL as the lifecycle authority. Use Zulip's commit-time queue publishing and periodic management-command pattern to dispatch work, with durable claim slots per server, one active writer per realm, and heartbeat plus fenced recovery. Store deterministic source keys and checkpoints alongside committed writes. Stage storage objects under stable run-owned keys and reconcile unreferenced staging objects.

**Rationale** — Queue deliveries and process restarts do not imply exactly-once execution. Slot ownership, row locks and execution epochs provide a common arbitration boundary for cancellation, rescheduling, decisions and worker recovery. A periodic due-run scan also recovers missed dispatches.

**Alternatives considered** — In-memory semaphore, delayed queue delivery as the schedule authority, or one transaction covering an entire conversion.

## Retrieval and rollout

**Decision** — Route archive and file fetching through deployment-controlled egress policy using the existing outgoing HTTP proxy conventions in docs/production/deployment.md. Require explicit deployment approval for private customer stores and isolate source-service credential use from archive and generic file retrieval. Keep secrets in protected storage behind references and delete source credentials on terminal transitions. Use separate feature availability and group authorization checks.

**Rationale** — Upload limits, deployment access, role permissions and resource identities are independent. Reuse the existing local and object-storage upload backends and their attachment authorization. Operational logs need structured, redacted failure categories and scoped counts.

**Alternatives considered** — Accept arbitrary destinations through converter HTTP clients, store raw signed URLs in job payloads, or infer feature availability from the group's membership.
