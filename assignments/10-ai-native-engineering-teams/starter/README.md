# Week 10 — LLM Gateway & Routing

A task-aware LiteLLM gateway with local and hosted models,
bounded fallback, request metrics and reproducible benchmarks.

## Models

- Easy: ollama/qwen3:4b
- Hard: gemini/gemini-3.8-flash
- Fallback: ollama/llama3.1:8b

## Setup

Python 3.12 was used for the recorded experiment.

    python -m venv .venv

Activate the virtual environment for your operating system.

    pip install -r requirements.txt
    ollama pull qwen3:4b
    ollama pull llama3.1:8b

Ensure Ollama is running locally.

Copy `.env.example` to `.env` and configure a Gemini API key
privately. Never commit the populated `.env` file.

Use an eligible free-tier project if avoiding API charges.
Verify provider quotas before running the benchmark.

## Run

    python gateway_app.py

## Automated tests

    python -m unittest test_gateway -v

Tests mock provider calls and consume no API quota.

## Benchmark

    python benchmark.py

The benchmark attempts 20 routed requests and 10 additional
hosted sentiment requests for comparison.

Existing benchmark results are protected against accidental
replacement. Archive them before starting another experiment.

## Offline analysis

    python analyze_results.py

This regenerates the analysis and writeup without API requests.

## Evidence and findings

See [writeup.md](../writeup.md) for methodology, results,
quality assessment, projected savings and limitations.

Raw measurements and derived analysis are stored in `evidence/`.
