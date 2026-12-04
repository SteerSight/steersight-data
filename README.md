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

New here? [OVERVIEW.md](OVERVIEW.md) is a one-page summary of how the team
works with the data.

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
    raw.dvc                      the release zip, as received
    derived/cases/ct_008.dvc     one pointer per case folder
  topcow/ ...
  phantoms/ ...
  head-neck-2016-09/ ...         the SPL head and neck atlas
```

Each case or phantom folder is tracked as **one unit**, so you can download
one case without the rest.

## Setup (once)

You need an MSI account in the project's group (Prof. Dan Keefe adds you; people
without a UMN Internet ID need a Person of Interest account first), Git and
Python 3.9 or newer. On a Mac, `xcode-select --install` provides both.

```bash
cd /vis/data
git clone https://github.com/steersight/steersight-data.git
cd steersight-data
./sdata setup
```

Clone into your machine's vis folder: `/vis/data` on Linux lab computers,
`C:\vis\data` on Windows ones, or wherever you keep it on your own laptop.
On Windows, run `.\sdata setup` (PowerShell and cmd both need the `.\`). On
a lab computer where the folder is already there, skip the clone: just `cd`
into it and run setup.

Setup installs DVC into `.venv` inside the folder, asks for your MSI S3 keys
(it tells you where to find them), and tests the connection. Your keys are
saved for your own computer account only (in `~/.aws/credentials`, profile
`steersight`), never in this folder or on GitHub. Run it again any time;
`./sdata setup --keys` enters new keys, and `./sdata check` just tests.

MSI's storage works off campus without the UMN VPN.

## Everyday use

`./sdata` (`.\sdata` on Windows) runs DVC with the settings MSI needs, so use it
wherever DVC's documentation says `dvc`.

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

It asks you to confirm the data contain no PHI first. To change a folder
that's already tracked, edit its files, then run
`./sdata add <dataset-folder-in-repo> <dataset-folder-in-repo>`, with the
same path twice.

Describe in the commit message, or in the dataset's `README.md`, how the data
were made (which script, which version of the code), so a later reader can
reproduce them. Upload before you push the commit (`add` does this for you);
otherwise others get a pointer to data that isn't in the bucket yet.

## If something goes wrong

`./sdata check` tests your keys and access and says what to do. The usual
causes:

- **Your keys are wrong:** `./sdata setup --keys`.
- **Your keys work but you have no access:** ask Prof. Dan Keefe to add you to
  the `dfk` group in MyMSI, or to re-share the bucket if you just joined it.
- **`The config profile (steersight) could not be found`:** you haven't run
  `./sdata setup` on this computer account yet.
- **`XAmzContentSHA256Mismatch`:** you ran `dvc` directly; use `./sdata`.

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

[ADMIN.md](ADMIN.md) covers the bucket, giving people access, and setting up
a shared folder on a lab computer.
