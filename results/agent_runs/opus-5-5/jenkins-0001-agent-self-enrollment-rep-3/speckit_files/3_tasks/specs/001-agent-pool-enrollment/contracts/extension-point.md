# Contract: `AgentPoolListener` Extension Point (metrics hooks)

**Requirements**: FR-038 · **Implemented by**: `jenkins.agents.pools.AgentPoolListener` (public API, `@since TODO`)

Core has no metrics library. Like `ComputerListener` and `RunListener`, it gets a listener extension point that metrics plugins (for example the Metrics plugin) implement. Core itself only fires the events.

```java
public abstract class AgentPoolListener implements ExtensionPoint {
    /** A machine enrolled successfully. kind is CREATED, REUSED or MOVED. */
    public void onEnrolled(@NonNull AgentPool pool, @NonNull String agentName,
                           @NonNull EnrollmentKind kind, @NonNull Duration elapsed) {}

    /** An enrollment was refused. reasonCode is one of the error codes in enrollment-api.md. */
    public void onRefused(@CheckForNull AgentPool pool, @NonNull String reasonCode) {}

    /** The admission hook was called. status is -1 if no HTTP status was received. */
    public void onHookCalled(@NonNull AgentPool pool, int status, @NonNull Duration latency, boolean success) {}

    /** The first build started on an enrolled agent. */
    public void onFirstBuild(@NonNull AgentPool pool, @NonNull String agentName, @NonNull Duration sinceEnrollment) {}

    /** A pool agent was removed. reason is RETENTION, MANUAL, BY_TOKEN, POOL_DELETED, NODE_DELETED or RENAMED. */
    public void onAgentRemoved(@NonNull AgentPool pool, @NonNull String agentName, @NonNull String reason) {}

    public static ExtensionList<AgentPoolListener> all() { … }
}
```

## Rules

- Events are fired through `jenkins.util.Listeners.notify(AgentPoolListener.class, true, …)`. An exception thrown by a listener is logged and never changes the outcome of the enrollment.
- Callbacks run on the request or worker thread and must not block. Implementations that do I/O must hand it off.
- `onRefused` gets `pool == null` when the pool in the URL does not exist. No callback ever receives token values or secrets.
- How the spec's metrics map to callbacks:
  - enrollments per minute: count `onEnrolled`
  - refusals by reason: `onRefused(reasonCode)`
  - hook latency: `onHookCalled`
  - agents per pool: `AgentPool.getAgentCount()` / `getOnlineCount()` (gauges)
  - time from enrollment to first build: `onFirstBuild`

The public getters on `AgentPool` that plugins may use (`getName`, `getLabels`, `getCeiling`, `getAgentCount`, `getOnlineCount`) are covered by the same `@since TODO` marker. Every other type in `jenkins.agents.pools` is `@Restricted(NoExternalUse.class)`.
