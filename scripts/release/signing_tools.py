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
    'linux': ('https://api.github.com/repos/jedisct1/minisign/releases/assets/220886623',
                '9a599b48ba6eb7b1e80f12f36b94ceca7c00b7a5173c95c3efc88d9822957e73'),
    'windows': ('https://api.github.com/repos/jedisct1/minisign/releases/assets/220886631',
                '37b600344e20c19314b2e82813db2bfdcc408b77b876f7727889dbd46d539479'),
}


# config.go and nsis.go must match each other and the module's language helpers.
# Keep the two active release lines separate. Never compile a go.mod from the app.
MYGO_MODULES = {
    (
        '0902b2b4f00ebedbe65fd885bd95c9ef125fa29abd01309b4aa2677417b7bfbe',
        '4bfc25db8a0a9458299a9e8d4a391656f75f6e9384aaf1ef3ec41473137b72ce',
    ): ('v1.0.0-beta.15', 'h1:td46pVP1Sg49AETthIay9Dy0QLgZqptZaue7WibU0Dc='),
    (
        '60fdc750e4774ddf8a0934175839c5ac0d37958a731351888613e8ff09e23aa1',
        'ac64705be2859dc49247daa6fbad509b7a810975981148c68ce98c415732286c',
    ): ('v1.0.0-beta.17', 'h1:j5qlbPG6rjBNHrcHi6UmhK7o+hPoP+S8a2549vn6LSw='),
}
MYGO_FILES = {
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
    config = (src / 'config.go').read_bytes()
    nsis = (src / 'nsis.go').read_bytes()
    module = MYGO_MODULES.get((digest(config), digest(nsis)))
    if module is None:
        raise ReleaseError('unapproved MyGO packaging tools: config.go and nsis.go')
    version, checksum = module
    patches = {name: checked(src / Path(name).name, expected) for name, expected in MYGO_FILES.items()}
    patches['cmd/mygo/config.go'] = config
    patches['cmd/mygo/nsis.go'] = nsis
    if system == 'windows':
        (work / 'installer.nsh').write_bytes(checked(src / 'installer.nsh', INSTALLER))
    env = dict(os.environ, CGO_ENABLED='0', GOWORK='off', GOENV='off', GOTOOLCHAIN='local')
    mod = json.loads(subprocess.check_output(
        ['go', 'mod', 'download', '-json', f'github.com/egoist/mygo@{version}'], cwd=work, env=env))
    if mod['Sum'] != checksum:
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
            exe.write_bytes(archive.read(f'minisign-win64/{arch}/minisign.exe'))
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
