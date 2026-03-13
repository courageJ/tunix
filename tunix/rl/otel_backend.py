"""OpenTelemetry backend for MetricsLogger."""

import collections
from typing import Any, Dict, Tuple

try:
  from opentelemetry import metrics
except ImportError:
  metrics = None

# Mapping from tunix metric name to (otel_metric_name, instrument_type)
# lookup_key format: "prefix/metric_name" (mode is extracted automatically)
NAME_MAPPING: Dict[str, Tuple[str, str]] = {
    # Rewards
    "rewards/score/mean": ("rl.reward.score", "gauge"),
    "rewards/reward/mean": ("rl.reward.total", "gauge"),
    "rewards/reward_kl_penalty": ("rl.reward.penalty.kl", "gauge"),
    # Advantage
    "advantages/mean": ("rl.advantage.mean", "gauge"),
    "advantages/returns/mean": ("rl.advantage.returns.mean", "gauge"),
    "advantages/old_values/mean": ("rl.advantage.values.mean", "gauge"),
    # Loss
    "pg_clipfrac": ("rl.loss.policy.clip_fraction", "gauge"),
    "loss/entropy": ("rl.loss.policy.entropy", "gauge"),
    "vpred_mean": ("rl.loss.value.prediction_mean", "gauge"),
    "vf_clipfrac": ("rl.loss.value.clip_fraction", "gauge"),
    # Generation
    "generation/completions/mean_length": ("rl.generation.completion_length", "gauge"),
    # Performance/Trace
    "actor_dequeue_time": ("rl.perf.actor_dequeue_time", "gauge"),
}


class OtelBackend:
  """OpenTelemetry backend for logging metrics from `MetricsLogger`."""

  def __init__(self, meter_name: str = "tunix"):
    """Initializes the `OtelBackend`.

    Args:
      meter_name: Name of the OpenTelemetry meter to use.
    """
    if metrics is None:
      raise ImportError(
          "opentelemetry-api is not installed. Please install it to use `OtelBackend`."
      )
    self._meter = metrics.get_meter(meter_name)
    self._instruments = {}

  def log_scalar(self, name: str, value: float, *args, **kwargs):
    """Logs a scalar value to OpenTelemetry.

    This method is designed to be registered as a listener to `jax.monitoring`.
    The `name` string is expected to be in the format: 
    `{metrics_prefix}/{mode}/{metric_name}`.

    Args:
      name: The metric name from `jax.monitoring`.
      value: The scalar metric value.
      *args: Absorbs any extra arguments from listener callback.
      **kwargs: Absorbs any extra keyword arguments.
    """
    parts = name.split("/")
    mode = None

    if len(parts) >= 3:
      prefix = parts[0]
      mode = parts[1]
      metric = "/".join(parts[2:])
      lookup_key = f"{prefix}/{metric}"
    elif len(parts) == 2:
      # Fallback for prefix/metric or name/mode without prefix
      prefix = parts[0]
      if parts[1] in ["train", "eval"]:
         mode = parts[1]
         lookup_key = prefix
         metric = prefix
      else:
         lookup_key = name
         metric = name
    else:
      lookup_key = name
      metric = name

    # 1. Lookup in Map
    if lookup_key in NAME_MAPPING:
      otel_name, inst_type = NAME_MAPPING[lookup_key]
    else:
      # 2. Fallback: hierarchical dot notation
      # Remove mode if it was parsed, but keep the rest
      if len(parts) >= 3:
         # Reconstruct without mode
         clean_name = f"{parts[0]}.{'.'.join(parts[2:])}"
      else:
         clean_name = name.replace("/", ".")
      
      otel_name = f"rl.{clean_name}"
      inst_type = "gauge" # Default fallback is Gauge

    attributes = {}
    if mode:
      attributes["mode"] = str(mode)

    try:
       instrument = self._get_or_create_instrument(otel_name, inst_type)
       if inst_type == "gauge":
         instrument.set(value, attributes)
       elif inst_type == "counter":
         instrument.add(value, attributes)
    except Exception as e:
       # Fail gracefully during metric recording to avoid crashing training
       # logging.warning might be better, but we don't assume absl is loaded here
       # implicitly unless needed.
       pass

  def _get_or_create_instrument(self, name: str, inst_type: str):
    """Retrieves or creates an instrument on demand."""
    if name not in self._instruments:
      if inst_type == "gauge":
        self._instruments[name] = self._meter.create_gauge(name)
      elif inst_type == "counter":
        self._instruments[name] = self._meter.create_counter(name)
    return self._instruments[name]

  def close(self):
    """No-op cleanup."""
    pass
