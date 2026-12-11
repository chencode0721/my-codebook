#!/usr/bin/env python3
"""Build a searchable, two-column codebook from Markdown and source files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
LANG = {'.cpp': 'cpp', '.hpp': 'cpp', '.cc': 'cpp', '.c': 'c', '.h': 'c',
        '.py': 'python', '.java': 'java', '.txt': 'text'}
READER = 'markdown+yaml_metadata_block+tex_math_dollars+fenced_code_blocks-raw_tex-raw_html'


# Embedded Pandoc Lua filter: no additional file to install.
TABLE_FILTER = r'''
-- Render each ordinary Markdown table row separately so TeX may break between rows.
local function latex(blocks)
  return pandoc.write(pandoc.Pandoc(blocks), 'latex', {wrap_text='none'}):gsub('%s+$','')
end
local function raw(s) return pandoc.RawBlock('latex',s) end
function Table(t)
  local n=#t.colspecs
  if n==0 then return {} end
  local specs,weights,total={}, {},0
  for i,s in ipairs(t.colspecs) do
    weights[i]=(s[2] and s[2]>0) and s[2] or 1/n
    total=total+weights[i]
  end
  for i,s in ipairs(t.colspecs) do
    local align=({AlignRight='\\raggedleft',AlignCenter='\\centering'})[tostring(s[1])] or '\\raggedright'
    specs[i]=string.format('>{%s\\arraybackslash}p{\\dimexpr%.8f\\linewidth-2\\tabcolsep-1pt\\relax}',align,weights[i]/total)
  end
  local out=pandoc.List()
  local caption=latex(t.caption.long)
  if caption~='' then out:insert(raw('\\noindent{\\small\\bfseries\\color{ink} '..caption..'}\\par\\nopagebreak[4]')) end
  local rows={}
  local function add(rs,head)
    for _,r in ipairs(rs) do
      local cells={}; local nonempty=false
      if #r.cells~=n then error('Codebook tables require ordinary cells without merged rows/columns') end
      for _,c in ipairs(r.cells) do
        if c.row_span~=1 or c.col_span~=1 then error('Codebook tables do not support merged cells') end
        local s=latex(c.contents)
        if s~='' then nonempty=true end
        if head then s='\\bfseries\\color{ink} '..s end
        cells[#cells+1]=s
      end
      if nonempty or not head then rows[#rows+1]={cells=cells,head=head} end
    end
  end
  add(t.head.rows,true)
  for _,b in ipairs(t.bodies) do add(b.head,true); add(b.body,false) end
  add(t.foot.rows,false)
  if #rows==0 then return out end
  out:insert(raw('\\par\\begingroup\\small\\setlength{\\tabcolsep}{3pt}\\renewcommand{\\arraystretch}{1.05}\\setlength{\\parskip}{0pt}'))
  for i,r in ipairs(rows) do
    local top=i==1 and '\\hline ' or ''
    out:insert(raw('\\noindent\\begin{tabular}{'..table.concat(specs)..'}'..top..table.concat(r.cells,' & ')..' \\\\ \\hline\\end{tabular}\\par'..(r.head and i<#rows and '\\nopagebreak[4]' or '')))
  end
  out:insert(raw('\\endgroup\\par\\smallskip'))
  return out
end
'''

def run(args, cwd=ROOT, input_text=None):
    result = subprocess.run([str(a) for a in args], cwd=cwd, text=True,
                            encoding='utf-8', errors='replace', input=input_text,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError('Command failed: ' + ' '.join(map(str, args)) + '\n' + result.stdout[-12000:])
    return result.stdout


def words(s):
    return [{'t': 'Space'} if x == ' ' else {'t': 'Str', 'c': x}
            for x in re.split(r'( )', s) if x]


def plain(node):
    if isinstance(node, list):
        return ''.join(plain(x) for x in node)
    if not isinstance(node, dict):
        return ''
    t, c = node.get('t'), node.get('c')
    if t in ('Str', 'MetaString'):
        return c
    if t in ('Space', 'SoftBreak', 'LineBreak'):
        return ' '
    if t == 'Code':
        return c[1]
    return plain(c)


def heading(level, label, ident):
    return {'t': 'Header', 'c': [level, [ident, [], []], words(label)]}


def para(label):
    return {'t': 'Para', 'c': words(label)}


def checksum(code):
    # Canonicalization: CRLF/CR -> LF; remove final LF(s), preserve all other spaces.
    canonical = code.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n')
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:8]


def category_title(folder, config):
    return config.get('categories', {}).get(folder, re.sub(r'^\d+[_ -]*', '', folder).replace('_', ' '))


def entries(notes):
    """Only immediate category folders; sort by folder and relative file path."""
    if not notes.is_dir():
        raise ValueError(f'Notes directory not found: {notes}')
    for folder in sorted(notes.iterdir(), key=lambda p: p.name.casefold()):
        if folder.name.startswith('.') or not folder.is_dir():
            continue
        files = [p for p in folder.rglob('*') if p.is_file()
                 and p.suffix.lower() in {'.md', *LANG}
                 and not any(part.startswith('.') for part in p.relative_to(folder).parts)
                 and p.name.lower() != 'readme.md']
        if files:
            yield folder.name, sorted(files, key=lambda p: p.relative_to(folder).as_posix().casefold())


def metadata_problems(meta):
    item = meta.get('problems', {})
    if item.get('t') == 'MetaList':
        return [plain(x).strip() for x in item['c'] if plain(x).strip()]
    value = plain(item).strip()
    return [value] if value else []


def transform(blocks, prefix, show_hash):
    """Shift note headings below subsection; add hash before each code block."""
    result = []
    identifiers = {}
    for b in blocks:
        if b['t'] == 'Header':
            old = b['c'][1][0]
            new = prefix + '-' + old
            identifiers[old] = new
            b['c'][0] = min(5, max(3, b['c'][0] + 1))
            b['c'][1][0] = new
    def fix_links(obj):
        if isinstance(obj, dict):
            if obj.get('t') == 'Link':
                target = obj['c'][2][0]
                if target.startswith('#') and target[1:] in identifiers:
                    obj['c'][2][0] = '#' + identifiers[target[1:]]
            for val in obj.values():
                fix_links(val)
        elif isinstance(obj, list):
            for val in obj:
                fix_links(val)
    fix_links(blocks)
    for b in blocks:
        if b['t'] == 'CodeBlock':
            if show_hash:
                result.append({'t': 'RawBlock', 'c': ['latex',
                    r'\Needspace{5\baselineskip}\noindent{\scriptsize\ttfamily\color{ink} SHA256: ' + checksum(b['c'][1]) + r'}\par\nopagebreak[4]']})
            # Plain code gets highlighting environment, too.
            if not b['c'][0][1]:
                b['c'][0][1] = ['text']
        result.append(b)
    return result


def assemble(notes, config):
    doc = json.loads(run(['pandoc', '-f', READER, '-t', 'json'], input_text=''))
    doc['blocks'] = [{'t': 'RawBlock', 'c': ['latex', r'\BookContents']}]
    index = {}
    count = 0
    for n, (folder, files) in enumerate(entries(notes), 1):
        doc['blocks'].append(heading(1, category_title(folder, config), f'category-{n}'))
        source_counter = 0
        for path in files:
            count += 1
            ident = f'note-{count}'
            title = re.sub(r'^\d+[_ -]*', '', path.stem).replace('_', ' ')
            problems = []
            unnumbered = False
            if path.suffix.lower() == '.md':
                note = json.loads(run(['pandoc', '-f', READER, '-t', 'json', path]))
                blocks = note['blocks']
                meta = note['meta']
                if blocks and blocks[0]['t'] == 'Header' and blocks[0]['c'][0] == 1:
                    title = plain(blocks.pop(0)['c'][2])
                elif 'title' in meta:
                    title = plain(meta['title'])
                problems = metadata_problems(meta)
                unnumbered = meta.get("unnumbered", {}).get("c") is True
            else:
                blocks = [{'t': 'CodeBlock', 'c': [['', [LANG[path.suffix.lower()]], []], path.read_text(encoding='utf-8-sig').rstrip('\n')]}]
            note_heading = heading(2, title, ident)
            if unnumbered:
                note_heading['c'][1][1].append('unnumbered')
                source_match = re.match(r'^\d+\.(\d+)(?:\.\d+)?\s', title)
                if source_match:
                    source_counter = max(source_counter, int(source_match.group(1)))
            elif source_counter:
                doc['blocks'].append({'t': 'RawBlock', 'c': ['latex',
                    r'\setcounter{subsection}{' + str(source_counter) + '}']})
                source_counter += 1
            doc['blocks'].append(note_heading)
            if problems:
                doc['blocks'].append(para('題目：' + ' / '.join(problems)))
                for problem in problems:
                    index.setdefault(problem, []).append((title, ident))
            doc['blocks'].extend(transform(blocks, ident, config.get('show_hash', True)))
    if not count:
        raise ValueError('No notes found. Add .md or source files in notes/<category>/.')
    if index:
        doc['blocks'].append(heading(1, 'Problem Index 題目索引', 'problem-index'))
        for problem, refs in sorted(index.items(), key=lambda x: x[0].casefold()):
            line = words(problem + '：')
            for i, (title, ident) in enumerate(refs):
                if i:
                    line += words(' / ')
                line.append({'t': 'Link', 'c': [['', [], []], words(title), ['#' + ident, '']]})
            doc['blocks'].append({'t': 'Para', 'c': line})
    return doc, count


def latex_escape(s):
    table = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
             '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_',
             '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(table.get(c, c) for c in str(s))


def build(notes, config_path, output):
    for exe in ('pandoc', 'xelatex'):
        if not shutil.which(exe):
            raise RuntimeError(f'{exe} not found on PATH. See README.md.')
    config = json.loads(config_path.read_text(encoding='utf-8'))
    if config.get('columns', 2) != 2:
        raise ValueError('v0.2 uses the two-column competition layout (columns: 2).')
    layout = config.get('layout', {})
    margin = layout.get('margin_mm', 10)
    top = layout.get('top_margin_mm', margin)
    bottom = layout.get('bottom_margin_mm', margin)
    gap = layout.get('column_gap_mm', 4)
    reserve = layout.get('right_reserve_mm', 30)
    for name, value, low, high in [('margin_mm', margin, 5, 25),
                                    ('top_margin_mm', top, 5, 25),
                                    ('bottom_margin_mm', bottom, 5, 25),
                                    ('column_gap_mm', gap, 3, 12),
                                    ('right_reserve_mm', reserve, 20, 60)]:
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError(f'{name} must be between {low} and {high} mm.')
    doc, count = assemble(notes, config)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='codebook-') as tmp:
        tmp = Path(tmp)
        (tmp / 'book.json').write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
        header = '\n'.join(r'\newcommand{\Book' + name + '}{' + latex_escape(config.get(key, default)) + '}'
                           for name, key, default in [('Title', 'title', 'Personal Codebook'),
                                                      ('Subtitle', 'subtitle', ''), ('Version', 'version', 'v0.2'),
                                                      ('School', 'school', 'NFU'), ('Team', 'team', 'Ctrl C + Ctrl V')])
        header += '\n' + '\n'.join(r'\newcommand{\Book' + name + '}{' + str(value) + 'mm}'
                                    for name, value in [('Margin', margin), ('Top', top), ('Bottom', bottom), ('Gap', gap), ('Reserve', reserve)])
        (tmp / 'header.tex').write_text(header + '\n' + (ROOT / 'template/layout.tex').read_text(encoding='utf-8'), encoding='utf-8')
        cmd = ['pandoc', 'book.json', '-f', 'json', '-t', 'latex', '-s', '--highlight-style=tango',
               '-H', 'header.tex', '-o', 'codebook.tex', '-V', 'documentclass=article',
               '-V', 'papersize=a4', '-V', 'fontsize=10pt', '-V', f'geometry=left={margin}mm,right={margin}mm,top={top}mm,bottom={bottom + 4}mm,noheadfoot',
               '-V', 'mainfont=DejaVu Sans', '-V', 'sansfont=DejaVu Sans', '-V', 'monofont=DejaVu Sans Mono',
               '-V', 'CJKmainfont=Noto Sans CJK TC', '-V', 'CJKsansfont=Noto Sans CJK TC',
               '-V', 'CJKmonofont=Noto Sans Mono CJK TC', '-V', 'colorlinks=true', '-V', 'linkcolor=ink',
               '-M', 'title-meta=' + config.get('title', 'Personal Codebook')]
        if config.get('columns', 2) == 2:
            cmd += ['-V', 'classoption=twocolumn']
        (tmp / 'tables.lua').write_text(TABLE_FILTER, encoding='utf-8')
        cmd += ['--lua-filter', 'tables.lua']
        run(cmd, tmp)
        # Pandoc's unnumbered note headings need their own hyperlink anchor.
        tex_path = tmp / 'codebook.tex'
        tex = tex_path.read_text(encoding='utf-8')
        tex = re.sub(r'(\\label\{note-\d+\}\s*)(?=\\addcontentsline\{toc\}\{subsection\})',
                     lambda m: m.group(1) + r'\phantomsection' + '\n', tex)
        tex_path.write_text(tex, encoding='utf-8')
        for _ in range(3):
            run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', '-file-line-error', 'codebook.tex'], tmp)
        log = (tmp / 'codebook.log').read_text(encoding='utf-8', errors='replace')
        warnings = [line for line in log.splitlines() if 'Missing character:' in line or 'Overfull \\hbox' in line]
        if warnings:
            print('Layout warnings:\n' + '\n'.join(warnings[:15]), file=sys.stderr)
        shutil.copy2(tmp / 'codebook.pdf', output / 'codebook.pdf')
        shutil.copy2(tmp / 'codebook.tex', output / 'codebook.tex')
        (output / 'build.log').write_text(log, encoding='utf-8')
    print(f'Built {count} notes -> {output / "codebook.pdf"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--notes', type=Path, default=ROOT / 'notes')
    parser.add_argument('--config', type=Path, default=ROOT / 'config.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    try:
        build(args.notes.resolve(), args.config.resolve(), args.output.resolve())
    except (RuntimeError, ValueError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()
