# Release note draft: ImageVerificationPolicy (Alpha)

Status: draft for the release notes process. Not part of the code change.

## Release note text

Kubernetes now includes an alpha `ImageVerificationPolicy` feature (feature gate `ImageVerificationPolicy`, default off). When enabled, cluster administrators can define `ImageVerificationPolicy` objects that require Pod container images to be signed (public keys or keyless Sigstore identities) and optionally to carry attestations. Policies are enforced by a new `ImageVerificationPolicy` admission plugin, with `Enforce`, `Warn` and `Audit` actions and a `Fail` or `Ignore` failure action for registries that cannot be reached.

The feature requires `admissionregistration.k8s.io/v1alpha1` to be enabled. Configure default timeouts and cache TTLs with the `ImageVerificationPolicy` admission plugin configuration file. Alpha APIs and behavior may change in incompatible ways between releases.

## Upgrade notes

- No behavior change while the feature gate is disabled.
- Enabling the gate on a cluster with no policies admits all Pods as before.
