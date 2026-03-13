# RL Golden Signals and Semantic Conventions (OTel)

This document defines the Reinforcement Learning (RL) Semantic Conventions in OpenTelemetry (OTel) format for `tunix`, incorporating best practices for OTel metrics and resource modeling.

---

## 1. Attributes (Metadata)

Attributes provide context to metrics and spans (e.g., for grouping and filtering in dashboards). In OTel, these should be modeled as **Resource Attributes** or **Span Attributes** rather than separate metric names.

| Attribute Name | Scope | Description |
| :--- | :--- | :--- |
| `rl.system` | Resource | The RL framework or system name (e.g., `tunix`, `nemo-rl`). |
| `rl.system.version` | Resource | Version of the RL system. |
| `rl.run_id` | Resource | Unique identifier for the training run / experiment. |
| `rl.algorithm` | Resource | RL Algorithm used (e.g., `ppo`, `grpo`). |
| `rl.model_name` | Resource | Name of the policy or backbone model. |
| `rl.environment.name` | Resource | Name of the environment or task (e.g., `math-qa`). |
| `mode` | Metric | Execution mode: `train` or `eval`. |

---

## 2. Metric Naming Convention

Hierarchical dot notation:
`rl.[scope].[sub-scope].[metric_name]`

| Scope | Description |
| :--- | :--- |
| `rl.reward` | Metrics related to rewards, scores, and penalties. |
| `rl.generation` | Metrics related to text generation / rollout. |
| `rl.advantage` | Metrics related to operations on returns and values. |
| `rl.loss` | Model update losses (Policy Gradient, Value Function). |
| `rl.train` / `rl.sample` | Counters tracking work done & throughput. |
| `rl.sync` | Weights or gradients synchronization. |

---

## 3. RL Golden Signals & Performance

### 🟢 Quality & Stability

| Metric Name | Type | Unit | Description |
| :--- | :--- | :--- | :--- |
| `rl.reward.score` | Gauge | `1` | Raw score from reward model (before penalties). |
| `rl.reward.total` | Gauge | `1` | Total reward (Score + KL penalty). |
| `rl.reward.penalty.kl` | Gauge | `1` | KL divergence penalty. |
| `rl.advantage.mean` | Gauge | `1` | Mean advantage value across the batch. |
| `rl.loss.policy.clip_fraction`| Gauge | `1` | Fraction of clipped policy updates (PPO). |
| `rl.loss.policy.entropy` | Gauge | `1` | Policy entropy (exploration measure). |
| `rl.loss.value.prediction_mean`| Gauge | `1` | Mean value prediction. |

### 🟢 Batch Sizes & Sync Counters

| Metric Name | Type | Unit | Description |
| :--- | :--- | :--- | :--- |
| `rl.sample.batch_size` | Gauge | `items` | Batch size during rollouts. |
| `rl.train.batch_size` | Gauge | `items` | Batch size during optimization / weight update. |
| `rl.sync.bytes` | Counter | `By` | Bandwidth utilized for model/grad sync. |
| `rl.train.mfu` | Gauge | `1` | Model Flops Utilization (Compute efficiency). |

---

## 4. Latency and Throughput (Counters)

### 🕒 Latency (Histograms)

Latency is best instrumented using Spans that automatically generate Duration metrics, or explicitly reported as Histograms to provide percentiles (p99, p90).

| Metric Name | Type | Unit | Description |
| :--- | :--- | :--- | :--- |
| `rl.loop.duration` | Histogram | `s` | Duration of the entire iteration loop. |
| `rl.sample.duration` | Histogram | `s` | Duration of sample collection / rollout. |
| `rl.reward.duration` | Histogram | `s` | Duration of reward computation. |
| `rl.train.duration` | Histogram | `s` | Duration of optimization / training step. |
| `rl.sync.duration` | Histogram | `s` | Duration of gradient/weights synchronization. |

### 📈 Throughput (Cumulative Counters)

At the application layer, OTel best practices dictate using **Cumulative Counters** rather than Instantaneous Rates (Gauges). **Rates are calculated at query time** by the metrics backend (e.g., Prometheus `rate()`).

| Metric Name | Type | Unit | Description |
| :--- | :--- | :--- | :--- |
| `rl.sample.samples.count` | Counter | `samples`| Total samples collected. |
| `rl.sample.episodes.count` | Counter | `episodes`| Total episodes completed. |
| `rl.train.steps.count` | Counter | `steps` | Total optimization steps taken. |
| `rl.train.tokens.count` | Counter | `tokens` | Total tokens processed. |

> [!TIP]
> **Why not Rates directly?**
> Rates like `rl.tokens.rate` as Gauges suffer from averaging artifacts and require heavy client-side computation. Submitting absolute counts enables precise downsampling and rate-calculations over arbitrary windows in your dashboard.
