#!/usr/bin/env python3
"""Lay out a mounted macOS DMG Finder window (background image and icon positions)."""
import argparse
from pathlib import Path
import shutil


def parse_pair(text):
    first, second = text.split(',', 1)
    return int(first), int(second)


def layout(mount, app, background, *, window=(660, 400), icon_size=128,
           app_pos=(180, 170), applications_pos=(480, 170)):
    from ds_store import DSStore
    from mac_alias import Alias

    # Resolve /var -> /private/var symlink so Finder resolves volume-relative aliases.
    mount = Path(mount).resolve()
    target = mount / '.background/background.tiff'
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(background, target)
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
            'backgroundImageAlias': Alias.for_file(str(target)).to_bytes(),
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
