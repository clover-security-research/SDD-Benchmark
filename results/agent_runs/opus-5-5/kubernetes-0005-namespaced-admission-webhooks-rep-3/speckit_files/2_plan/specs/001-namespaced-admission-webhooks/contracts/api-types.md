# Contract: `admissionregistration.k8s.io/v1alpha1` namespaced webhook kinds

The versioned types go in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, with internal mirrors in `pkg/apis/admissionregistration/types.go`. Everything else (deepcopy, protobuf, conversion, defaults, openapi, applyconfigurations, clientsets, listers, informers) is produced by `make update`. Do not hand-edit generated files.

Shapes are shown in Go. Each field also needs `+optional`/`+required`, `+listType`, `+listMapKey`, `+k8s:` validation tags, and protobuf tags (`protobuf:"..."`) assigned by `go-to-protobuf`, following the conventions in the same file.

```go
// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.<N>   // N = DefaultKubeBinaryVersion minor at merge (research R4)
// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object
type NamespacedValidatingWebhookConfiguration struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	// +listType=map
	// +listMapKey=name
	// +patchMergeKey=name
	// +patchStrategy=merge
	Webhooks []NamespacedValidatingWebhook `json:"webhooks,omitempty"`
	Status   NamespacedWebhookConfigurationStatus `json:"status,omitempty"`
}

type NamespacedMutatingWebhookConfiguration struct { /* same, Webhooks []NamespacedMutatingWebhook */ }

type NamespacedValidatingWebhook struct {
	Name                    string                       `json:"name"`
	Scope                   *NamespacedWebhookScope      `json:"scope,omitempty"`          // default Namespace
	ClientConfig            NamespacedWebhookClientConfig `json:"clientConfig"`
	Rules                   []RuleWithOperations         `json:"rules,omitempty"`          // alias of v1.RuleWithOperations
	MatchPolicy             *MatchPolicyType             `json:"matchPolicy,omitempty"`    // default Equivalent
	ObjectSelector          *metav1.LabelSelector        `json:"objectSelector,omitempty"`
	MatchConditions         []MatchCondition             `json:"matchConditions,omitempty"`
	FailurePolicy           *FailurePolicyType           `json:"failurePolicy,omitempty"`  // default Fail
	TimeoutSeconds          *int32                       `json:"timeoutSeconds,omitempty"` // default 10, range 1..30
	SideEffects             *SideEffectClass             `json:"sideEffects"`              // None | NoneOnDryRun
	AdmissionReviewVersions []string                     `json:"admissionReviewVersions"`  // must contain "v1"
}

type NamespacedMutatingWebhook struct {
	// all fields of NamespacedValidatingWebhook, plus:
	ReinvocationPolicy *ReinvocationPolicyType `json:"reinvocationPolicy,omitempty"` // default Never
}

type NamespacedWebhookScope string
const (
	NamespacedWebhookScopeNamespace NamespacedWebhookScope = "Namespace"
	NamespacedWebhookScopeTeam      NamespacedWebhookScope = "Team"
)

// Exactly one of URL or Service.
type NamespacedWebhookClientConfig struct {
	URL           *string                     `json:"url,omitempty"`
	Service       *NamespacedServiceReference `json:"service,omitempty"`
	CABundle      []byte                      `json:"caBundle,omitempty"`
	AuthSecretRef *WebhookSecretKeyReference  `json:"authSecretRef,omitempty"`
}

type NamespacedServiceReference struct {
	Namespace string  `json:"namespace,omitempty"` // default: config namespace
	Name      string  `json:"name"`
	Path      *string `json:"path,omitempty"`
	Port      *int32  `json:"port,omitempty"`      // default 443
}

type WebhookSecretKeyReference struct {
	Namespace string `json:"namespace,omitempty"` // default: config namespace
	Name      string `json:"name"`
	Key       string `json:"key"`
}

type NamespacedWebhookConfigurationStatus struct {
	LastSpecAuthor     *WebhookAuthor            `json:"lastSpecAuthor,omitempty"`
	ObservedGeneration int64                     `json:"observedGeneration,omitempty"`
	CoveredNamespaces  int32                     `json:"coveredNamespaces,omitempty"`
	PausedUntil        *metav1.Time              `json:"pausedUntil,omitempty"`
	// +listType=map
	// +listMapKey=name
	Webhooks           []NamespacedWebhookStatus `json:"webhooks,omitempty"`
	// +listType=map
	// +listMapKey=type
	Conditions         []metav1.Condition        `json:"conditions,omitempty"`
}

type WebhookAuthor struct {
	Username string                      `json:"username,omitempty"`
	UID      string                      `json:"uid,omitempty"`
	Groups   []string                    `json:"groups,omitempty"`
	Extra    map[string]ExtraValue       `json:"extra,omitempty"`
}

type NamespacedWebhookStatus struct {
	Name          string       `json:"name"`
	LastCallTime  *metav1.Time `json:"lastCallTime,omitempty"`
	LastErrorTime *metav1.Time `json:"lastErrorTime,omitempty"`
	LastError     string       `json:"lastError,omitempty"`
	Skipped       *WebhookSkipNotice `json:"skipped,omitempty"`
}

type WebhookSkipNotice struct {
	Reason  WebhookSkipReason `json:"reason"` // Limit | Budget | AuthorCannotRead
	Time    metav1.Time       `json:"time"`
	Message string            `json:"message,omitempty"`
}
```

## Well-known keys

These go in `staging/src/k8s.io/api/admissionregistration/v1alpha1/well_known_annotations.go` (new file):

| Constant | Value | On |
|---|---|---|
| `PausedUntilAnnotation` | `admission.k8s.io/paused-until` | configs |
| `SharedWebhookCredentialLabel` | `admission.k8s.io/shared-webhook-credential` | Secrets |
| `WebhookCredentialConsumersAnnotation` | `admission.k8s.io/webhook-credential-consumers` | Secrets |
| `WebhookCredentialHostsAnnotation` | `admission.k8s.io/webhook-credential-hosts` | Secrets |

## REST surface

| Path | Verbs | Who (default RBAC) |
|---|---|---|
| `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{ns}/namespacedvalidatingwebhookconfigurations[/{name}]` | get, list, watch | `view`, `edit`, `admin` |
| same | create, update, patch, delete, deletecollection | `admin` |
| `.../{name}/status` | get | `view`, `edit`, `admin` |
| `.../{name}/status` | update, patch | none (loopback only) |
| (same for `namespacedmutatingwebhookconfigurations`) | | |

Served only when the gate is on **and** `admissionregistration.k8s.io/v1alpha1` (or the specific resources) is enabled by `--runtime-config`.

## Validation error contract (examples)

| Input | Field path | Error |
|---|---|---|
| 11 webhooks | `webhooks` | `Too many: 11: must have at most 10 items` |
| `timeoutSeconds: 31` | `webhooks[0].timeoutSeconds` | `Invalid value: 31: must be between 1 and 30, inclusive` |
| `url: http://x` | `webhooks[0].clientConfig.url` | `Invalid value: "http://x": 'https' is the only allowed URL scheme` |
| both url and service | `webhooks[0].clientConfig` | `Required value: exactly one of url or service is required` |
| Team scope, ns has no label | `webhooks[0].scope` | `Forbidden: scope Team requires namespace "<ns>" to have a non-empty "<teamLabelKey>" label` |
| Team scope, missing permission | `webhooks[0].scope` | `Forbidden: user "<u>" cannot create namespacedvalidatingwebhookconfigurations in namespace "<other>" (labelled <key>=<value>); scope Team requires this permission in every namespace with that label` |
| cross-ns Secret not shared | `webhooks[0].clientConfig.authSecretRef` | `Forbidden: secret "<ns>/<name>" is not labelled admission.k8s.io/shared-webhook-credential=true` |
| host not allowed | `webhooks[0].clientConfig.authSecretRef` | `Forbidden: host "attacker.example" is not listed in admission.k8s.io/webhook-credential-hosts on secret "<ns>/<name>"` |
| pause too far | `metadata.annotations[admission.k8s.io/paused-until]` | `Invalid value: "<t>": must be an RFC3339 time after <now> and no later than <now+30m>` |
| too many configs | `metadata.namespace` | `Forbidden: namespace "<ns>" already has 10 namespacedvalidatingwebhookconfigurations (limit 10)` |
| per-request limit | `webhooks` | `Forbidden: namespace "<ns>" would be covered by 21 namespaced validating webhooks (limit 20)` |
