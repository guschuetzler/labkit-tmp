# Lab kit (temporary)

Runs numbered test jobs on a Windows lab machine with a local model. Needs `uv`, and Ollama installed and running. It downloads the models it needs.

In PowerShell:

```powershell
cd $HOME; curl.exe -sLo kit.zip https://github.com/guschuetzler/labkit-tmp/archive/main.zip; tar -xf kit.zip; cd labkit-tmp-main; uv run run.py 0
```

Job 0 is a two-minute check that loads no model. Do it on the first machine. Then change the number at the end: `uv run run.py` with no number lists the jobs.

Each job writes one zip in that folder, named `is456-results-<machine>-job<N>-<time>.zip`. Send it back, then delete the folder and `kit.zip` from the machine.

No `uv`? Run this, then open a new PowerShell window:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
