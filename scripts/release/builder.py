"""Build private native sources, redact diagnostics and stage signed packages for this run."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from artifacts import bundle_directory
from common import ReleaseError
from windows_signing import signing_session, take_credentials


def build_release(publisher, run, platform, arch):
    credentials = take_credentials()
    key = os.environ.pop('RELEASE_UPDATE_PRIVATE_KEY', '')
    if not key.strip():
        raise ReleaseError('missing update signing key')
    record = publisher.reservation(run)
    if record['status'] != 'reserved':
        raise ReleaseError('build requires a fresh reserved run')
    if not any((row['platform'], row['arch']) == (platform, arch) for row in record['matrix']):
        raise ReleaseError('target does not match reservation')
    env = {name: value for name, value in os.environ.items()
           if not name.startswith(('R2_', 'ACTIONS_')) and not name.endswith('_TOKEN') and name not in {
               'RELEASE_WINDOWS_SIGNING_DIR', 'RELEASE_WINDOWS_SIGNING_SESSION',
               'GITHUB_ENV', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_PATH', 'GITHUB_STEP_SUMMARY',
               'DEVELOPER_ID_P12_BASE64', 'DEVELOPER_ID_P12_PASSWORD',
               'NOTARY_APPLE_ID', 'NOTARY_APP_SPECIFIC_PASSWORD', 'APPLE_TEAM_ID',
               'RELEASE_BASELINES_JSON', 'RELEASE_BASELINES_FILE',
               'MYGO_UPDATER_PRIVATE_KEY', 'TINYMD_UPDATE_PRIVATE_KEY', 'TINYMD_UPDATE_PRIVATE_KEY_PATH',
           }}
    source = Path('.private-source').resolve()
    if subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True, env=env).strip() != record['sourceSha']:
        raise ReleaseError('source checkout SHA mismatch')
    workspace = Path('.release-output').resolve()
    workspace.mkdir(exist_ok=True)
    packages = workspace / 'packages'
    packages.mkdir(exist_ok=True)
    if any(packages.iterdir()):
        raise ReleaseError('package output must be empty before a fresh build')
    baselines = workspace / 'baselines'
    baselines.mkdir(exist_ok=True)
    baseline_data = publisher.baseline(run, platform, arch, baselines)
    env['RELEASE_WORKSPACE'] = str(workspace)
    if platform == 'macos':
        env['RELEASE_DMG_LAYOUT'] = str(Path(__file__).with_name('dmg_layout.py').resolve())
    baseline_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix='release-baselines-', suffix='.json', dir=workspace,
                                         delete=False, mode='w', encoding='utf-8') as baseline_file:
            baseline_path = Path(baseline_file.name)
            json.dump(baseline_data, baseline_file, ensure_ascii=False)
        env['RELEASE_BASELINES_FILE'] = str(baseline_path.resolve())
        command = [sys.executable, str(source / 'scripts/release/build.py'), '--platform', platform, '--arch', arch,
                   '--update-version', record['updateVersion'], '--display-version', record['displayVersion'],
                   '--build-seq', str(record['buildSeq']), '--channel', record['channel'], '--output-dir', str(packages), '--update-key-stdin']
        signing = signing_session(env, credentials, source, workspace) if platform == 'windows' else nullcontext()
        with signing, (workspace / 'private-build.log').open('wb') as log:
            result = subprocess.run(command, cwd=source, env=env, input=key.encode('utf-8'),
                                    stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            diagnostic = (workspace / 'private-build.log').read_bytes()
            for line in key.splitlines():
                if line.strip():
                    diagnostic = diagnostic.replace(line.strip().encode('utf-8'), b'[REDACTED]')
            sensitive = {**os.environ, **env, **credentials}
            for name, value in sensitive.items():
                if value and (name in credentials or name == 'RELEASE_WINDOWS_SIGNING_SESSION'
                              or any(token in name for token in ('KEY', 'TOKEN', 'PASSWORD', 'SECRET', 'BASE64', 'OTP'))):
                    diagnostic = diagnostic.replace(value.encode(), b'[REDACTED]')
            log_key = f'debug/{publisher.prefix}/{run}/{platform}-{arch}/private-build.log'
            publisher.store.put(log_key, diagnostic, True)
            print('Build exited ' + str(result.returncode) + '; private diagnostic: ' + log_key)
            raise ReleaseError('private source build failed')
        bundle = bundle_directory(packages)
        publisher.prepare(record, {'platform': platform, 'arch': arch}, bundle)
        publisher.stage(run, platform, arch, bundle)
    finally:
        if baseline_path is not None:
            baseline_path.unlink(missing_ok=True)
