#!/usr/bin/env python3
"""Lay out a mounted macOS DMG Finder window (background image and icon positions)."""
import argparse
from pathlib import Path
import shutil


def parse_pair(text):
    first, second = text.split(',', 1)
    return int(first), int(second)


def background_alias(mount, target, volume):
    from datetime import datetime, timezone
    from cross_macos.dmg import _scan_staging_tree
    from mac_alias import Alias, TargetInfo, VolumeInfo

    # Finder aliases reference HFS+ catalog IDs. Linux inodes do not survive image creation.
    (mount / '.DS_Store').touch()
    _, files, _ = _scan_staging_tree(mount, volume)
    node, = [f for f in files if f.name == target.name]
    created = datetime.fromtimestamp(int(target.stat().st_mtime), timezone.utc)
    disk = VolumeInfo(volume, datetime.now(timezone.utc), b'H+', 0, 0, b'\0\0', posix_path='/Volumes/' + volume)
    file = TargetInfo(0, target.name, node.parent_cnid, node.cnid, created, bytes(4), bytes(4),
                      folder_name='.background', cnid_path=[node.parent_cnid],
                      carbon_path=volume.encode() + b':.background:\0background.tiff',
                      posix_path='/.background/background.tiff')
    return Alias(volume=disk, target=file)


def layout(mount, app, background, *, volume=None, window=(660, 400), icon_size=128,
           app_pos=(180, 170), applications_pos=(480, 170)):
    from ds_store import DSStore
    from mac_alias import Alias

    # Resolve /var -> /private/var symlink so Finder resolves volume-relative aliases.
    mount = Path(mount).resolve()
    target = mount / '.background/background.tiff'
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(background, target)
    alias = background_alias(mount, target, volume) if volume else Alias.for_file(str(target))
    width, height = window
    with DSStore.open(str(mount / '.DS_Store'), 'w+') as store:
        store['.']['bwsp'] = {
            'WindowBounds': f'{{{{200, 120}}, {{{width}, {height}}}}}',
            'ShowSidebar': False, 'ContainerShowSidebar': False,
            'ShowToolbar': False, 'ShowTabView': False,
            'ShowPathbar': False, 'ShowStatusBar': False,
        }
        store['.']['icvp'] = {
            'viewOptionsVersion': 1,
            'backgroundType': 2,
            'backgroundImageAlias': alias.to_bytes(),
            'backgroundColorRed': 1.0, 'backgroundColorGreen': 1.0, 'backgroundColorBlue': 1.0,
            'iconSize': float(icon_size), 'textSize': 13.0, 'labelOnBottom': True,
            'arrangeBy': 'none', 'gridSpacing': 100.0, 'gridOffsetX': 0.0, 'gridOffsetY': 0.0,
            'showIconPreview': False, 'showItemInfo': False,
            'scrollPositionX': 0.0, 'scrollPositionY': 0.0,
        }
        store['.']['vSrn'] = ('long', 1)
        store[app]['Iloc'] = app_pos
        store['Applications']['Iloc'] = applications_pos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--background', type=Path, required=True)
    parser.add_argument('--window', type=parse_pair, default=(660, 400))
    parser.add_argument('--icon-size', type=int, default=128)
    parser.add_argument('--app-pos', type=parse_pair, default=(180, 170))
    parser.add_argument('--applications-pos', type=parse_pair, default=(480, 170))
    parser.add_argument('mount', type=Path)
    parser.add_argument('app')
    args = parser.parse_args()
    layout(args.mount, args.app, args.background, window=args.window,
           icon_size=args.icon_size, app_pos=args.app_pos,
           applications_pos=args.applications_pos)


if __name__ == '__main__':
    main()
