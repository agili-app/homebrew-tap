"""Developer ID signing and App Store Connect notarization on the isolated Linux runner."""
import base64
from contextlib import contextmanager
import io
import os
from pathlib import Path
import plistlib
import subprocess
import tarfile
import tempfile

from common import ReleaseError
from signing_tools import download
from transfer import WORK

TOOL = WORK / 'rcodesign'


def prepare():
    data = download('https://api.github.com/repos/indygreg/apple-platform-rs/releases/assets/209933442',
                    '4af92c87ddf52f5f2d1258a3b4e56c7dcb8f1b2468df744976c5f139e031961f')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        binary, = [entry for entry in archive if entry.isfile() and Path(entry.name).name == 'rcodesign']
        TOOL.write_bytes(archive.extractfile(binary).read())
    TOOL.chmod(0o700)


def run(command, *args):
    result = subprocess.run([TOOL, command, *args], capture_output=True, stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ReleaseError(f'rcodesign {command} failed (exit {result.returncode})')
    return result.stdout


def take_credentials():
    return {name: os.environ.pop(name, '') for name in (
        'DEVELOPER_ID_P12_BASE64', 'DEVELOPER_ID_P12_PASSWORD', 'NOTARY_ASC_KEY_ID',
        'NOTARY_ASC_ISSUER_ID', 'NOTARY_ASC_PRIVATE_KEY')}


@contextmanager
def session(credentials):
    from cross_macos.signing import NotaryConfig

    if not all(credentials.values()):
        raise ReleaseError('missing Developer ID or Apple Notary API credentials')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        certificate, password, key, config = (root / name for name in ('sign.p12', 'password', 'key.p8', 'api.json'))
        certificate.write_bytes(base64.b64decode(credentials['DEVELOPER_ID_P12_BASE64'].strip(), validate=True))
        password.write_bytes(credentials['DEVELOPER_ID_P12_PASSWORD'].encode())
        key.write_bytes(base64.b64decode(credentials['NOTARY_ASC_PRIVATE_KEY'].strip(), validate=True))
        run('encode-app-store-connect-api-key', '--output-path', config,
            credentials['NOTARY_ASC_ISSUER_ID'], credentials['NOTARY_ASC_KEY_ID'], key)
        key.unlink()
        yield (['--p12-file', certificate, '--p12-password-file', password, '--for-notarization'],
               NotaryConfig(api_key_path=str(config), rcodesign_bin=str(TOOL)))


def seal(layout, options, workspace):
    for path, rights in layout:
        args = list(options)
        # Keep independently sealed helpers and extensions. A versioned framework needs a recursive seal.
        if path.suffix == '.app':
            args.append('--shallow')
        if rights:
            entitlements = workspace / 'signing.plist'
            entitlements.write_bytes(plistlib.dumps(rights))
            args.extend(['--entitlements-xml-file', entitlements])
        run('sign', *args, path)


def executable(path):
    if path.suffix == '.framework':
        return path / 'Versions/A' / path.stem
    if path.is_dir():
        return path / 'Contents/MacOS' / path.stem
    return path


def check_signature(signature, rights):
    team = os.environ['DEVELOPMENT_TEAM']
    identity = os.environ['MACOS_SIGNING_IDENTITY']
    directory, cms = signature['code_directory'], signature['cms']
    signer, = cms['signers']
    if (directory.get('team_name') != team or 'RUNTIME' not in directory['flags']
            or not signer.get('signature_verifies') or not signer.get('time_stamp_token')
            or not identity.startswith('Developer ID Application: ')
            or not any(cert['subject'].startswith(f'CN={identity},') and cert.get('apple_team_id') == team
                       and cert.get('chains_to_apple_root_ca') for cert in cms['certificates'])):
        raise ReleaseError('unexpected Developer ID signature, runtime or timestamp')
    xml = '\n'.join(signature.get('entitlements_plist', []))
    if (plistlib.loads(xml.encode()) if xml else {}) != rights:
        raise ReleaseError('incorrect code entitlements')


def verify(layout):
    import yaml
    from cross_macos.verify import verify_bundle

    verify_bundle(layout[-1][0], require_signed=True, rcodesign_bin=str(TOOL))
    for path, rights in layout:
        entries = yaml.safe_load(run('print-signature-info', executable(path)))
        if not entries:
            raise ReleaseError('missing Mach-O signature')
        for entry in entries:
            check_signature(entry['entity']['mach_o']['signature'], rights)
