"""Only tap's trusted steps talk to the buckets. Build receives two create-only URLs."""
import io
import json
import ntpath
import os
from pathlib import Path, PurePosixPath
import re
import tarfile

from artifacts import bundle_directory
from common import ReleaseError, digest, encoded

WORK = Path('.release-output').resolve()


def target(record, platform, arch):
    if record['status'] != 'reserved':
        raise ReleaseError('expected a fresh reservation')
    for row in record['matrix']:
        if (row['platform'], row['arch']) == (platform, arch):
            return row
    raise ReleaseError('unexpected release target')


def identity(record, platform, arch):
    target(record, platform, arch)
    return dict(platform=platform, arch=arch, **{name: record[name] for name in (
        'product', 'runId', 'sourceSha', 'updateVersion', 'displayVersion', 'buildSeq', 'channel')})


def report(platform, arch, blob):
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        output.write(f'{platform}_{arch}={digest(blob)}\n')


def input_key(publisher, run, platform, arch):
    return f'{publisher.stage_prefix}{run}/unsigned/{platform}-{arch}.tar'


def grant(publisher, run, platform, arch):
    record = publisher.reservation(run)
    info = identity(record, platform, arch)
    log = f'debug/{publisher.prefix}/{run}/{platform}-{arch}/private-build.log'
    grants = {'input': publisher.store.upload_url(input_key(publisher, run, platform, arch)),
              'log': publisher.store.upload_url(log)}
    for url in grants.values():
        print('::add-mask::' + url)
    WORK.mkdir(mode=0o700)
    (WORK / 'grant.json').write_bytes(encoded({'info': info, 'urls': grants}))


def unpack(blob, dest, platform):
    # Preserve internal macOS framework symlinks. Never extract a file through a link.
    dest.mkdir(mode=0o700)
    seen, links = set(), {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:') as archive:
        for entry in archive:
            path = PurePosixPath(entry.name)
            key = entry.name.casefold()
            if (not path.parts or path.is_absolute() or '..' in path.parts or str(path) != entry.name
                    or re.search(r'[\\:\x00-\x1f]', entry.name) or key in seen or len(seen) >= 50000
                    or entry.issparse() or entry.size > len(blob) or not (entry.isfile() or entry.isdir() or entry.issym())):
                raise ReleaseError('unsafe build input')
            if platform == 'windows' and ntpath.isreserved(entry.name):
                raise ReleaseError('invalid Windows package path')
            seen.add(key)
            if entry.issym():
                link = PurePosixPath(entry.linkname)
                if (platform != 'macos' or not link.parts or link.is_absolute() or '..' in link.parts
                        or re.search(r'[\\:\x00-\x1f]', entry.linkname)):
                    raise ReleaseError('unsafe build symlink')
                links[dest / path] = link
            else:
                archive.extract(entry, dest, filter='data')
    for path, link in links.items():
        path.symlink_to(link)
    for path in links:
        if not path.resolve(strict=True).is_relative_to(dest.resolve()):
            raise ReleaseError('escaping build symlink')


def receive(publisher, run, platform, arch, expected):
    record = publisher.reservation(run)
    info = identity(record, platform, arch)
    blob, _ = publisher.store.get(input_key(publisher, run, platform, arch), True)
    if not blob or digest(blob) != expected:
        raise ReleaseError('missing or mismatched build input')
    WORK.mkdir(mode=0o700)
    (WORK / 'unsigned.tar').write_bytes(blob)
    (WORK / 'baselines').mkdir()
    baselines = publisher.baseline(run, platform, arch, WORK / 'baselines')
    (WORK / 'context.json').write_bytes(encoded(dict(info=info, baselines=baselines, base=publisher.base)))


def stage_signed(publisher, run, platform, arch):
    record = publisher.reservation(run)
    row = target(record, platform, arch)
    blob = bundle_directory(WORK / 'packages')
    publisher.prepare(record, row, blob)
    publisher.stage(run, platform, arch, blob)
    report(platform, arch, blob)
