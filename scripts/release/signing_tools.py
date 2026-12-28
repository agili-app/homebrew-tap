"""Prepare only pinned upstream tools, before any signing credential is installed."""
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
import zipfile

from common import ReleaseError, digest

MINISIGN = {
    # The 0.12 macOS binary is arm64-only. Use the universal 2.0.1 build with the same key format.
    'macos': ('https://api.github.com/repos/jedisct1/minisign/releases/assets/852230531',
                'ee31659a00637be255009ebfe056a3cd99d7fce08bc4e48dfdabf7e89c95aea6'),
    'linux': ('https://api.github.com/repos/jedisct1/minisign/releases/assets/220886623',
                '9a599b48ba6eb7b1e80f12f36b94ceca7c00b7a5173c95c3efc88d9822957e73'),
    'windows': ('https://api.github.com/repos/jedisct1/minisign/releases/assets/220886631',
                '37b600344e20c19314b2e82813db2bfdcc408b77b876f7727889dbd46d539479'),
}


# These are the only patched third-party files needed for the installer / updater.
# They travel as data. Never compile a directory or go.mod from the app.
MYGO_FILES = {
    'cmd/mygo/config.go': '0902b2b4f00ebedbe65fd885bd95c9ef125fa29abd01309b4aa2677417b7bfbe',
    'cmd/mygo/nsis.go': '4bfc25db8a0a9458299a9e8d4a391656f75f6e9384aaf1ef3ec41473137b72ce',
    'cmd/mygo/proc.go': '6907614b1d9cde22878c48dbe3285f2e23807c032a4327a1e9ee46a106b76250',
    'cmd/mygo/updates.go': '43f50dc5970e3bd503806564527aecb029ddf91848388adaf6979f100356ea15',
    'internal/update/update.go': '58d68e9f55ab8efc6c46c844d41029b39996b7314c66fd1670d241a98adb71da',
}
INSTALLER = 'fa46e82884891d2e8135eed17e2837be9833b4a0a658576d4d9e95e038f2d50d'


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ReleaseError('unapproved packaging tool: ' + path.name)
    return data


def prepare_mygo(work, system):
    src = work / 'input/tools'
    patches = {name: checked(src / Path(name).name, expected) for name, expected in MYGO_FILES.items()}
    if system == 'windows':
        (work / 'installer.nsh').write_bytes(checked(src / 'installer.nsh', INSTALLER))
    env = dict(os.environ, CGO_ENABLED='0', GOWORK='off', GOENV='off', GOTOOLCHAIN='local')
    mod = json.loads(subprocess.check_output(
        ['go', 'mod', 'download', '-json', 'github.com/egoist/mygo@v1.0.0-beta.15'], cwd=work, env=env))
    if mod['Sum'] != 'h1:td46pVP1Sg49AETthIay9Dy0QLgZqptZaue7WibU0Dc=':
        raise ReleaseError('unexpected MyGO module')
    root = work / 'mygo-src'
    shutil.copytree(mod['Dir'], root, copy_function=shutil.copyfile)
    for name, data in patches.items():
        (root / name).write_bytes(data)
    cli = root / 'cmd/mygo'
    cli.chmod(0o755)
    shutil.copyfile(Path(__file__).with_name('mygo_finish.go'), cli / 'finish.go')
    entry = cli / 'main.go'
    main = entry.read_text(encoding='utf-8')
    if main.count('func main() {') != 1:
        raise ReleaseError('unexpected MyGO entry')
    entry.write_text(main.replace('func main() {', '''func main() {
    if len(os.Args) == 3 && (os.Args[1] == "archive" || os.Args[1] == "installer") {
        if err := finish(); err != nil { fmt.Fprintln(os.Stderr, err); os.Exit(1) }
        return
    }
    if len(os.Args) != 3 || os.Args[1] != "sign-uninstaller" { os.Exit(2) }
'''), encoding='utf-8')
    tool = work / ('package.exe' if system == 'windows' else 'package')
    subprocess.run(['go', 'build', '-mod=readonly', '-trimpath', '-o', tool, './cmd/mygo'], cwd=root, env=env, check=True)


def download(url, expected):
    headers = ''
    if url.startswith('https://api.github.com/') and (token := os.getenv('GITHUB_TOKEN')):
        headers = f'header = "Authorization: Bearer {token}"\n'
    data = subprocess.run(['curl', '-q', '--proto-redir', '=https', '--config', '-', '--fail', '--location',
                           '--silent', '--show-error', '--header', 'Accept: application/octet-stream',
                           '--retry', '3', '--connect-timeout', '30', '--max-time', '180', url],
                          input=headers.encode(), stdout=subprocess.PIPE, check=True).stdout
    if digest(data) != expected:
        raise ReleaseError('release tool checksum mismatch')
    return data


def prepare_gpui(work, system, delta):
    arch = {'amd64': 'x86_64', 'x86_64': 'x86_64', 'arm64': 'aarch64', 'aarch64': 'aarch64'}[platform.machine().lower()]
    data = download(*MINISIGN[system])
    exe = work / ('minisign.exe' if system == 'windows' else 'minisign')
    if system == 'linux':
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
            exe.write_bytes(archive.extractfile(f'minisign-linux/{arch}/minisign').read())
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            exe.write_bytes(archive.read(f'minisign-win64/{arch}/minisign.exe' if system == 'windows' else 'minisign'))
    exe.chmod(0o700)
    if not delta or system == 'windows':
        return
    rev = 'a7343f3f3c168cf02c4e0f11fbaa462451c2a8e0'
    data = download('https://codeload.github.com/AprilNEA/gpui-updater/tar.gz/' + rev,
                    '5be8a2e42129995c3c5ce76598de8ad4c1100223117b947df65cdb445a69e2a8')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        archive.extractall(work, filter='data')
    root = work / ('gpui-updater-' + rev)
    subprocess.run(['rustup', 'toolchain', 'install', '1.100.1', '--profile', 'minimal', '--no-self-update'], check=True)
    subprocess.run(['rustup', 'run', '1.100.1', 'cargo', 'build', '--locked', '--release',
                    '-p', 'gpui-updater-core', '--features', 'delta', '--example', 'make_delta'], cwd=root, check=True)
    shutil.copy2(root / 'target/release/examples/make_delta', work / 'make_delta')
