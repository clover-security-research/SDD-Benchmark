# Implementation Plan for Image Signature and Attestation Verification Policy

**Feature identifier** `001-image-verification-policy`  
**Checkout** Detached HEAD at `d576041686e`  
**Date** 2026-12-08  
**Specification** [spec.md](spec.md)

## Summary

Add opt-in native Pod admission verification for image signatures and CEL-checked provenance. Cluster policy defines trust and behavior, while namespace bindings activate or narrow policy. Verify the submitted digest for enforcement and resolve tags for report-only evaluation. Aggregate decisions for audit, warning and denial.

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27.0 as declared by this checkout |
| Dependencies | Kubernetes REST strategies, client-go, API machinery, authorizer, CEL, component-base metrics, Cosign and its OCI client |
| Storage | Native API storage in etcd and an in-memory bounded verdict cache per apiserver |
| Testing | Table-driven Go unit tests, generated API verification and real-apiserver integration tests with local evidence fixtures |
| Target | Kubernetes kube-apiserver. v1.34 is the PRD release target |
| Performance | One default 10-second external-work budget, five-minute verdict TTL and zero registry reads on eligible hits |
| Scope | Pod admission including init and ephemeral containers. Feature gate defaults off |

## Constitution Check

The Spec Kit constitution is an unfilled template. Initial and post-design checks apply repository guidance. The plan uses the existing Go and staging boundaries, preserves generated-file ownership and uses the repository dependency pinning workflow. Implementation adds the required Go license headers and focused integration coverage. No exceptions are needed.

## Project Structure

- `staging/src/k8s.io/api/policy/v1alpha1` and `pkg/apis/policy` hold versioned and internal API types, conversions, defaults, validation and install wiring. Generate deepcopy, schema, clients and informers through the repository update workflow.
- `pkg/registry/policy` supplies scoped storage and authorization-aware strategies. Register the alpha resource enablement in `pkg/controlplane/instance.go`.
- `plugin/pkg/admission/imageverification` owns matching, evaluation, evidence transport, caching, audit and metrics. Register and order it through `pkg/kubeapiserver/options/plugins.go`. Wire initializers, runtime flags and plugin configuration through kube-apiserver startup.
- `test/integration/apiserver/imageverification` exercises API storage, policy authorization and admission using local OCI and trust fixtures.
- This feature directory contains [research.md](research.md), [data-model.md](data-model.md), [the interface contract](contracts/admission.md) and [quickstart.md](quickstart.md).

## Implementation Design

1. Gate both REST serving and plugin activation. Install the three alpha resources, validate scope and enforce authorization on writes, including updates and deletes. Use native resource enablement for the new API version. Deny unauthorized tenant use at evaluation as well as binding writes so delegation revocation takes effect.
2. Start informers before evaluation. Build an immutable effective snapshot of bindings, policy, namespace, trust and parameters from observed state. Handle unsynced state and missing referenced configuration explicitly. Prevent a stale in-flight result from being eligible under a later active revision.
3. Match resource, namespace and canonical repository against policy and binding by intersection. Enumerate all covered images from the final Pod and share equivalent work within a request. Verify every applicable binding and collect all results before returning the aggregate denial or warning. Apply missing-parameter actions and enforce digest pinning before remote work.
4. Resolve credential eligibility for the incoming workload. Scope each outbound connection to the platform allowlist, including registry token realms, redirects, DNS results and trust endpoints. Reuse Kubernetes Secret parsing, apply per-source order and keep authorization context in verdict keys. Bound data sizes, evidence count, evaluation cost and concurrency. Use cancellation-aware I/O for the entire request budget.
5. Verify image signatures and signed attestation statements using the active trust profile. Run typed, cost-bounded CEL over parsed predicates. Record audit findings once and return a single warning with relevant details. Publish the specified metrics and test all success criteria.
