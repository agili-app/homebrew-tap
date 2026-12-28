"""Sign nested Windows payloads before packing MSIX, NSIS and the updater."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

from common import ReleaseError
import windows_signing as windows


def pe_machine(path, arch):
    with path.open('rb') as f:
        head = f.read(64)
        if head[:2] != b'MZ':
            raise ReleaseError('expected a PE executable')
        f.seek(int.from_bytes(head[60:64], 'little'))
        if f.read(6) != b'PE\0\0' + {'x86_64': b'\x64\x86', 'arm64': b'\x64\xaa'}[arch]:
            raise ReleaseError('incorrect PE architecture')


def sign(paths, credentials):
    root = windows.signing_root()
    windows.sign(paths, root, windows.signing_env(root, credentials))


def publisher_id(subject):
    # MSIX PublisherId encodes 64 bits as 13 characters, with one trailing zero bit.
    bits = int.from_bytes(hashlib.sha256(subject.encode('utf-16le')).digest()[:8], 'big') << 1
    alphabet = '0123456789abcdefghjkmnpqrstvwxyz'
    return ''.join(alphabet[(bits >> (5 * i)) & 31] for i in range(12, -1, -1))


def pack_msix(source, key, name, publisher, version, cpu, dest, sdk):
    manifest = source / 'AppxManifest.xml'
    text = manifest.read_text(encoding='utf-8-sig')
    identity = ET.fromstring(text).find('{*}Identity')
    if identity is None or any(identity.get(k) != v for k, v in
                               dict(Name=name, Version=version, ProcessorArchitecture=cpu, Publisher='CN=Metrix.Bar').items()):
        raise ReleaseError('unexpected Windows package identity')
    text = text.replace('Publisher="CN=Metrix.Bar"', 'Publisher="' + escape(publisher, {'"': '&quot;'}) + '"', 1)
    manifest.write_text(text, encoding='utf-8')
    dest.unlink(missing_ok=True)
    subprocess.run([sdk / 'makeappx.exe', 'pack', '/d', source, '/p', dest, '/o',
                    *(['/nv'] if key == 'explorer' else [])], check=True, capture_output=True)
    with zipfile.ZipFile(dest) as package:
        if ET.fromstring(package.read('AppxManifest.xml')).find('{*}Identity').get('Publisher') != publisher:
            raise ReleaseError('MSIX publisher mismatch')


def verify_runtime(path, work, cpu):
    with zipfile.ZipFile(path) as archive:
        key = json.loads(archive.read('dependencies.json'))['framework']['file'].replace('\\', '/')
        if (not re.fullmatch(r'dependencies/' + cpu + r'/[a-zA-Z0-9._-]+\.msix', key, re.I)
                or sorted(archive.namelist()) != sorted([key, 'dependencies.json'])):
            raise ReleaseError('invalid runtime archive')
        runtime = work / 'runtime.msix'
        runtime.write_bytes(archive.read(key))
    windows.verify([runtime])
    with zipfile.ZipFile(runtime) as package:
        identity = ET.fromstring(package.read('AppxManifest.xml')).find('{*}Identity')
        if (identity is None or 'CN=Microsoft Corporation' not in identity.get('Publisher', '').split(', ')
                or identity.get('ProcessorArchitecture') != cpu):
            raise ReleaseError('unexpected runtime publisher or architecture')


def embed_share_identity(mt, executable, work, package, publisher, application):
    assembly = ET.Element("assembly", {"xmlns": "urn:schemas-microsoft-com:asm.v1", "manifestVersion": "1.0"})
    ET.SubElement(assembly, "assemblyIdentity", {"type": "win32", "name": application, "version": "1.0.0.0"})
    ET.SubElement(assembly, "msix", {"xmlns": "urn:schemas-microsoft-com:msix.v1", "packageName": package,
                                    "publisher": publisher, "applicationId": application})
    dependency = ET.SubElement(ET.SubElement(assembly, "dependency"), "dependentAssembly")
    ET.SubElement(dependency, "assemblyIdentity", {"type": "win32", "name": "Microsoft.Windows.Common-Controls",
                                                  "version": "6.0.0.0", "processorArchitecture": "*",
                                                  "publicKeyToken": "6595b64144ccf1df", "language": "*"})
    manifest = work / "MetrixShareTarget.manifest"
    ET.ElementTree(assembly).write(manifest, encoding="utf-8", xml_declaration=True)
    subprocess.run([str(mt), "-manifest", str(manifest), f"-outputresource:{executable};#1"], check=True, capture_output=True)


def package_extensions(work, stage, info, credentials):
    source = work / 'input'
    sdk = Path(windows.signtool()).parent
    cpu = {'x86_64': 'x64', 'arm64': 'arm64'}[info['arch']]
    seq = info['buildSeq']
    version = f'1.{seq // 65536}.{seq % 65536}.0'
    actions = stage / 'MetrixFileActions'
    widgets = stage / 'MetrixWidgets'
    provider = source / 'widgets/MetrixWidgetProvider.exe'
    share = actions / 'MetrixShareTarget.exe'
    stem = f'metrix-bar-widgets-{info["updateVersion"]}-{info["arch"]}'
    runtime = source / (stem + '-runtime.zip')
    verify_runtime(runtime, work, cpu)
    sign([stage / 'Metrix.Bar.exe', actions / 'MetrixExplorer.dll', provider], credentials)
    publisher = windows.subject(provider)
    if not publisher:
        raise ReleaseError('missing certificate subject')
    embed_share_identity(sdk / 'mt.exe', share, work, 'Metrix.Bar.FileActions', publisher, 'MetrixShareTarget')
    sign([share], credentials)
    packages = [('widgets', 'Metrix.Bar.Widgets', widgets / 'Provider.msix'),
                ('explorer', 'Metrix.Bar.FileActions', actions / 'Explorer.msix')]
    for key, name, path in packages:
        pack_msix(source / key, key, name, publisher, version, cpu, path, sdk)
    sign([path for _, _, path in packages], credentials)
    contract = widgets / 'deployment.json'
    deployment = json.loads(contract.read_bytes())
    deployment['provider']['publisher'] = publisher
    contract.write_text(json.dumps(deployment, indent=2) + '\n', encoding='utf-8')
    catalog = stage / 'appfiles.json'
    files = json.loads(catalog.read_bytes())
    for _, name, _ in packages:
        old = name + '_' + publisher_id('CN=Metrix.Bar')
        entry = next(r for r in files['windows']['registrations'] if r['type'] == 'package' and r['id'] == old)
        entry['id'] = name + '_' + publisher_id(publisher)
    catalog.write_text(json.dumps(files, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    dest = work / 'packages'
    shutil.copyfile(widgets / 'Provider.msix', dest / (stem + '.msix'))
    shutil.copyfile(runtime, dest / runtime.name)
    return [dict(path=stem + '.msix', kind='companion', role='widgets', format='msix', minimumSystemVersion='Windows 11 22H2'),
            dict(path=runtime.name, kind='companion', role='widget-runtime', format='zip', minimumSystemVersion='Windows 11 22H2')]
