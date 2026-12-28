"""Seal only the expected nested code, using entitlements owned by tap."""
import os
from pathlib import Path
import plistlib
import re
import subprocess
import shutil
import tempfile

import apple_signing
import dmg_layout

from common import ReleaseError, updater_protocol

GROUPS = 'com.apple.security.application-groups'
SANDBOX = 'com.apple.security.app-sandbox'
HOST_RIGHTS = ('cs.allow-unsigned-executable-memory', 'device.audio-input', 'personal-information.calendars',
               'personal-information.addressbook', 'automation.apple-events', 'personal-information.location')


def layout(app, info, identifier, minimum):
    from cross_macos.macho import inspect_macho, is_macho_file
    from cross_macos.signing import fix_bundle_permissions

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
    fix_bundle_permissions(app)
    expected_files = {(contents / name).resolve(strict=True) for name in binaries}
    actual = {p for p in contents.rglob('*') if p.is_file() and not p.is_symlink() and is_macho_file(p)}
    if actual != expected_files:
        raise ReleaseError('unexpected nested macOS code')
    for path in actual:
        if not os.access(path, os.X_OK) or set(inspect_macho(path).arches) != cpus:
            raise ReleaseError('invalid Mach-O architecture or permissions')
    return [*code, (app, host)]


def check_bundle(bundle, expected):
    data = plistlib.loads((bundle / 'Contents/Info.plist').read_bytes())
    if bundle.is_symlink() or any(data.get(key) != value for key, value in expected.items()):
        raise ReleaseError('unexpected macOS bundle identity or version: ' + bundle.name)


def extract_app(image, directory):
    # Both images have already passed Minisign verification. Ignore the absolute Applications link.
    reader = shutil.which('7zz') or shutil.which('7z')
    if not reader:
        raise ReleaseError('missing DMG reader')
    result = subprocess.run([reader, 'x', '-y', f'-o{directory}', str(image),
                             '*/TinyMD.app/*', 'TinyMD.app/*'], capture_output=True)
    matches = list(directory.rglob('TinyMD.app'))
    if result.returncode or len(matches) != 1 or not matches[0].is_dir() or matches[0].is_symlink():
        raise ReleaseError('cannot read TinyMD.app from signed DMG')
    return matches[0]


def image(app, background, dmg, work):
    from cross_macos.dmg import create_udzo_dmg
    from cross_macos.verify import verify_dmg

    contents = work / 'contents'
    shutil.copytree(app, contents / app.name, symlinks=True)
    dmg_layout.layout(contents, app.name, background, volume=app.stem)
    create_udzo_dmg(contents, dmg, volume_name=app.stem)
    verify_dmg(dmg)


def package(layout, background, dmg, credentials):
    from cross_macos.signing import notarize_and_staple
    from cross_macos.verify import verify_dmg

    app = layout[-1][0]
    with apple_signing.session(credentials) as (options, notary), tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        apple_signing.seal(layout, options, work)
        apple_signing.verify(layout)
        notarize_and_staple(app, notary)
        image(app, background, dmg, work)
        apple_signing.run('sign', *options, dmg)
        notarize_and_staple(dmg, notary)
        verify_dmg(dmg)
