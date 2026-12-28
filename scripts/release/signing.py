"""Trusted finalization of a detached build. Never load app code or app configuration."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlparse

from common import PRODUCTS, ReleaseError, encoded, run_cli, updater_protocol
import apple_signing
import macos_package
import signing_tools
from transfer import WORK, unpack
import windows_package
import windows_signing

SRC = WORK / 'input'
OUT = WORK / 'packages'


def run(*args, **options):
    result = subprocess.run(args, capture_output=True, **options)
    if result.returncode:
        raise ReleaseError(f'{Path(args[0]).name} {args[1]} failed (exit {result.returncode})')


def require_file(path):
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise ReleaseError('missing required input: ' + path.name)
    return path


def check_tar(path, exe):
    with tarfile.open(require_file(path), 'r:gz') as archive:
        members = archive.getmembers()
        if (sorted(p.name for p in members) != sorted([exe, 'THIRD_PARTY_NOTICES.txt'])
                or not all(p.isfile() and p.size > 0 for p in members)
                or not archive.getmember(exe).mode & 0o111):
            raise ReleaseError('invalid Linux package')


def layout(info, protocol):
    system, arch = info['platform'], info['arch']
    bundle = PRODUCTS[info['product']]['bundle']
    name = bundle['name']
    if protocol == 'gpui':
        stage = SRC
        for suffix in (() if system == 'macos' else ('', '-cli')):
            base = f'TinyMD-{info["updateVersion"]}-{system}-{arch}{suffix}'
            if system == 'windows':
                windows_package.pe_machine(require_file(stage / (base + '.exe')), arch)
            else:
                check_tar(stage / (base + '.tar.gz'), 'tinymd' if suffix else 'TinyMD')
    else:
        target = {'macos': 'darwin'}.get(system, system) + '-' + ('amd64' if arch == 'x86_64' else arch)
        stage = SRC / target
        require_file(SRC / 'CHANGELOG.md')
        if system != 'macos':
            if any(not re.fullmatch(r'[\w .-]+', p.name) for p in stage.iterdir()):
                raise ReleaseError('unexpected installed filename')
            files = set(require_file(stage / '.mygo-files').read_text(encoding='utf-8').splitlines())
            if files | {'.mygo-files'} != {p.name for p in stage.iterdir()}:
                raise ReleaseError('installed tree does not match MyGO file list')
        if system == 'windows':
            for path in (stage / (name + '.exe'), stage / 'MetrixFileActions/MetrixExplorer.dll',
                         stage / 'MetrixFileActions/MetrixShareTarget.exe', SRC / 'widgets/MetrixWidgetProvider.exe'):
                windows_package.pe_machine(require_file(path), arch)
            require_file(SRC / 'icon.png')
        elif system == 'linux':
            require_file(stage / 'metrix-bar')
    if system == 'macos':
        require_file(SRC / 'background.tiff')
        if protocol == 'mygo' and {p.name for p in stage.iterdir()} != {name + '.app'}:
            raise ReleaseError('unexpected macOS update entry')
        return stage, macos_package.layout(stage / (name + '.app'), info, bundle['identifier'], bundle['minimum'])
    return stage, None


@contextmanager
def unpacked(path, system, temporary):
    if system == 'macos':
        yield macos_package.extract_app(path, temporary)
    else:
        temporary.mkdir()
        with tarfile.open(path, 'r:gz') as archive:
            member = archive.getmember('TinyMD')
            if not member.isfile():
                raise ReleaseError('missing executable in signed archive')
            archive.extract(member, temporary, filter='data')
        yield temporary / 'TinyMD'


def gpui(context, catalog, code, private, public, credentials):
    info = context['info']
    version, system = info['updateVersion'], info['platform']
    base = f'TinyMD-{version}-{system}-{info["arch"]}'
    fmt = {'macos': 'dmg', 'windows': 'exe', 'linux': 'tar.gz'}[system]
    payload = OUT / f'{base}.{fmt}'
    if code:
        macos_package.package(code, SRC / 'background.tiff', payload, credentials)
        minimum = PRODUCTS[info['product']]['bundle']['minimum']
    else:
        cli = OUT / f'{base}-cli.{fmt}'
        for path in (payload, cli):
            shutil.copy2(SRC / path.name, path)
        if system == 'windows':
            windows_package.sign([payload, cli], credentials)
            minimum, cli_minimum = 'Windows 10 1803', 'Windows 10'
        else:
            cli_minimum = 'Ubuntu 24.04 (glibc 2.39)'
            minimum = cli_minimum + '; Wayland or X11'
        catalog['artifacts'].append(dict(path=cli.name, kind='installer', role='cli', format=fmt,
                                         minimumSystemVersion=cli_minimum))
    tool = WORK / ('minisign.exe' if system == 'windows' else 'minisign')

    def sign(path):
        signature = path.with_name(path.name + '.minisig')
        with tempfile.TemporaryDirectory() as temp:
            key = Path(temp) / 'key'
            with key.open('xb') as stream:
                key.chmod(0o600)
                stream.write(private)
            run(tool, '-S', '-s', key, '-m', path, '-t', f'version:{version} build:{info["buildSeq"]}', '-x', signature)
        run(tool, '-V', '-P', public, '-m', path, '-x', signature)
        return signature.name

    asset = dict(path=payload.name, kind='installer', format=fmt, updater=True, signaturePath=sign(payload),
                 minimumSystemVersion=minimum, deltas=[])
    catalog['artifacts'].append(asset)
    old = [item for item in context['baselines'] if item['format'] == fmt][:3]
    if old and system != 'windows':
        with unpacked(payload, system, WORK / 'new') as new:
            for i, item in enumerate(old):
                run(tool, '-V', '-P', public, '-m', item['path'], '-x', item['signaturePath'])
                with unpacked(item['path'], system, WORK / f'old-{i}') as previous:
                    delta = OUT / (base + f'.from-{i}.delta')
                    run(WORK / 'make_delta', previous, new, item['updateVersion'], version, delta, '--verify')
                    asset['deltas'].append(dict(path=delta.name, signaturePath=sign(delta), format='files-bsdiff-v1',
                                                 **{'from': item['updateVersion']}))


def linux_installers(info, artifacts):
    for manager in ('', 'nautilus', 'thunar', 'dolphin'):
        prefix = 'metrix-bar' + ('-' + manager if manager else '')
        cpu = 'amd64' if info['arch'] == 'x86_64' else info['arch']
        version = info['updateVersion'].replace('-', '~', 1)
        path = require_file(SRC / f'{prefix}_{version}_{cpu}.deb')
        shutil.copyfile(path, OUT / path.name)
        if manager:
            artifacts.append(dict(kind='companion', format='deb', role='file-actions-' + manager, path=path.name))
        else:
            artifacts.append(dict(kind='installer', format='deb', path=path.name))


def mygo(context, catalog, stage, code, private, public, credentials):
    info, base = context['info'], context['base']
    system, version = info['platform'], info['updateVersion']
    target = stage.name
    cpu = target.split('-')[1]
    tool = WORK / ('package.exe' if system == 'windows' else 'package')
    bundle = PRODUCTS[info['product']]['bundle']
    config = dict(name=bundle['name'], identifier=bundle['identifier'], version=version, buildSeq=info['buildSeq'],
                  urlSchemes=['metrixbar'], fileAssociations=[dict(ext=['bar'], name='Metrix Dashboard', role='Editor')],
                  updates=dict(publicKey=public, url=base + '/feeds/' + info['channel'], deltas=3))
    artifacts = catalog['artifacts']
    if system == 'windows':
        artifacts.extend(windows_package.package_extensions(WORK, stage, info, credentials))
        env = os.environ.copy()
        config['icon'] = str(SRC / 'icon.png')
        config['windows'] = dict(installerInclude=str(WORK / 'installer.nsh'),
            signCommand=subprocess.list2cmdline([sys.executable, str(Path(windows_signing.__file__).resolve()), 'sign']) + ' %1')
        (WORK / 'packaging.json').write_bytes(encoded(config))
        with windows_signing.signing_session(env, credentials, WORK):
            run(tool, 'installer', target, cwd=WORK, env=env)
        installer = require_file(OUT / f'metrix-bar-setup-{version}-{cpu}.exe')
        windows_signing.verify([installer])
        artifacts.append(dict(path=installer.name, kind='installer', format='exe', minimumSystemVersion='10'))
    elif code:
        dmg = OUT / (f'metrix-bar-{version}' + ('' if cpu == 'universal' else '-' + cpu) + '.dmg')
        macos_package.package(code, SRC / 'background.tiff', dmg, credentials)
        artifacts.append(dict(path=dmg.name, kind='installer', format='dmg', minimumSystemVersion=bundle['minimum']))
    else:
        linux_installers(info, artifacts)
    shutil.copyfile(SRC / 'CHANGELOG.md', WORK / 'CHANGELOG.md')
    (WORK / 'packaging.json').write_bytes(encoded(config))
    baselines = WORK / 'baselines.json'
    baselines.write_bytes(encoded(context['baselines']))
    env = dict(os.environ, MYGO_UPDATER_PRIVATE_KEY_STDIN='1', RELEASE_BASELINES_FILE=str(baselines))
    run(tool, 'archive', target, cwd=WORK, input=private, env=env)
    manifest = stage / f'update-{target}.json'
    native = json.loads(manifest.read_bytes())

    def collect(item):
        name = Path(urlparse(item['url']).path).name
        if not item.get('signature2') or not re.fullmatch(r'[A-Za-z0-9._-]+', name):
            raise ReleaseError('missing native signature or invalid filename')
        shutil.move(require_file(stage / name), OUT / name)
        signature = name + '.sig'
        (OUT / signature).write_text(item['signature'] + '\n', encoding='utf-8')
        return dict(path=name, signaturePath=signature)

    deltas = [dict(collect(d), **{'from': d['from']}) for d in native.get('deltas', [])]
    artifacts.append(dict(collect(native), kind='installer' if system == 'linux' else 'update',
                          format='tar.gz', updater=True, deltas=deltas))
    previous = {item['updateVersion']: item['url'] for item in context['baselines'] if item['format'] == 'tar.gz'}
    for item in native.get('previous', []):
        item['url'] = previous[item['version']]
    (OUT / manifest.name).write_bytes(encoded(native))
    catalog['mygoManifestPath'] = manifest.name


def main():
    private = os.environ.pop('RELEASE_UPDATE_PRIVATE_KEY', '').strip()
    credentials = windows_signing.take_credentials()
    context = json.loads((WORK / 'context.json').read_bytes())
    info = context['info']
    protocol = updater_protocol(info['product'])
    system = info['platform']
    native = 'linux' if system == 'macos' else system
    if platform.system().lower() != native:
        raise ReleaseError('unexpected signing host')
    if system == 'macos':
        credentials = apple_signing.take_credentials()
        sys.path.insert(0, str(Path('.release-tools/xcode').resolve()))
    if sys.argv[1:] == ['prepare']:
        archive = WORK / 'unsigned.tar'
        unpack(archive.read_bytes(), SRC, system)
        archive.unlink()
    if (SRC / 'identity.json').read_bytes() != encoded(info):
        raise ReleaseError('build input does not match the reservation')
    stage, code = layout(info, protocol)
    metadata = json.loads(require_file(SRC / 'release.json').read_bytes())
    if not isinstance(metadata.get('notes'), str) or not metadata['notes'].strip():
        raise ReleaseError('missing release notes')
    if sys.argv[1:] == ['prepare']:
        if system == 'macos':
            apple_signing.prepare()
        if protocol == 'gpui':
            signing_tools.prepare_gpui(WORK, native, bool(context['baselines']))
        else:
            signing_tools.prepare_mygo(WORK, native)
        return
    public = os.environ.get('RELEASE_UPDATE_PUBLIC_KEY', '').strip()
    if sys.argv[1:] != ['sign'] or not public or not private:
        raise ReleaseError('sign requires the configured update key pair')
    OUT.mkdir()
    catalog = {k: info[k] for k in ('product', 'platform', 'arch', 'updateVersion', 'buildSeq')}
    catalog.update(schemaVersion=1, notes=metadata['notes'], artifacts=[])
    if protocol == 'gpui':
        catalog['changelog'] = metadata['changelog']
        gpui(context, catalog, code, private.encode() + b'\n', public, credentials)
    else:
        mygo(context, catalog, stage, code, private.encode(), public, credentials)
    (OUT / 'artifacts.json').write_bytes(encoded(catalog))


if __name__ == '__main__':
    run_cli(main)
