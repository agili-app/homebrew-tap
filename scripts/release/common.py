"""Shared release constants, validation and safe CLI diagnostics."""
import hashlib
import json
import re
import sys
from urllib.parse import quote

from semver import Version

APPLE_CREDENTIALS = {
    'appleTeamId': 'APPLE_TEAM_ID',
    'notaryAppleId': 'NOTARY_APPLE_ID',
    'notaryPassword': 'NOTARY_APP_SPECIFIC_PASSWORD',
    'developerIdP12Base64': 'DEVELOPER_ID_P12_BASE64',
    'developerIdP12Password': 'DEVELOPER_ID_P12_PASSWORD',
    'signingIdentity': 'MACOS_SIGNING_IDENTITY',
}
PRODUCTS = {
    'tinymd': {
        'repo': 'miantiao-me/TinyMD.app',
        'prefix': 'tinymd-app',
        'bundle': {'name': 'TinyMD', 'identifier': 'app.agili.tinymd', 'minimum': '15.3'},
        'updater': 'gpui',
        'credentials': {
            **APPLE_CREDENTIALS,
            'updatePublicKey': 'TINYMD_UPDATE_PUBLIC_KEY',
            'updatePrivateKey': 'TINYMD_UPDATE_PRIVATE_KEY',
            'deployWebhookUrl': 'TINYMD_DEPLOY_WEBHOOK_URL',
        },
    },
    'metrix-bar': {
        'repo': 'miantiao-me/Metrix.Bar',
        'prefix': 'metrix-bar',
        'bundle': {'name': 'Metrix.Bar', 'identifier': 'bar.metrix', 'minimum': '13.0'},
        'updater': 'mygo',
        'credentials': {
            **APPLE_CREDENTIALS,
            'updatePublicKey': 'METRIX_UPDATE_PUBLIC_KEY',
            'updatePrivateKey': 'METRIX_UPDATE_PRIVATE_KEY',
            'deployWebhookUrl': 'METRIX_DEPLOY_WEBHOOK_URL',
        },
    },
}
DYNAMIC = 'public, max-age=300, s-maxage=300, must-revalidate'
IMMUTABLE = 'public, max-age=31536000, immutable'
RUNNERS = {'macos': {'macos-latest', 'macos-26', 'macos-15', 'macos-15-intel', 'macos-14'},
           'windows': {'windows-latest', 'windows-2025', 'windows-11-arm'},
           'linux': {'ubuntu-latest', 'ubuntu-24.04', 'ubuntu-24.04-arm'}}


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def public_artifact_url(base, relative_path, product_prefix=None):
    """Resolve an object key with a product-root base; two-argument calls stay relative."""
    if product_prefix is not None:
        if base.rsplit('/', 1)[-1] != product_prefix:
            raise ReleaseError('public download base must end with product prefix')
        if relative_path.startswith(('stable/' + product_prefix + '/', 'preview/' + product_prefix + '/')):
            base = base.rsplit('/', 1)[0]
        else:
            relative_path = relative_path.removeprefix(product_prefix + '/')
    return base + '/' + quote(relative_path, safe='/')


def digest(data):
    return hashlib.sha256(data).hexdigest()


class ReleaseError(Exception):
    """A diagnostic generated locally and safe to display in CI."""


def source_version(channel, branch_name, requested):
    """Validate the product branch before using its name in the GitHub API path."""
    if channel not in {'preview', 'stable'}:
        raise ReleaseError('invalid release channel')
    if branch_name == 'main':
        return requested
    if channel != 'preview' or not branch_name.startswith('v'):
        raise ReleaseError('only preview may use a vX.Y.Z product branch')
    base = branch_name[1:]
    if not base.isascii() or version(base).prerelease is not None:
        raise ReleaseError('preview branch must be vX.Y.Z')
    if requested and requested != base:
        raise ReleaseError('version must match the selected preview branch')
    return base


def approved_source(requested_sha, branch_name, branch):
    if (not re.fullmatch('[0-9a-f]{40}', requested_sha) or branch.get('name') != branch_name
            or branch.get('commit', {}).get('sha') != requested_sha):
        raise ReleaseError('source_ref must be the reviewed full SHA at the tip of the selected branch')
    return requested_sha


def run_cli(main):
    try:
        main()
    except ReleaseError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print('Release step failed (' + type(exc).__name__ + ').', file=sys.stderr)
        sys.exit(1)


def version(value):
    if not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-preview\.(0|[1-9]\d*))?', value):
        raise ReleaseError('invalid release version')
    return Version.parse(value)


def updater_protocol(product):
    protocol = PRODUCTS[product]['updater']
    if protocol not in {'gpui', 'mygo'}:
        raise ReleaseError('unsupported updater protocol')
    return protocol


def validate_build_seq(seq):
    if type(seq) is not int:
        raise ReleaseError('buildSeq must be an integer')
    if not 0 < seq <= 9999 * 10000:
        raise ReleaseError('buildSeq exceeds Apple version capacity')


def validate_minimum_system_version(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d+(?:\.\d+){0,2}', value):
        raise ReleaseError('invalid or missing macOS minimumSystemVersion')
    return tuple(int(n) for n in value.split('.'))


def targets(document):
    if document.get('schemaVersion') != 1:
        raise ReleaseError('unsupported platform schema')
    rows = document['targets']
    if not rows:
        raise ReleaseError('source owner has enabled no verified targets')
    seen = set()
    for row in rows:
        key = (row['platform'], row['arch'])
        if key in seen or row['platform'] not in RUNNERS or row['arch'] not in {'arm64', 'x86_64', 'universal'}:
            raise ReleaseError('invalid/duplicate platform target')
        if row['arch'] == 'universal' and row['platform'] != 'macos':
            raise ReleaseError('universal only supported on macOS')
        if row['runner'] not in RUNNERS[row['platform']]:
            raise ReleaseError('unsupported runner')
        seen.add(key)
    return rows


TOKEN_RE = re.compile(r'^[a-z0-9][a-z0-9-]*$')
SAFE_RUBY_STRING_RE = re.compile(r'^[^\r\n"\\]+$')
SAFE_FILENAME_RE = re.compile(r'^[A-Za-z0-9._-]+$')
CASK_REF_RE = re.compile(r'^(?:[a-z0-9-]+/[a-z0-9-]+/)?[a-z0-9][a-z0-9-]*$')
BUNDLE_ID_RE = re.compile(r'^[A-Za-z0-9.-]+$')


def _require_str(value, label, pattern=None):
    if not isinstance(value, str) or not value.strip():
        raise ReleaseError(f'invalid package {label}')
    if pattern and not pattern.fullmatch(value):
        raise ReleaseError(f'unsafe package {label}')
    return value


def _require_str_list(values, label, pattern=None):
    if not isinstance(values, list):
        raise ReleaseError(f'invalid package {label}')
    return [_require_str(item, label, pattern) for item in values]


def _require_token(token, product, seen, section):
    _require_str(token, f'{section} token', TOKEN_RE)
    if token != product and not token.startswith(product + '-'):
        raise ReleaseError(f'{section} token outside product namespace: {token}')
    if token in seen:
        raise ReleaseError(f'duplicate {section} token: {token}')
    seen.add(token)


def validate_packages(document, product):
    if not isinstance(document, dict) or document.get('schemaVersion') != 1:
        raise ReleaseError('unsupported packages schema')
    homebrew = document.get('homebrew')
    scoop = document.get('scoop')
    if not isinstance(homebrew, list) or not homebrew:
        raise ReleaseError('packages.homebrew must be a nonempty list')
    if not isinstance(scoop, list) or not scoop:
        raise ReleaseError('packages.scoop must be a nonempty list')

    seen_casks = set()
    for entry in homebrew:
        if not isinstance(entry, dict):
            raise ReleaseError('invalid homebrew package entry')
        _require_token(entry.get('token'), product, seen_casks, 'homebrew')
        _require_str(entry.get('name'), 'homebrew name', SAFE_RUBY_STRING_RE)
        _require_str(entry.get('desc'), 'homebrew desc', SAFE_RUBY_STRING_RE)
        homepage = _require_str(entry.get('homepage'), 'homebrew homepage', SAFE_RUBY_STRING_RE)
        if not homepage.startswith('https://'):
            raise ReleaseError('homebrew homepage must be HTTPS')
        if 'autoUpdates' in entry and not isinstance(entry['autoUpdates'], bool):
            raise ReleaseError('homebrew autoUpdates must be boolean')
        if 'conflictsWithCask' in entry:
            _require_str_list(entry['conflictsWithCask'], 'homebrew conflictsWithCask', CASK_REF_RE)
        macos = entry.get('macos')
        if not isinstance(macos, dict):
            raise ReleaseError('homebrew entry requires macos config')
        if not macos.get('app') and not macos.get('binary'):
            raise ReleaseError('homebrew macos config requires app or binary')
        if 'app' in macos:
            _require_str(macos['app'], 'homebrew macos.app', SAFE_RUBY_STRING_RE)
        if 'binary' in macos:
            _require_str(macos['binary'], 'homebrew macos.binary', SAFE_RUBY_STRING_RE)
        if 'zapBundleId' in macos:
            _require_str(macos['zapBundleId'], 'homebrew macos.zapBundleId', BUNDLE_ID_RE)
        if 'conflictsWithCask' in macos:
            _require_str_list(macos['conflictsWithCask'], 'homebrew macos.conflictsWithCask', CASK_REF_RE)
        if 'linux' in entry:
            linux = entry['linux']
            if not isinstance(linux, dict):
                raise ReleaseError('invalid homebrew linux config')
            if linux.get('role', 'gui') not in {'gui', 'cli'}:
                raise ReleaseError('invalid homebrew linux.role')
            _require_str(linux.get('binary'), 'homebrew linux.binary', SAFE_RUBY_STRING_RE)
            if 'binaryTarget' in linux:
                _require_str(linux['binaryTarget'], 'homebrew linux.binaryTarget', SAFE_RUBY_STRING_RE)
            if 'requireRoles' in linux:
                roles = _require_str_list(linux['requireRoles'], 'homebrew linux.requireRoles')
                if any(r not in {'gui', 'cli'} for r in roles):
                    raise ReleaseError('invalid homebrew linux.requireRoles')
            if 'dependsOnCask' in linux:
                _require_str_list(linux['dependsOnCask'], 'homebrew linux.dependsOnCask', CASK_REF_RE)

    seen_scoop = set()
    for entry in scoop:
        if not isinstance(entry, dict):
            raise ReleaseError('invalid scoop package entry')
        _require_token(entry.get('token'), product, seen_scoop, 'scoop')
        _require_str(entry.get('description'), 'scoop description')
        homepage = _require_str(entry.get('homepage'), 'scoop homepage')
        if not homepage.startswith('https://'):
            raise ReleaseError('scoop homepage must be HTTPS')
        _require_str(entry.get('license', 'Proprietary'), 'scoop license')
        assets = entry.get('assets')
        if not isinstance(assets, list) or not assets:
            raise ReleaseError('scoop entry requires nonempty assets')
        for asset in assets:
            if not isinstance(asset, dict) or asset.get('role') not in {'gui', 'cli'}:
                raise ReleaseError('invalid scoop asset role')
            _require_str(asset.get('urlSuffix'), 'scoop asset urlSuffix', SAFE_FILENAME_RE)
        for field in ('bin', 'shortcuts'):
            if field in entry:
                rows = entry[field]
                if not isinstance(rows, list) or not rows:
                    raise ReleaseError(f'invalid scoop {field}')
                for pair in rows:
                    if not isinstance(pair, list) or len(pair) != 2 or any(not isinstance(x, str) or not x.strip() for x in pair):
                        raise ReleaseError(f'invalid scoop {field} entry')
        if 'pre_install' in entry:
            _require_str(entry['pre_install'], 'scoop pre_install')
        if 'uninstaller' in entry:
            uninstaller = entry['uninstaller']
            if not isinstance(uninstaller, dict) or not uninstaller.get('script'):
                raise ReleaseError('invalid scoop uninstaller')
            _require_str_list(uninstaller['script'], 'scoop uninstaller.script')
    return document
