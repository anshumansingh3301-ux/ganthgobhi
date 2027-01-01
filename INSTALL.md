# Windows installation • v1.0.0-rc.4

## Existing project

Use the current installation in place. No folder rename, database reset or change to environment variables is required. The previous Windows shortcuts remain supported.

Double-click START_GANTHGOBHI.bat. Default [home](http://127.0.0.1:5173) and [Creator Studio](http://127.0.0.1:5173/creator). If a port is busy, read the printed address. STOP_GANTHGOBHI.bat requests shutdown from these two managed instances only. Stop before switching modes or upgrading. Back up first. Do not replace your private database with sample data.

For the [playable feed](http://127.0.0.1:5173/home?feed=playable) use normal mode with your own registered local account. Choose interests, import authorized videos and select Personalized Playable Feed on Home. The first ranking indexes your library. The standalone showcase blocks private imports.

## Fresh ZIP

1. Unzip the entire folder to a short writable path. Open PowerShell there. Use Python 3.11 x64 with the Windows py launcher, Node 24+ with npm, FFmpeg and FFprobe on PATH. Chrome is needed for automated browser checks. Check with py -3.11 -V, node -v, npm.cmd -v, ffmpeg -version and ffprobe -version.
2. Run the following once in the extracted directory. The script refuses to modify an existing virtual environment. It installs Python packages inside this project and uses npm ci in frontend. Use a fresh extraction for a failed partial install.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\INSTALL.ps1
.\START_GANTHGOBHI.bat
```

3. Choose Explore Demo. The full app uses a temporary account. Go to Creator Studio and choose Load four demo channels. Reset demo removes the trial. Use a registered account only in the private full installation for your own files.
4. The smaller Demo ZIP has a LITE marker. The same installer omits neural packages. The launcher selects an isolated database, disables account creation and privileged endpoints and seeds four sample profiles per trial. Text similarity uses character hashing. It cannot reproduce neural benchmarks.
5. On the full installation you can also run .\START_GANTHGOBHI.bat -Showcase after stopping the normal app. This is local-only. Separate folders avoid mode confusion. Stop one before opening the other.

## Downloads and recovery

Full setup uses PyPI, the official CPU wheel index, npm and two pinned Sentence Transformers repositories. The English weights are 90,868,376 bytes and multilingual weights are 470,641,600 bytes, plus tokenizers and configs. SHA-256 is checked against src/recommendation/model_files.py. Never copy a stranger's Python environment or serialized model. Re-run .\.venv\Scripts\python.exe -m src.recommendation.model_files after a network interruption. If the checksum fails, quarantine only the indicated cache file before retry. First full ranking and multilingual requests also create catalogue vectors. Warm the app locally before a presentation. Allow several minutes for CPU encoding.

For an optional compatible NVIDIA installation, use a new full extraction and append -GPU to the PowerShell installer command. This selects cu128. Check driver compatibility against [PyTorch](https://pytorch.org/get-started/previous-versions/). The existing Windows CUDA installation was exercised. A new CUDA wheel installation is a separate verification target. No GPU is needed for the CPU build.

Planning allowance for full local work is four CPU cores, 8–16 GB RAM and 10 GB of free disk. These are estimates. Browser tabs, uploads, concurrent requests and build caches raise requirements. For a small demo start with two to four CPU cores, 4–8 GB RAM and an empty demo store. Confirm on the host before sharing.

If startup fails, read the console error, run .\.venv\Scripts\python.exe -m pip check and npm.cmd ls --depth=0 inside frontend. Use npm.cmd ci in a fresh checkout if dependencies are incomplete. Keep .local private. See docs/BACKUPS.md for storage safeguards.
