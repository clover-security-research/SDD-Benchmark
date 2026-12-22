# Research — Private Plugin Hub

## Product boundary and permissions

- **Decision**. Gate every Hub route and background action on the generated `pluginHub` flag and a product-provided account entitlement. Resolve account membership, delegated permissions, and stack ownership from authenticated server-side product context. The shared service fails closed when the product integration is unavailable.
- **Rationale**. A Grafana organization or server administrator alone cannot establish Cloud account ownership or Enterprise license eligibility. The existing feature management, authorization, API registration, and plugin settings provide the local integration patterns.
- **Alternatives considered**. Using org IDs as account IDs would conflate org and fleet scope. Extending legacy plugin routes would combine distinct authorization and unsigned-plugin policies.

## Artifact identity, signing and source policy

- **Decision**. Reuse Grafana's signed manifest vocabulary, per-file integrity checks and private root URL matching through a strict Hub verifier with explicit public or account-scoped trust. Use authorized account-managed signing through a product signer backed by protected key storage. Bind review to an immutable artifact digest and an immutable version identity. Verify independently at the target immediately before activation.
- **Rationale**. Review must cover the exact bytes that deploy. Key rotation and retirement govern admission independently of the version review lifecycle. Existing plugin manager signature tests supply format compatibility fixtures.
- **Alternatives considered**. Relying only on submission-time checks leaves later changes unchecked. Extending the instance-wide unsigned override to Hub conflicts with the signed-only requirement.
- **Decision**. Keep public distribution and Grafana trust separate from private artifact sources, with explicit deployment-local source rules governing each request and redirect. Air-gapped mode uses internal private sources and authenticated offline public trust imports. Public entries appear offline only if an authorized Grafana distribution integration provides locally available metadata and artifacts consistent with its distribution policy.
- **Rationale**. A private source registration must confer neither public publisher trust nor unrestricted server-side fetch authorization. The connected repository client and runtime's background key refresh are separate integration points to consider when operating without egress.
- **Alternatives considered**. Automatically mirroring or rehosting the public catalog conflicts with the scope. Falling back to connected services would violate the isolation requirement.

## Fleet, activation and credentials

- **Decision**. Persist approval and rollout intent together. Use an account-scoped durable queue with atomic claims, recoverable leases and per-stack generation fencing. Prefer the newest eligible stable SemVer within the installed major for automation. Initial installs select the approved reconciliation target and explicit installs can select an eligible major. A pin becomes effective together with successful activation of its selected target.
- **Rationale**. Multiple workers, interrupted requests and partial rollout completion need consistent retry behavior. Explicit major changes remain under stack control.
- **Alternatives considered**. Per-process semaphores cannot enforce the account limit across replicas. Starting installs synchronously in approval requests couples review success to stack availability.
- **Decision**. Keep staging and verification separate from live plugin files and runtime registration. Add a managed activation path to Grafana's existing plugin runtime with recoverable rollback. Use existing secret services to encrypt template credentials and the stack data-source service to handle secure fields. Upsert a Hub-owned data source by a stable UID and preserve prior configuration on failure.
- **Rationale**. The runtime owns app and data-source integration. An installation record alone cannot establish that the plugin is usable. Stack-local credential handling keeps plaintext out of catalog, status and audit representations.
- **Alternatives considered**. Directly replacing live files or blindly invoking the legacy installer cannot establish the preservation guarantee. A new runtime or independent credential store duplicates existing infrastructure.

## Reporting and rollout

- **Decision**. Persist operation audit records with explicit actor attribution and sanitized outcome codes. Use Grafana's standard usage reporting for connected, opted-in deployments and suppress Hub usage collection and export in isolated mode. Stage enablement as private preview, Enterprise GA after security review, then Cloud rollout.
- **Rationale**. Operators need stack-level failure details, while product acceptance needs aggregate rollout and adoption baselines without exporting plugin contents or credentials.
- **Alternatives considered**. Using logs as the audit source weakens attribution and completion tracking. Mandatory telemetry would violate isolated deployment requirements.

## Repository integration findings

- **Decision**. Reuse the manifest checks in `pkg/plugins/manager/signature/manifest.go` with explicit strict Hub policy, including mandatory private root URL authorization. Use the key retriever integration under `pkg/services/pluginsintegration/keyretriever/` for connected public trust. Offline imports require a provisioned trust anchor and authenticated, freshness-checked, rollback-protected bundles.
- **Rationale**. The normal loader supports local signature exemptions. The existing installer can warn on archive identity mismatch, remove an active plugin before loading its replacement, and resolve dependencies through the default repository. Hub must fail closed on mismatch and apply Hub eligibility and source policy to deployable dependencies and assets.
- **Alternatives considered**. Direct reuse of `pkg/plugins/manager/installer.go` would inherit these behaviors. The process-local install lock and HA synchronization under `pkg/services/pluginsintegration/installsync/` do not provide account-wide fleet scheduling.
- **Decision**. Integrate with `pkg/services/pluginsintegration/licensing/`, Grafana Secrets Manager, `pkg/services/datasources/service/`, and `pkg/infra/usagestats/`. Reject a same-runtime-ID provenance conflict, including with unmanaged plugins, and report it to the operator.
- **Rationale**. The runtime registry identifies plugins by plugin ID. Catalog provenance alone cannot make two matching runtime IDs coexist. Existing licensing, secrets, and usage interfaces keep product dependencies narrow.
- **Alternatives considered**. Silent replacement can change the selected publisher or disable an instance-local installation. Renaming plugin IDs would change signed identity and runtime references.
