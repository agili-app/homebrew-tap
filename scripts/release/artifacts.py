"""Validate staged catalogs and adapt native updater artifacts."""
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
from urllib.parse import urlparse, unquote
import zipfile

from common import ReleaseError, digest, public_artifact_url, updater_protocol, version, validate_build_seq, validate_minimum_system_version


@dataclass
class PreparedTarget:
    files: dict[str, bytes]
    downloads: list[dict]
    updates: list[dict]
    companions: list[dict]
    assets: list[dict]
    native: dict | None
    notes: str
    changelog: list[dict] | None = None


def validate_changelog(entries):
    if entries is None:
        return None
    if not isinstance(entries, list) or not entries:
        raise ReleaseError('catalog changelog must be a nonempty list')
    result = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {'version', 'notes'}:
            raise ReleaseError('invalid catalog changelog entry')
        item_version, item_notes = entry['version'], entry['notes']
        if not isinstance(item_version, str) or not isinstance(item_notes, str) or not item_notes.strip():
            raise ReleaseError('catalog changelog entry requires version and nonempty notes')
        version(item_version)
        result.append({'version': item_version, 'notes': item_notes.strip()})
    return result


COMPANION_ROLE_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
COMPANION_FORMATS = {
    'windows': {'msix', 'zip'},
    'linux': {'deb', 'tar.gz'},
    'macos': {'zip', 'pkg', 'dmg'},
}


def validate_artifact(entry, platform):
    kind, fmt, role = entry['kind'], entry['format'], entry.get('role', 'gui')
    if kind == 'companion':
        if (not isinstance(role, str) or role in {'gui', 'cli'}
                or not COMPANION_ROLE_RE.fullmatch(role)
                or fmt not in COMPANION_FORMATS.get(platform, ())
                or entry.get('updater') or entry.get('deltas')):
            raise ReleaseError('invalid companion role/format or updater')
    elif kind not in {'installer', 'update'} or fmt not in {'dmg', 'zip', 'exe', 'tar.gz', 'deb', 'appimage'}:
        raise ReleaseError('invalid artifact kind/format')
    elif role not in {'gui', 'cli'} or (role == 'cli' and (kind == 'update' or entry.get('updater'))):
        raise ReleaseError('invalid artifact role or CLI updater')
    return role


def prepare_target(product, prefix, base, record, row, bundle):
    updater = updater_protocol(product)
    validate_build_seq(record.get('buildSeq'))
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        catalog = json.loads(archive.read('artifacts.json'))
        for key, expected in [('schemaVersion', 1), ('product', product),
                              ('platform', row['platform']), ('arch', row['arch']),
                              ('updateVersion', record['updateVersion'])]:
            if catalog.get(key) != expected:
                raise ReleaseError('catalog does not match reservation: ' + key)
        validate_build_seq(catalog.get('buildSeq'))
        if catalog['buildSeq'] != record['buildSeq']:
            raise ReleaseError('catalog does not match reservation: buildSeq')
        notes = catalog.get('notes')
        if notes is None and updater == 'mygo':
            notes = json.loads(archive.read(catalog['mygoManifestPath'])).get('notes')
        if not isinstance(notes, str) or not notes.strip():
            raise ReleaseError('catalog requires nonempty release notes')
        changelog = validate_changelog(catalog.get('changelog'))
        files, downloads, updates, companions, assets = {}, [], [], [], []
        def artifact(path):
            if not path or Path(path).is_absolute() or '..' in Path(path).parts or '\\' in path:
                raise ReleaseError('unsafe catalog path')
            data = archive.read(path)
            name = Path(path).name
            key = f'{record.get("artifactPrefix", prefix + "/releases")}/{record.get("artifactPath", record["updateVersion"])}/{row["platform"]}-{row["arch"]}/{name}'
            if key in files and files[key] != data:
                raise ReleaseError('duplicate artifact basename')
            files[key] = data
            return {'name': name, 'url': public_artifact_url(base, key, prefix),
                    'size': len(data), 'sha256': digest(data), 'key': key}
        for entry in catalog['artifacts']:
            role = validate_artifact(entry, row['platform'])
            info = {**artifact(entry['path']), 'platform': row['platform'], 'arch': row['arch'], 'format': entry['format']}
            if 'role' in entry:
                info['role'] = role
            if not info['size']:
                raise ReleaseError('empty artifact')
            if row['platform'] == 'macos' and role == 'gui' and entry['kind'] == 'installer':
                validate_minimum_system_version(entry.get('minimumSystemVersion'))
            if entry.get('minimumSystemVersion'):
                info['minimumSystemVersion'] = entry['minimumSystemVersion']
            if entry['kind'] == 'companion':
                companions.append({k: v for k, v in info.items() if k != 'key'})
            elif entry['kind'] == 'installer':
                downloads.append({k: v for k, v in info.items() if k != 'key'})
            if entry['kind'] == 'update' or entry.get('updater'):
                updates.append(info)
                if updater == 'mygo':
                    for delta in entry.get('deltas', []):
                        artifact(delta['path'])
                        if delta.get('signaturePath'):
                            artifact(delta['signaturePath'])
                if updater == 'gpui':
                    signature = artifact(entry['signaturePath'])
                    info.update(signatureKey=signature['key'])
                    asset = {k: info[k] for k in ('name', 'url', 'size', 'arch', 'format', 'sha256')}
                    asset.update(os=row['platform'], signature_url=signature['url'], deltas=[])
                    for delta in entry.get('deltas', []):
                        if delta['format'] != 'files-bsdiff-v1' or version(delta['from']) >= version(record['updateVersion']):
                            raise ReleaseError('invalid delta baseline')
                        d = artifact(delta['path'])
                        sig = artifact(delta['signaturePath'])
                        asset['deltas'].append({**{k: d[k] for k in ('name', 'url', 'size', 'sha256')},
                                               'from': delta['from'], 'to': record['updateVersion'],
                                               'signature_url': sig['url'], 'format': 'files-bsdiff-v1'})
                    if len(asset['deltas']) > 3 or (row['platform'] == 'windows' and asset['deltas']):
                        raise ReleaseError('unsupported delta matrix')
                    assets.append(asset)
        if not downloads or not updates:
            raise ReleaseError('target needs an installer and updater payload')
        native = None
        if updater == 'mygo':
            native = json.loads(archive.read(catalog['mygoManifestPath']))
            validate_build_seq(native.get('buildSeq'))
            if native['buildSeq'] != record['buildSeq']:
                raise ReleaseError('native MyGO manifest does not match reservation: buildSeq')
            native['notes'] = notes
            if native['version'] != record['updateVersion'] or not native.get('signature'):
                raise ReleaseError('invalid native MyGO manifest')
            def rewrite(item):
                name = unquote(Path(urlparse(item['url']).path).name)
                match = next((k for k in files if Path(k).name == name), None)
                if match is None:
                    match = artifact(name)['key']
                if len(files[match]) != item['size'] or not item.get('signature'):
                    raise ReleaseError('native manifest size/signature mismatch')
                item['url'] = public_artifact_url(base, match, prefix)
            rewrite(native)
            if native['url'] not in {a['url'] for a in updates}:
                raise ReleaseError('native update payload is absent from catalog')
            for previous in native.get('previous', []):
                allowed = [base + '/releases/'] + [
                    public_artifact_url(base, channel + '/' + prefix + '/releases/', prefix)
                    for channel in ('stable', 'preview')]
                path = unquote(urlparse(previous['url']).path)
                if (not any(previous['url'].startswith(root) for root in allowed)
                        or '..' in path.split('/') or '\\' in path):
                    raise ReleaseError('native previous archive must reference public immutable release')
            for delta in native.get('deltas', []):
                if version(delta['from']) >= version(record['updateVersion']):
                    raise ReleaseError('native delta baseline is not older')
                rewrite(delta)
            if len(native.get('deltas', [])) > 3:
                raise ReleaseError('too many native deltas')
            for info in updates:
                if info['url'] == native['url']:
                    info['nativeManifest'] = native
        return PreparedTarget(files=files, downloads=downloads, updates=updates, companions=companions,
                              assets=assets, native=native, notes=notes, changelog=changelog)


def bundle_directory(directory):
    catalog = json.loads((directory / 'artifacts.json').read_text())
    paths = {'artifacts.json'}
    for artifact in catalog['artifacts']:
        paths.add(artifact['path'])
        if artifact.get('signaturePath'):
            paths.add(artifact['signaturePath'])
        for delta in artifact.get('deltas', []):
            paths.add(delta['path'])
            if delta.get('signaturePath'):
                paths.add(delta['signaturePath'])
    if catalog.get('mygoManifestPath'):
        paths.add(catalog['mygoManifestPath'])
        native = json.loads((directory / catalog['mygoManifestPath']).read_text())
        for delta in native.get('deltas', []):
            name = unquote(Path(urlparse(delta['url']).path).name)
            if not any(Path(path).name == name for path in paths):
                raise ReleaseError('native delta must be listed in catalog')
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_STORED) as archive:
        for path in sorted(paths):
            source = (directory / path).resolve()
            if not source.is_relative_to(directory.resolve()):
                raise ReleaseError('artifact escapes output directory')
            archive.writestr(path, source.read_bytes())
    return stream.getvalue()
