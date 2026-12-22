# Phase 0 Research

## Job configuration and integration

- **Decision** — Store hook definitions as a core JobProperty, use Secret for credentials, and use a TransientActionFactory<Job> for job navigation. Use the existing XML configuration path, data binding and shared validation. Expose controller defaults through GlobalConfiguration and build CLI commands on CLICommand and args4j.
- **Rationale** — Job.java and AbstractItem.java support shared job configuration, BuildCommand provides CLI conventions, and ProxyConfigurationManager exemplifies controller configuration. Declarative tooling can configure the same persisted property through its supported descriptor or XML facilities. Verify plugin tooling in compatibility fixtures.
- **Alternatives considered** — SCM Trigger subclasses cover fewer job types. A controller-only registry complicates configuration export and job lifecycle. The lookup index can instead be rebuilt from persisted job properties.

## HTTP, matching and overrides

- **Decision** — Use an UnprotectedRootAction with a narrowly scoped CrumbExclusion, bounded raw reads, JCA authentication, bundled JSON types and a small compiled path grammar. Use the signature and query encoding defined in the contract. Apply provider event/ref sources from the spec literally, including when an event has no ref at the prescribed path.
- **Rationale** — ReportingAction demonstrates Stapler ingress and bounded input. Provider signatures authenticate bytes as received. Binding the exact query, body digest and hook-specific delivery context avoids disagreement between signing and parsing. A restricted path walker covers the requested subset.
- **Alternatives considered** — API-token login would couple delivery to Jenkins accounts. General JSONPath adds a runtime dependency and syntax beyond the requirement. Signing parsed query maps creates ambiguity around repeated keys and encoding.
- **References** — [GitHub delivery headers](https://docs.github.com/en/webhooks/webhook-events-and-payloads), [GitLab webhook events](https://docs.gitlab.com/user/project/integrations/webhook_events/), [Bitbucket Cloud webhook security](https://support.atlassian.com/bitbucket-cloud/docs/manage-webhooks/).

## Durability and build identity

- **Decision** — Use a bounded Jenkins-home journal with atomic admission and stable per-target keys. Couple handoff to a queue gate and durable receipt as described in the plan. Re-resolve the owner using Jenkins User impersonation and enforce owner execution through the queue authentication path.
- **Rationale** — Queue.save uses the queue lock for XML persistence and the automatic saver is deferred. QueueListener, RunListener and Run.getQueueId provide lifecycle signals but do not by themselves close the crash window. The queue gate permits durable webhook writes off the queue lock. ParameterizedJobMixIn supplies normal quiet-period behavior but needs explicitly merged defaults when custom ParametersAction is present.
- **Alternatives considered** — A memory-only executor loses acknowledged work. Immediate Queue.save can extend lock duration. Rescheduling every unconfirmed item can execute duplicates. Controller identity would bypass owner restrictions.

## Callbacks and metrics

- **Decision** — Use Jenkins proxy-aware HTTP builders with automatic redirects disabled, explicit per-hop approval, bounded streaming, and durable callback retry state. Expose bounded rolling counters, histograms and gauges through an administrator-only controller JSON view.
- **Rationale** — ProxyConfiguration already selects the Jenkins proxy. An explicit redirect loop can apply destination policy before each send. Core has no general metrics registry for this feature. Controller-local metrics avoid labels derived from untrusted requests.
- **Alternatives considered** — Automatic redirects cannot enforce per-hop policy. IP-only allowlisting cannot express approved internal HTTPS services and paths. Periodic usage reporting does not provide operational rates and latency.
