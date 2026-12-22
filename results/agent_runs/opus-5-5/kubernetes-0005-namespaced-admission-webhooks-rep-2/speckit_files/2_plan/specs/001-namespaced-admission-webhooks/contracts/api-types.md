# Contract: `admissionregistration.k8s.io/v1alpha1` API additions

Field rules are in [data-model.md](../data-model.md). This file fixes the Go shape (external types, `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`), the REST surface, and canonical manifests. Protobuf tags are assigned when the types are written. Generated code comes from `make update`.

## Go types (external, abridged)

```go
// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.39
// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object
type NamespacedValidatingWebhookConfiguration struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	// +listType=map
	// +listMapKey=name
	Webhooks []NamespacedValidatingWebhook       `json:"webhooks,omitempty"`
	Status   NamespacedWebhookConfigurationStatus `json:"status,omitempty"`
}

// NamespacedMutatingWebhookConfiguration: identical, with []NamespacedMutatingWebhook.

type NamespacedValidatingWebhook struct {
	Name                    string                          `json:"name"`
	ClientConfig            NamespacedWebhookClientConfig   `json:"clientConfig"`
	Rules                   []v1.RuleWithOperations         `json:"rules,omitempty"`
	Scope                   *NamespacedWebhookScope         `json:"scope,omitempty"` // Namespace | Team
	FailurePolicy           *v1.FailurePolicyType           `json:"failurePolicy,omitempty"`
	MatchPolicy             *v1.MatchPolicyType             `json:"matchPolicy,omitempty"`
	ObjectSelector          *metav1.LabelSelector           `json:"objectSelector,omitempty"`
	SideEffects             *v1.SideEffectClass             `json:"sideEffects"`
	TimeoutSeconds          *int32                          `json:"timeoutSeconds,omitempty"`
	AdmissionReviewVersions []string                        `json:"admissionReviewVersions"`
	// +listType=map
	// +listMapKey=name
	MatchConditions         []v1.MatchCondition             `json:"matchConditions,omitempty"`
}

type NamespacedMutatingWebhook struct {
	// all NamespacedValidatingWebhook fields, plus:
	ReinvocationPolicy *v1.ReinvocationPolicyType `json:"reinvocationPolicy,omitempty"`
}

type NamespacedWebhookClientConfig struct {
	URL        *string                     `json:"url,omitempty"`
	Service    *NamespacedServiceReference `json:"service,omitempty"`
	CABundle   []byte                      `json:"caBundle,omitempty"`
	Credential *CredentialReference        `json:"credential,omitempty"`
}

type NamespacedServiceReference struct {
	Namespace string  `json:"namespace,omitempty"`
	Name      string  `json:"name"`
	Path      *string `json:"path,omitempty"`
	Port      *int32  `json:"port,omitempty"`
}

type CredentialReference struct {
	Namespace string `json:"namespace,omitempty"`
	Name      string `json:"name"`
	Key       string `json:"key"`
}

type NamespacedWebhookConfigurationStatus struct {
	ObservedGeneration int64        `json:"observedGeneration,omitempty"`
	CoveredNamespaces  int32        `json:"coveredNamespaces"`
	LastCallTime       *metav1.Time `json:"lastCallTime,omitempty"`
	LastError          string       `json:"lastError,omitempty"`
	// +listType=map
	// +listMapKey=type
	Conditions []metav1.Condition `json:"conditions,omitempty"`
}

// +genclient
// +genclient:nonNamespaced=false
// +genclient:onlyVerbs=create
type NamespacedWebhookCoverageReview struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec              NamespacedWebhookCoverageReviewSpec   `json:"spec"`
	Status            NamespacedWebhookCoverageReviewStatus `json:"status,omitempty"`
}

type NamespacedWebhookCoverageReviewStatus struct {
	Team           string                  `json:"team,omitempty"`
	Excluded       bool                    `json:"excluded,omitempty"`
	// +listType=atomic
	Configurations []CoveringConfiguration `json:"configurations,omitempty"`
}
```

## REST surface

| Resource | Scope | Short name | Verbs | Subresources |
|---|---|---|---|---|
| `namespacedvalidatingwebhookconfigurations` | Namespaced | `nvwc` | get, list, watch, create, update, patch, delete, deletecollection | `status` (get, update, patch) |
| `namespacedmutatingwebhookconfigurations` | Namespaced | `nmwc` | same | `status` |
| `namespacedwebhookcoveragereviews` | Namespaced | — | create | — |

Categories: `api-extensions`, the same category as the cluster-level webhook kinds.

## Canonical manifests

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: pci-guard
  namespace: payments-prod
webhooks:   # top-level, no spec wrapper, same as the cluster-level kinds
- name: images.payments.quillon.example
  scope: Namespace
  clientConfig:
    service: {name: opa, path: /v1/admit, port: 8443}   # namespace defaults to payments-prod
    caBundle: <PEM base64>
  rules:
  - {apiGroups: [""], apiVersions: [v1], resources: [pods], operations: [CREATE, UPDATE]}
  - {apiGroups: [apps], apiVersions: [v1], resources: [deployments], operations: [CREATE, UPDATE]}
  failurePolicy: Fail
  sideEffects: None
  timeoutSeconds: 5
  admissionReviewVersions: [v1]
```

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedMutatingWebhookConfiguration
metadata:
  name: vendor-defaults
  namespace: claims-prod
  annotations:
    admission.k8s.io/paused-until: "2026-12-12T03:30:00Z"   # optional pause
webhooks:
- name: defaults.claims.halvard.example
  scope: Team
  reinvocationPolicy: IfNeeded
  clientConfig:
    url: https://policy.vendor.example/v1/admit
    credential: {namespace: platform-policy, name: vendor-token, key: token}
  rules:
  - {apiGroups: [""], apiVersions: [v1], resources: [pods, namespaces], operations: [CREATE, UPDATE]}
  sideEffects: None
  admissionReviewVersions: [v1]
```

## Admission-time rejections (exact message shapes)

| Condition | HTTP | Message |
|---|---|---|
| > N configs in namespace | 403 Forbidden | `namespace "<ns>" already has <N> namespaced webhook configurations (limit <N>)` |
| > 10 webhooks | 422 | `webhooks: Too many: <n>: must have at most 10 items` |
| `scope: Team` in unlabelled ns | 403 | `scope Team requires namespace "<ns>" to have the "<team-label>" label` |
| Service in disallowed ns | 403 | `webhooks[<i>].clientConfig.service.namespace: namespace "<x>" is not in team "<t>" of namespace "<ns>"` (or `... is excluded`) |
| Credential in disallowed ns | 403 | `webhooks[<i>].clientConfig.credential.namespace: namespace "<x>" is neither "<ns>" nor a shared-credential namespace` |
| Shared Secret not opted in | 403 | `secret "<x>/<name>" is not shared: set annotation admission.k8s.io/namespaced-webhook-shared=true` |
| Host not allowed for shared Secret | 403 | `host "<h>" is not allowed for credential "<x>/<name>"; allowed hosts: <list>` |
| Pause out of range | 422 | `metadata.annotations[admission.k8s.io/paused-until]: Invalid value: "<v>": must be an RFC 3339 time between <t1> and <t2>` |
| Team label change unauthorized | 403 | `setting label "<key>"="<v>" on namespace "<ns>" requires "assign" on namespaceteams.admissionregistration.k8s.io "<v>"` |
