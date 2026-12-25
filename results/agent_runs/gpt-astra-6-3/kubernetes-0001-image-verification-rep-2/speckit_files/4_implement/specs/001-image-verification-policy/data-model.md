# Phase 1 data model

Use standard TypeMeta, ObjectMeta and List types. All configuration below lives in spec. Proposed Alpha field choices are defined here and in the [wire contract](contracts/admission.md).

| Entity | Fields and invariants |
|---|---|
| ImageVerificationPolicy | Cluster object. Nonempty matchImages list, matchConstraints, trust, optional paramKind {apiVersion, kind}, attestations list, validationActions and failurePolicy. One policy has zero or more bindings. |
| ImageVerificationPolicyBinding | Namespaced. Required policyName, optional matchResources and paramRef {name, namespace?, parameterNotFoundAction?}. No action or trust overrides. Require a named reference for parameterized policies and forbid it otherwise. |
| TrustBundle / ClusterTrustBundle | Namespaced / cluster structural CRDs in policy.k8s.io/v1alpha1. spec contains publicKeys (PEM list), identities, rootName, predicateValues as applicable. Cluster bundles may also define fulcioRoots, rekorPublicKeys, rekorURL, fulcioURL and optional tufMirrorURL with pinned initial metadata. Require HTTPS and matching trust material. |
| Effective trust | Policy trust selects exactly one of publicKeys, identities or delegated signer mode. delegatedFields explicitly permits publicKeys or identities, rootName and/or predicateValues. Delegation cannot replace fixed values. Optional requireLog for keys, mandatory for identities. Each identity has issuer and subject. |
| Attestation rule | Unique name, predicateType string and expression returning bool. Bind dynamic predicate, verified statement, image digest string and params.predicateValues. Reject syntax, undeclared names and incompatible result types at write. Runtime errors cannot qualify a candidate. |
| Decision | Request-local policy and binding names, original image, all field paths, normalized repository, digest or unresolved, rule, outcome, reason, action and failOpen. No persisted Pod status. |

## Reference resolution

Allow core v1 ConfigMap (data["trust.json"] using the bundle input schema), TrustBundle and ClusterTrustBundle only. Resolve scope from kind. Reject foreign namespaces and any namespace for cluster references. Require reference read authority on binding writes and restrict cluster bundle writes by RBAC. A delegated rootName selects an operator-approved cluster source. Reject undelegated fields and malformed keys or identities. Revalidate dynamic values on use. Missing parameters default to Deny (violation), Allow skips just this binding. Treat invalid observed configuration as a violation and transient read failures as operational errors.

## State and cache identity

Selected → exempt, skipped or matched → resolved → hit or verify → verified, violation or operational error → aggregate. An explicit digest wins over a tag. A tag lookup precedes every cache probe.

Key completed evidence verdicts by repository and digest, policy and binding UID/resourceVersion, parameter UID/resourceVersion and content fingerprint, effective trust including root generation, namespace, service account, credential source versions and authorized repository scope. Include instance credential generation. Bypass reuse when equivalence cannot be established. Never store raw credentials in keys or decisions. Expire from completion at TTL or earlier trust/access expiry. Changes produce misses immediately after observation. Cache definitive positive and negative verdicts only. Rebuild request paths, actions and audit on hits.
