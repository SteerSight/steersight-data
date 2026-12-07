#!/bin/bash -l
# Shares this repository's bucket (the s3:// url in .dvc/config) with everyone
# in an MSI group: they can list, download and upload, but not delete or
# change the bucket's settings.
#
# Run it on an MSI login node, as the bucket's owner (Prof. Dan Keefe),
# whenever the group's membership changes in MyMSI (someone accepts an
# invitation, joins or leaves):
#
#     bash -l tools/msi-share-bucket.sh                     # the dfk group
#     bash -l tools/msi-share-bucket.sh <group>             # another group
#     bash -l tools/msi-share-bucket.sh dfk <bucket>        # another bucket
#
# The bucket defaults to the one this repository's .dvc/config names. Naming
# one lets either repository's copy share the other's bucket, e.g. from the
# public steersight-data clone: bash -l tools/msi-share-bucket.sh dfk ivlab-vis-data
#
# How: MSI's cephtools turns the group's current members into the internal
# Tier 2 user IDs a bucket policy needs. It grants every action (s3:*), so this
# script then narrows the policy to the actions DVC uses and applies it again.
# The policy is a snapshot of the group, which is why it must be rerun.
# The bucket's owner keeps full control through the bucket's ACL either way.
set -eo pipefail
module load cephtools   # before set -u: MSI's module command trips over it
set -u

HERE=$(cd "$(dirname "$0")/.." && pwd)
BUCKET=${2:-}
[ -n "$BUCKET" ] || BUCKET=$(sed -n 's|^[[:space:]]*url[[:space:]]*=[[:space:]]*s3://\([^/[:space:]]*\).*|\1|p' "$HERE/.dvc/config")
GROUP=${1:-dfk}
if [ -z "$BUCKET" ]; then
    echo "No s3:// url in $HERE/.dvc/config." >&2
    exit 1
fi
echo "Sharing s3://$BUCKET with the $GROUP group ..."

cephtools bucketpolicy -b "$BUCKET" -p GROUP_READ_WRITE -g "$GROUP" >/dev/null

DIR=/projects/standard/$GROUP/shared/cephtools/bucketpolicy
SRC=$DIR/$BUCKET.bucket_policy.json
OUT=$DIR/$BUCKET.bucket_policy.no_delete.json
if [ ! -f "$SRC" ]; then
    echo "cephtools didn't write $SRC; run it by hand to see why:" >&2
    echo "  cephtools bucketpolicy -b $BUCKET -p GROUP_READ_WRITE -g $GROUP" >&2
    exit 1
fi

python3 - "$SRC" "$OUT" <<'EOF'
import json, sys
policy = json.load(open(sys.argv[1]))
for statement in policy['Statement']:
    statement['Action'] = ['s3:ListBucket', 's3:GetObject', 's3:PutObject',
                           's3:AbortMultipartUpload', 's3:ListMultipartUploadParts']
    users = statement['Principal']['AWS']
    print('%d people in the group get list, download and upload access.' % len(users))
json.dump(policy, open(sys.argv[2], 'w'), indent=2)
EOF

s3cmd setpolicy "$OUT" "s3://$BUCKET" >/dev/null
echo "Applied. The policy now in force:"
s3cmd info "s3://$BUCKET" | sed -n '/Policy:/,/CORS:/p' | sed '$d'
