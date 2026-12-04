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
  old URLs).
- **Access:** everyone in the `dfk` MSI group can list, download and upload;
  only the owner, Prof. Dan Keefe, can delete. MyMSI's member list is the record of who has
  access ("Giving people access").
- **Versioning:** by this git repository and DVC, not by S3 bucket
  versioning.

## To confirm with MSI (help@msi.umn.edu)

Record the answers here when you have them.

- [x] The group's second-tier quota: **120 TB** for the `dfk` group
      (December 2026).
- [x] Whether `s3.msi.umn.edu` is reachable off campus without the UMN VPN:
      **yes** (December 2026, from an off-campus cloud machine).
- [x] How a bucket policy names another MSI user: by Tier 2 user ID,
      `arn:aws:iam:::user/uid=<number>` (`s3info -u <internet id>` shows it).
      `cephtools bucketpolicy` looks these up for a whole group (December 2026).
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

Access follows the `dfk` group in MyMSI: everyone in the group can list,
download and upload, and nobody but Prof. Dan Keefe can delete. MSI's S3 storage
has no notion of a group, though. A bucket policy has to list each person by
their internal Tier 2 user ID (`uid=…`, not their Internet ID), and it's a
snapshot: people who join later aren't covered until you apply it again.
`tools/msi-share-bucket.sh` does that in one step.

To add people:

1. Add them to the `dfk` group in MyMSI (external collaborators need a POI
   account first; the sponsoring PI renews accounts yearly). Wait until they
   accept the invitation; pending invitees can't be added to the policy.
2. On an MSI login node, as Prof. Dan Keefe (the bucket's owner):

   ```bash
   git clone https://github.com/steersight/steersight-data.git ~/steersight-data   # once
   cd ~/steersight-data && git pull
   bash -l tools/msi-share-bucket.sh
   ```

   It prints how many people now have access and the policy in force.
3. Ask them to run `./sdata setup`; its last step tests their access.

To remove someone, remove them from the group in MyMSI and run the script
again. Data they uploaded stay in the bucket: DVC stores data by content,
not by uploader.

The script uses MSI's `cephtools bucketpolicy -p GROUP_READ_WRITE -g dfk`,
which grants every action (`s3:*`, including deleting data and changing the
bucket's policy), then narrows the policy to listing, downloading and
uploading. With no bucket versioning, a deletion is permanent, so keep
deleting to Prof. Dan Keefe: to reclaim space, he runs `./sdata gc --cloud`
after agreeing on which history to keep (see "Disk use").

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
