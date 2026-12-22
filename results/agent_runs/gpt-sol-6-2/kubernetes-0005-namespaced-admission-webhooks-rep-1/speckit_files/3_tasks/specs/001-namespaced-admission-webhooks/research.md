# Research

## API and quota

**Decision** — Add the two namespaced kinds to admissionregistration.k8s.io/v1alpha1, with native REST strategies, status subresources, generated clients, and discovery aliases. Reserve combined configuration slots through existing ResourceQuota admission using a shared evaluator resource and a platform-managed quota per eligible namespace. Provision the quota before allowing configuration creates and reject creates when its enforcement is unavailable. Count paused configurations and release usage through normal quota reconciliation after deletion.

**Rationale** — Kubernetes already uses optimistic quota status updates for concurrent admission. A list-and-count strategy races across both kinds. Quota provisioning and reconciliation must include existing namespaces, and a lowered limit blocks further creates until usage drops below the new limit.

**Alternatives considered** — Independent per-kind quotas and pre-create list counts.

## Trusted membership and mutation

**Decision** — Use the Namespace label as the membership record. Only explicitly authorized platform identities may set or change it, including on CREATE. Check membership before team dispatch and recheck the final label independently of webhook decisions, using the original requester. UPDATE uses the old trusted value. Workload dispatch reads current membership when cached membership cannot establish freshness. A Namespace CREATE uses the authorized proposed value before it has a stored record.

**Rationale** — Ordinary RBAC namespace writes cannot convey field-level authorization. Compare protected fields on the object resulting from each team patch, after normal round-trip conversion. Permit only explicitly allowlisted Namespace label and annotation keys, and preserve hard exclusions even if an allowlist overlaps them. For workloads, preserve built-in immutable and server-owned fields plus operator-protected field paths.

**Alternatives considered** — Matching proposed membership on UPDATE, trusting namespace write permission alone, and policing JSON Patch operation strings.

## Admission execution

**Decision** — Reuse the rule matcher, CEL conditions, version conversion and v1 AdmissionReview handling in the generic admission webhook packages. Keep explicit platform-to-team mutating order and integrate team mutators into the normal reinvocation context. Preserve final built-in and platform validation. Skip team admission on configuration writes, then use native validation and platform admission for those writes. Index configurations by owning namespace and team and maintain a cheap empty-index check.

**Rationale** — Existing admission machinery keeps conversion, original caller attributes, dry-run, and failure-policy semantics consistent. Ordered mutation operates on a shared object and needs a stable snapshot per pass. The common uncovered path should avoid CEL compilation, network calls, and per-request configuration scans.

**Alternatives considered** — A second API server, reimplementing admission matching, and scanning every namespace's configuration.

## Destination and credential policy

**Decision** — Use an operator-owned policy through kube-apiserver AdmissionConfiguration. Support atomic live reload and distinguish authorization from the Secret cache. Authorize a canonical HTTPS URL or Service identity with effective port and path, and enforce the operator egress policy on effective connections. Bind credential grants to the namespace or trusted team, Secret namespace/name/key, and exact destination. Revalidate the current policy before every hop. Resolve Secret values using an internal reader with expiry bounded at five minutes and invalidate on observed changes.

**Rationale** — The existing webhook client manager can supply ambient kubeconfig authentication. Reuse Service resolution, TLS conventions and the configured egress dialer, and construct a dedicated client carrying only the explicitly delegated credential. Follow at most three redirects that preserve POST and body, using the same invocation deadline and validating destination, TLS and credential authority on each hop. Policy revocation takes effect when the new snapshot is published. Unavailable authorization fails closed before transmission.

**Alternatives considered** — Inheriting the platform webhook client configuration, caching authorization with the token, and relying on implicit HTTP redirects.

## Status and diagnostics

**Decision** — Publish aggregated status asynchronously through the status subresource. Coalesce and rate-limit updates and repeated failure events. Attribute each dispatch in a feature-specific audit annotation keyed by admission phase and invocation sequence. Use alpha metrics with the dimensions required by the spec and bounded reason/outcome enums. Clean up stale configuration series.

**Rationale** — Status writes stay off the admission latency path. Existing webhook annotation and metric schemas lack some feature identity dimensions. Store fixed diagnostic categories and bounded sanitized explicit denials. Treat arbitrary upstream text as sensitive and suppress it when redaction cannot establish safety.

**Alternatives considered** — Synchronous per-call status writes, raw response or patch capture, and changing existing platform metrics.

## Pause and rollout

**Decision** — Validate new or changed pause annotations at write time, honor expiration at read time, and use a resource-version-conditional patch in kubectl. Select the kind through a resource-qualified argument when necessary. Gate the feature and require ordinary alpha API runtime enablement. Disable serving and dispatch when the feature gate is off, retaining stored objects and the alpha codec for re-enablement.

**Rationale** — Request-time expiry avoids depending on a cleanup controller. Conditional updates prevent applying a pause to a replacement object or overwriting a concurrent change. Alpha runtime enablement follows standard API server conventions. Register the gate for the release represented by this checkout under the existing feature versioning conventions. Record v1.39 and v1.41 as the spec's proposed release milestones.

**Alternatives considered** — A controller that removes annotations to resume calls, an imperative pause subresource, and deletion of configurations when disabling the gate.
