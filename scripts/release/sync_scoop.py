#!/usr/bin/env python3
"""Render Scoop manifests from the same stable metadata used by Homebrew."""
import json

from common import ReleaseError


def scoop_paths(scoop):
    return [f'bucket/{entry["token"]}.json' for entry in scoop]


def update_scoop(checkout, scoop, release):
    windows = [a for a in release['downloads']
               if a['platform'] == 'windows' and a['format'] == 'exe'
               and a['arch'] in {'arm64', 'x86_64'}]
    assets_by_role = {
        role: {arch: next(a for a in windows if a['arch'] == arch and a.get('role', 'gui') == role)
               for arch in ('arm64', 'x86_64')
               if any(a['arch'] == arch and a.get('role', 'gui') == role for a in windows)}
        for role in ('gui', 'cli')
    }
    rendered = {}
    for entry in scoop:
        token = entry['token']
        asset_specs = entry['assets']
        arches = [arch for arch in ('arm64', 'x86_64')
                  if all(arch in assets_by_role[spec['role']] for spec in asset_specs)]
        if not arches:
            raise ReleaseError(f'stable release has no Windows Scoop assets for {token}')
        architecture = {}
        for arch in arches:
            urls = [f'{assets_by_role[spec["role"]][arch]["url"]}#/{spec["urlSuffix"]}' for spec in asset_specs]
            hashes = [assets_by_role[spec['role']][arch]['sha256'] for spec in asset_specs]
            config = ({'url': urls[0], 'hash': hashes[0]}
                      if len(asset_specs) == 1 else {'url': urls, 'hash': hashes})
            architecture['arm64' if arch == 'arm64' else '64bit'] = config
        manifest = {
            'version': f'{release["displayVersion"]}.{release["buildSeq"]}',
            'description': entry['description'],
            'homepage': entry['homepage'],
            'license': entry.get('license', 'Proprietary'),
            'architecture': architecture,
        }
        for field in ('bin', 'shortcuts', 'pre_install', 'uninstaller'):
            if field in entry:
                manifest[field] = entry[field]
        rendered[f'bucket/{token}.json'] = json.dumps(manifest, indent=4) + '\n'
    # Validate every variant before writing so missing GUI/CLI assets leave no partial set.
    for filename, content in rendered.items():
        path = checkout / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')
