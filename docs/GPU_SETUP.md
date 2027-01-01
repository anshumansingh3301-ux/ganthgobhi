# Local GPU and model setup

Windows 11 x64, CPython 3.11.9, NVIDIA RTX 4050 Laptop GPU (6 GB), driver 610.74. The project uses the official PyTorch CUDA 12.8 Windows wheel. No driver or system CUDA Toolkit change is needed for this tested installation. Keep the project's existing virtual environment when available.

## Fresh Windows copy

Run from GanthGobhi in PowerShell. A fresh environment needs several GB for the CUDA wheel and its extracted runtime. The two model weight files together need about 562 MB in decimal units. Internet access is required for the first download. No API token is needed.

~~~powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install torch==2.10.0+cu128 --index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://pypi.org/simple
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py -m src.recommendation.model_files
& $py -m src.recommendation.embeddings en
& $py -m src.recommendation.embeddings multi
& $py main.py
~~~

For a CPU-only environment use torch==2.10.0+cpu and the CPU index https://download.pytorch.org/whl/cpu in place of the CUDA installation command. The requirements file accepts either local build of torch 2.10.0. The existing Phase 4 device JSON files are measurements from the original host. A full fresh encode refreshes them. Option 28 reports the current device separately.

## Model assets

The downloader uses fixed revisions of [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2). Both model cards specify Apache 2.0. Only tokenizer/configuration files and SHA-256 checked Safetensors weights are downloaded. Downloads go to .semantic_cache. Local-only loading uses trust_remote_code=False. No Hugging Face login, remote model code, pickle weights or external inference service is required.

The multilingual model uses its fast tokenizer JSON. All four vector matrices are derived locally. Cache hits require matching text hashes, encoder revision and package metadata. Re-run the two embedding commands after metadata changes. CPU and CUDA tensor products are checked separately. A batch starts at 16 and halves on CUDA out-of-memory. At batch one it retries on CPU. If CUDA is unavailable, CPU is selected directly.

## Diagnostics

~~~powershell
nvidia-smi
& $py -c "import torch; print(torch.__version__,torch.version.cuda,torch.cuda.is_available()); print(torch.cuda.get_device_name() if torch.cuda.is_available() else 'CPU')"
~~~

The timing scripts warm up, synchronize CUDA around 128-row inference and use four CPU threads. Peak CUDA allocation excludes driver and CUDA context overhead. Process working set includes the Python runtime and loaded model. Wall-clock results vary with background load, power policy and thermals.

Official references include the [PyTorch Windows wheel table](https://pytorch.org/get-started/previous-versions/) and [Sentence Transformers installation guide](https://www.sbert.net/docs/installation.html).
