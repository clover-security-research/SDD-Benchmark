# Contract: `authentication.k8s.io/v1alpha1` resources

Served only when the `WorkloadIdentityFederation` feature gate is on **and** `--runtime-config=authentication.k8s.io/v1alpha1=true`. Field semantics and limits are in [../data-model.md](../data-model.md).

## Go types (external, `staging/src/k8s.io/api/authentication/v1alpha1/types.go`)

The JSON/Protobuf shape below is the contract. Doc comments are abbreviated here; the real types carry full API doc comments.

```go
// +genclient
// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object
// +k8s:prerelease-lifecycle-gen:introduced=1.39
// +k8s:supportsSubresource="/status"

type WorkloadIdentityFederation struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty" protobuf:"bytes,1,opt,name=metadata"`
	Spec   WorkloadIdentityFederationSpec   `json:"spec" protobuf:"bytes,2,opt,name=spec"`
	Status WorkloadIdentityFederationStatus `json:"status,omitempty" protobuf:"bytes,3,opt,name=status"`
}

type WorkloadIdentityFederationSpec struct {
	Issuer FederationIssuer `json:"issuer" protobuf:"bytes,1,opt,name=issuer"`
	// +listType=set
	// +optional
	Audiences []string `json:"audiences,omitempty" protobuf:"bytes,2,rep,name=audiences"`
	// +listType=set
	// +k8s:minItems=1
	Subjects []string `json:"subjects" protobuf:"bytes,3,rep,name=subjects"`
	ServiceAccountRef FederatedServiceAccountReference `json:"serviceAccountRef" protobuf:"bytes,4,opt,name=serviceAccountRef"`
	// +listType=atomic
	// +optional
	ClaimValidationRules []FederationClaimValidationRule `json:"claimValidationRules,omitempty" protobuf:"bytes,5,rep,name=claimValidationRules"`
	// +optional
	ClaimMappings FederationClaimMappings `json:"claimMappings,omitempty" protobuf:"bytes,6,opt,name=claimMappings"`
}

type FederationIssuer struct {
	URL string `json:"url" protobuf:"bytes,1,opt,name=url"`
	// +optional
	DiscoveryURL string `json:"discoveryURL,omitempty" protobuf:"bytes,2,opt,name=discoveryURL"`
	// +optional
	CertificateAuthority string `json:"certificateAuthority,omitempty" protobuf:"bytes,3,opt,name=certificateAuthority"`
}

type FederatedServiceAccountReference struct {
	Name string `json:"name" protobuf:"bytes,1,opt,name=name"`
	// +optional  (defaulted to metadata.namespace)
	Namespace string `json:"namespace,omitempty" protobuf:"bytes,2,opt,name=namespace"`
}

// Same shape as apiserver.config.k8s.io ClaimValidationRule.
type FederationClaimValidationRule struct {
	Claim         string `json:"claim,omitempty"`
	RequiredValue string `json:"requiredValue,omitempty"`
	Expression    string `json:"expression,omitempty"`
	Message       string `json:"message,omitempty"`
}

// Same shapes as apiserver.config.k8s.io PrefixedClaimOrExpression / ExtraMapping.
type FederationClaimMappings struct {
	// +optional
	Groups FederationPrefixedClaimOrExpression `json:"groups,omitempty"`
	// +listType=atomic
	// +optional
	Extra []FederationExtraMapping `json:"extra,omitempty"`
}
type FederationPrefixedClaimOrExpression struct {
	Claim      string  `json:"claim,omitempty"`
	Prefix     *string `json:"prefix,omitempty"` // unset or "" → "wif:<namespace>:"
	Expression string  `json:"expression,omitempty"`
}
type FederationExtraMapping struct {
	Key             string `json:"key"`
	ValueExpression string `json:"valueExpression"`
}

type WorkloadIdentityFederationStatus struct {
	// +listType=map
	// +listMapKey=type
	// +optional
	Conditions []metav1.Condition `json:"conditions,omitempty"`
	// +listType=map
	// +listMapKey=subject
	// +optional
	RecentSubjects []FederationRecentSubject `json:"recentSubjects,omitempty"`
	// +optional
	ObservationsUpdateTime *metav1.Time `json:"observationsUpdateTime,omitempty"`
	// +optional
	IssuerConfigurationHash string `json:"issuerConfigurationHash,omitempty"`
}
type FederationRecentSubject struct {
	Subject  string      `json:"subject"`
	LastSeen metav1.Time `json:"lastSeen"`
}

// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.39
type WorkloadIdentityFederationGrant struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec WorkloadIdentityFederationGrantSpec `json:"spec"`
}
type WorkloadIdentityFederationGrantSpec struct {
	ServiceAccountName string `json:"serviceAccountName"`
	// +listType=map
	// +listMapKey=namespace
	// +listMapKey=name
	Federations []FederationReference `json:"federations"`
}
type FederationReference struct {
	Namespace string `json:"namespace"`
	Name      string `json:"name"`
}
```

## REST endpoints

| Verb | Path | Notes |
|------|------|-------|
| get/list/watch/create/update/patch/delete/deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}]` | Create/update: field validation, the per-namespace limit, a same-namespace `serviceaccounts/token` check, static group-prefix check. May return `Warning:` headers (subject prefix delimiter, same-namespace overlap). |
| get/update/patch | `.../workloadidentityfederations/{name}/status` | Writable only by `system:apiserver` in practice (no aggregated role grants it). Spec changes through `/status` are ignored. |
| list/watch | `/apis/authentication.k8s.io/v1alpha1/workloadidentityfederations` | Cluster-wide list (used by the API server's own informer). |
| get/list/watch/create/update/patch/delete/deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederationgrants[/{name}]` | Create/update need `create serviceaccounts/token` for `spec.serviceAccountName` in `{ns}`. |

Status on main-resource writes is reset to the old value (standard `PrepareForUpdate`). `metadata.generation` increments on spec change only.

## Error contract (examples)

| Situation | HTTP | Message (shape) |
|-----------|------|-----------------|
| Missing subjects | 422 | `spec.subjects: Required value: at least one subject pattern is required; a bare "*" is not allowed` |
| `*` subject / embedded `*` | 422 | `spec.subjects[0]: Invalid value: "*": a subject pattern must be an exact value or a non-empty prefix followed by a single trailing "*"` |
| Limit reached | 403 | `workloadidentityfederations "x" is forbidden: namespace "claims-api" already has 50 WorkloadIdentityFederations; the limit is set by workloadIdentityFederation.maxFederationsPerNamespace in the API server's --authentication-config file` |
| Static prefix not allowed | 422 | `spec.claimMappings.groups.prefix: Invalid value: "oidc:": prefix must be "wif:claims-api:" or one granted to namespace "claims-api" by the cluster operator (groupPrefixGrants)` |
| `system:` prefix | 422 | `spec.claimMappings.groups.prefix: Invalid value: "system:": groups starting with "system:" cannot be mapped` |
| Reserved extra key | 422 | `spec.claimMappings.extra[0].key: Invalid value: "authentication.k8s.io/federation": k8s.io, kubernetes.io and their subdomains are reserved for Kubernetes use` |
| Grant without token permission | 403 | `workloadidentityfederationgrants "ci" is forbidden: user "alice" cannot create serviceaccounts/token for "payments/deployer"; creating a grant requires permission to obtain that ServiceAccount's credentials` |
| Prefix warning | 201 + `Warning` | `spec.subjects[0]: "repo:vantor/claims-api*" also matches subjects such as "repo:vantor/claims-api-other..."; end the prefix with ":" or "/" to avoid matching unintended subjects` |

## Default RBAC (FR-034)

Aggregated into the bootstrap roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`:

| Role | `workloadidentityfederations` | `workloadidentityfederationgrants` |
|------|------------------------------|------------------------------------|
| `admin` | get, list, watch, create, update, patch, delete, deletecollection | same |
| `edit` | get, list, watch | get, list, watch |
| `view` | get, list, watch | get, list, watch |

None grant `workloadidentityfederations/status`. `system:kube-apiserver` / loopback already has full access.
