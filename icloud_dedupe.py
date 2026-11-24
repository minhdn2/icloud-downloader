#!/usr/bin/env python3
"""
iCloud Dedupe
Finds duplicate photos and videos in a folder tree and moves them into one folder
for review. Nothing is overwritten or deleted. Every move is written to a log, so
files can be put back where they came from with --restore.
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import click

MEDIA_EXTENSIONS = {
    '.heic', '.heif', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.tif', '.tiff',
    '.mov', '.mp4', '.m4v', '.avi', '.mkv', '.3gp',
}
SAMPLE = 256 * 1024  # first and last 256KB
LOG_NAME = '.dedupe-log.jsonl'
PROGRESS_EVERY = 500


def quick_hash(path):
    """Hash size plus the first and last 256KB. Same bytes give the same hash."""
    size = path.stat().st_size
    digest = hashlib.sha256(str(size).encode())
    with path.open('rb') as f:
        digest.update(f.read(SAMPLE))
        if size > SAMPLE:
            f.seek(max(SAMPLE, size - SAMPLE))
            digest.update(f.read())
    return digest.hexdigest()


def collect_files(root, dest_dir):
    """Yield media files under root, all depths, skipping hidden files and dest."""
    found = 0
    for path in root.rglob('*'):
        if not path.is_file() or dest_dir in path.parents:
            continue
        if path.name.startswith('.'):
            continue
        if path.suffix.lower() not in MEDIA_EXTENSIONS:
            continue
        found += 1
        if found % PROGRESS_EVERY == 0:
            print(f'  scanned {found} media files...', flush=True)
        yield path


def unique_dest(folder, name, taken):
    """Never overwrite: add a counter when the name is already taken."""
    dest = folder / name
    counter = 1
    while dest.exists() or dest in taken:
        dest = folder / f'{Path(name).stem}-{counter}{Path(name).suffix}'
        counter += 1
    taken.add(dest)
    return dest


def find_groups(files):
    """Group paths by quick hash, keep only groups with more than one file."""
    groups = {}
    total = len(files)
    for number, path in enumerate(files, 1):
        try:
            groups.setdefault(quick_hash(path), []).append(path)
        except OSError as e:
            print(f'  skip {path}: {e}')
        if number % PROGRESS_EVERY == 0:
            print(f'  hashed {number}/{total}', flush=True)
    return [paths for paths in groups.values() if len(paths) > 1]


def do_restore(dest_dir, dry_run):
    """Move files back to the paths from the log. Skip deleted and taken paths."""
    log_path = dest_dir / LOG_NAME
    if not log_path.exists():
        sys.exit(f'Error: no log at {log_path}')

    entries = [
        json.loads(line)
        for line in log_path.read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]

    print(f'Restoring {len(entries)} moves from {log_path}...')
    restored = 0
    gone = 0
    taken = 0
    for entry in reversed(entries):
        src = Path(entry['to'])
        dst = Path(entry['from'])
        if not src.exists():
            gone += 1
            print(f'  gone, already deleted: {src.name}')
            continue
        if dst.exists():
            taken += 1
            print(f'  skip, path taken: {dst}')
            continue
        print(f'  {src.name} -> {dst}')
        if dry_run:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        restored += 1

    print(f'\n{"DRY RUN: " if dry_run else ""}Restored: {restored}, deleted: {gone}, path taken: {taken}')


def show(path, root):
    """Print a path relative to root, or the full path when it is outside root."""
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def do_import(root, dest_dir, source):
    """Rebuild the move log from the text this script printed to a terminal."""
    entries = []
    group = 0
    for line in Path(source).read_text(encoding='utf-8').splitlines():
        if line.startswith('Group '):
            group = int(line.split()[1])
            continue
        parts = line.strip().split(' -> ')
        if not line.startswith('  ') or len(parts) != 2:
            continue
        entries.append({
            'group': group,
            'from': str(root / parts[0].strip()),
            'to': str(root / parts[1].strip()),
        })

    if not entries:
        sys.exit(f'Error: no move lines found in {source}')

    dest_dir.mkdir(parents=True, exist_ok=True)
    log_path = dest_dir / LOG_NAME
    with log_path.open('w', encoding='utf-8') as log:
        for entry in entries:
            log.write(json.dumps(entry) + '\n')
    print(f'Imported {len(entries)} moves from {source}')


@click.command()
@click.option('--folder', '-f', required=True, help='Parent folder to scan, all subfolders included')
@click.option('--dest', '-d', help='Where duplicates go (default: <folder>/duplicates)')
@click.option('--dry-run', is_flag=True, help='Show what would move, move nothing')
@click.option('--restore', is_flag=True, help='Move files back to their original folders using the log')
@click.option('--import-log', help='Rebuild the log from text this script printed to a terminal')
def main(folder, dest, dry_run, restore, import_log):
    """Move all copies of duplicate photos and videos into one folder

    Every copy in a duplicate group is moved, so you can compare them yourself.
    Names get the group number in front (0001_, 0002_, ...) so each group sits
    together, and nothing is ever overwritten. Use --restore to undo the moves.
    """
    sys.stdout.reconfigure(line_buffering=True)

    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        sys.exit(f'Error: folder not found: {root}')

    dest_dir = Path(dest).expanduser().resolve() if dest else root / 'duplicates'
    if dest_dir == root:
        sys.exit('Error: --dest must be different from --folder')

    if import_log:
        do_import(root, dest_dir, import_log)
        if not restore:
            return

    if restore:
        do_restore(dest_dir, dry_run)
        return

    print(f'Scanning {root}...')
    files = list(collect_files(root, dest_dir))
    print(f'Found {len(files)} media files. Hashing first and last 256KB...')
    groups = find_groups(files)
    groups.sort(key=lambda paths: str(paths[0]))

    total_size = sum(p.stat().st_size for paths in groups for p in paths)
    print(f'Duplicate groups: {len(groups)} ({total_size / (1024 * 1024):.1f} MB)\n')

    log = None
    if groups and not dry_run:
        dest_dir.mkdir(parents=True, exist_ok=True)
        log = (dest_dir / LOG_NAME).open('a', encoding='utf-8')

    moved = 0
    taken = set()
    for number, paths in enumerate(groups, 1):
        print(f'Group {number} ({len(paths)} copies):')
        for src in paths:
            target = unique_dest(dest_dir, f'{number:04d}_{src.name}', taken)
            print(f'  {show(src, root)} -> {show(target, root)}')
            if dry_run:
                continue
            shutil.move(str(src), str(target))
            log.write(json.dumps({'group': number, 'from': str(src), 'to': str(target)}) + '\n')
            log.flush()
            moved += 1
        print()

    if log:
        log.close()

    if dry_run:
        print(f'DRY RUN: {sum(len(p) for p in groups)} files would move to {dest_dir}')
    else:
        print(f'Moved {moved} files to {dest_dir}')
        if moved:
            print(f'Log: {dest_dir / LOG_NAME} (put files back with --restore)')


if __name__ == '__main__':
    main()
