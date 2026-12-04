# Administering the SteerSight data

For the PI (Dan Keefe) or a long-term group admin. Students should not own
the bucket: on MSI's S3 storage a bucket belongs to the person who created
it, not to the group.

## Decisions on record

- **Host group:** the Keefe MSI group hosts the shared data for all three
  groups (Keefe, Karthik, Tim). Members of the other groups are added to the
  Keefe group as well; they keep their own groups for other work.
- **Bucket:** `s3://steersight-data` on MSI second-tier storage, endpoint
  `https://s3.msi.umn.edu`, created and owned by the PI's account. (December
  2026: not created yet. A `steerwise-data` bucket from before the rename
  exists; see "Creating the bucket" for moving it.)
- **GitHub:** this repository lives in the project's GitHub org, TRUST-umn
  (proposed to be renamed `steersight`; GitHub redirects the old URLs after a
  rename). Grant access through the org's teams.
- **Versioning:** by this git repository and DVC, not by S3 bucket
  versioning.

## To confirm with MSI (help@msi.umn.edu)

Record the answers here when you have them.

- [ ] The group's current second-tier quota.
- [x] Whether `s3.msi.umn.edu` is reachable off campus without the UMN VPN:
      **yes** (December 2026, from an off-campus cloud machine).
- [ ] The exact bucket-policy format MSI's storage accepts for granting other
      MSI users read or read-write access, or that `set_s3policy` covers it.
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

MSI's S3 storage has no notion of a group: access is granted per user,
through the bucket's policy. MSI provides a helper, `set_s3policy`, and also
documents writing a policy file and applying it with:

```bash
s3cmd setpolicy steersight-policy.json s3://steersight-data
s3cmd info s3://steersight-data          # shows the policy now in force
```

Follow MSI's current documentation for the policy file's format (the
"Principal" that names an MSI user in particular). Grant:

- **read** (`s3:GetObject`, `s3:ListBucket`) to everyone in the project;
- **read and write** (also `s3:PutObject`) to the people who prepare data.

Keep the policy file in this repository's history (it holds MSI user names,
not secrets) so everyone can see who has access, and update it when people
join or leave.

## Adding a person

1. Add them to the Keefe group in MyMSI (external collaborators need a POI
   account first). Accounts are renewed yearly by the sponsoring PI.
2. Add their MSI user name to the bucket policy and apply it.
3. Give them access to `TRUST-umn/steersight-data` on GitHub.

## Removing a person

Remove them from the bucket policy (and apply it), from the GitHub
repository, and, if they are leaving, from the MSI group. Data they pushed
stay in the bucket: DVC stores data by content, not by uploader.

## Disk use

Old versions stay in the bucket so that every commit can be checked out.
To reclaim space, `dvc gc --cloud` deletes data no longer referenced by the
commits you name (see `dvc gc --help`); use it rarely, and only after
agreeing on which history to keep.
