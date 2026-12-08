# Local Windows instructions to publish the complete QKAAD reproducibility package

The prepared `QKAAD_GitHub_Publication_Ready.zip` contains a `QKAAD/` folder with reviewed source code, 3 frozen archives, tables, figures, `docs/PROVENANCE.json` and a standard-library verification program.

From PowerShell:

```powershell
$sourceZip = "E:\PHD\CYBERSECURITY\REVISED\QKAAD_GitHub_Publication_Ready.zip"
$work = "E:\PHD\CYBERSECURITY\REVISED\qkaad_github_upload"
Expand-Archive -LiteralPath $sourceZip -DestinationPath $work -Force

git clone https://github.com/WeyoriJoshua/QKAAD.git "$work\repo"
cd "$work\repo"
git fetch origin
git switch reviewer2-reproducibility-2026-12

# Preserve the repo's existing notebooks and reference implementation.
Copy-Item -Path "$work\QKAAD\*" -Destination "." -Recurse -Force
Copy-Item -LiteralPath "$work\QKAAD\.gitignore" -Destination ".\.gitignore" -Force

python scripts/verify_release.py
git status --short
# Inspect changes; confirm no sensitive information.
git add README.md CITATION.cff .gitignore requirements.txt requirements-revision.txt docs scripts experiments results analysis artifacts
git commit -m "Release audited Reviewer 2 experiments and corrected Phase 3/4 results"
git push origin reviewer2-reproducibility-2026-12
```

**IMPORTANT:** The ZIP is generated within this ChatGPT conversation; download it first and change `$sourceZip` to its actual saved location. The three nested frozen results archives together occupy about 17 MB. GitHub web upload is an alternative, but the local Git workflow is more reliable. This script cannot log you into GitHub automatically; use your normal Git credential manager.

The existing top-level `qkaad_reference.py` and `notebooks/` remain. Do not upload the manuscript, private correspondence, unpublished patient records, credentials or the superseded, invalid Phase 4 outputs.
