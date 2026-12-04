# Administering the SteerSight data

For Prof. Dan Keefe or a long-term group admin. Students should not own
the bucket: on MSI's S3 storage a bucket belongs to the person who created
it, not to the group.

## Decisions on record

- **Host group:** the Keefe MSI group (`dfk`, 14 members in December 2026)
  hosts the shared data for all three
  groups (Keefe, Karthik, Tim). Members of the other groups are added to the
  Keefe group as well; they keep their own groups for other work.
- **Bucket:** `s3://steersight-data` on MSI second-tier storage, endpoint
  `https://s3.msi.umn.edu`, created and owned by Prof. Dan Keefe's account (created
  December 2026; the old `steerwise-data` bucket was removed).
- **GitHub:** this repository is public, in the project's GitHub org,
  `steersight` (called TRUST-umn until December 2026; GitHub redirects the
  old URLs). The access list is in the private `steersight/steersight-admin`.
- **Versioning:** by this git repository and DVC, not by S3 bucket
  versioning.

## To confirm with MSI (help@msi.umn.edu)

Record the answers here when you have them.

- [x] The group's second-tier quota: **120 TB** for the `dfk` group
      (December 2026).
- [x] Whether `s3.msi.umn.edu` is reachable off campus without the UMN VPN:
      **yes** (December 2026, from an off-campus cloud machine).
- [ ] How a bucket policy names another MSI user. `./sdata access` assumes
      Ceph's form, `arn:aws:iam:::user/<MSI user name>` (`PRINCIPAL` in
      `tools/sdata.py`); confirm, or get the right form, and change it there.
- [ ] Whether a project-level group (rather than one PI's group) is
      available for multi-PI work.

## Creating the bucket (once)

On an MSI login node, where `s3cmd` is set up with your keys (or on your own
machine with `s3cmd --configure`, endpoint `s3.msi.umn.edu`):

```bash
s3cmd mb s3://steersight-data
```

If the name is taken, use `steersight-stroke-data` and change `url` in
`.dvc/config` to match.

The project was called SteerWise until December 2026. S3 buckets can't be
renamed, so if a `steerwise-data` bucket was already made, create
`steersight-data`, copy everything across, check it, then delete the old one:

```bash
s3cmd mb s3://steersight-data
s3cmd sync s3://steerwise-data/ s3://steersight-data/
s3cmd du s3://steerwise-data s3://steersight-data     # sizes should match
s3cmd rb --recursive s3://steerwise-data
```

## Giving people access

MSI's S3 storage has no notion of a group: access is granted per MSI user,
through the bucket's policy. `access.txt` in the private repository
[steersight/steersight-admin](https://github.com/steersight/steersight-admin)
is the list of who has access (it's private because it names people), and
`./sdata access` turns it into the policy. Clone that repository next to
this one once: `git clone https://github.com/steersight/steersight-admin.git`
from `~/vis/data`.

1. Add the person to the Keefe group in MyMSI (external collaborators need a
   POI account first; the sponsoring PI renews accounts yearly).
2. Add a line to `access.txt` in `steersight-admin`: their MSI user name,
   `read` or `write`, and who they are.
3. On a computer where you've run `./sdata setup` with your own keys (only
   the bucket's owner can change the policy):

   ```bash
   ./sdata access            # shows what would change
   ./sdata access --apply
   ```

4. Commit and push `access.txt` in `steersight-admin`. This repository is
   public, so they can clone it without a GitHub account in the org.
5. Ask them to run `./sdata setup`; its last step tests their access.

To remove someone, delete their line and repeat steps 3 and 4. Data they
uploaded stay in the bucket: DVC stores data by content, not by uploader.

The first time you apply a policy, ask one reader to run `./sdata check`
right after. If they get "no access", MSI names users differently from what
`PRINCIPAL` assumes (see "To confirm with MSI" above).

## A shared folder on a lab computer

Several people can share one checkout, for example `C:\vis\data\steersight-data`
on a lab computer. Each person's MSI keys live in their own computer account
(`~/.aws/credentials`), not in the folder, so everyone uses their own keys
and access. Set it up once, on Windows:

```bat
cd C:\vis\data
git clone https://github.com/steersight/steersight-data.git
cd steersight-data
.\sdata setup --shared
```

`--shared` gives every account on the computer write access to the folder
(on Linux it makes DVC's cache group-writable, and says which group commands
to run). Run it from the account that cloned the folder; that needs no
administrator terminal, which only a folder owned by another account does.
Then each person logs in as themselves and runs `.\sdata setup` in the
folder; that trusts the folder for their git (it was created by another
account) and saves their keys. The Python environment in `.venv` is shared,
so later setups take seconds.

Things to know about sharing:

- **One checkout means one version for everyone.** Pulling updates the data
  for every user, and checking out an old commit changes it under everyone's
  feet. Keep the shared folder on `main`; anyone who needs an old version or
  wants to add data uses their own clone.
- **Two DVC commands at once** in the same folder: the second waits briefly,
  then stops with "Unable to acquire lock". Run it again.
- **A shared Windows login** (everyone uses one lab account) shares one set
  of MSI keys, whoever entered them. Prefer individual logins.

## Disk use

Old versions stay in the bucket so that every commit can be checked out.
To reclaim space, `dvc gc --cloud` deletes data no longer referenced by the
commits you name (see `dvc gc --help`); use it rarely, and only after
agreeing on which history to keep.
