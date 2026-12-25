# Alpha interfaces

## REST and RBAC

Serve /apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/{resource} with standard create, list and watch, and its /{name} path with get, update, patch and delete. Support all-namespaces list/watch. Resources are workloadidentityfederations (short name wif) and workloadidentityfederationapprovals. Only federations expose /status (get, update, patch). Main writes discard supplied status. Status writes preserve spec. Publish schemas and typed clients for both kinds. Invalid specs return 422 with field paths. At the namespace cap return 403 identifying the flag, namespace and limit. Dry-run enforces the same checks without reserving capacity.

Aggregate create/update/patch/delete for both kinds to admin, and get/list/watch to view (inherited by edit and admin). Status is visible on get. Grant status mutation only to the control-plane writer identity under default RBAC. Operator configuration is local to the API server.

## Authentication

Candidates match verified issuer and at least one effective audience. Iterate oldest creationTimestamp then lexical UID. For explicit audiences require a common member of signed, configured and requested sets and return their intersection. For the implicit API audience, a configured federation delegates its matched audience to the local API; return accepted local API audiences to the existing request filter and default TokenReview. An explicit request for those same local audiences still requires literal intersection. Continue on ineligible candidates. Return a failed bearer authentication when none succeeds. No JWT-derived URL initiates discovery.

Emit system:serviceaccount:<namespace>:<name>, live UID, system:serviceaccounts, system:serviceaccounts:<namespace>, system:authenticated exactly once, approved mapped groups and extras, authentication.k8s.io/federation=<source namespace>/<name> and optional authentication.kubernetes.io/credential-id=JTI=<jti>. Extra values are string lists. Reject all externally mapped system: groups and Kubernetes-reserved extra domains, including their subdomains and the federation and credential keys. Reject the candidate on any unauthorized mapped value. Existing authorization, admission, quota, audit and identity review APIs consume ordinary user.Info.

## CLI and flags

kubectl create workloadidentityfederation NAME --issuer=URL --service-account=NAME accepts repeatable --subject and --audience, --namespace, standard dry-run and output options. Allow NAMESPACE/NAME for an explicit remote reference. Expand only literal issuer aliases github and gitlab to https://token.actions.githubusercontent.com and https://gitlab.com. Send the same API object as the equivalent manifest. kubectl describe wif prints spec, both conditions and recent subject times.

kube-apiserver exposes --workload-identity-federation-max-per-namespace (integer, default 50, zero disallows creates), --workload-identity-federation-cache-ttl (duration, default 15m, zero disables credential caching) and --workload-identity-federation-config-file (optional path). Reject negative limits/durations and invalid policy at startup. Without the policy file, no issuer network destinations or claim mappings are authorized. Operators can preapprove shared public CI endpoints once. All replicas must use consistent gate, policy and limits.

## Observability

Register alpha component-base metrics apiserver_federation_authentication_total{result}, with one terminal value success (fresh), cache_hit (successful reuse), no_match or invalid; apiserver_federation_issuer_fetch_total{result} with success or error per refresh attempt; apiserver_federation_issuer_fetch_duration_seconds histogram per attempt; apiserver_federation_cache_entries gauge of credential entries. Exclude object names, endpoints and claims from labels. Normal audit includes resource writes and the same user and extra fields as SelfSubjectReview.
