# SteerSight data

The shared, versioned data for **SteerSight**: world-model-guided robotics for
stroke thrombectomy, a collaboration among three University of Minnesota
research groups (Dan Keefe's, Karthik's and Tim's). SurgicalTwin and the
project's other code read their patient cases, phantoms and atlases from
here.

This repository holds **no data itself**. It holds small pointer files
(`*.dvc`) that record exactly which version of each folder belongs to each
commit. The data are stored in an S3 bucket on MSI's second-tier storage,
and [DVC](https://dvc.org) (Data Version Control) moves them between the
bucket and your computer. You download only the folders you need.

```mermaid
flowchart LR
    GH["<b>GitHub</b><br/>steersight/steersight-data<br/>pointer files, READMEs, sdata<br/>public, holds no data"]
    ME["<b>Your computer</b><br/>vis/data/steersight-data<br/>a clone, plus the datasets you pulled"]
    MSI["<b>MSI Tier 2</b><br/>s3://steersight-data<br/>the data files, 120 TB quota<br/>open to the dfk MSI group"]
    GH <-- "git pull / git push" --> ME
    ME <-- "./sdata pull / ./sdata add" --> MSI
```

One helper, `sdata`, handles setup, downloads and uploads. Every git commit
is a complete snapshot of the data, so any past version can be restored.

## Quick start

If you're already in the MSI group and have your S3 keys (see
[Setup](#setup-once) if not):

```bash
cd /vis/data                       # your vis folder's data folder
git clone https://github.com/steersight/steersight-data.git
cd steersight-data
./sdata setup                      # once: installs DVC, saves your keys, tests access
./sdata ls                         # what's here, and what you've downloaded
./sdata pull topbrain-2025/derived/cases/ct_008
```

On Windows, write `.\sdata` for `./sdata` throughout.

## Rules

- **No patient records, ever.** Only de-identified research data (such as the
  public TopBrain and TopCoW challenge datasets) and phantom data go here.
  Data with protected health information (PHI) must not be stored on MSI's
  second-tier storage or in Google Drive; ask Prof. Dan Keefe first.
- **Respect each dataset's license.** The challenge datasets are for
  non-commercial research. Keep copies off public machines and cite each
  dataset in anything you publish; each dataset's `README.md` says how.
- **This repository is public; the data aren't.** Anyone can read these
  files, but only people on the bucket's access list can download the data.
  When you describe a dataset in its `README.md` or a commit message, say
  what it is and how to cite it, but leave out unpublished methods and
  anything about a person.
- **Never commit data files to git.** Add them with `./sdata add` (below);
  git then tracks only the pointer file.

## Layout

The layout matches the lab's data tree (`vis/data`), so code that knew the
old paths finds the same relative paths under this repository's clone:

```
steersight-data/                  this repository, cloned into vis/data
  topbrain-2025/
    README.md                    what the dataset is, its license, how to cite it
    raw.dvc                      the release zip, as received (not uploaded yet)
    derived/cases/ct_008.dvc     one pointer per case folder
  topcow/ ...                    planned
  phantoms/ ...                  planned
  head-neck-2016-09/ ...         planned: the SPL head and neck atlas
```

Each dataset folder has a `README.md`, and is meant to have a `raw` part
(the files exactly as received) and a `derived` part (everything made from
them). Each case or phantom folder is tracked as **one unit**, so you can
download one case without the rest. `./sdata ls` shows what is actually here today.

## Setup (once)

You need Git and Python 3.9 or newer (on a Mac, `xcode-select --install`
provides both; on Windows, install Python from python.org or the Microsoft
Store), and three steps:

1. **Get into the MSI group.** Prof. Dan Keefe adds you to the `dfk` group in
   MyMSI (people without a UMN Internet ID need a Person of Interest account
   first). Accept the invitation at
   <https://mymsi.msi.umn.edu/user/user-agreement/>, then tell him, so he can
   share the bucket with you.
2. **Find your keys.** Run `ssh <your-msi-username>@login.msi.umn.edu`, then
   `s3info`. The keys are yours alone: never share or commit them.
3. **Clone and set up:**

   ```bash
   cd /vis/data
   git clone https://github.com/steersight/steersight-data.git
   cd steersight-data
   ./sdata setup
   ```

Clone into your machine's vis folder: `/vis/data` on Linux lab computers,
`C:\vis\data` on Windows ones, or wherever you keep it on your own laptop.
That folder is itself the lab's data repository,
[ivlab/vis-data](https://github.com/ivlab/vis-data) (private, for lab
members), which ignores this clone inside it.
On Windows, run `.\sdata setup` (PowerShell and cmd both need the `.\`). On
a lab computer where the folder is already there, skip the clone: just `cd`
into it and run setup.

Setup installs DVC into `.venv` inside the folder, asks for your MSI S3 keys
(from step 2), and tests the connection. Your keys are
saved for your own computer account only (in `~/.aws/credentials`, profile
`msi`, shared with the lab's other data repositories), never in this folder
or on GitHub. Run it again any time;
`./sdata setup --keys` enters new keys, and `./sdata check` just tests. For
a script or a cluster job, set `SDATA_ACCESS_KEY` and `SDATA_SECRET_KEY` in
the environment instead of typing the keys.

MSI's storage works off campus without the UMN VPN.

## Everyday use

`./sdata` (`.\sdata` on Windows) runs DVC with the settings MSI needs, so use it
wherever DVC's documentation says `dvc`. Never run `dvc` directly: MSI
rejects its uploads.

| Command | What it does |
|---|---|
| `./sdata setup` | once per computer account: DVC, your keys, a test |
| `./sdata setup --keys` | enter new keys |
| `./sdata setup --shared` | once per lab computer: let every account use this folder |
| `./sdata check` | test your keys and access to the bucket |
| `./sdata ls [folder]` | list the datasets, their sizes, and which you've downloaded |
| `./sdata pull <folder> ...` | download those folders |
| `./sdata add <source> <destination>` | copy a folder in, track it, upload it |
| `./sdata <anything else>` | passed to DVC: `status`, `checkout`, `push`, `gc`, ... |

`./sdata help` prints the same list.

**See what's there.** `./sdata ls` lists every dataset folder in your
checkout, with its size and whether you've downloaded it; `./sdata ls
topbrain-2025` narrows it to one dataset. It reads the `.dvc` files, so it
needs no connection to MSI (run `git pull` first for the latest list). Or
browse [the repository on GitHub](https://github.com/steersight/steersight-data),
where each `.dvc` file stands for one folder of data.

**Download what you need.** Name the folders; leaving the names out downloads
everything, which is large:

```bash
git pull
./sdata pull topbrain-2025/derived/cases/ct_008
```

**Use an older version.** Every git commit is a complete snapshot of the
data:

```bash
git checkout <commit-or-tag>
./sdata checkout
```

`git checkout main` followed by `./sdata checkout` returns to the latest. On a
shared lab computer, do this in your own clone, not the shared folder: it
changes the files for everyone.

## Adding or updating data

You need write access (ask Prof. Dan Keefe). One command copies a folder in, tracks it
and uploads it, then prints the git commands to finish:

```bash
./sdata add <source-folder> <destination-relative-to-steersight-data-root>
```

`<source-folder>` is the folder on your computer. The destination is where it
goes inside this repository, following the layout above. For example:

```bash
./sdata add ~/scans/ct_011 topbrain-2025/derived/cases/ct_011
```

It asks you to confirm the data contain no PHI first. It copies the source
folder (so you need room for a second copy), and leaves the original alone.
To change a folder that's already tracked, edit its files, then run
`./sdata add <dataset-folder-in-repo> <dataset-folder-in-repo>`, with the
same path twice.

Describe in the commit message, or in the dataset's `README.md`, how the data
were made (which script, which version of the code), so a later reader can
reproduce them. Upload before you push the commit (`add` does this for you);
otherwise others get a pointer to data that isn't in the bucket yet.

## Who can do what

| Action | Anyone | dfk group | Prof. Dan Keefe |
|---|---|---|---|
| Read this repository | yes | yes | yes |
| Download data | no | yes | yes |
| Upload data | no | yes | yes |
| Push pointer files | no | org members | yes |
| Delete data | no | no | yes |

Pushing to GitHub needs membership in the `steersight` GitHub org. The bucket
has no versioning, so deleting is kept to Prof. Dan Keefe, who owns the
bucket (it was created from his MSI account) and the GitHub org.

## In code and on lab computers

**SurgicalTwin** looks for data in `$SURGICALTWIN_DATA_DIR`, then
`$VIS/data/steersight-data`, then `$VIS/data`. Set `VIS` to your vis folder
(`/vis` or `C:\vis` on lab computers); without it, SurgicalTwin assumes `vis`
in your home folder. Old copies keep working during the move.

**Lab computers** share one clone, for example `C:\vis\data\steersight-data`.
Whoever clones it runs `.\sdata setup --shared` once, which lets every
account on the computer update the folder. On Windows that is all it takes
(if it reports an error, run it once from an administrator terminal). On
Linux it makes DVC's cache group-writable, and then prints the `chgrp` and
`chmod` commands that give the folder to a group everyone is in; run them.
Then each person runs `.\sdata setup` under their own login, so everyone uses
their own keys; a shared lab login means shared keys, so prefer individual
logins. Keep the shared folder on `main`, since pulling or checking out
changes it for everyone; to add data or use an old version, work in your own
clone.

## If something goes wrong

`./sdata check` tests your keys and access and says what to do. The usual
causes:

- **Your keys are wrong:** `./sdata setup --keys`.
- **Your keys work but you have no access:** ask Prof. Dan Keefe to add you to
  the `dfk` group in MyMSI, or to re-share the bucket if you just joined it.
- **`The config profile (msi) could not be found`:** you haven't run
  `./sdata setup` on this computer account yet. (Keys saved by an older
  setup under the profile `steersight` are copied to `msi` automatically.)
- **`XAmzContentSHA256Mismatch`:** you ran `dvc` directly; use `./sdata`.
- **"Couldn't reach MSI's storage":** check your internet connection. It
  normally works off campus without the VPN; if it still fails, try the UMN
  VPN.
- **"Unable to acquire lock":** someone else is running `sdata` in the same
  folder (on a shared lab computer); run it again.
- **`sdata needs Python 3.9 or newer`:** install Python (see
  [Setup](#setup-once)), then run setup again.

## How it works, briefly

`dvc add` hashes the folder's files, copies them into a local cache
(`.dvc/cache`), and writes a `.dvc` file holding the hashes. `dvc push`
uploads cached files to the bucket, named by hash. `dvc pull` reads the
`.dvc` files in your checkout and downloads only the hashes you lack. The
bucket's contents are therefore not browsable by name; browse this
repository or run `./sdata ls` instead. See DVC's
[getting started guide](https://dvc.org/doc/start/data-management/data-versioning)
for more.

## Administration

**Giving people access.** Prof. Dan Keefe adds them to the `dfk` group in
MyMSI and, once they've accepted, reruns this on an MSI login node from a
clone of this repository:

```bash
bash -l tools/msi-share-bucket.sh
```

MSI's bucket policies list people individually, so the policy is a snapshot
of the group: people who join (or leave) aren't covered until it runs again.
The script's comments explain how it works. The bucket belongs to the account
that created it, so it stays with Prof. Dan Keefe, not a student.

**Reclaiming space.** Old versions stay in the bucket so every commit can be
checked out. Rarely, and only after agreeing which history to keep, Prof. Dan
Keefe runs `./sdata gc --cloud` (see `./sdata gc --help`).

`tools/sdata.py` and `tools/msi-share-bucket.sh` are the same files as in
ivlab/vis-data; change them in both.

Questions: Prof. Dan Keefe.
