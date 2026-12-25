# Alpha interfaces

## REST and authorization

Serve namespaced workloadidentityfederations (short name wif), workloadidentityfederationgrants and their ordinary collection/watch endpoints under /apis/authentication.k8s.io/v1alpha1. Expose /status only for federations. Main writes clear incoming status on create and preserve it on update; status updates preserve spec. Use standard metadata, conflicts and field errors. Check the gate and API resource configuration at storage installation and authenticator startup; disabling either required trust resource fails closed. Gate-off discovery omits both new kinds. Stored objects survive disable/re-enable.

Aggregate get/list/watch for both resources to view, edit and admin. Aggregate create/update/patch/delete only to admin. Publish a control-plane-only status update/patch rule. Existing audit policy applies to resource mutations. Namespace writes are trust-administration privileges. Apply the namespace cap to federations, including create-on-patch/apply; return AlreadyExists for duplicates and Forbidden at capacity. Preserve normal dry-run, update and deletion. Keep admission and API-server options consistent on HA replicas.

## Operator configuration

Add --workload-identity-federation-max-per-namespace (default 50, positive integer) and --workload-identity-federation-cache-ttl (default 15m, nonnegative duration, zero disables decision caching). Under the structured authentication config add federation.destinationRules (HTTPS host, port, allowed destination CIDRs and direct or cluster egress selection) and federation.mappingApprovals (exact issuer/discovery/CA tuple, exact group/extra mapping definitions, permitted group prefixes and extra keys). Empty destination configuration permits public HTTPS on port 443 with globally routable addresses only; block special-use, metadata and loopback destinations. Private/service DNS requires explicit host, port and address scope. Permit only redirects satisfying the same policy, cap the hop count and drop credentials. For proxied connections require equivalent address enforcement where DNS and dialing occur; fail closed if the egress path cannot enforce it. Load updates atomically and discard affected cached trust.

Reject mappings into system: groups or reserved Kubernetes identity/provenance extra namespaces, including credential-id, regardless of approval. An unapproved requested mapping or out-of-scope output makes the candidate ineligible. Changes to approvals take effect on cached credentials too.

## Authentication

Use unverified issuer and audiences only to locate candidates. Iterate by creationTimestamp then lexical namespace/name. Verify an allowed asymmetric signing algorithm with current trusted keys, exact issuer, required expiration, subject, matching audience and supported temporal claims (60s clock skew for exp, nbf, iat). Enforce claim checks, mapping approval and destination consent before selecting a winner. A failing or unavailable candidate permits evaluation of later candidates. A caller that cannot authenticate receives the existing bearer failure response.

Ordinary API and omitted-audience TokenReview calls validate the policy audience as a credential accepted for this API and return the applicable API audiences. Explicit TokenReview audiences must intersect the signed, policy- and grant-authorized audiences; return only that intersection. Preserve existing review behavior for other authenticators.

Return system:serviceaccount:<namespace>:<name>, the current UID, system:serviceaccounts, system:serviceaccounts:<namespace>, system:authenticated, approved groups and extras. Set authentication.k8s.io/federation to the selected namespace/name and authentication.kubernetes.io/credential-id to JTI=<jti> only for a present valid jti. Use the normal request user through RBAC, admission, quota, audit and SelfSubjectReview.

## CLI and observability

kubectl create workloadidentityfederation NAME (alias wif) requires --issuer and --service-account NAME or NAMESPACE/NAME. Repeat --subject and --audience. Expand github and gitlab to https://token.actions.githubusercontent.com and https://gitlab.com respectively. Support namespace selection, existing create printers and client/server dry run. Use apply for delegated mode, grants and CEL. Describe shows trust, target, both conditions and ordered history.

Register alpha metrics with component-base. Increment apiserver_federation_authentication_total{result} once per federation invocation: success for fresh success, cache_hit for reused success, no_match for absent applicable policy or consent, invalid for rejected credentials when no candidate succeeds. Existing authenticator successes bypass this counter. Count shared fetch attempts in apiserver_federation_issuer_fetch_total{result="success|error"} and time them with apiserver_federation_issuer_fetch_duration_seconds. apiserver_federation_cache_entries gauges live decision entries. No URL, namespace or subject labels.
