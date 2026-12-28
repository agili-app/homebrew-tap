"""Set up the Darwin compiler tools and run the existing unsigned entry in iDroid."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile

from common import ReleaseError, updater_protocol
from signing_tools import download

ROOT = Path('.release-tools').resolve()
GUEST = '/work/workspace'
ARM = 'aarch64-apple-darwin'
DARWIN = {
    'arm64': [ARM],
    'x86_64': [ARM, 'x86_64-apple-darwin'],
    'universal': [ARM, 'x86_64-apple-darwin'],
}


def unpack(url, checksum, dest, *, component=None):
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / 'download'
        source.write_bytes(download(url, checksum))
        with tarfile.open(source) as archive:
            archive.extractall(dest if not component else folder, filter='data')
        if component:
            tree, = Path(folder).glob('*/' + component)
            shutil.copytree(tree, dest, dirs_exist_ok=True, symlinks=True)


def prepare_rust(source, arch):
    release = tomllib.loads((source / 'rust-toolchain.toml').read_text())['toolchain']['channel']
    if release != '1.100.1':
        raise ReleaseError('update the pinned Darwin toolchain manifest')
    manifest = download(f'https://static.rust-lang.org/dist/channel-rust-{release}.toml',
                        '5b7037aed7436905b9c8ebc5af92554df9e045408a294a8f08f216ff7687d273')
    packages = tomllib.loads(manifest.decode())['pkg']
    for name in ('rustc', 'cargo', 'rust-std'):
        for host in DARWIN[arch] if name == 'rust-std' else [ARM]:
            row = packages[name]['target'][host]
            unpack(row['xz_url'], row['xz_hash'], ROOT / 'rust',
                   component=name if name != 'rust-std' else f'rust-std-{host}')
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / 'xcodegen.zip'
        archive.write_bytes(download('https://api.github.com/repos/yonaskolb/XcodeGen/releases/assets/478866069',
                                     '4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806'))
        with zipfile.ZipFile(archive) as zip_file:
            zip_file.extractall(ROOT)
        (ROOT / 'xcodegen/bin/xcodegen').chmod(0o755)


def prepare(source, info):
    ROOT.mkdir(exist_ok=True)
    unpack('https://api.github.com/repos/astral-sh/python-build-standalone/releases/assets/887282153',
           '31560ea435133f1f81691492e56a84471e618ce242a835eb87e24c79c57c993c', ROOT)
    if updater_protocol(info['product']) == 'gpui':
        prepare_rust(source, info['arch'])
    else:
        unpack('https://go.dev/dl/go1.27.5.darwin-arm64.tar.gz',
               'fc3e42ad253316ca380b8c79650e5949a2070035240bcba14020400eef19d2b0', ROOT)


def build(command, source, env, info, stream):
    # Dependency downloads and Node generators can run natively on Linux. Only the working tree
    # is shared with the guest. The wrapper forwards neither the host environment nor credentials.
    tools = GUEST + '/.release-tools'
    values = {k: env[k] for k in ('RELEASE_UPDATE_PUBLIC_KEY', 'DEVELOPMENT_TEAM')}
    values['RELEASE_WORKSPACE'] = GUEST + '/.release-output'
    options = dict(env=env, cwd=source, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT)
    if updater_protocol(info['product']) == 'mygo':
        env['GOMODCACHE'] = str(ROOT / 'gomod')
        subprocess.run(['python3', 'scripts/release/prepare.py'], **options, check=True)
        subprocess.run(['go', 'mod', 'download'], **options, check=True)
        # MyGO sets per-arch CGO_CFLAGS itself. Pass the guest SDK through CC for both compile and link.
        guest_setup = ['SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"', 'export SDKROOT',
                       'export CC="clang -isysroot $SDKROOT" CXX="clang++ -isysroot $SDKROOT"']
        values.update(GOMODCACHE=tools + '/gomod', GOTOOLCHAIN='local', METRIX_RELEASE_PREPARED='1',
                      GOPROXY='https://proxy.golang.org', GOSUMDB='sum.golang.org')
    else:
        env['CARGO_HOME'] = str(ROOT / 'cargo-home')
        subprocess.run(['cargo', 'fetch', '--locked'], **options, check=True)
        # Xcode build phases can start with a clean environment and look for $HOME/.cargo/bin.
        guest_setup = [f'ln -s {tools}/cargo-home "$HOME/.cargo"',
                       f'ln -s {tools}/rust/bin "$HOME/.cargo/bin"']
        values.update(CARGO_HOME=tools + '/cargo-home', CARGO=tools + '/rust/bin/cargo', RUSTC=tools + '/rust/bin/rustc')
    args = ['python3', 'scripts/release/build.py', *command[2:-1], GUEST + '/.release-output/input']
    script = '\n'.join([
        'set -eu',
        # Headless launchd sets HOME but XcodeGen also requires USER.
        'export USER=root LOGNAME=root',
        'cd /work/workspace/.private-source',
        f'export PATH="{tools}/python/bin:{tools}/go/bin:{tools}/rust/bin:{tools}/xcodegen/bin:$PATH"',
        *[f'export {name}={shlex.quote(value)}' for name, value in values.items()],
        *guest_setup,
        'exec ' + shlex.join(args),
    ])
    return subprocess.run(['bash', env['XCODE_RUNNER'], '--root', env['XCODE_ROOT'], '--ikernel',
                           env['XCODE_KERNEL'], '--timeout', '17000', '--', '/bin/bash', '-c', script], **options)


if __name__ == '__main__':
    prepare(Path('.private-source'), {'product': os.environ['PRODUCT'], 'arch': os.environ['ARCH']})
