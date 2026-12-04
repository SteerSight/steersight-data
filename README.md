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

## Rules

- **No patient records, ever.** Only de-identified research data (such as the
  public TopBrain and TopCoW challenge datasets) and phantom data go here.
  Data with protected health information (PHI) must not be stored on MSI's
  second-tier storage or in Google Drive; ask the PI first.
- **Respect each dataset's license.** The challenge datasets are for
  non-commercial research. Keep copies off public machines and cite each
  dataset in anything you publish; each dataset's `README.md` says how.
- **Never commit data files to git.** Add them with `dvc add` (below); git
  then tracks only the pointer file.

## Layout

The layout matches the lab's data tree (`~/vis/data`), so code that knew the
old paths finds the same relative paths under this repository's clone:

```
steersight-data/                  this repository, cloned to ~/vis/data/steersight-data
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

## One-time setup

1. **Get an MSI account in the project's group.** The PI adds you in MyMSI.
   People without a UMN Internet ID need a Person of Interest (POI) account
   first; ask the PI.
2. **Get your MSI S3 keys.** Each person has their own access key and secret
   key. Find them on MSI's website (the S3 credentials page, when logged in)
   or by running `s3info` on an MSI login node. Keep them private.
3. **Install DVC** with S3 support, in the Python environment you use for the
   project:

   ```bash
   pip install "dvc[s3]"
   ```

   Then turn off a default that MSI's storage rejects. Since early 2025,
   Amazon's Python S3 library adds a checksum to every upload, and uploads
   fail with `XAmzContentSHA256Mismatch` until you add these two lines to
   your shell's startup file (`~/.zshrc` on a Mac, `~/.bashrc` on Linux):

   ```bash
   export AWS_REQUEST_CHECKSUM_CALCULATION=when_required
   export AWS_RESPONSE_CHECKSUM_VALIDATION=when_required
   ```

   On Windows, set both as user environment variables instead (System
   Properties, Environment Variables).

4. **Clone this repository** into the lab's data folder:

   ```bash
   git clone https://github.com/TRUST-umn/steersight-data.git ~/vis/data/steersight-data
   cd ~/vis/data/steersight-data
   ```

   On Windows, use your `$VIS` folder, for example `C:\vis\data\steersight-data`.

5. **Give DVC your keys.** `--local` stores them in `.dvc/config.local`,
   which git ignores, so they never reach GitHub:

   ```bash
   dvc remote modify --local msi access_key_id     <your access key>
   dvc remote modify --local msi secret_access_key <your secret key>
   ```

   If you already keep them in `~/.aws/credentials` under a profile, say
   `[msi]`, use `dvc remote modify --local msi profile msi` instead.

6. **Check the connection.** This lists what's in the bucket against your
   checkout, and fails with an error if your keys or access are wrong:

   ```bash
   dvc status --cloud
   ```

   "Cache and remote 'msi' are in sync" (or a list of files to pull) means
   you're set up. `AccessDenied` means your keys are wrong or the bucket's
   policy doesn't include you yet (ask the PI); `NoSuchBucket` means the
   bucket hasn't been made (ADMIN.md).

MSI's S3 endpoint works off campus without the UMN VPN (checked December
2026 from an off-campus cloud machine).

## Everyday use

**Download what you need.** Name the folders; omit the names to download
everything (large):

```bash
cd ~/vis/data/steersight-data
git pull
dvc pull topbrain-2025/derived/cases/ct_008
```

`dvc status` tells you whether your local copy matches the current commit.

**Use an older version.** Every git commit is a complete snapshot of the
data. Check out the commit or tag, then let DVC update your files:

```bash
git checkout <commit-or-tag>
dvc checkout                      # or: dvc pull <folder>, if not yet downloaded
git checkout main && dvc checkout # back to the latest
```

## Adding or updating data

Anyone in the group with write access can do this. Work on a branch and open
a pull request, as for code, so others can see what changed.

```bash
git switch -c add-ct-011
mkdir -p topbrain-2025/derived/cases     # git doesn't keep empty folders
# copy the new folder into place, e.g. topbrain-2025/derived/cases/ct_011/
dvc add topbrain-2025/derived/cases/ct_011
dvc push                          # uploads the data to the bucket
git commit -m "TopBrain case 011, prepared with ..."   # the .dvc file is staged for you
git push -u origin add-ct-011
```

To change a folder that is already tracked, edit its files and run
`dvc add <folder>` again, then `dvc push` and commit. Always `dvc push`
**before** pushing the commit; otherwise others get a pointer to data that
is not in the bucket yet.

Describe in the commit message, or in the dataset's `README.md`, how the
data were made (which script, which version of the code), so a later reader
can reproduce them.

## How it works, briefly

`dvc add` hashes the folder's files, copies them into a local cache
(`.dvc/cache`), and writes a `.dvc` file holding the hashes. `dvc push`
uploads cached files to the bucket, named by hash. `dvc pull` reads the
`.dvc` files in your checkout and downloads only the hashes you lack. The
bucket's contents are therefore not browsable by name; browse this
repository instead. See DVC's
[getting started guide](https://dvc.org/doc/start/data-management/data-versioning)
for more.

## Administration

[ADMIN.md](ADMIN.md) covers the bucket, its access policy, and adding and
removing people.
