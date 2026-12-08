"""Render the project cover template and register it in an EPUB 2 build."""
from pathlib import Path
import argparse
import re

from lxml import etree as E, html
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
X = 'http://www.w3.org/1999/xhtml'
O = 'http://www.idpf.org/2007/opf'


def is_chinese(source):
    """Use AO3's work language, not the download page's HTML language."""
    with Path(source).open('rb') as stream:
        doc = html.parse(stream)
    values = doc.xpath('//*[@id="preface"]/div/dl/dt[normalize-space(.)="Language:"]/following-sibling::dd[1]')
    if not values:
        return False
    language = ' '.join(values[0].text_content().split()).casefold()
    return ('中文' in language or 'chinese' in language
            or re.match(r'^zh(?:[-_]|$)', language) is not None)


def metadata(source):
    with Path(source).open('rb') as stream:
        doc = html.parse(stream)
    meta = doc.xpath('//*[@id="preface"]/div')[0]
    title = ' '.join(meta.xpath('./h1')[0].text_content().split())
    authors = meta.xpath('./div[contains(concat(" ", normalize-space(@class), " "), " byline ")]//*[@rel="author"]')
    author = ', '.join(' '.join(a.text_content().split()) for a in authors)
    stats = meta.xpath('./dl[contains(concat(" ", normalize-space(@class), " "), " tags ")]/dd[last()]')[0].text_content()
    dates = dict(re.findall(r'(Published|Completed):\s*(\d{4}-\d{2}-\d{2})', stats))
    words = re.search(r'Words:\s*([\d,]+)', stats)
    if not author or not words or 'Published' not in dates:
        raise ValueError('Cover requires author, Published, and Words metadata')
    info = [f'Completed: {dates["Completed"]}'] if 'Completed' in dates else []
    info += [f'Published: {dates["Published"]}', f'Words: {int(words.group(1).replace(",", "")):,}']
    return title, author, info


def render_cover(source, destination):
    """Use a 72-DPI raster layout: one typographic point equals one pixel."""
    title, author, info = metadata(source)
    scale = 3
    template = ROOT / '3-template'
    with Image.open(template / 'cover-template.jpg') as original:
        if original.size != (600, 800):
            raise ValueError('Cover template must be 600 × 800 pixels')
        image = original.convert('RGB').resize((600 * scale, 800 * scale), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)
    text_font = 'NotoSerifSC-Medium.ttf' if is_chinese(source) else 'Georgia.ttf'
    title_font = ImageFont.truetype(str(template / text_font), 64 * scale)
    author_font = ImageFont.truetype(str(template / 'Georgia.ttf'), 30 * scale)
    info_font = ImageFont.truetype(str(template / 'LucidaGrande.ttf'), 18 * scale)
    left, width = 110 * scale, 460 * scale

    def wrap(text, font):
        lines = []
        line = ''
        for word in text.split():
            candidate = f'{line} {word}'.strip()
            if draw.textbbox((0, 0), candidate, font=font)[2] > width:
                if line:
                    lines.append(line)
                    line = ''
                # Split a single word only when it cannot fit on a line.
                for char in word:
                    if draw.textbbox((0, 0), line + char, font=font)[2] > width:
                        lines.append(line)
                        line = ''
                    line += char
            else:
                line = candidate
        if line:
            lines.append(line)
        return lines

    def block(lines, font, top, spacing, color):
        bottom = top
        for line in lines:
            bounds = draw.textbbox((0, 0), line, font=font, anchor='lt')
            draw.text((left - bounds[0], top), line, font=font, anchor='lt', fill=color)
            bottom = top + bounds[3]
            top += spacing
        return bottom

    # Anchor visible glyphs, rather than the font's ascender box, to the offsets.
    title_bottom = block(wrap(title, title_font), title_font, 100 * scale, 76 * scale, '#960001')
    author_bottom = block(wrap(author, author_font), author_font, title_bottom + 30 * scale, 38 * scale, '#000000')
    last_height = draw.textbbox((0, 0), info[-1], font=info_font, anchor='lt')[3]
    info_top = (800 - 52) * scale - last_height - (len(info) - 1) * 27 * scale
    if author_bottom + 30 * scale > info_top:
        raise ValueError('Title and author exceed the cover text area at the specified font sizes')
    block(info, info_font, info_top, 27 * scale, '#000000')
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.resize((600, 800), Image.Resampling.LANCZOS).save(destination, format="JPEG", quality=95, subsampling=0, dpi=(72, 72))
    return destination


def add_cover(source, build):
    """Add or replace the cover without changing the source or chapter files."""
    render_cover(source, build / 'cover.jpg')
    root = E.Element(f'{{{X}}}html', nsmap={None: X})
    head = E.SubElement(root, f'{{{X}}}head')
    E.SubElement(head, f'{{{X}}}title').text = 'Cover'
    E.SubElement(head, f'{{{X}}}style', type='text/css').text = 'html, body { margin: 0; padding: 0; text-align: center; } img { max-width: 100%; max-height: 100%; height: auto; }'
    body = E.SubElement(root, f'{{{X}}}body')
    paragraph = E.SubElement(body, f'{{{X}}}p', style='margin: 0; padding: 0;')
    E.SubElement(paragraph, f'{{{X}}}img', src='cover.jpg', alt='Cover')
    (build / 'cover.xhtml').write_bytes(E.tostring(root, encoding='utf-8', xml_declaration=True))
    package = E.parse(str(build / 'content.opf'))
    ns = {'o': O}
    md = package.find(f'{{{O}}}metadata')
    for old in md.xpath('o:meta[@name="cover"]', namespaces=ns):
        md.remove(old)
    E.SubElement(md, f'{{{O}}}meta', name='cover', content='cover-image')
    manifest = package.find(f'{{{O}}}manifest')
    for id_, href, mime in [('cover-image', 'cover.jpg', 'image/jpeg'), ('cover-page', 'cover.xhtml', 'application/xhtml+xml')]:
        for old in manifest.xpath('o:item[@id=$id]', namespaces=ns, id=id_):
            manifest.remove(old)
        E.SubElement(manifest, f'{{{O}}}item', id=id_, href=href, attrib={'media-type': mime})
    spine = package.find(f'{{{O}}}spine')
    for old in spine.xpath('o:itemref[@idref="cover-page"]', namespaces=ns):
        spine.remove(old)
    spine.insert(0, E.Element(f'{{{O}}}itemref', idref='cover-page'))
    guide = package.find(f'{{{O}}}guide')
    if guide is None:
        guide = E.SubElement(package.getroot(), f'{{{O}}}guide')
    for old in guide.xpath('o:reference[@type="cover"]', namespaces=ns):
        guide.remove(old)
    E.SubElement(guide, f'{{{O}}}reference', type='cover', title='Cover', href='cover.xhtml')
    package.write(str(build / 'content.opf'), encoding='utf-8', xml_declaration=True, pretty_print=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='HTML path; defaults to the only HTML file in 0-raw')
    parser.add_argument('--output', type=Path, help='JPEG output path; defaults to 1-build/<source stem>/cover.jpg')
    args = parser.parse_args()
    if args.source is None:
        sources = sorted(p for p in (ROOT / '0-raw').iterdir()
                         if p.is_file() and p.suffix.lower() in ('.html', '.htm'))
        if len(sources) != 1:
            parser.error(f'Expected exactly one HTML file in 0-raw; found {len(sources)}.')
        source = sources[0]
    else:
        source = args.source if args.source.is_absolute() else ROOT / args.source
    destination = args.output or ROOT / '1-build' / source.stem / 'cover.jpg'
    if not destination.is_absolute():
        destination = ROOT / destination
    render_cover(source, destination)
    print(f'Cover: {destination}')
