The Spec Kit implementation is incomplete. I marked T001 and T003 complete in `tasks.md` and left all changes in the working tree.

I registered the default-off v1.39 Alpha gate and added the internal and external API types, scheme registration, generated conversions and deep copies, and initial validation. The checkout defaults to Kubernetes v1.38, so I updated the feature registration test to check the versioned registry.

`go test ./pkg/features ./pkg/apis/access/... k8s.io/api/access/v1alpha1` passed. The REST and streaming paths, controllers, kubectl commands, and cluster validation remain unfinished.