#!/usr/bin/env python3
"""Build personal/ with the same generator, configuration and layout as notes/."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from generate import ROOT, build as build_codebook

CATEGORIES = {
    '01_CPP': 'C++ 語法與 STL',
    '02_Math': '數學與數論',
    '03_Data_Structure': '資料結構',
    '04_Algorithm': '演算法',
    '05_Techniques': '實用技巧與注意事項',
}


def build(notes, output, config_path=ROOT / 'config.json'):
    config = json.loads(config_path.read_text(encoding='utf-8'))
    config['title'] = 'Personal Knowledge Notes'
    config['categories'] = {**config.get('categories', {}), **CATEGORIES}
    # Reuse every contest layout setting, including the stamp zone and header.
    # Build into a separate temporary directory so codebook.pdf is never overwritten.
    with tempfile.TemporaryDirectory(prefix='personal-shared-') as d:
        tmp = Path(d)
        settings = tmp / 'config.json'
        settings.write_text(json.dumps(config, ensure_ascii=False), encoding='utf-8')
        build_codebook(notes, settings, tmp / 'build')
        output.mkdir(parents=True, exist_ok=True)
        for src, dst in [('codebook.pdf', 'personal.pdf'), ('build.log', 'personal-build.log'), ('codebook.tex', 'personal.tex')]:
            shutil.copy2(tmp / 'build' / src, output / dst)
    print(f'Personal PDF -> {output / "personal.pdf"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--notes', type=Path, default=ROOT / 'personal')
    parser.add_argument('--config', type=Path, default=ROOT / 'config.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    try:
        build(args.notes.resolve(), args.output.resolve(), args.config.resolve())
    except (RuntimeError, ValueError, OSError) as exc:
        sys.exit(str(exc))
