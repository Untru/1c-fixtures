#!/usr/bin/env python3
"""Prove stored references whose target is absent, where XML cannot carry them.

    stored_targets_set.py --source <set> --recipe <recipe.json> --set <new set> \
        --work <scratch> --ibcmd <ibcmd> --platform <build> --xml-version <version> \
        --assembler <ibcmd-rs> --assembler-source-commit <commit>

The platform drops some references to absent objects while it imports XML, so
an ordinary set never stores them. Each record of the recipe names one object
of a native-proven source set and one object it refers to; the stored UUID of
that target is replaced with a UUID the configuration does not hold. Nothing
else in the record changes. Expected XML always comes from native ibcmd.
"""
import argparse
import base64
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native_round_trip import inputs_digest, tree_files
from stored_panels_set import assembler, native, sha

UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


def object_uuid(native_root, relative):
    text = (native_root / relative).read_text(encoding='utf-8-sig')
    return re.search(r'<MetaDataObject[^>]*>\s*<\w+ uuid="([^"]+)"', text).group(1)


def redirect(plain, target, absent):
    """The record with its only reference to `target` pointing at `absent`."""
    if not UUID.fullmatch(absent):
        raise ValueError('the absent target must be a lower-case UUID')
    if absent in plain:
        raise ValueError('the record already names the absent target')
    if plain.count(target) != 1:
        raise ValueError(f'the record names its target {plain.count(target)} times, not once')
    return plain.replace(target, absent)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ['source', 'recipe', 'set', 'work', 'assembler', 'ibcmd']:
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ['platform', 'xml-version', 'assembler-source-commit']:
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    if args.work.exists() or args.set.exists():
        raise SystemExit('use new work and set directories')
    if not re.fullmatch('[0-9a-f]{40}', args.assembler_source_commit):
        raise SystemExit('pin the storage assembler source commit')
    args.ibcmd = str(args.ibcmd)
    # The native server resolves its data directory against its own folder.
    work, source_native = args.work.resolve(), args.source / 'native'
    source = json.loads((args.source / 'manifest.json').read_text(encoding='utf-8'))
    recipe = json.loads(args.recipe.read_text(encoding='utf-8'))
    if source['evidence']['status'] != 'platform_proven':
        raise SystemExit('requires a public native-proven source set')
    cf = base64.b64decode((args.source / 'configuration.cf.b64').read_bytes())
    if sha(cf) != source['configuration_cf']['decoded_sha256']:
        raise SystemExit('source CF hash differs from its public native manifest')
    present = {match for path in source_native.rglob('*.xml') for match in UUID.findall(path.read_text(encoding='utf-8-sig'))}
    work.mkdir(parents=True)
    (work / 'base.cf').write_bytes(cf)
    (work / 'patches').mkdir()
    (work / 'verify').mkdir()
    overlay = ['cf', 'overlay', work / 'base.cf', work / 'patched.cf', '--platform', args.platform]
    records = []
    for record in recipe['records']:
        if record['absent'] in present:
            raise SystemExit(f'{record["absent"]} is not absent from the source set')
        entry = object_uuid(source_native, record['native_xml'])
        assembler(args.assembler, work, 'extract-' + entry, 'cf', 'extract', work / 'base.cf', entry, work / ('extract-' + entry))
        original = (work / ('extract-' + entry) / 'unpacked.bin').read_bytes()
        changed = redirect(original.decode('utf-8-sig'), object_uuid(source_native, record['target']), record['absent'])
        data = (b'\xef\xbb\xbf' if original.startswith(b'\xef\xbb\xbf') else b'') + changed.encode('utf-8')
        (work / 'patches' / entry).write_bytes(data)
        overlay += ['--raw-asset', f'{entry}={work / "patches" / entry}']
        records.append({**record, 'entry': entry, 'source_sha256': sha(original), 'stored_sha256': sha(data)})
    assembler(args.assembler, work, 'overlay', *overlay)

    def round_trip(number, option, origin):
        base = work / f'ib{number}'
        native(args, work, f'create-{number}', 'infobase', 'create', f'--db-path={base}', '--create-database',
               '--locale=ru_RU', f'--{option}={origin}', '--apply', '--force')
        native(args, work, f'export-{number}', 'infobase', 'config', 'export', f'--db-path={base}', work / f'round{number}')
        return tree_files(work / f'round{number}')

    first = round_trip(1, 'load', work / 'patched.cf')
    native(args, work, 'save', 'infobase', 'config', 'save', f'--db-path={work / "ib1"}', work / 'native.cf')
    second = round_trip(2, 'load', work / 'native.cf')
    if first != second:
        raise SystemExit('native load/save/load exports differ outside ConfigDumpInfo.xml')
    for record in records:
        target = work / 'verify' / record['entry']
        assembler(args.assembler, work, 'verify-' + record['entry'], 'cf', 'extract', work / 'native.cf', record['entry'], target)
        if sha((target / 'unpacked.bin').read_bytes()) != record['stored_sha256']:
            raise SystemExit('native save did not retain the stored absent target')

    publish = work / 'publish'
    (publish / 'input').mkdir(parents=True)
    dependency = {'set': source['set'], 'path': Path(os.path.relpath(args.source, args.set.parent)).as_posix(),
                  'manifest_sha256': sha((args.source / 'manifest.json').read_bytes())}
    for name, value in (('source', dependency), ('recipe', {**recipe, 'records': records})):
        (publish / 'input' / f'{name}.json').write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copytree(work / 'round2', publish / 'native', ignore=shutil.ignore_patterns('ConfigDumpInfo.xml'))
    raw = (work / 'native.cf').read_bytes()
    encoded = base64.encodebytes(raw)
    (publish / 'configuration.cf.b64').write_bytes(encoded)
    owners = {item['path']: variant['name'] for variant in source['variants'] for item in variant.get('files', [])}
    changed = {unicodedata.normalize('NFC', Path(record['native_xml']).stem) for record in records}
    variants = {'configuration': {'name': 'configuration', 'status': 'platform_proven', 'files': []}}
    for path, data in second.items():
        # Untouched objects of the source set are only the surroundings here.
        name = owners.get(path)
        name = name if name in changed else 'configuration'
        variants.setdefault(name, {'name': name, 'property': None, 'status': 'platform_proven', 'files': []})
        variants[name]['files'].append({'path': path, 'size': len(data), 'sha256': sha(data)})
    manifest = {'schema_version': 1, 'kind': 'stored_layout',
                'set': f'{args.platform}-xml-{args.xml_version}-{args.set.name}', 'collection': source['collection'],
                'evidence': {'status': 'platform_proven', 'created_on': datetime.date.today().isoformat(),
                             'platform_version': args.platform, 'source_version': args.xml_version,
                             'ibcmd_sha256': sha(Path(args.ibcmd).read_bytes()), 'database_kind': 'isolated_file_infobase',
                             'rounds': 'synthetic public storage overlay -> native load/export -> native save -> native load/export; identical outside ConfigDumpInfo.xml; every altered record retained byte-for-byte by native save',
                             'origin': 'synthetic stored profile, not a native XML writer fixture',
                             'storage_assembler': {'sha256': sha(args.assembler.read_bytes()), 'source_commit': args.assembler_source_commit,
                                                   'scope': 'CF extraction/container assembly only; native ibcmd provides all expected XML'}},
                'inputs_sha256': inputs_digest(publish), 'sources': [dependency],
                'configuration_cf': {'path': 'configuration.cf.b64', 'decoded_size': len(raw), 'decoded_sha256': sha(raw),
                                     'encoded_sha256': sha(encoded)},
                'variants': list(variants.values())}
    (publish / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copytree(publish, args.set)
    print(f'{len(records)} stored absent targets proven on {args.platform}')


if __name__ == '__main__':
    main()
