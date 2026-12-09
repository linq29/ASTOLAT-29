"""Unpack AO3 download HTML into an EPUB 2 build using the reference styles.
Requires lxml, Pillow, and certifi. Refuses to overwrite existing outputs.
"""
from pathlib import Path
from copy import deepcopy
import argparse
import re
import uuid
import io
import shutil
import tempfile
import sys
import ssl
import certifi
from urllib.request import Request, urlopen
from PIL import Image
from urllib.parse import urlsplit, unquote
from lxml import etree as E, html
from cover import add_cover, is_chinese

from common import project_path, select_sources, require_single_output, run_batch


X = 'http://www.w3.org/1999/xhtml'
O = 'http://www.idpf.org/2007/opf'
D = 'http://purl.org/dc/elements/1.1/'
N = 'http://www.daisy.org/z3986/2005/ncx/'


def write(path, root):
    path.write_bytes(E.tostring(root, encoding='utf-8', xml_declaration=True, pretty_print=True))


def convert(source, reference, output):
    source, reference, output = map(project_path, (source, reference, output))
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    styles = {name: (reference / name).read_bytes()
              for name in ("stylesheet.css", "page_styles.css")}
    language = 'zh' if is_chinese(source) else 'en'
    if language == 'zh':
        rule = b'.userstuff2 .calibre7 {\n  margin: 0;\n  padding: 0;\n  text-indent: 2em;\n}'
        stylesheet, count = re.subn(
            rb'\.userstuff2\s+\.calibre7\s*\{[^}]*\}', rule, styles['stylesheet.css']
        )
        styles['stylesheet.css'] = stylesheet if count else stylesheet + b'\n' + rule + b'\n'
    with Path(source).open('rb') as stream:
        doc = html.parse(stream)
    pre = deepcopy(doc.xpath('//*[@id="preface"]')[0])
    meta = pre.xpath('./div')[0]
    title = meta.xpath('./h1')[0].text_content()
    authors = [' '.join(a.text_content().split()) for a in meta.xpath(
        './div[contains(concat(" ", normalize-space(@class), " "), " byline ")]//*[@rel="author"]')]
    if not authors:
        raise ValueError('Missing author byline')
    summary = None
    for label in meta.xpath('./p[normalize-space(.)="Summary"]'):
        candidate = label.getnext()
        if candidate is not None and candidate.tag == 'blockquote':
            summary = candidate
        else:
            # Omit an orphaned Summary heading without consuming opening notes.
            meta.remove(label)
    titlemeta = E.Element('div', {'class': 'calibre1'})
    start = False
    for child in list(meta):
        if child.tag == 'h1':
            start = True
        if start:
            titlemeta.append(child)
    pages = [('Preface', pre), (title, titlemeta)]
    chapters = doc.xpath('//*[@id="chapters"]')[0]
    current = None
    for child in chapters:
        if not isinstance(child.tag, str):
            continue
        heading = child if child.tag == 'h2' else child.find('h2')
        if heading is not None:
            current = E.Element('div', {'id': f'chapter-{len(pages)-1}', 'class': 'userstuff1'})
            pages.append((' '.join(heading.text_content().split()), current))
        if current is None:
            raise ValueError('Chapter content before first heading')
        current.append(deepcopy(child))
    pages.append(('Afterword', deepcopy(doc.xpath('//*[@id="afterword"]')[0])))
    filenames = [f'page_{i:03d}.xhtml' for i in range(len(pages))]
    ids = {}
    roots = []
    for (label, content), filename in zip(pages, filenames):
        root = E.Element(f'{{{X}}}html', nsmap={None: X}, attrib={
            'lang': language, '{http://www.w3.org/XML/1998/namespace}lang': language,
        })
        head = E.SubElement(root, f'{{{X}}}head')
        E.SubElement(head, f'{{{X}}}title').text = doc.find('head/title').text
        E.SubElement(head, f'{{{X}}}meta', {'http-equiv': 'Content-Type', 'content': 'text/html; charset=utf-8'})
        for css in ('stylesheet.css', 'page_styles.css'):
            E.SubElement(head, f'{{{X}}}link', rel='stylesheet', type='text/css', href=css)
        body = E.SubElement(root, f'{{{X}}}body', {'class': 'calibre'})
        body.append(content)
        for el in content.iter():
            if not isinstance(el.tag, str):
                continue
            tag = el.tag
            style = el.get('style', '')
            center_attribute = el.get('align', '').strip().lower() == 'center'
            centered_paragraph = tag == 'p' and center_attribute
            if not centered_paragraph and (center_attribute
                    or re.search(r'(?:^|;)\s*text-align\s*:\s*center\s*(?:!important\s*)?(?:;|$)',
                                 style, re.IGNORECASE)):
                el.set('style', style.rstrip().rstrip(';') + '; text-indent: 0;' if style.strip()
                       else 'text-indent: 0;')
            old = el.get('class', '').split()
            cls = {'div': 'calibre1', 'p': 'calibre7', 'b': 'calibre2', 'strong': 'calibre2', 'i': 'calibre8', 'em': 'calibre8', 'br': 'calibre1', 'dt': 'calibre3', 'dd': 'calibre4', 'h1': 'calibre6'}.get(tag)
            if 'toc-heading' in old: cls = 'toc-heading'
            elif 'heading' in old: cls = 'heading'
            elif 'message' in old: cls = 'message'
            elif 'tags' in old: cls = 'tags'
            elif 'byline' in old: cls = 'byline'
            elif 'endnote-link' in old: cls = 'endnote-link'
            elif 'userstuff' in old: cls = 'userstuff' if tag == 'blockquote' else 'userstuff2'
            elif 'userstuff1' in old: cls = 'userstuff1'
            if tag == 'center':
                tag = 'div'; cls = 'byline'
            if centered_paragraph:
                del el.attrib['align']
                cls = 'align-center'
            if tag == 'p' and el.find('.//img') is not None and not ''.join(el.itertext()).strip():
                cls = f'{cls} image-only' if cls else 'image-only'
            if cls: el.set('class', cls)
            elif 'class' in el.attrib: del el.attrib['class']
            if tag == 'dd' and el.getnext() is None: el.set('class', 'calibre5')
            if el.get('id'):
                if el.get('id') in ids: raise ValueError('Duplicate ID')
                ids[el.get('id')] = filename
            el.tag = f'{{{X}}}{tag}'
        roots.append(root)
    images = {}
    for root in roots:
        for a in root.iter(f'{{{X}}}a'):
            href = a.get('href', '')
            if href.startswith('#'):
                target = unquote(href[1:])
                if target not in ids: raise ValueError(f'Missing fragment {href}')
                a.set('href', ids[target] + href)
        for img in root.iter(f'{{{X}}}img'):
            src = img.get('src', '')
            if not src:
                raise ValueError('Image has no source')
            if src not in images:
                data, extension, mime = load_image(src, source)
                images[src] = (f'images/image_{len(images) + 1:03d}.{extension}', data, mime)
            img.set('src', images[src][0])
            img.set('class', 'calibre10')
            if 'alt' not in img.attrib:
                img.set('alt', '')
            # Use responsive reference styling instead of HTML size attributes.
            for attribute in ('width', 'height', 'border'):
                img.attrib.pop(attribute, None)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'META-INF').mkdir()
    (output / 'mimetype').write_text('application/epub+zip')
    (output / 'META-INF/container.xml').write_text('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    for css, data in styles.items():
        (output / css).write_bytes(data)
    for name, data, _ in images.values():
        (output / name).parent.mkdir(exist_ok=True)
        (output / name).write_bytes(data)
    for filename, root in zip(filenames, roots): write(output / filename, root)
    uid = str(uuid.uuid5(uuid.NAMESPACE_URL, doc.xpath('//*[@id="preface"]/p/a[last()]/@href')[0]))
    package = E.Element(f'{{{O}}}package', nsmap={None: O}, version='2.0', attrib={'unique-identifier': 'uuid_id'})
    md = E.SubElement(package, f'{{{O}}}metadata', nsmap={'dc': D, 'opf': O})
    metadata_values = [('title', title), ('language', language), ('identifier', uid), ('publisher', 'Archive of Our Own')]
    metadata_values.extend(('creator', author) for author in authors)
    if summary is not None:
        metadata_values.append(('description', ''.join(E.tostring(c, encoding='unicode') for c in summary)))
    for key, value in metadata_values:
        el = E.SubElement(md, f'{{{D}}}{key}'); el.text = value
        if key == 'identifier': el.set('id', 'uuid_id')
        if key == 'creator': el.set(f'{{{O}}}role', 'aut')
    stats = doc.xpath('//*[@class="tags"]/dd[last()]')[0].text_content()
    dates = re.findall(r'(?:Published|Completed|Updated):\s*(\d{4}-\d{2}-\d{2})', stats)
    if dates: E.SubElement(md, f'{{{D}}}date').text = dates[-1]
    for dt in doc.xpath('//*[@class="tags"]/dt'):
        if dt.text_content().rstrip(':') in ['Rating', 'Archive Warning', 'Archive Warnings', 'Category', 'Categories', 'Fandom', 'Fandoms', 'Relationship', 'Relationships', 'Characters', 'Additional Tags']:
            for a in dt.getnext().xpath('./a'): E.SubElement(md, f'{{{D}}}subject').text = a.text_content()
    manifest = E.SubElement(package, f'{{{O}}}manifest')
    for i, name in enumerate(filenames): E.SubElement(manifest, f'{{{O}}}item', id=f'page{i}', href=name, attrib={'media-type': 'application/xhtml+xml'})
    for id_, name, mime in [('css', 'stylesheet.css', 'text/css'), ('page_css', 'page_styles.css', 'text/css'), ('ncx', 'toc.ncx', 'application/x-dtbncx+xml')]: E.SubElement(manifest, f'{{{O}}}item', id=id_, href=name, attrib={'media-type': mime})
    for i, (name, _, mime) in enumerate(images.values(), 1):
        E.SubElement(manifest, f'{{{O}}}item', id=f'image{i}', href=name, attrib={'media-type': mime})
    spine = E.SubElement(package, f'{{{O}}}spine', toc='ncx')
    for i in range(len(pages)): E.SubElement(spine, f'{{{O}}}itemref', idref=f'page{i}')
    write(output / 'content.opf', package)
    ncx = E.Element(f'{{{N}}}ncx', nsmap={None: N}, version='2005-1')
    head = E.SubElement(ncx, f'{{{N}}}head')
    for name, value in [('dtb:uid', uid), ('dtb:depth', '1'), ('dtb:totalPageCount', '0'), ('dtb:maxPageNumber', '0')]: E.SubElement(head, f'{{{N}}}meta', name=name, content=value)
    E.SubElement(E.SubElement(ncx, f'{{{N}}}docTitle'), f'{{{N}}}text').text = title
    nav = E.SubElement(ncx, f'{{{N}}}navMap')
    for i, ((label, _), filename) in enumerate(zip(pages, filenames), 1):
        point = E.SubElement(nav, f'{{{N}}}navPoint', id=f'nav{i}', playOrder=str(i))
        E.SubElement(E.SubElement(point, f'{{{N}}}navLabel'), f'{{{N}}}text').text = label
        E.SubElement(point, f'{{{N}}}content', src=filename)
    write(output / 'toc.ncx', ncx)
    add_cover(source, output)
    print(f'Created {output}: {len(pages)} XHTML pages; {len(images)} embedded images')


def load_image(src, source):
    """Read local or HTTP images and identify their format from their bytes."""
    url = urlsplit(src)
    if src.startswith('//'):
        src = 'https:' + src
        url = urlsplit(src)
    if url.scheme in ('http', 'https'):
        request = Request(src, headers={'User-Agent': 'ASTOLAT-29/1.0'})
        with urlopen(request, timeout=60, context=ssl.create_default_context(cafile=certifi.where())) as response:
            data = response.read()
    elif not url.scheme and not url.netloc:
        data = (source.parent / unquote(url.path)).read_bytes()
    else:
        raise ValueError(f'Unsupported image URL: {src}')
    with Image.open(io.BytesIO(data)) as image:
        image.verify()
        format_ = image.format
    formats = {'JPEG': ('jpg', 'image/jpeg'), 'PNG': ('png', 'image/png'),
               'GIF': ('gif', 'image/gif')}
    if format_ in formats:
        extension, mime = formats[format_]
        return data, extension, mime
    # Normalize formats such as WebP to an EPUB 2-compatible PNG.
    with Image.open(io.BytesIO(data)) as image:
        buffer = io.BytesIO()
        image.convert('RGBA').save(buffer, format='PNG')
    return buffer.getvalue(), 'png', 'image/png'



def unpack_book(source, reference, output):
    """Build in staging; ask before replacing an existing build."""
    output = project_path(output)
    if output.exists():
        while True:
            print(f'\n=============================\n{Path(source).name}\nOverwrite? [Y/N]\n=============================', flush=True)
            try:
                if sys.stdin.isatty():
                    answer = input()
                else:
                    # Leave later answers on stdin for pack.py when run by make dist.
                    answer = sys.stdin.buffer.raw.readline().decode(sys.stdin.encoding)
                    if not answer:
                        raise EOFError
                answer = answer.strip().upper()
            except EOFError:
                answer = 'N'
            if answer in ('Y', 'N'):
                break
            print('Please enter Y or N.')
        if answer == 'N':
            return False
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ao3-', dir=output.parent) as staging:
        build = Path(staging) / 'book'
        convert(source, reference, build)
        backup = Path(staging) / 'previous'
        if output.exists():
            output.rename(backup)
        try:
            build.rename(output)
        except Exception:
            if backup.exists():
                backup.rename(output)
            raise
    print(f'Build: {output}')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='HTML path; defaults to all HTML files in 0-raw')
    parser.add_argument('--reference', type=Path, default=Path('resources/css'), help='Directory containing the two stylesheets')
    parser.add_argument('--output', type=Path, help='Build directory for one source (default: 1-build/<source stem>)')
    args = parser.parse_args()
    sources = select_sources(args.source, parser)
    require_single_output(sources, parser, args.output)
    return run_batch(
        sources,
        lambda source: [args.output or Path('1-build') / source.stem],
        lambda source, paths: unpack_book(source, args.reference, paths[0]),
    )


if __name__ == '__main__':
    raise SystemExit(main())
