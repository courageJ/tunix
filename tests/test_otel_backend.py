import sys
import os

# Add tunix root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

from tunix.rl.otel_backend import OtelBackend

def test_otel_backend():
  print("Initializing InMemoryMetricReader...")
  reader = InMemoryMetricReader()
  provider = MeterProvider(metric_readers=[reader])
  metrics.set_meter_provider(provider)

  print("Creating OtelBackend...")
  backend = OtelBackend()

  # 1. Test mapped metric with mode
  print("Logging mapped metric with mode...")
  backend.log_scalar("advantages/train/mean", 42.0)
  
  # 2. Test mapped metric with another mode
  print("Logging mapped metric with eval mode...")
  backend.log_scalar("rewards/eval/score/mean", 10.0)

  # 3. Test unmapped metric (fallback dot notation)
  print("Logging unmapped metric for fallback...")
  backend.log_scalar("custom_prefix/train/my_metric", 5.5)

  # Flush/Read metrics
  metrics_data = reader.get_metrics_data()
  
  print("\n--- Verification Results ---")
  found_metrics = {}
  for resource_metric in metrics_data.resource_metrics:
    for scope_metric in resource_metric.scope_metrics:
      for metric in scope_metric.metrics:
        print(f"Metric: {metric.name}")
        for point in metric.data.data_points:
             # For Gauge, value is in point.value?
             # Wait, in OTel Python, Gauge value is point.value or point.value?
             # Let's just print the point attributes to be safe.
             val = getattr(point, "value", None)
             if val is None and hasattr(point, "data"):
                 val = point.data # For older versions?
             print(f"  Value: {val}, Attributes: {point.attributes}")
             found_metrics[metric.name] = (val, point.attributes)

  print("\n--- Running Assertions ---")
  if "rl.advantage.mean" not in found_metrics:
     raise AssertionError("Metric `rl.advantage.mean` not found in collected list.")
  if found_metrics["rl.advantage.mean"][1].get("mode") != "train":
     raise AssertionError(f"Expected mode 'train', got {found_metrics['rl.advantage.mean'][1].get('mode')}")

  if "rl.reward.score" not in found_metrics:
     raise AssertionError("Metric `rl.reward.score` not found in collected list.")
  if found_metrics["rl.reward.score"][1].get("mode") != "eval":
     raise AssertionError(f"Expected mode 'eval', got {found_metrics['rl.reward.score'][1].get('mode')}")

  if "rl.custom_prefix.my_metric" not in found_metrics:
     raise AssertionError("Metric `rl.custom_prefix.my_metric` not found in collected list.")
  if found_metrics["rl.custom_prefix.my_metric"][1].get("mode") != "train":
     raise AssertionError(f"Expected mode 'train', got {found_metrics['rl.custom_prefix.my_metric'][1].get('mode')}")

  print("\n✅ All assertions passed!")

if __name__ == "__main__":
  try:
    test_otel_backend()
  except AssertionError as e:
    print(f"\n❌ Assertion Failed: {e}")
    sys.exit(1)
  except Exception as e:
    print(f"\n❌ Test Crashed: {e}")
    sys.exit(1)
