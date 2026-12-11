# SteerSight data

This repository holds the shared data for
[SteerSight](https://steersight.github.io): the patient cases, phantoms
and atlases that SurgicalTwin and the project's other code read.

The data themselves are kept in a storage bucket at MSI. Here, each folder
of data has only a small pointer file (`.dvc`), and a helper called
`sdata` downloads the folders you need and uploads new ones. In this
guide, you will set up `sdata`, learn the commands you use every day, and
then learn how to add data. Read the [rules](#rules) before you add
anything.

## Setup (once per computer account)

If this is your first time, first get the three things listed under
[Before you start](#before-you-start) below. Then clone this repository into
your computer's data folder and run setup. On a lab computer, the data
folder is `/vis/data` (Linux) or `C:\vis\data` (Windows):

```bash
cd /vis/data
git clone https://github.com/steersight/steersight-data.git
cd steersight-data
./sdata setup
```

On your own computer, use `~/vis/data` instead of `/vis/data`, creating it
first with `mkdir -p ~/vis/data` if it doesn't exist yet. On a lab computer
where `steersight-data` is already there, skip the clone: `cd` into the
folder and run `./sdata setup`.

On Windows, type `.\sdata` wherever this guide says `./sdata`. PowerShell
and cmd both need the `.\` in front.

Setup installs DVC (the tool that does the work underneath `sdata`) into a
`.venv` folder inside this one, asks for your MSI keys, and then tests the
connection to the bucket. When everything works, it prints
`OK: connected, and you can read the bucket.` and suggests a folder to
download. If it prints something else instead, see
[If something goes wrong](#if-something-goes-wrong).

Your keys are saved for your own computer account only, in
`~/.aws/credentials` under the profile `msi`, which the lab's other data
repositories share. They are never saved in this folder or sent to GitHub.
You can run setup again at any time. To enter new keys, run
`./sdata setup --keys`, and to test your access without changing anything,
run `./sdata check`. A script or a cluster job can set `SDATA_ACCESS_KEY`
and `SDATA_SECRET_KEY` in its environment instead of saving keys. MSI's
storage works off campus, so you don't need the UMN VPN.

### Before you start

You need three things before you run setup.

1. You need Git and Python 3.9 or newer. On a Mac, running
   `xcode-select --install` installs both. On Windows, install Python from
   python.org or the Microsoft Store.
2. You need to be in the project's MSI group, `dfk`. Ask Prof. Dan Keefe to
   add you in MyMSI. If you don't have a UMN Internet ID, you will need a
   Person of Interest account first. Once you're invited, accept the
   invitation at <https://mymsi.msi.umn.edu/user/user-agreement/>, and then
   let Prof. Keefe know, so that the bucket can be shared with you.
3. You need your MSI S3 keys. To see them, log in to MSI with
   `ssh <your-msi-username>@login.msi.umn.edu` and run `s3info`. The keys
   are yours alone, so never share them or commit them anywhere.

## Everyday use

Most days, you need only these three commands:

```bash
git pull                                          # get the latest list of datasets
./sdata ls                                        # see what's there, and what you have
./sdata pull topbrain-2025/derived/cases/ct_008   # download a folder, or update it
```

`./sdata ls` prints one line for each folder of data, with its size and the
word `downloaded` if you already have it, followed by a total:

```
topbrain-2025/derived/cases/ct_008    21.5 MB      4 files  downloaded

1 folder, 21.5 MB in all. Download one with:  ./sdata pull <folder>
```

It reads only the pointer files, so it works without a connection to MSI,
but it knows only about what your last `git pull` brought in. To narrow the
list to one dataset, name it: `./sdata ls topbrain-2025`. You can also
browse [the repository on GitHub](https://github.com/steersight/steersight-data),
where each `.dvc` file stands for one folder of data.

`./sdata pull` downloads the folders you name into the same place in this
folder, so the command above fills in
`topbrain-2025/derived/cases/ct_008/`. Always name the folders you want:
`./sdata pull` with no names downloads everything, which is large.

### When to use git, and when to use sdata

Git and `sdata` each move a different kind of file. Git moves the small text
files in this folder: the `.dvc` pointer files, the READMEs and the tools.
`sdata` moves the data those pointer files name, between your computer and
MSI. Git never moves data, and `sdata` never makes a commit.

So most tasks take one of each, and the order matters. When you get
something, run git first, to learn what exists, and then `sdata`, to fetch
it. When you give something, run `sdata` first, to upload it, and then git,
to tell everyone it's there.

| To do this | Run this |
|---|---|
| See what datasets exist | `git pull`, then `./sdata ls` |
| Download a folder, or update one after a `git pull` | `./sdata pull <folder>` |
| Add new data, or change data | `./sdata add ...`, then `git commit` and `git push` (see [below](#adding-or-updating-data)) |
| Change a README or a tool, with no data | `git commit` and `git push` only |
| Use an older version of the data | `git checkout <commit>`, then `./sdata checkout` |
| See whether your copy of the data matches the pointer files | `./sdata status` (`git status` can't tell you) |

Note that `git pull` updates the pointer files but not the data. After a
`git pull`, run `./sdata pull` again for the folders you use. Never edit a
`.dvc` file by hand, and never `git add` the data files themselves:
`./sdata add` writes the pointer files for you.

## Adding or updating data

To add a folder of data, give `sdata add` the folder on your computer and
the place it belongs in this repository, then commit and push the pointer
file it makes:

```bash
./sdata add ~/scans/ct_011 topbrain-2025/derived/cases/ct_011
git commit -m "topbrain-2025/derived/cases/ct_011: <what it is and how it was made>"
git pull --rebase && git push
```

`./sdata add` copies your folder into this repository at the
destination you named (following the [layout](#layout)), writes its pointer
file, stages that file in git, and uploads the data to MSI. It leaves your
original folder alone, so you need enough disk space for a second copy.
Uploading needs write access, which Prof. Dan Keefe can give you. Make
sure the data contain no protected health information first (see the
[rules](#rules)).

To change a folder that is already here, edit its files in place, run
`./sdata add <folder> <folder>` with the same path twice, and then commit
and push as above.

The upload has to happen before the `git push`. `./sdata add` does the
upload for you, so this happens naturally if you follow the steps in order.
If a pointer file reaches GitHub first, everyone who pulls gets a pointer
to data that isn't in the bucket yet.

In the commit message, or in the dataset's `README.md`, say how the data
were made (which script, and which version of the code), so that someone
can make them again later. A new dataset also needs its own `README.md`
saying what it is, its license and how to cite it.

## Using an older version of a data file

Every git commit records exactly which data went with it, so you can go back
to the data as it was at any commit or tag:

```bash
git checkout <commit-or-tag>
./sdata checkout
```

To come back to the latest data, run `git checkout main` and then
`./sdata checkout` again. On a shared lab computer, do this in a clone of
your own rather than in the shared folder, because checking out changes the
files for everyone who uses that folder.

## Command reference

| Command | What it does |
|---|---|
| `./sdata setup` | Installs DVC, saves your keys and tests your access. Run it once per computer account. |
| `./sdata setup --keys` | Asks for new keys and saves them. |
| `./sdata setup --shared` | Lets every account on a lab computer use this folder. Run it once per lab computer. |
| `./sdata check` | Tests your keys and your access to the bucket. |
| `./sdata ls [folder]` | Lists the datasets, their sizes, and which ones you've downloaded. |
| `./sdata pull <folder> ...` | Downloads the folders you name. |
| `./sdata add <source> <destination>` | Copies a folder in, tracks it and uploads it. |
| `./sdata <anything else>` | Passes the command to DVC, for example `status`, `checkout`, `push` or `gc`. |

`./sdata help` prints the same list. `sdata` runs DVC with the settings
MSI needs, so wherever DVC's documentation says `dvc`, use `./sdata`. Don't
run `dvc` directly, because MSI rejects the uploads it makes.

## Layout

The folders here follow the same layout as the lab's data folder, so a
path such as `topbrain-2025/derived/cases/ct_008` means the same thing in
both:

```
steersight-data/                  this repository, cloned into the data folder
  topbrain-2025/
    README.md                    what the dataset is, its license, how to cite it
    raw.dvc                      the release zip, as received (not uploaded yet)
    derived/cases/ct_008.dvc     one pointer file per case folder
  topcow/ ...                    planned
  phantoms/ ...                  planned
  head-neck-2016-09/ ...         planned: the SPL head and neck atlas
```

Each dataset has a `README.md`. It also has a `raw` part, which holds the
files exactly as we received them, and a `derived` part, which holds
everything made from them. Each case or phantom folder is tracked as a
single unit, so you can download one case without the rest. Run
`./sdata ls` to see what is actually here today.

## Using the data from code and on lab computers

SurgicalTwin looks for data in `$SURGICALTWIN_DATA_DIR` if you set it, then
in `$VIS/data/steersight-data`, and then in `$VIS/data`. On lab computers,
`VIS` is `/vis` or `C:\vis`. On your own computer, set `VIS` to your vis
folder; if you don't, SurgicalTwin uses `vis` in your home folder.

A lab computer has one shared clone of this repository, for example
`C:\vis\data\steersight-data`. Whoever clones it runs
`./sdata setup --shared` once, which lets every account on the computer
update the folder. On Windows, that is all it takes; if it reports an
error, run it once more from an administrator terminal. On Linux, it makes
DVC's cache writable by a group and then prints the `chgrp` and `chmod`
commands that give the folder to a group everyone is in, which you then
run.

After that, each person runs `./sdata setup` under their own login, so that
everyone uses their own keys. A shared lab login would mean shared keys,
so we recommend individual logins. Keep the shared folder on `main`,
because pulling or checking out there changes the files for everyone. To
add data or to use an older version, work in a clone of your own.

## If something goes wrong

Start with `./sdata check`, which tests your keys and your access and tells
you what to do next. These are the usual causes:

- If your keys are wrong, run `./sdata setup --keys` and enter them again.
- If your keys work but you have no access to the bucket, ask Prof. Dan
  Keefe to add you to the `dfk` group in MyMSI, or to share the bucket
  again if you have just joined the group.
- If you see `The config profile (msi) could not be found`, you haven't run
  `./sdata setup` on this computer account yet.
- If you see `XAmzContentSHA256Mismatch`, you ran `dvc` directly. Run the
  same command with `./sdata` instead.
- If you see "Couldn't reach MSI's storage", check your internet
  connection. The storage normally works off campus without the VPN, but if
  it still fails, try connecting to the UMN VPN.
- If you see "Unable to acquire lock", someone else is running `sdata` in
  the same folder, which happens on a shared lab computer. Wait a moment and
  run your command again.
- If you see `sdata needs Python 3.9 or newer`, install Python (see
  [Before you start](#before-you-start)) and run setup again.
- If `./sdata ls` doesn't show a dataset that someone just added, run
  `git pull` first.

## How it works

There are three places involved: this repository on GitHub, your clone of
it, and the bucket at MSI. Git moves pointer files between GitHub and your
clone, and `sdata` moves data between your clone and MSI:

```mermaid
flowchart LR
    GH["<b>GitHub</b><br/>steersight/steersight-data<br/>pointer files, READMEs, sdata<br/>public, holds no data"]
    ME["<b>Your computer</b><br/>vis/data/steersight-data<br/>a clone, plus the datasets you pulled"]
    MSI["<b>MSI Tier 2</b><br/>s3://steersight-data<br/>the data files, 120 TB quota<br/>open to the dfk MSI group"]
    GH <-- "git pull / git push" --> ME
    ME <-- "./sdata pull / ./sdata add" --> MSI
```

Underneath, [DVC](https://dvc.org) (Data Version Control) does the work.
When you add a folder, DVC computes a hash of each file, copies the files
into a local cache (`.dvc/cache`), and writes a `.dvc` file that lists the
hashes. Pushing uploads the cached files to the bucket, each named by its
hash. Pulling reads the `.dvc` files in your clone and downloads only the
files you don't already have. Because each commit records the hashes, every
git commit pins down exactly which data went with it. The bucket's files
are named by hash, so you can't browse them by name there; browse this
repository or run `./sdata ls` instead. If you want to learn more, DVC's
[getting started guide](https://dvc.org/doc/start/data-management/data-versioning)
is a good place to begin.

## Rules

Never put patient records here. Only de-identified research data, such as
the public TopBrain and TopCoW challenge datasets, and phantom data belong
in this repository. Data with protected health information (PHI) must not
be stored on MSI's Tier 2 storage or in Google Drive; if you have such
data, ask Prof. Dan Keefe first.

Respect each dataset's license. The challenge datasets are licensed for
non-commercial research only, so keep copies off public machines, and cite
each dataset in anything you publish. Each dataset's `README.md` says how
to cite it.

This repository is public, but the data are not. Anyone can read the files
here, but only people on the bucket's access list can download the data.
When you describe a dataset in its `README.md` or in a commit message, say
what it is and how to cite it, and leave out unpublished methods and
anything about a person.

Never commit data files to git. Add them with `./sdata add`, and git will
track only the pointer file.

## Who can do what

| Action | Anyone | The `dfk` group | Prof. Dan Keefe |
|---|---|---|---|
| Read this repository | yes | yes | yes |
| Download data | no | yes | yes |
| Upload data | no | yes | yes |
| Push pointer files | no | members of the GitHub org | yes |
| Delete data | no | no | yes |

Pushing to GitHub requires membership in the `steersight` GitHub
organization. The bucket keeps no old versions of its own, so only Prof.
Dan Keefe deletes data. Prof. Keefe owns the bucket, which was created
from that MSI account, and the GitHub organization.

## Administration

To give someone access, Prof. Dan Keefe adds them to the `dfk` group in
MyMSI. Once they have accepted, Prof. Keefe runs this script on an MSI
login node, from a clone of this repository:

```bash
bash -l tools/msi-share-bucket.sh
```

MSI's bucket policies list people one by one, so the policy covers the
people who were in the group when the script last ran. Anyone who joins or
leaves the group isn't covered until it runs again. The comments in the
script explain how it works. A bucket belongs to the account that created
it, which is why this one belongs to Prof. Keefe rather than to a student.

To reclaim space, Prof. Keefe can run `./sdata gc --cloud` (see
`./sdata gc --help`). Old versions of the data stay in the bucket so that
every commit can be checked out, so this is done rarely, and only after
the group agrees on which history to keep.

`tools/sdata.py` and `tools/msi-share-bucket.sh` are the same files as in
`ivlab/vis-data`, so if you change one, change it in both.

If you have questions, ask Prof. Dan Keefe.
