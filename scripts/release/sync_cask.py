#!/usr/bin/env python3
"""Regenerate Homebrew and Scoop manifests from stable metadata on latest main."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from common import PRODUCTS, ReleaseError, run_cli, validate_minimum_system_version, validate_packages
from storage import R2
from sync_scoop import scoop_paths, update_scoop


# Homebrew's MacOSVersion::SYMBOLS; publishing runs on Linux without Homebrew.
MACOS_RELEASES = {
    11: 'big_sur',
    12: 'monterey',
    13: 'ventura',
    14: 'sonoma',
    15: 'sequoia',
    26: 'tahoe',
    27: 'golden_gate',
}


def macos_requirement(minimum):
    version = validate_minimum_system_version(minimum)
    major = version[0]
    symbol = MACOS_RELEASES.get(major)
    if symbol is None:
        raise ReleaseError(f'unsupported Homebrew macOS minimum {minimum}; update MACOS_RELEASES from Homebrew MacOSVersion::SYMBOLS')
    requirement = f'  depends_on macos: :{symbol}'
    if any(version[1:]):
        requirement = (f'  # macOS {minimum} required; Homebrew allows {major}.0+, but macOS <{minimum} is rejected by LSMinimumSystemVersion on launch.\n'
                       + requirement)
    return requirement


def cask_paths(homebrew):
    return [f'Casks/{entry["token"]}.rb' for entry in homebrew]


def update_cask(checkout, homebrew, release):
    mac = [a for a in release['downloads'] if a['platform'] == 'macos' and a['format'] in {'dmg', 'zip'} and a.get('role', 'gui') == 'gui']
    universal = [a for a in mac if a['arch'] == 'universal']
    native = [next(a for a in mac if a['arch'] == arch) for arch in ('arm64', 'x86_64') if any(a['arch'] == arch for a in mac)]
    chosen = native if len(native) == 2 else universal[:1] or native
    if not chosen:
        raise ReleaseError('stable release has no macOS Cask installer')
    minimums = [a.get('minimumSystemVersion') for a in chosen]
    minimum = max(minimums, key=validate_minimum_system_version)
    for entry in homebrew:
        render_cask(checkout / f'Casks/{entry["token"]}.rb', entry, release, chosen, minimum)


def asset_config(assets):
    if assets[0]['arch'] == 'universal':
        asset = assets[0]
        return f'  sha256 "{asset["sha256"]}"\n\n  url "{asset["url"]}"'
    return '\n'.join(
        f'  on_{"arm" if a["arch"] == "arm64" else "intel"} do\n'
        f'    sha256 "{a["sha256"]}"\n    url "{a["url"]}"\n  end'
        for a in assets
    )


def platform_block(platform, text):
    return f'  on_{platform} do\n' + '\n'.join('  ' + line if line else '' for line in text.splitlines()) + '\n  end'


def render_cask(path, entry, release, chosen, minimum):
    token = entry['token']
    macos_spec = entry['macos']
    linux_spec = entry.get('linux')
    linux = []
    if linux_spec:
        linux_role = linux_spec.get('role', 'gui')
        linux = [a for a in release['downloads']
                 if a['platform'] == 'linux' and a['format'] == 'tar.gz'
                 and a['arch'] in {'arm64', 'x86_64'} and a.get('role', 'gui') == linux_role]
        for required_role in linux_spec.get('requireRoles', []):
            role_arches = {a['arch'] for a in release['downloads']
                           if a['platform'] == 'linux' and a['format'] == 'tar.gz'
                           and a.get('role', 'gui') == required_role and a['arch'] in {'arm64', 'x86_64'}}
            linux = [a for a in linux if a['arch'] in role_arches]
        linux = [next(a for a in linux if a['arch'] == arch)
                 for arch in ('arm64', 'x86_64') if any(a['arch'] == arch for a in linux)]

    requirement = macos_requirement(minimum)
    if chosen[0]['arch'] != 'universal' and len(chosen) == 1:
        requirement += f'\n  depends_on arch: :{chosen[0]["arch"]}'
    mac_conflict = '\n'.join(f'  conflicts_with cask: "{c}"' for c in macos_spec.get('conflictsWithCask', []))
    mac_artifact_lines = []
    if macos_spec.get('app'):
        mac_artifact_lines.append(f'  app "{macos_spec["app"]}"')
    if macos_spec.get('binary'):
        mac_artifact_lines.append(f'  binary "{macos_spec["binary"]}"')
    mac_artifacts = '\n'.join(mac_artifact_lines)
    if bundle := macos_spec.get('zapBundleId'):
        mac_artifacts += (f'\n\n  zap trash: [\n'
                          f'    "~/Library/Application Support/{bundle}",\n'
                          f'    "~/Library/Caches/{bundle}",\n'
                          f'    "~/Library/Preferences/{bundle}.plist",\n'
                          f'    "~/Library/Saved Application State/{bundle}.savedState",\n  ]')
    metadata = f'  name "{entry["name"]}"\n  desc "{entry["desc"]}"\n  homepage "{entry["homepage"]}"'
    common = []
    if entry.get('autoUpdates'):
        common.append('  auto_updates true')
    for conflict in entry.get('conflictsWithCask', []):
        common.append(f'  conflicts_with cask: "{conflict}"')
    if linux:
        mac = '\n\n'.join(filter(None, [asset_config(chosen), requirement, mac_conflict, mac_artifacts]))
        linux_parts = [asset_config(linux)]
        if len(linux) == 1:
            linux_parts.append(f'  depends_on arch: :{linux[0]["arch"]}')
        if deps := linux_spec.get('dependsOnCask'):
            linux_parts.append('\n'.join(f'  depends_on cask: "{dep}"' for dep in deps))
        linux_binary = (f'  binary "{linux_spec["binary"]}", target: "{linux_spec["binaryTarget"]}"'
                        if linux_spec.get('binaryTarget') else f'  binary "{linux_spec["binary"]}"')
        linux_parts.append(linux_binary)
        body = '\n\n'.join(filter(None, [metadata, '\n'.join(common), platform_block('macos', mac),
                                         platform_block('linux', '\n\n'.join(linux_parts))]))
    else:
        body = '\n\n'.join(filter(None, [asset_config(chosen), metadata,
                                         '\n'.join([requirement, *common, *([mac_conflict] if mac_conflict else [])]),
                                         mac_artifacts]))
    path.write_text(f'cask "{token}" do\n  version "{release["displayVersion"]}"\n\n{body}\nend\n')


def git(directory, *args, check=True):
    return subprocess.run(['git', '-C', str(directory), *args], check=check,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def sync(product, stable_reader, remote='origin', branch='main', attempts=3):
    # An isolated checkout avoids resetting the workflow's scripts/private outputs.
    remote_url = git(Path.cwd(), 'remote', 'get-url', remote).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='agili-packages-') as temporary:
        checkout = Path(temporary)
        git(checkout, 'init')
        git(checkout, 'remote', 'add', 'origin', remote_url)
        # Resolve checkout's includeIf credentials before forwarding to the isolated checkout.
        auth = git(Path.cwd(), 'config', '--includes', '--get-regexp', r'^http\..*\.extraheader$', check=False)
        for line in auth.stdout.splitlines():
            key, value = line.split(' ', 1)
            git(checkout, 'config', key, value)
        git(checkout, 'config', 'user.name', 'Agili')
        git(checkout, 'config', 'user.email', 'git@agili.app')
        for _ in range(attempts):
            git(checkout, 'fetch', 'origin', branch)
            git(checkout, 'checkout', '-B', 'cask-sync', 'FETCH_HEAD')
            stable, packages = stable_reader()
            if stable is None:
                raise ReleaseError('stable metadata missing')
            if packages is None:
                raise ReleaseError('stable package manifest config missing')
            packages = validate_packages(packages, product)
            update_cask(checkout, packages['homebrew'], stable)
            update_scoop(checkout, packages['scoop'], stable)
            filenames = cask_paths(packages['homebrew']) + scoop_paths(packages['scoop'])
            git(checkout, 'add', *filenames)
            if git(checkout, 'diff', '--cached', '--quiet', '--', *filenames, check=False).returncode == 0:
                return 'unchanged'
            git(checkout, 'commit', '-m', f'chore(packages): sync stable {product} release')
            if git(checkout, 'push', 'origin', f'HEAD:refs/heads/{branch}', check=False).returncode == 0:
                return 'updated'
        raise ReleaseError('Package manifest push failed after bounded fetch/regenerate retries')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--product', required=True, choices=PRODUCTS)
    args = parser.parse_args()
    store = R2()
    prefix = PRODUCTS[args.product]['prefix']
    def stable():
        data, _ = store.get(f'{prefix}/release-info.json')
        control, _ = store.get(f'{prefix}/control.json', True)
        release = json.loads(data)['channels']['stable'] if data else None
        packages = json.loads(control).get('stablePackages') if control else None
        return release, packages
    print('Package manifest sync: ' + sync(args.product, stable))


if __name__ == '__main__':
    run_cli(main)
