# Research — Private Plugin Hub

## Account identity and rollout

- **Decision.** Resolve account and stack membership from a server-side provider. Compose the new feature toggle with Enterprise licensing or Cloud entitlement and account enablement. Use a fail-closed OSS stub and test adapters.
- **Rationale.** `pkg/services/licensing`, `pkg/services/featuremgmt` and `pkg/services/accesscontrol` provide instance licensing, feature flags and resource permissions. The public checkout does not define the required cross-stack tenancy and entitlement provider.
- **Alternatives considered.** Using an organization ID as an account would conflate local membership with fleet ownership. Using only a feature flag would omit eligibility.

## Artifact trust and activation

- **Decision.** Add a Hub-specific installation coordinator around `pkg/plugins` repository, signature, file verification and lifecycle facilities. Resolve reads from account-approved source records and enforce source policy on every fetch and redirect, including assets and prefetch. Use deployment-managed local source adapters offline. Pin the reviewed archive by digest and verify signature, origin and extracted content before activation. Preserve the existing global loader policy for instance-local plugins.
- **Rationale.** The plugin lifecycle already controls what becomes usable by Grafana. Hub needs stricter admission and transactional coordination around that lifecycle. Retired signing keys may remain trusted for verification.
- **Alternatives considered.** Rehosting public packages and relying on the global unsigned-plugin setting conflict with the specification. Replacing the loader duplicates runtime behavior. The existing installer can remove the current version before load, so reuse archive, signature and loader primitives through the staging coordinator. Check loader results for the expected initialized plugin and owned bundle before committing.

## Fleet state and recovery

- **Decision.** Store account state in Grafana SQL with durable reconciliation jobs and account-scoped capacity leases. Use a stack executor behind a deployment adapter. Serialize work per stack and plugin, grant activation through the account authority, and use fencing and compensation for stale or failed attempts.
- **Rationale.** Multiple workers, retries, pin edits and revocation can race. Persisted intents and acknowledgments support restarts. Plugin install locations are shared across organizations on a Grafana instance, so the integration must prove runtime isolation or restrict Hub enrollment to stacks with an exclusive account installation namespace.
- **Alternatives considered.** In-memory queues lose state across restarts. Treating a shared installation directory as tenant-scoped risks cross-account activation.

## Configuration and telemetry

- **Decision.** Store template credentials through Grafana Secrets Manager (GSM) and resolve them only inside authorized provisioning. Reuse normal data-source provisioning and secure settings. Publish typed, redacted audit events through a deployment adapter and aggregate connected metrics through the existing `pkg/infra/usagestats` registration path.
- **Rationale.** `pkg/services/secrets` and `pkg/services/provisioning/datasources` already provide credential and provisioning primitives. An adapter keeps deployment-specific sinks and account topology outside the OSS implementation.
- **Alternatives considered.** Storing secrets with catalog metadata or posting them to clients increases disclosure risk. Treating audit records as usage telemetry would prevent retaining local audits offline.
