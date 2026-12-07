#!/usr/bin/env python3
"""sdata: set up and use a lab data repository (DVC + MSI Tier 2 storage).

The same file serves ivlab/vis-data and steersight/steersight-data; each
repository's .dvc/config names its bucket. Run it through the launchers at
the repository root: ./sdata on macOS and Linux, .\\sdata (sdata.cmd) in
PowerShell or cmd on Windows.

    sdata setup              one-time setup: Python environment, MSI keys, test
    sdata setup --keys       enter new MSI keys
    sdata setup --shared     (once per lab computer) let every account use this folder
    sdata check              test the connection to the bucket
    sdata ls [folder]        list the datasets, their sizes and which you've downloaded
    sdata pull <dataset-folder-in-repo> ...
                             download folders listed by "sdata ls"
                             (any command not listed here goes to DVC)
    sdata add <source-folder> <destination-relative-to-repo-root>
                             copy a folder in, track it and upload it, e.g.
                             sdata add ~/Downloads/brain-atlas brain-atlas-2024/raw

Everything it installs goes in .venv inside this repository (git ignores it).
Your MSI keys go in your own account's ~/.aws/credentials, under the profile
"msi" (shared by every lab data repository), never in this folder, so several
people can share one checkout on a lab computer, each with their own keys.
For scripts, setup also takes the keys from SDATA_ACCESS_KEY and
SDATA_SECRET_KEY.
"""
import getpass
import hashlib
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
REMOTE = 'msi'
PROFILE = 'msi'          # the AWS profile; .dvc/config names it too
OLD_PROFILES = ('steersight',)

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


def bucket_url():
    """The remote's URL, read straight from .dvc/config (no DVC needed)."""
    with open(os.path.join(ROOT, '.dvc', 'config')) as f:
        m = re.search(r'^\s*url\s*=\s*(\S+)', f.read(), re.M)
    return m.group(1) if m else '(no remote in .dvc/config)'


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


def profile_keys(profile=PROFILE):
    ini = read_ini(aws_files()[0])
    if ini.has_section(profile):
        return (ini.get(profile, 'aws_access_key_id', fallback=''),
                ini.get(profile, 'aws_secret_access_key', fallback=''))
    return '', ''


def migrate_old_profile():
    """Copies keys saved under an earlier profile name ("steersight") to "msi",
    so one set of MSI keys serves every lab data repository."""
    if all(profile_keys()):
        return
    for old in OLD_PROFILES:
        keys = profile_keys(old)
        if all(keys):
            save_keys(*keys, quiet=True)
            return


def save_keys(access, secret, quiet=False):
    """Saves the keys for this computer account only, in the AWS profile
    .dvc/config names, so a checkout shared by several people never holds
    anyone's keys."""
    profile = PROFILE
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
    if not quiet:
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
    say('Data setup for %s\n' % bucket_url())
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
                    'Ask Prof. Dan Keefe to add you to the dfk group in MyMSI (or, if you\'re '
                    'already in it, to re-share the bucket).' % bucket)
        if code in ('NoSuchBucket', '404', 'NotFound'):
            return 'The bucket %s doesn\'t exist. Tell Prof. Dan Keefe.' % bucket
        return 'MSI returned an error: %s' % code
    return 'Unexpected error: %s' % err


def cmd_check(args):
    rerun_in_venv()
    client, bucket, endpoint = s3_client()
    say('Testing %s at %s ...' % (bucket, endpoint))
    try:
        client.list_objects_v2(Bucket=bucket, MaxKeys=1)
    except Exception as err:  # explain() maps the ones people hit
        fail('FAILED. ' + explain(err, bucket))
    say('OK: connected, and you can read the bucket.')
    first = next(tracked(), None)
    say()
    if first:
        say('See what\'s here with "%s ls", and download a folder with, for example:'
            % launcher())
        say('  %s pull %s' % (launcher(), first[0]))
    else:
        say('Nothing is tracked here yet; add data with "%s add".' % launcher())


# ------------------------------------------------------------------- ls ----

def human_size(n):
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if n < 1000 or unit == 'TB':
            return ('%d %s' if unit == 'B' else '%.1f %s') % (n, unit)
        n /= 1000.0


def is_other_repo(path):
    """True for a folder that's a separate git repository inside this one,
    such as steersight-data cloned inside vis-data."""
    return os.path.abspath(path) != ROOT and os.path.exists(os.path.join(path, '.git'))


def nested_repos():
    return sorted(d for d in os.listdir(ROOT)
                  if not d.startswith('.') and is_other_repo(os.path.join(ROOT, d)))


def tracked():
    """Yields (path, size, nfiles) for each .dvc pointer file in the repository,
    read from git's copy, so it needs no network and no download. Separate
    repositories inside this one are skipped; they have their own sdata."""
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith('.')
                             and not is_other_repo(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            if not name.endswith('.dvc'):
                continue
            text = open(os.path.join(dirpath, name), encoding='utf-8').read()
            size = re.search(r'^\s*size:\s*(\d+)', text, re.M)
            nfiles = re.search(r'^\s*nfiles:\s*(\d+)', text, re.M)
            path = os.path.relpath(os.path.join(dirpath, name[:-4]), ROOT)
            yield (path.replace(os.sep, '/'), int(size.group(1)) if size else 0,
                   int(nfiles.group(1)) if nfiles else 1)


def cmd_ls(args):
    prefix = args[0].replace('\\', '/').strip('/') if args else ''
    rows = [r for r in tracked()
            if not prefix or r[0] == prefix or r[0].startswith(prefix + '/')]
    others = [d for d in nested_repos() if not prefix or d == prefix.split('/')[0]]
    if not rows and not others:
        fail('Nothing tracked%s. Run "git pull" to get the latest list.'
             % (' under ' + prefix if prefix else ''))
    if not rows and prefix:
        fail('%s is a separate repository. List it from there:  cd %s; %s ls'
             % (others[0], others[0], launcher()))
    if not rows:
        say('Nothing is tracked in this repository yet; add data with "%s add".'
            % launcher())
        for d in others:
            say('%s/ is a separate data repository: cd %s, then %s ls.' % (d, d, launcher()))
        return
    width = max(len(r[0]) for r in rows)
    total = 0
    for path, size, nfiles in rows:
        here = os.path.exists(os.path.join(ROOT, *path.split('/')))
        total += size
        say(('%-*s  %9s  %5d file%s  %s' % (width, path, human_size(size), nfiles,
                                           ' ' if nfiles == 1 else 's',
                                           'downloaded' if here else '')).rstrip())
    say()
    say('%d folder%s, %s in all. Download one with:  %s pull <folder>'
        % (len(rows), '' if len(rows) == 1 else 's', human_size(total), launcher()))
    say('Each dataset\'s README.md says what it is and how to cite it.')
    for d in others:
        say('%s/ is a separate data repository: cd %s, then %s ls.' % (d, d, launcher()))


# ------------------------------------------------------------------ add ----

def cmd_add(args):
    if len(args) != 2:
        fail('Usage: %s add <source-folder> <destination-relative-to-repo-root>\n'
             'Example: %s add ~/Downloads/brain-atlas brain-atlas-2024/raw'
             % (launcher(), launcher()))
    src = os.path.abspath(os.path.expanduser(args[0]))
    dest_rel = args[1].replace('\\', '/').strip('/')
    dest = os.path.join(ROOT, *dest_rel.split('/'))
    if not os.path.isdir(src):
        fail('Not a folder: ' + src)
    if os.path.abspath(dest) == ROOT or dest_rel.startswith(('.', 'tools')):
        fail('Pick a data folder inside the repository, such as '
             '<dataset>/raw or <dataset>/derived/<part>.')
    part = ROOT
    for name in dest_rel.split('/')[:-1]:
        part = os.path.join(part, name)
        if is_other_repo(part):
            fail('%s is inside %s, a separate repository. Run its own sdata:\n'
                 '  cd %s; %s add ...' % (dest_rel, os.path.relpath(part, ROOT),
                                          os.path.relpath(part, ROOT), launcher()))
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
            'cite it.' % top)


# ----------------------------------------------------------------- main ----

def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help', 'help'):
        say(__doc__.split('\n', 2)[2].strip().replace('    sdata ', '    ' + launcher() + ' '))
        return
    cmd, rest = args[0], args[1:]
    migrate_old_profile()
    commands = {'setup': cmd_setup, 'check': cmd_check, 'ls': cmd_ls,
                'add': cmd_add}
    if cmd in commands:
        commands[cmd](rest)
    else:  # anything else is a DVC command: pull, push, status, ...
        sys.exit(dvc(*args).returncode)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        fail('Stopped.', 130)
