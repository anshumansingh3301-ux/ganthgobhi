# Contributing locally

Work in a clean branch or separate checkout. Keep private data, weights, secrets and generated caches outside commits. Use synthetic fixtures and disposable databases. Run python -m pytest tests backend/tests, then npm run unit and npm run build from frontend. From the root run python -m backend.browser_qa with Chrome and FFmpeg available. Set RECMIND_INTEGRATION=1 only for model integration. PostgreSQL integration requires dedicated disposable databases documented in docs/DEPLOYMENT.md. Never point tests at a live account.

For model changes record data provenance, split boundaries, seed, candidates, latency, diversity and uncertainty. Document AI assistance and human review accurately. Check python tools/check_release.py before staging. Contact the owner about contribution rights before redistribution. No license grant is implied.
