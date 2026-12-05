import glob
import json
import os
import platform
import sys

print("=== SiteGuard GPU Smoke Test ===")
print("python_version:", sys.version)
print("platform:", platform.platform())

try:
    import torch
    print("torch_version:", torch.__version__)
    cuda_available = torch.cuda.is_available()
    print("cuda_available:", cuda_available)
    if not cuda_available:
        raise RuntimeError("CUDA is not available; GPU smoke test cannot pass")
    print("gpu_name:", torch.cuda.get_device_name(0))
    props = torch.cuda.get_device_properties(0)
    print("gpu_memory_bytes:", props.total_memory)
    print("gpu_memory_gib:", round(props.total_memory / (1024 ** 3), 2))
    x = torch.tensor([1.0, 2.0, 3.0], device="cuda")
    print("cuda_tensor_device:", x.device)
    print("cuda_tensor_sum:", float(x.sum().item()))
except Exception as exc:
    print("torch_check_error:", repr(exc))
    raise

try:
    import pandas as pd
    candidates = glob.glob("/kaggle/input/**/*.csv", recursive=True)
    print("dataset_csv_candidates:", json.dumps(candidates))
    if not candidates:
        raise FileNotFoundError("No CSV files found below /kaggle/input")
    csv_path = next((p for p in candidates if "osha" in p.lower()), candidates[0])
    df = pd.read_csv(csv_path)
    print("dataset_path:", csv_path)
    print("dataset_rows:", len(df))
    print("dataset_columns_count:", len(df.columns))
    print("dataset_columns:", json.dumps([str(c) for c in df.columns]))
    print("dataset_schema:", json.dumps({str(k): str(v) for k, v in df.dtypes.items()}))
    print("dataset_head_columns:", json.dumps([str(c) for c in df.head(2).columns]))
except Exception as exc:
    print("dataset_check_error:", repr(exc))
    raise

print("SMOKE_TEST_STATUS: PASS")
