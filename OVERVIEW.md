# How we work with SteerSight data

The data live on **MSI Tier 2 storage**. This public GitHub repository records
**which version** of each dataset belongs to each commit, and one helper,
`sdata`, handles setup, downloads and uploads. Every git commit is a complete
snapshot of the data, so any past version can be restored.

```mermaid
flowchart LR
    GH["<b>GitHub</b><br/>steersight/steersight-data<br/>pointer files, READMEs, sdata<br/>public, holds no data"]
    ME["<b>Your computer</b><br/>vis/data/steersight-data<br/>a clone, plus the datasets you pulled"]
    MSI["<b>MSI Tier 2</b><br/>s3://steersight-data<br/>the data files, 120 TB quota<br/>open to the dfk MSI group"]
    GH <-- "git pull / git push" --> ME
    ME <-- "./sdata pull / ./sdata add" --> MSI
```

## Joining takes three steps

1. **Get into the MSI group.** Prof. Dan Keefe adds you to the `dfk` group in
   MyMSI. Accept the invitation at
   <https://mymsi.msi.umn.edu/user/user-agreement/>, then tell him, so he can
   share the bucket with you.
2. **Get your keys.** Run `ssh <your-msi-username>@login.msi.umn.edu`, then
   `s3info`. The keys are yours alone.
3. **Clone and set up.** Setup installs DVC inside the folder, asks for your
   keys and tests your access:

   ```bash
   cd /vis/data
   git clone https://github.com/steersight/steersight-data.git
   cd steersight-data
   ./sdata setup
   ```

   Use your machine's vis folder: `/vis/data` on Linux lab computers,
   `C:\vis\data` on Windows ones (with `.\sdata setup`), or wherever you keep
   it on your own laptop.

## Everyday use

**See what's there.** `./sdata ls` lists every dataset folder, its size and
whether you've downloaded it, with no download needed. You can also browse
[this repository on GitHub](https://github.com/steersight/steersight-data): each `.dvc` file stands for one folder of data,
and each dataset's README says what it is.

**Download what you need.** Only the folders you name come down:

```bash
git pull
./sdata ls
./sdata pull topbrain-2025/derived/cases/ct_008
```

**Add or update a dataset:**

```bash
./sdata add <source-folder> <destination-relative-to-steersight-data-root>
```

For example, `./sdata add ~/scans/ct_011 topbrain-2025/derived/cases/ct_011`.
It asks you to confirm there's no PHI, uploads the data, then prints the git
commands to commit the pointer file.

**Use an older version:**

```bash
git checkout <commit>
./sdata checkout
```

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

**Lab computers** share one clone, set up once with `.\sdata setup --shared`.
Each person runs `.\sdata setup` under their own login, so everyone uses their
own keys. Keep the shared folder on `main`. To add data or use an old version,
work in your own clone.

## Rules

- **No PHI, ever.** Only de-identified research data and phantom data. Nothing
  with protected health information goes on Tier 2 or Google Drive.
- **Respect licenses.** The challenge datasets are for non-commercial research.
  Cite each dataset as its README says.
- **This repository is public.** Describe what a dataset is and how to cite
  it. Leave out unpublished methods and anything about a person.

## Upkeep

**When the group changes in MyMSI**, Prof. Dan Keefe reruns, on an MSI login
node:

```bash
bash -l tools/msi-share-bucket.sh
```

The bucket's access list is a snapshot of the group, so people who join
aren't covered until it runs again.

**Reclaiming space** is rare: Prof. Dan Keefe runs `./sdata gc --cloud`, and
only after agreeing which history to keep.

Full details are in the [README](README.md) and [ADMIN.md](ADMIN.md).
Questions: Prof. Dan Keefe.
