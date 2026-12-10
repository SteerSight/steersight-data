# TopBrain 2025

Head and neck CTA and MRA scans with labels for the arteries of the brain,
from the TopBrain 2025 challenge (https://topbrain2025.grand-challenge.org).
The scans are de-identified and publicly released.

**License: non-commercial research only.** Don't copy these data to public
machines or public repositories.

## Contents

| Path | What it is |
|---|---|
| `raw.dvc` | the release as downloaded from Zenodo, unchanged (not uploaded yet) |
| `derived/cases/ct_NNN.dvc` | one prepared case per folder (meshes and volumes the apps read) |

Download just the case you need, for example
`./sdata pull topbrain-2025/derived/cases/ct_008` (`.\sdata` on Windows),
from the repository's root.

## How to cite

Cite the data release and the challenge papers in anything you publish:

- TopBrain Challenge Organizers. *TopBrain Challenge Data Release*. Zenodo,
  2025. doi:10.5281/zenodo.16878417
- Yang K, Shi P, Huang H, et al. medRxiv, 2026.
- Yang K, Musio F, Ma Y, et al. arXiv:2312.17670.

The public website credits the anatomy in its images to this dataset (case 008).
