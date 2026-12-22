# Contract: `WorkloadIdentityFederation` API (authentication.k8s.io/v1alpha1)

External Go types to add to `staging/src/k8s.io/api/authentication/v1alpha1/types.go`. Internal types in `pkg/apis/authentication/types.go` mirror them without JSON/protobuf tags. Protobuf field numbers are assigned in the order shown. Generated files (`generated.pb.go`, `zz_generated.*`, `types_swagger_doc_generated.go`, OpenAPI, apply configurations, clients, listers, informers) are produced by `make update`, never by hand.

```go
// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.39
// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object

// WorkloadIdentityFederation lets tokens from an external OIDC issuer authenticate
// as a ServiceAccount. Tokens are accepted only when no operator-configured
// authenticator accepts them.
type WorkloadIdentityFederation struct {
	metav1.TypeMeta `json:",inline"`
	// +optional
	metav1.ObjectMeta `json:"metadata,omitempty" protobuf:"bytes,1,opt,name=metadata"`

	Spec WorkloadIdentityFederationSpec `json:"spec" protobuf:"bytes,2,opt,name=spec"`
	// +optional
	Status WorkloadIdentityFederationStatus `json:"status,omitempty" protobuf:"bytes,3,opt,name=status"`
}

type WorkloadIdentityFederationSpec struct {
	// +required
	Issuer FederationIssuer `json:"issuer" protobuf:"bytes,1,opt,name=issuer"`

	// When empty, only the audience "kubernetes.io/workload-identity" is accepted.
	// +optional
	// +listType=set
	// +k8s:maxItems=16
	Audiences []string `json:"audiences,omitempty" protobuf:"bytes,2,rep,name=audiences"`

	// Exact "sub" values, or prefixes ending in ":*" or "/*".
	// +required
	// +listType=set
	// +k8s:minItems=1
	// +k8s:maxItems=64
	Subjects []string `json:"subjects" protobuf:"bytes,3,rep,name=subjects"`

	// +required
	ServiceAccountRef FederatedServiceAccountReference `json:"serviceAccountRef" protobuf:"bytes,4,opt,name=serviceAccountRef"`

	// +optional
	// +listType=atomic
	// +k8s:maxItems=16
	ClaimValidationRules []FederationClaimValidationRule `json:"claimValidationRules,omitempty" protobuf:"bytes,5,rep,name=claimValidationRules"`

	// +optional
	ClaimMappings *FederationClaimMappings `json:"claimMappings,omitempty" protobuf:"bytes,6,opt,name=claimMappings"`
}

type FederationIssuer struct {
	// +required
	URL string `json:"url" protobuf:"bytes,1,opt,name=url"`
	// +optional
	DiscoveryURL string `json:"discoveryURL,omitempty" protobuf:"bytes,2,opt,name=discoveryURL"`
	// PEM-encoded CA bundle. When set, only these CAs are trusted for the issuer.
	// +optional
	CertificateAuthority string `json:"certificateAuthority,omitempty" protobuf:"bytes,3,opt,name=certificateAuthority"`
}

type FederatedServiceAccountReference struct {
	// +required
	Name string `json:"name" protobuf:"bytes,1,opt,name=name"`
	// Defaults to the federation's namespace. A different namespace requires the
	// target ServiceAccount to list this federation's namespace in annotation
	// authentication.k8s.io/workload-identity-federation-allowed-namespaces.
	// +optional
	Namespace string `json:"namespace,omitempty" protobuf:"bytes,2,opt,name=namespace"`
}

type FederationClaimValidationRule struct {
	// +optional
	Claim string `json:"claim,omitempty" protobuf:"bytes,1,opt,name=claim"`
	// +optional
	RequiredValue string `json:"requiredValue,omitempty" protobuf:"bytes,2,opt,name=requiredValue"`
	// +optional
	Expression string `json:"expression,omitempty" protobuf:"bytes,3,opt,name=expression"`
	// +optional
	Message string `json:"message,omitempty" protobuf:"bytes,4,opt,name=message"`
}

type FederationClaimMappings struct {
	// Requires the cluster operator to allow group prefixes.
	// +optional
	Groups *FederationPrefixedClaimOrExpression `json:"groups,omitempty" protobuf:"bytes,1,opt,name=groups"`
	// +optional
	// +listType=map
	// +listMapKey=key
	// +k8s:maxItems=16
	Extra []FederationExtraMapping `json:"extra,omitempty" protobuf:"bytes,2,rep,name=extra"`
}

type FederationPrefixedClaimOrExpression struct {
	// +optional
	Claim string `json:"claim,omitempty" protobuf:"bytes,1,opt,name=claim"`
	// +optional
	Prefix *string `json:"prefix,omitempty" protobuf:"bytes,2,opt,name=prefix"`
	// +optional
	Expression string `json:"expression,omitempty" protobuf:"bytes,3,opt,name=expression"`
}

type FederationExtraMapping struct {
	// +required
	Key string `json:"key" protobuf:"bytes,1,opt,name=key"`
	// +required
	ValueExpression string `json:"valueExpression" protobuf:"bytes,2,opt,name=valueExpression"`
}

type WorkloadIdentityFederationStatus struct {
	// +optional
	ObservedGeneration int64 `json:"observedGeneration,omitempty" protobuf:"varint,1,opt,name=observedGeneration"`
	// Known types: IssuerReady, ServiceAccountFound, Ambiguous, MappingValid.
	// +optional
	// +listType=map
	// +listMapKey=type
	Conditions []metav1.Condition `json:"conditions,omitempty" protobuf:"bytes,2,rep,name=conditions"`
	// Up to 20 most recently seen distinct subjects, newest first.
	// +optional
	// +listType=map
	// +listMapKey=subject
	// +k8s:maxItems=20
	RecentSubjects []FederationRecentSubject `json:"recentSubjects,omitempty" protobuf:"bytes,3,rep,name=recentSubjects"`
}

type FederationRecentSubject struct {
	// +required
	Subject string `json:"subject" protobuf:"bytes,1,opt,name=subject"`
	// +required
	LastSeen metav1.Time `json:"lastSeen" protobuf:"bytes,2,opt,name=lastSeen"`
}

// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object
// +k8s:prerelease-lifecycle-gen:introduced=1.39
type WorkloadIdentityFederationList struct {
	metav1.TypeMeta `json:",inline"`
	// +optional
	metav1.ListMeta `json:"metadata,omitempty" protobuf:"bytes,1,opt,name=metadata"`
	Items []WorkloadIdentityFederation `json:"items" protobuf:"bytes,2,rep,name=items"`
}
```

Exported constants (same file):

```go
const (
	DefaultFederationAudience = "kubernetes.io/workload-identity"
	FederationAllowedNamespacesAnnotation = "authentication.k8s.io/workload-identity-federation-allowed-namespaces"
	FederationExtraKey = "authentication.k8s.io/federation"

	FederationConditionIssuerReady         = "IssuerReady"
	FederationConditionServiceAccountFound = "ServiceAccountFound"
	FederationConditionAmbiguous           = "Ambiguous"
	FederationConditionMappingValid        = "MappingValid"
)
```

## REST surface

| Verb | Path | Who (defaults) |
|---|---|---|
| create/update/patch/delete/deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}]` | `admin` |
| get/list/watch | same, plus cluster-wide list/watch `/apis/authentication.k8s.io/v1alpha1/workloadidentityfederations` | `admin`, `edit`, `view` (namespaced) |
| get/update/patch | `.../{name}/status` | kube-apiserver loopback only |

Served only when feature gate `WorkloadIdentityFederation` is enabled **and** `authentication.k8s.io/v1alpha1` is enabled via `--runtime-config`.

## Validation error contract (examples)

| Input | Error |
|---|---|
| `subjects: []` | `spec.subjects: Required value: at least one subject is required; an empty list would accept every subject from the issuer` |
| `subjects: ["*"]` | `spec.subjects[0]: Invalid value: "*": a prefix pattern needs a non-empty prefix ending with ":" or "/" before "*", for example "repo:my-org/my-repo:*"` |
| `subjects: ["repo:a/b*"]` | `spec.subjects[0]: Invalid value: "repo:a/b*": a prefix pattern must end with ":*" or "/*" so it cannot match other names that share the prefix; for example "repo:a/b:*"` |
| `issuer.url: http://...` | `spec.issuer.url: Invalid value: "http://...": URL scheme must be https` |
| issuer is a cluster ServiceAccount issuer | `spec.issuer.url: Forbidden: issuer "https://kubernetes.default.svc" is reserved by the cluster operator and cannot be used in a WorkloadIdentityFederation` |
| cross-namespace without consent | `spec.serviceAccountRef: Forbidden: target ServiceAccount payments/deployer does not allow federations from namespace "ci-system"; an owner of that ServiceAccount must add "ci-system" to annotation authentication.k8s.io/workload-identity-federation-allowed-namespaces` |
| same-namespace without token rights | `spec.serviceAccountRef: Forbidden: user "alice" cannot create serviceaccounts/token for claims-api/deployer; creating this federation would grant access to that ServiceAccount` |
| groups mapping, no allowed prefixes | `spec.claimMappings.groups: Forbidden: group mapping is disabled on this cluster; the cluster operator must set allowedGroupPrefixes in the workload identity federation configuration` |
| groups prefix `system:` / outside allowed | `spec.claimMappings.groups.prefix: Invalid value: "system:": mapped groups must start with one of [oidc:] and must never start with "system:"` |
| extra key `kubernetes.io/foo` | same message as structured authentication configuration for reserved domains |
| namespace at limit | `workloadidentityfederations.authentication.k8s.io "x" is forbidden: namespace "claims-api" already has 50 federations, the maximum allowed; the cluster operator controls this with maxFederationsPerNamespace` |
