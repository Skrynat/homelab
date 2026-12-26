# Local LLM Hardware Benchmark — December 26, 2026

## Results at a glance

- **473** test records across **7** GGUF model files; **472** successful, **1** failed.
- Run start 08:07 UTC, completion 18:49 UTC (approximately 10 h 42 min).
- Arch Linux, Intel i5-14600KF, 32 GB DDR5, Radeon RX 7600 8 GB, llama.cpp Vulkan (build 13368, commit `7b923e60af`).
- Measurements are specific to this machine, model artifacts and runtime version.

## Throughput comparison

All values are generation throughput (tokens/s). The peak is the maximum successful result across all stages, not the expected daily-use speed. The depth values are from the finalist configuration with the greater **16K stability-test** generation rate for each model. The last column is that stability run. Depth is the number of already-prefilled synthetic tokens, not a measured recall score or server context allocation. 31K means 31,744 tokens.

| Model | Tests | Peak TG | 0 | 4K | 8K | 16K | 24K | 31K | Stability TG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma-4-26B-A4B-IT | 69 | 36.28 | 33.05 | 31.36 | 30.91 | 30.12 | 28.83 | 27.03 | 29.61 |
| Gemma-4-26B-A4B-IT-QAT | 69 | 50.83 | 48.76 | 44.89 | 43.61 | 41.80 | 22.61 | 19.04 | 41.48 |
| Gemma-4-31B-IT | 65 | 4.94 | 4.54 | 4.30 | 4.15 | 3.92 | 3.29 | Failed | 3.86 |
| Magistral-Small-1.2-24B | 65 | 7.71 | 7.13 | 7.31 | 6.67 | 4.64 | 4.09 | 3.24 | 4.60 |
| Mistral-Small-3.2-24B | 65 | 7.71 | 7.16 | 7.31 | 6.68 | 5.61 | 4.10 | 3.25 | 5.59 |
| Nemotron-3-Nano-30B-A3B | 69 | 38.46 | 38.34 | 38.25 | 38.03 | 37.62 | 37.29 | 36.98 | 37.62 |
| Qwen3.6-35B-A3B | 71 | 40.22 | 40.03 | 39.09 | 38.52 | 37.29 | 36.07 | 18.80 | 37.13 |

### Interpretation

- Gemma QAT produced the highest measured peak and selected 16K result, but throughput dropped significantly at 24K and beyond. This is a useful daily-use candidate at shorter contexts.
- Nemotron showed the most consistent generation rate across the tested depth range, including 36.98 tokens/s at 31,744 tokens. That does not establish its ability to accurately recall long conversations.
- Qwen's quantized-cache finalist improved high-depth throughput relative to its f16-cache finalist until the final depth. This needs live-server validation and quality checks.
- The dense models were much slower on this hardware. The 31B Gemma run at the maximum tested depth failed; the source archive records a Vulkan device-loss error. Root cause is not established.
- The QAT and regular Gemma files also differ in GGUF quantization variants and selected configurations. The experiment does not isolate the effect of quantization-aware training or measure perplexity/accuracy.

## Method

The Python runner invokes `llama-bench` with a staged search: GPU layers, CPU threads and affinity, expert offloading where applicable, flash attention, batch/microbatch, KV precision and placement, followed by two finalists at six context depths and stability tests. The exact settings and available devices are in [manifest.json](manifest.json); the finalist settings and series are in [candidates.json](candidates.json).

Screening generally uses two repetitions and finalist measurements three. Telemetry samples at one-second intervals. The runner records throughput, timing, memory, reported temperatures and swapout alongside configuration. Sampling can miss short peaks; VRAM/GTT numbers describe sampled system/device activity, not necessarily exclusive model allocations. GPU layers, CPU experts and KV-cache placement differ between model architectures.

The benchmark is a performance experiment. It does not measure factual correctness, model personality, instruction adherence or long-context recall. A separate [interactive evaluation](../../README.md) covers preliminary qualitative findings.

## Reproduce

With a compatible llama.cpp installation, Vulkan backend, Python 3 and local GGUF files, inspect the runner first. Close other GPU-heavy applications, stop any existing model server, and select a pilot before running the full suite. The full run is time-consuming and consumes RAM/VRAM; the supplied script does not install software or use sudo. Re-run on your own hardware before adopting the finalist configurations.

```bash
python3 runner.py --models-dir /path/to/gguf --list
python3 runner.py --models-dir /path/to/gguf --profile pilot --model Qwen
python3 runner.py --models-dir /path/to/gguf --profile full
python3 summarize.py
```

## Evidence and files

| File | Contents |
|---|---|
| [master-results.csv](master-results.csv) | All 473 records, with relative log paths replaced by test IDs; metrics/config values unchanged |
| [manifest.json](manifest.json) | Run metadata, model file names, sizes, GGUF metadata, CPU topology, settings and original archive SHA-256; local paths/file modification timestamps omitted |
| [run-status.json](run-status.json) | Completion status |
| [candidates.json](candidates.json) | Both finalists for each model, settings and all depth measurements |
| [runner.py](runner.py) | Original Python benchmark runner |
| [summarize.py](summarize.py) | Reproduces the throughput table from the CSV |
| [results.zip](results.zip) | Public-safe bundle of the above files, including this report |

The original .tar.zst archive remains private. This public archive includes the complete tabular dataset and reproducibility materials, but excludes raw per-test telemetry time series, standard output/error logs, machine inventory dumps and private filesystem paths. The source archive's SHA-256 permits identifying the original without publishing it. The GGUF model weights are not included.
