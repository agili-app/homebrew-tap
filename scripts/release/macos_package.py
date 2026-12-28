"""Seal only the expected nested code, using entitlements owned by tap."""
from contextlib import contextmanager
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile
import time

from common import ReleaseError, updater_protocol

GROUPS = 'com.apple.security.application-groups'
SANDBOX = 'com.apple.security.app-sandbox'
HOST_RIGHTS = ('cs.allow-unsigned-executable-memory', 'device.audio-input', 'personal-information.calendars',
               'personal-information.addressbook', 'automation.apple-events', 'personal-information.location')


def run(*args):
    completed = subprocess.run(args, capture_output=True)
    if completed.returncode:
        raise ReleaseError(f'macOS packaging failed: {Path(args[0]).name} {args[1]} (exit {completed.returncode})')


def layout(app, info, identifier, minimum):
    team = os.environ['DEVELOPMENT_TEAM']
    if not re.fullmatch(r'[A-Z0-9]{10}', team):
        raise ReleaseError('invalid team')
    contents = app / 'Contents'
    host = {}
    if updater_protocol(info['product']) == 'gpui':
        extensions = [('TinyMDPreview', 'Preview', 'shared', 'TinyMDAppGroupID')]
        code = [(contents / 'Frameworks/TinyMDCore.framework', {}), (contents / 'Helpers/tinymd', {})]
        binaries = ['Helpers/tinymd', 'Frameworks/TinyMDCore.framework/TinyMDCore']
    else:
        extensions = [('MetrixWidgets', 'widgets', 'widgets', 'MetrixWidgetAppGroup'),
                      ('MetrixFinder', 'finder', 'files', 'MetrixFileActionsAppGroup'),
                      ('MetrixShare', 'share', 'share', 'MetrixShareAppGroup')]
        host = {'com.apple.security.' + key: True for key in HOST_RIGHTS}
        media = 'Resources/SystemMedia/MediaRemoteAdapter.framework'
        binaries = ['Frameworks/libmetrixbar.dylib', 'Resources/MetrixWidgetUsage.dylib', 'Resources/WidgetRefresh']
        code = [(contents / name, {}) for name in binaries[:2] + [media]]
        code.append((contents / binaries[2], {**host, GROUPS: [f'{team}.{identifier}.widgets']}))
        binaries.append(media + '/Versions/A/MediaRemoteAdapter')
    seq = info['buildSeq'] - 1
    versions = {'CFBundleShortVersionString': info['displayVersion'],
                'CFBundleVersion': f'{seq // 10000 + 1}.{seq // 100 % 100}.{seq % 100}'}
    expected = {**versions, 'CFBundleIdentifier': identifier, 'LSMinimumSystemVersion': minimum,
                'CFBundleExecutable': app.stem}
    binaries.append('MacOS/' + app.stem)
    if set(app.rglob('*.appex')) != {contents / 'PlugIns' / (name + '.appex') for name, *_ in extensions}:
        raise ReleaseError('unexpected app extension list')
    for name, suffix, group, key in extensions:
        address = f'{team}.{identifier}.{group}'
        expected[key] = address
        rights = {GROUPS: [address], SANDBOX: True}
        if name == 'TinyMDPreview':
            rights['com.apple.security.files.user-selected.read-only'] = True
        host.setdefault(GROUPS, []).append(address)
        ext = contents / 'PlugIns' / (name + '.appex')
        check_bundle(ext, {**versions, 'CFBundleIdentifier': f'{identifier}.{suffix}', key: address,
                           'CFBundleExecutable': name})
        binaries.append(f'PlugIns/{name}.appex/Contents/MacOS/{name}')
        code.append((ext, rights))
    check_bundle(app, expected)
    cpus = {'arm64', 'x86_64'} if info['arch'] == 'universal' else {info['arch']}
    for name in binaries:
        path = contents / name
        if (not path.is_file() or not os.access(path, os.X_OK) or
                set(subprocess.check_output(['lipo', '-archs', path], text=True).split()) != cpus):
            raise ReleaseError('invalid Mach-O architecture or permissions')
    return [*code, (app, host)]


def check_bundle(bundle, expected):
    data = plistlib.loads((bundle / 'Contents/Info.plist').read_bytes())
    if bundle.is_symlink() or any(data.get(key) != value for key, value in expected.items()):
        raise ReleaseError('unexpected macOS bundle identity or version: ' + bundle.name)


def seal(path, rights, identity, workspace):
    args = ['codesign', '--force', '--sign', identity, '--options', 'runtime', '--timestamp']
    if rights:
        entitlements = workspace / 'signing.plist'
        entitlements.write_bytes(plistlib.dumps(rights))
        args.extend(['--entitlements', entitlements])
    run(*args, path)
    run('codesign', '--verify', '--strict', path)
    details = subprocess.check_output(['codesign', '-dvvvv', path], stderr=subprocess.STDOUT, text=True)
    for tag in ('Authority=Developer ID Application', 'TeamIdentifier=' + os.environ['DEVELOPMENT_TEAM'],
                'Timestamp=', 'runtime'):
        if tag not in details:
            raise ReleaseError('missing Developer ID signature attributes')
    ent = subprocess.check_output(['codesign', '-d', '--xml', '--entitlements', '-', path], stderr=subprocess.PIPE)
    if (plistlib.loads(ent) if ent.strip() else {}) != rights:
        raise ReleaseError('incorrect code entitlements')


def staple(action, path):
    for attempt in range(5):
        proc = subprocess.run(['xcrun', 'stapler', action, path], capture_output=True)
        if proc.returncode == 0:
            return
        if attempt == 4 or not re.search(rb'NSURLErrorDomain\s+Code=-1005(?!\d)', proc.stdout + proc.stderr):
            raise ReleaseError('notarization ticket ' + action + ' failed')
        time.sleep(2 ** (attempt + 1))


def notarize(submit, path):
    run('xcrun', 'notarytool', 'submit', submit, '--keychain-profile', os.environ['MACOS_NOTARY_KEYCHAIN_PROFILE'],
        '--keychain', os.environ['MACOS_NOTARY_KEYCHAIN'], '--wait')
    staple('staple', path)
    staple('validate', path)


@contextmanager
def mounted(image, directory, writable=False):
    directory.mkdir()
    run('hdiutil', 'attach', '-readwrite' if writable else '-readonly', '-noautoopen', '-nobrowse',
        '-mountpoint', directory, image)
    try:
        yield directory
    finally:
        run('hdiutil', 'detach', directory)


def package(layout, background, dmg):
    app = layout[-1][0]
    identity = os.environ['MACOS_SIGNING_IDENTITY']
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        for path, rights in layout:
            seal(path, rights, identity, work)
        run('codesign', '--verify', '--deep', '--strict', app)
        archive = work / 'app.zip'
        run('ditto', '-c', '-k', '--keepParent', app, archive)
        notarize(archive, app)
        run('spctl', '--assess', '--type', 'execute', app)
        contents = work / 'contents'
        contents.mkdir()
        run('ditto', app, contents / app.name)
        (contents / 'Applications').symlink_to('/Applications', target_is_directory=True)
        size = sum(p.stat().st_size for p in app.rglob('*') if not p.is_symlink() and p.is_file())
        rw = work / 'staging.dmg'
        run('hdiutil', 'create', '-volname', app.stem, '-srcfolder', contents, '-format', 'UDRW',
            '-size', f'{size * 6 // 5 // (1 << 20) + 257}m', rw)
        with mounted(rw, work / 'rw', True) as mount:
            run(sys.executable, Path(__file__).with_name('dmg_layout.py'), '--background', background, mount, app.name)
        run('hdiutil', 'convert', rw, '-format', 'UDZO', '-o', dmg)
        run('codesign', '--force', '--timestamp', '--sign', identity, dmg)
        notarize(dmg, dmg)
        run('spctl', '--assess', '--type', 'open', '--context', 'context:primary-signature', dmg)
        with mounted(dmg, work / 'check') as mount:
            staple('validate', mount / app.name)
            run('spctl', '--assess', '--type', 'execute', mount / app.name)
