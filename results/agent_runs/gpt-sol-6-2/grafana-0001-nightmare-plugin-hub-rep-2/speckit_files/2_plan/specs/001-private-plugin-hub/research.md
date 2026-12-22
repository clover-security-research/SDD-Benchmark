# Research

## Account and stack boundaries

- **Decision** — Resolve account and stack from authenticated server-side context behind deployment adapters. Require entitlement and enablement on every Hub surface and reconciliation. Use existing Grafana access control for distinct submit, curate, install and trust actions.
- **Rationale** — An organization, account and stack can represent different boundaries. The OSS licensing implementation provides a dependency seam for licensed builds.
- **Alternatives considered** — Treating organization ID as account ID would bind the feature to one deployment topology. Client-provided tenancy cannot serve as authorization evidence.

## Verification and loading

- **Decision** — Reuse upstream repository and signature facilities for public releases. Add account-scoped signature verification for private releases with explicit target-origin matching. Use a single allowlisted retrieval and verification policy for prefetch, review and install, including every redirect and external asset. Stage artifacts before handing them to the runtime.
- **Rationale** — Catalog status establishes approval while verification binds actual bytes, identity and destination. Staging preserves the currently usable release across download and validation failures.
- **Alternatives considered** — The instance-wide unsigned-plugin setting weakens the Hub trust boundary. Direct installation into the live plugin directory cannot provide safe rollback on failure.

## Work scheduling and capacity

- **Decision** — Persist desired state and a durable approval event in SQL. Reconcile with leased work, per-stack/plugin serialization and a configurable default of four concurrent installs per account.
- **Rationale** — Four slots permit 40 installs in ten one-minute waves under an illustrative one-minute slot budget. Queue, startup and retry overhead require headroom. Use 32 opted-in stacks and representative artifact sizes as the initial acceptance benchmark, then tune using measured slot duration, store throughput and backlog. This is a planning assumption.
- **Alternatives considered** — In-memory fan-out loses work on restart. Unbounded parallelism can overload the source and runtime.

## Templates and operational signals

- **Decision** — Store encrypted credential material via Grafana secrets handling, with account-scoped references in release metadata. Provision via the data-source service with a stable Hub-owned identifier and secure fields. Audit lifecycle transitions separately from aggregate operational telemetry.
- **Rationale** — Existing data-source behavior can consume secure fields while clients see only presence. A deterministic identifier supports recovery after interruption.
- **Alternatives considered** — Putting credentials in plugin archives distributes them to every artifact reader. Treating telemetry as an audit trail fails offline operation and actor-level accountability.

## Signing and deployment

- **Decision** — Use an account signing provider behind an internal interface with authorized signing operations and versioned public verification material. Keep public trust separate. In isolated mode, use local distribution and trust inputs, disable outbound refresh and telemetry, and retain local audit.
- **Rationale** — Key rotation can overlap trust, and withdrawal can take effect as policy is reconciled. The same artifact verification rules apply in connected and isolated installations.
- **Alternatives considered** — Exporting signing keys to authors broadens key exposure. Mirroring the public catalog without its upstream signatures loses public provenance.
