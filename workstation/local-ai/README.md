# Local AI Inference & Evaluation

The workstation hosts and evaluates local GGUF language models using llama.cpp and the AMD Vulkan backend. This is an ongoing experiment in inference performance, technical accuracy and conversational behavior—not a trained model or a deployed multi-agent system.

## Hardware and runtime

- Intel Core i5-14600KF, 32 GB DDR5, Radeon RX 7600 (8 GB VRAM).
- Arch Linux; llama.cpp 1.2.0-dev, build 13368 (commit `7b923e60af`); RADV Vulkan.
- CPU affinity and expert offloading are variables in the benchmark, rather than fixed assumptions about GPU utilization.

## Benchmark: December 26, 2026

**473 configurations/run records, 472 successful, seven model files.** Approximately 10 hours 42 minutes elapsed for the full run. Peak generation throughput: **50.83 tokens/s** on Gemma 4 26B A4B QAT; a selected configuration produced 41.80 tokens/s at a synthetic 16,384-token prefilled context.

[Full report and methodology](benchmarks/2026-12-26/README.md) · [All measured results (CSV)](benchmarks/2026-12-26/master-results.csv) · [Sanitized reproducibility archive (ZIP)](benchmarks/2026-12-26/results.zip)

## Preliminary interactive evaluation

The server was tested separately from the synthetic benchmarks. The same models show different trade-offs in actual conversations:

| Model | Observed generation rate (tokens/s) | Qualitative observations |
|---|---:|---|
| Qwen3.6-35B-A3B | 29.21–32.25 after tuning | Engaging philosophical discussion; numerical and multi-topic tracking errors observed |
| Nemotron-3-Nano-30B-A3B | 32.44–33.95 | Warm conversational style; initially accepted a deliberately contradictory benchmark count |
| Gemma-4-26B-A4B-IT-QAT | 33.00–39.97 in logged exchanges | Preferred conversational candidate in this round; flagged a conflicting count without prompting, but made overly broad technical claims that required correction |

These are selected, manually reviewed exchanges, not controlled quality scores. Rates include generated reasoning tokens where present. Prompt lengths, context, reasoning effort and generated answers differ. The remaining models still need equivalent behavioral evaluation.

An early Qwen launch produced 18.08 tokens/s on a 108-token prompt; a later launch produced 32.25 tokens/s after changing the load configuration. The responses differed; this is an observed improvement, not an isolated causal measurement. Nemotron's initial high-context server configuration failed with a Vulkan device-loss error; a subsequent launch worked, but the final configuration was not captured here.

## Next steps

- Develop repeatable tests for numerical consistency, evidence grounding, context retention, distinguishing fact from inference and appropriate pushback.
- Validate selected server settings at realistic context depths, including quality effects of quantized KV caches.
- Evaluate Hindsight for persistent conversational memory and Obsidian for curated knowledge; separate memory provenance from generated claims.
- Prototype an agent/controller and tool interfaces, with independent inference hosting and resource budgets.
- Record versioned behavioral instructions and test results rather than assuming memory guarantees personality consistency.

Personal conversations, private memories and model weights are excluded from the repository.
