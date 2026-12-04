#!/usr/bin/env python3
"""sdata: set up and use the SteerSight data repository.

Run it through the launchers at the repository root: ./sdata on macOS and
Linux, .\\sdata (sdata.cmd) in PowerShell or cmd on Windows.

    sdata setup              one-time setup: Python environment, MSI keys, test
    sdata setup --keys       enter new MSI keys
    sdata setup --shared     (once per lab computer) let every account use this folder
    sdata check              test the connection to the bucket
    sdata pull <dataset-folder-in-repo> ...
                             download folders, e.g. topbrain-2025/derived/cases/ct_008
                             (any command not listed here goes to DVC)
    sdata add <source-folder> <destination-relative-to-steersight-data-root>
                             copy a folder in, track it and upload it, e.g.
                             sdata add ~/scans/ct_011 topbrain-2025/derived/cases/ct_011
    sdata access [--apply]   (admin) show or apply the access list

Everything it installs goes in .venv inside this repository (git ignores it).
Your MSI keys go in your own account's ~/.aws/credentials, under the profile
"steersight", never in this folder, so several people can share one checkout
on a lab computer, each with their own keys. For scripts, setup also takes
the keys from SDATA_ACCESS_KEY and SDATA_SECRET_KEY.
"""
import difflib
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, '.venv')
WINDOWS = os.name == 'nt'
BIN = os.path.join(VENV, 'Scripts' if WINDOWS else 'bin')
VENV_PYTHON = os.path.join(BIN, 'python.exe' if WINDOWS else 'python')
VENV_DVC = os.path.join(BIN, 'dvc.exe' if WINDOWS else 'dvc')
REQUIREMENTS = os.path.join(ROOT, 'tools', 'requirements.txt')
# The bucket's access list names people, so it lives in a private repository,
# steersight/steersight-admin, cloned next to this one.
ACCESS_FILE = os.environ.get('SDATA_ACCESS_FILE') or os.path.join(
    os.path.dirname(ROOT), 'steersight-admin', 'access.txt')
REMOTE = 'msi'

# How a bucket policy names an MSI user. MSI's storage is Ceph, whose policies
# name users as arn:aws:iam:::user/<user id>. Confirm with MSI that the user
# id is the MSI user name (ADMIN.md, "To confirm with MSI").
PRINCIPAL = 'arn:aws:iam:::user/{user}'

# Amazon's S3 library (botocore 1.36 and later) adds a checksum to every
# upload by default, which MSI's storage rejects (XAmzContentSHA256Mismatch).
CHECKSUM_ENV = {
    'AWS_REQUEST_CHECKSUM_CALCULATION': 'when_required',
    'AWS_RESPONSE_CHECKSUM_VALIDATION': 'when_required',
}
os.environ.update(CHECKSUM_ENV)

KEY_HELP = """\
Your MSI S3 keys are personal: an access key and a secret key. To find them,
log in to an MSI login node (ssh <you>@login.msi.umn.edu) and run:  s3info
They're also on MSI's website when you're logged in (search MSI's site for
"S3 credentials"). If you don't have an MSI account in the project's group
yet, ask Prof. Dan Keefe to add you."""


def say(msg=''):
    print(msg, flush=True)


def fail(msg, code=1):
    print('\n' + msg, file=sys.stderr, flush=True)
    sys.exit(code)


def dvc(*args, capture=False, cwd=None):
    """Runs this repository's DVC; returns the CompletedProcess."""
    if not os.path.exists(VENV_DVC):
        fail('DVC isn\'t installed here yet. Run setup first:  ' + launcher() + ' setup')
    return subprocess.run([VENV_DVC, *args], cwd=cwd, text=True,
                          capture_output=capture)


def launcher():
    return '.\\sdata' if WINDOWS else './sdata'  # PowerShell won't run it bare


def in_venv():
    return os.path.abspath(sys.prefix) == os.path.abspath(VENV)


def rerun_in_venv():
    """Runs this command again with the repository's Python, which has DVC
    and botocore, and exits with its status."""
    if in_venv():
        return
    if not os.path.exists(VENV_PYTHON):
        fail('Run setup first:  ' + launcher() + ' setup')
    sys.exit(subprocess.call([VENV_PYTHON, os.path.abspath(__file__), *sys.argv[1:]]))


# ---------------------------------------------------------------- setup ----

def requirements_hash():
    with open(REQUIREMENTS, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def ensure_venv():
    stamp = os.path.join(VENV, '.sdata-requirements')
    want = requirements_hash()
    if os.path.exists(VENV_DVC) and os.path.exists(stamp):
        with open(stamp) as f:
            if f.read().strip() == want:
                say('Python environment: up to date (.venv)')
                return
    if sys.version_info < (3, 9):
        fail('This needs Python 3.9 or newer; this is ' + sys.version.split()[0] + '.')
    if not os.path.exists(VENV_PYTHON):
        say('Creating a Python environment in .venv ...')
        import venv
        venv.create(VENV, with_pip=True)
    say('Installing DVC (a minute or two the first time) ...')
    pip = [VENV_PYTHON, '-m', 'pip', '--disable-pip-version-check', '-q']
    if subprocess.call(pip + ['install', '-r', REQUIREMENTS]) != 0:
        fail('Installing DVC failed; the messages above say why.')
    with open(stamp, 'w') as f:
        f.write(want + '\n')
    say('Python environment: ready (.venv)')


def get_config(name, level=None):
    args = ['config'] + ([level] if level else []) + ['remote.%s.%s' % (REMOTE, name)]
    r = dvc(*args, capture=True, cwd=ROOT)
    return r.stdout.strip() if r.returncode == 0 else ''


def aws_files():
    home = os.path.expanduser('~')
    return (os.environ.get('AWS_SHARED_CREDENTIALS_FILE', os.path.join(home, '.aws', 'credentials')),
            os.environ.get('AWS_CONFIG_FILE', os.path.join(home, '.aws', 'config')))


def read_ini(path):
    import configparser
    ini = configparser.RawConfigParser()
    ini.read(path)
    return ini


def write_ini(path, ini):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        ini.write(f)
    if not WINDOWS:
        os.chmod(path, 0o600)


def profile_keys():
    profile = get_config('profile') or 'steersight'
    ini = read_ini(aws_files()[0])
    if ini.has_section(profile):
        return (ini.get(profile, 'aws_access_key_id', fallback=''),
                ini.get(profile, 'aws_secret_access_key', fallback=''))
    return '', ''


def save_keys(access, secret):
    """Saves the keys for this computer account only, in the AWS profile the
    project config names, so a checkout shared by several people never holds
    anyone's keys."""
    profile = get_config('profile') or 'steersight'
    cred_path, conf_path = aws_files()
    ini = read_ini(cred_path)
    if not ini.has_section(profile):
        ini.add_section(profile)
    ini.set(profile, 'aws_access_key_id', access)
    ini.set(profile, 'aws_secret_access_key', secret)
    write_ini(cred_path, ini)
    conf = read_ini(conf_path)
    section = 'profile ' + profile
    if not conf.has_section(section):
        conf.add_section(section)
    for k, v in CHECKSUM_ENV.items():
        conf.set(section, k.lower().replace('aws_', '', 1), v)
    write_ini(conf_path, conf)
    say('Keys saved for your computer account only, in %s (profile "%s").'
        % (cred_path, profile))


def migrate_local_keys():
    """Moves keys an older setup put in .dvc/config.local into the profile."""
    access, secret = get_config('access_key_id', '--local'), get_config('secret_access_key', '--local')
    if not (access and secret):
        return
    if not all(profile_keys()):
        save_keys(access, secret)
    for name in ('access_key_id', 'secret_access_key'):
        dvc('remote', 'modify', '--local', '--unset', REMOTE, name, cwd=ROOT)
    say('Moved your keys out of .dvc/config.local.')


def read_secret(prompt):
    if sys.stdin.isatty():
        return getpass.getpass(prompt)
    print(prompt, end='', flush=True)  # piped in: nothing to hide
    return sys.stdin.readline()


def ask_keys():
    access = os.environ.get('SDATA_ACCESS_KEY', '').strip()
    secret = os.environ.get('SDATA_SECRET_KEY', '').strip()
    if access and secret:
        say('Using the keys in SDATA_ACCESS_KEY and SDATA_SECRET_KEY.')
        save_keys(access, secret)
        return
    say()
    say(KEY_HELP)
    say()
    access = input('MSI S3 access key: ').strip()
    secret = read_secret('MSI S3 secret key (not shown as you type or paste): ').strip()
    if not access or not secret:
        fail('Both keys are needed; nothing was saved.')
    save_keys(access, secret)


def fix_git_ownership():
    """Git refuses a folder another account created ("dubious ownership"),
    which is the normal case for a shared lab folder."""
    r = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--git-dir'],
                       capture_output=True, text=True)
    if r.returncode and 'dubious ownership' in r.stderr:
        path = ROOT.replace('\\', '/')
        subprocess.run(['git', 'config', '--global', '--add', 'safe.directory', path])
        say('Git: trusted this shared folder for your account (safe.directory).')


def share_folder():
    """Lets every account on this computer update the checkout and its cache."""
    if WINDOWS:
        # S-1-5-32-545 is the local Users group, whatever the language.
        r = subprocess.run(['icacls', ROOT, '/grant', '*S-1-5-32-545:(OI)(CI)M', '/T', '/Q'],
                           capture_output=True, text=True)
        if r.returncode:
            fail('Couldn\'t share the folder (%s). Run this once from an '
                 'administrator terminal.' % (r.stderr.strip() or r.stdout.strip()))
        say('Shared: every account on this computer can update %s.' % ROOT)
    else:
        dvc('config', '--local', 'cache.shared', 'group', cwd=ROOT)
        say('Shared: DVC will make cache files group-writable. Make the folder '
            'belong to a group everyone is in (chgrp -R <group> .; chmod -R g+rwX .; '
            'find . -type d -exec chmod g+s {} +).')


def cmd_setup(args):
    say('SteerSight data setup\n')
    fix_git_ownership()
    ensure_venv()
    if '--shared' in args:
        share_folder()
    migrate_local_keys()
    if '--keys' in args or not all(profile_keys()):
        ask_keys()
    else:
        say('MSI keys: already saved for your account (run "%s setup --keys" to change them)'
            % launcher())
    say()
    sys.exit(subprocess.call([VENV_PYTHON, os.path.abspath(__file__), 'check']))


# ---------------------------------------------------------------- check ----

def s3_client():
    import botocore.session
    from botocore.config import Config
    access, secret = profile_keys()
    if not access or not secret:
        fail('No MSI keys saved yet. Run:  %s setup' % launcher())
    url = get_config('url', '--project')
    m = re.match(r's3://([^/]+)', url)
    if not m:
        fail('The remote "%s" in .dvc/config isn\'t an S3 bucket (%r).' % (REMOTE, url))
    endpoint = get_config('endpointurl', '--project')
    session = botocore.session.get_session()
    client = session.create_client(
        's3', endpoint_url=endpoint, aws_access_key_id=access,
        aws_secret_access_key=secret, region_name='us-east-1',
        config=Config(request_checksum_calculation='when_required',
                      response_checksum_validation='when_required',
                      retries={'max_attempts': 2}, connect_timeout=15))
    return client, m.group(1), endpoint


def explain(err, bucket):
    from botocore.exceptions import ClientError, EndpointConnectionError
    if isinstance(err, EndpointConnectionError):
        return ('Couldn\'t reach MSI\'s storage. Check your internet connection; '
                'if it still fails, try the UMN VPN.')
    if isinstance(err, ClientError):
        code = err.response.get('Error', {}).get('Code', '')
        if code in ('InvalidAccessKeyId', 'SignatureDoesNotMatch'):
            return ('MSI didn\'t accept your keys (%s). Enter them again:  %s setup --keys'
                    % (code, launcher()))
        if code in ('AccessDenied', '403', 'Forbidden'):
            return ('Your keys work, but you don\'t have access to the bucket %s yet. '
                    'Send Prof. Dan Keefe your MSI user name and ask to be added.' % bucket)
        if code in ('NoSuchBucket', '404', 'NotFound'):
            return 'The bucket %s doesn\'t exist. Tell Prof. Dan Keefe.' % bucket
        return 'MSI returned an error: %s' % code
    return 'Unexpected error: %s' % err


def cmd_check(args):
    rerun_in_venv()
    client, bucket, endpoint = s3_client()
    say('Testing %s at %s ...' % (bucket, endpoint))
    try:
        r = client.list_objects_v2(Bucket=bucket, MaxKeys=1)
    except Exception as err:  # explain() maps the ones people hit
        fail('FAILED. ' + explain(err, bucket))
    say('OK: connected, and you can read the bucket.')
    if r.get('KeyCount', 0):
        say()
        say('Download a folder with, for example:')
        say('  %s pull topbrain-2025/derived/cases/ct_008' % launcher())


# ------------------------------------------------------------------ add ----

def cmd_add(args):
    if len(args) != 2:
        fail('Usage: %s add <source-folder> <destination-relative-to-steersight-data-root>\n'
             'Example: %s add ~/scans/ct_011 topbrain-2025/derived/cases/ct_011'
             % (launcher(), launcher()))
    src = os.path.abspath(os.path.expanduser(args[0]))
    dest_rel = args[1].replace('\\', '/').strip('/')
    dest = os.path.join(ROOT, *dest_rel.split('/'))
    if not os.path.isdir(src):
        fail('Not a folder: ' + src)
    if os.path.abspath(dest) == ROOT or dest_rel.startswith(('.', 'tools')):
        fail('Pick a data folder inside the repository, such as '
             'topbrain-2025/derived/cases/ct_011.')
    if os.path.exists(dest) and os.path.abspath(src) != os.path.abspath(dest):
        fail('%s already exists. To update it, change the files there and run:\n'
             '  %s add %s %s' % (dest_rel, launcher(), dest_rel, dest_rel))
    say('Only de-identified research data or phantom data may go here: no patient')
    say('records and nothing with protected health information (PHI).')
    if input('Is %s free of PHI? [y/N] ' % src).strip().lower() not in ('y', 'yes'):
        fail('Nothing was added.')
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        say('Copying into %s ...' % dest_rel)
        shutil.copytree(src, dest)
    if dvc('add', dest, cwd=ROOT).returncode:
        fail('dvc add failed; the messages above say why.')
    say('Uploading to MSI ...')
    if dvc('push', dest + '.dvc', cwd=ROOT).returncode:
        fail('The upload failed. Run "%s check" to test your connection, then\n'
             'run "%s push %s.dvc" to try again.' % (launcher(), launcher(), dest_rel))
    top = dest_rel.split('/')[0]
    say()
    say('Uploaded. Now save the pointer file in git:')
    say('  git commit -m "%s: <what it is and how it was made>"' % dest_rel)
    say('  git pull --rebase && git push')
    if not os.path.exists(os.path.join(ROOT, top, 'README.md')):
        say()
        say('Also add %s/README.md: what the dataset is, its license and how to '
            'cite it (see topbrain-2025/README.md).' % top)


# --------------------------------------------------------------- access ----

USER_RE = re.compile(r'^[a-z0-9][a-z0-9._-]*$')


def read_access():
    readers, writers = set(), set()
    if not os.path.exists(ACCESS_FILE):
        fail('No access list at %s. It\'s in the private repository\n'
             'steersight/steersight-admin; clone it next to this folder:\n'
             '  git clone https://github.com/steersight/steersight-admin.git %s\n'
             '(or set SDATA_ACCESS_FILE to where access.txt is).'
             % (ACCESS_FILE, os.path.dirname(ACCESS_FILE)))
    with open(ACCESS_FILE) as f:
        for n, line in enumerate(f, 1):
            line = line.split('#', 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 2 or parts[1] not in ('read', 'write') or not USER_RE.match(parts[0]):
                fail('%s line %d: expected "<msi user name> read|write  # who"'
                     % (ACCESS_FILE, n))
            (writers if parts[1] == 'write' else readers).add(parts[0])
    return readers, writers


def build_policy(bucket, readers, writers):
    arns = lambda users: sorted(PRINCIPAL.format(user=u) for u in users)
    everyone = readers | writers
    statements = []
    if everyone:
        statements += [
            {'Sid': 'ProjectList', 'Effect': 'Allow',
             'Principal': {'AWS': arns(everyone)},
             'Action': ['s3:ListBucket'], 'Resource': ['arn:aws:s3:::' + bucket]},
            {'Sid': 'ProjectRead', 'Effect': 'Allow',
             'Principal': {'AWS': arns(everyone)},
             'Action': ['s3:GetObject'], 'Resource': ['arn:aws:s3:::%s/*' % bucket]}]
    if writers:
        statements.append(
            {'Sid': 'ProjectWrite', 'Effect': 'Allow',
             'Principal': {'AWS': arns(writers)},
             'Action': ['s3:PutObject'], 'Resource': ['arn:aws:s3:::%s/*' % bucket]})
    return {'Version': '2012-10-17', 'Statement': statements}


def cmd_access(args):
    rerun_in_venv()
    from botocore.exceptions import ClientError
    readers, writers = read_access()
    client, bucket, _ = s3_client()
    want = build_policy(bucket, readers, writers)
    try:
        have = json.loads(client.get_bucket_policy(Bucket=bucket)['Policy'])
    except ClientError as err:
        if err.response.get('Error', {}).get('Code') != 'NoSuchBucketPolicy':
            fail('Reading the current policy failed. ' + explain(err, bucket))
        have = None
    show = lambda p: json.dumps(p, indent=2, sort_keys=True).splitlines()
    say('%d people can read, %d of them can also upload (%s).'
        % (len(readers | writers), len(writers), ACCESS_FILE))
    if have is not None and show(have) == show(want):
        say('The bucket policy already matches. Nothing to do.')
        return
    say('\nChanges to the bucket policy:')
    for line in difflib.unified_diff(show(have) if have else [], show(want),
                                     'current', 'access.txt', lineterm=''):
        say('  ' + line)
    if '--apply' not in args:
        say('\nNothing changed yet. To apply:  %s access --apply' % launcher())
        return
    if not want['Statement']:
        client.delete_bucket_policy(Bucket=bucket)
    else:
        try:
            client.put_bucket_policy(Bucket=bucket, Policy=json.dumps(want))
        except ClientError as err:
            fail('Applying the policy failed. ' + explain(err, bucket) +
                 '\n(Only the bucket\'s owner can change its policy.)')
    say('\nApplied.')
    where = os.path.dirname(ACCESS_FILE)
    git = lambda *a: subprocess.run(['git', '-C', where, *a], capture_output=True, text=True).stdout.strip()
    if git('status', '--porcelain', '--', 'access.txt'):
        say('Now commit and push access.txt in %s, so the record matches the bucket.' % where)
    elif git('log', '--oneline', '@{u}..HEAD', '--', 'access.txt'):
        say('Now push your commit of access.txt in %s, so the record matches.' % where)
    else:
        say('access.txt is already committed and pushed, so the record matches.')


# ----------------------------------------------------------------- main ----

def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help', 'help'):
        say(__doc__.split('\n', 2)[2].strip().replace('    sdata ', '    ' + launcher() + ' '))
        return
    cmd, rest = args[0], args[1:]
    commands = {'setup': cmd_setup, 'check': cmd_check, 'add': cmd_add, 'access': cmd_access}
    if cmd in commands:
        commands[cmd](rest)
    else:  # anything else is a DVC command: pull, push, status, ...
        sys.exit(dvc(*args).returncode)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        fail('Stopped.', 130)
