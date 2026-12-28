"""Compile a fixed checkout without signing keys or bucket credentials."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from http.client import HTTPSConnection
from urllib.parse import urlsplit

from common import ReleaseError, encoded, run_cli
from transfer import WORK, report


def upload(url, data):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or not parsed.hostname.endswith('.r2.cloudflarestorage.com'):
        raise ReleaseError('unexpected upload origin')
    connection = HTTPSConnection(parsed.hostname, timeout=300)
    try:
        connection.request('PUT', parsed.path + '?' + parsed.query, data, {'If-None-Match': '*'})
        with connection.getresponse() as response:
            if response.status != 200:
                raise ReleaseError(f'private upload failed (HTTP {response.status})')
    finally:
        connection.close()


def main():
    path = WORK / 'grant.json'
    grant = json.loads(path.read_bytes())
    path.unlink()
    info = grant['info']
    source = Path('.private-source').resolve()
    if subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip() != info['sourceSha']:
        raise ReleaseError('source checkout SHA mismatch')
    env = {k: v for k, v in os.environ.items() if not k.startswith(('R2_', 'ACTIONS_', 'CERTUM_', 'NOTARY_', 'DEVELOPER_ID_'))
           and not k.endswith(('_TOKEN', '_PRIVATE_KEY')) and k not in
           {'GITHUB_ENV', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_PATH', 'GITHUB_STEP_SUMMARY'}}
    env['RELEASE_WORKSPACE'] = str(WORK)
    out = WORK / 'input'
    out.mkdir()
    command = [sys.executable, str(source / 'scripts/release/build.py'), '--unsigned',
               '--platform', info['platform'], '--arch', info['arch'], '--update-version', info['updateVersion'],
               '--display-version', info['displayVersion'], '--build-seq', str(info['buildSeq']),
               '--channel', info['channel'], '--output-dir', str(out)]
    log = WORK / 'private-build.log'
    with log.open('wb') as stream:
        if info['platform'] == 'macos':
            import macos_build
            try:
                result = macos_build.build(command, source, env, info, stream)
            except subprocess.CalledProcessError as exc:
                result = exc
        else:
            result = subprocess.run(command, cwd=source, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        diagnostic = log.read_bytes()
        for url in grant['urls'].values():
            diagnostic = diagnostic.replace(url.encode(), b'[REDACTED]')
        for k, v in os.environ.items():
            if v and any(word in k for word in ('KEY', 'TOKEN', 'PASSWORD', 'SECRET', 'BASE64', 'OTP')):
                diagnostic = diagnostic.replace(v.encode(), b'[REDACTED]')
        upload(grant['urls']['log'], diagnostic)
        raise ReleaseError('build failed, see private diagnostics')
    (out / 'identity.json').write_bytes(encoded(info))
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:') as archive:
        for child in sorted(out.iterdir()):
            archive.add(child, arcname=child.name)
    data = buffer.getvalue()
    upload(grant['urls']['input'], data)
    report(info['platform'], info['arch'], data)


if __name__ == '__main__':
    run_cli(main)
