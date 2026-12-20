"""Small helpers that write paragraphs, tables, code blocks and figures into a copy of the
COMSATS report template, using the exact formatting the template's own examples use."""
import copy
import re
from xml.sax.saxutils import escape

import docx
from docx.oxml import parse_xml
from docx.shared import Inches
from PIL import Image

W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
FONT = '<w:rFonts w:ascii="Arial" w:cs="Arial" w:eastAsia="Arial" w:hAnsi="Arial"/>'
MONO = '<w:rFonts w:ascii="Courier New" w:cs="Courier New" w:eastAsia="Courier New" w:hAnsi="Courier New"/>'
CONTENT_W = 9026  # twips, from the template's data table


def _t(text):
    return f'<w:t xml:space="preserve">{escape(text)}</w:t>'


def rich_runs(text, size=22, base_bold=False, color=None):
    """Body text runs. **bold** and `code` are recognised."""
    out = []
    for part in re.split(r'(\*\*[^*]+\*\*|`[^`]+`)', text):
        if not part:
            continue
        bold = base_bold
        font = FONT
        sz = size
        if part.startswith('**'):
            part, bold = part[2:-2], True
        elif part.startswith('`'):
            part, font, sz = part[1:-1], MONO, size - 2
        rpr = font + ('<w:b/><w:bCs/>' if bold else '')
        if color:
            rpr += f'<w:color w:val="{color}"/>'
        rpr += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr>{_t(part)}</w:r>')
    return ''.join(out)


class Report:
    def __init__(self, template):
        self.doc = docx.Document(template)
        self.body = self.doc.element.body
        self.fig = 0
        self.tab = 0
        self.toc = []

    # ---------------------------------------------------------------- template edits
    def replace_text(self, old, new):
        """Replace text inside single runs everywhere (body, tables, footers)."""
        parts = [self.body] + [s.footer._element for s in self.doc.sections]
        for root in parts:
            for t in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'):
                if t.text and old in t.text:
                    t.text = t.text.replace(old, new)

    def set_cell_lines(self, label, lines):
        """Cover table: put one line per paragraph in the value cell of the row labelled `label`."""
        for tbl in self.doc.tables:
            for row in tbl.rows:
                if row.cells[0].text.strip() == label:
                    cell = row.cells[1]
                    first = cell.paragraphs[0]
                    for extra in cell.paragraphs[1:]:
                        extra._p.getparent().remove(extra._p)
                    proto = copy.deepcopy(first._p)
                    first._p.getparent().remove(first._p)
                    for line in lines:
                        p = copy.deepcopy(proto)
                        runs = p.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r')
                        for r in runs[1:]:
                            p.remove(r)
                        runs[0].find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t').text = line
                        cell._tc.append(p)
                    return

    def strip_sample_content(self, first_index):
        """Remove the template's sample pages (everything from body child `first_index`)."""
        kids = list(self.body.iterchildren())
        for el in kids[first_index:]:
            if el.tag.endswith('sectPr'):
                continue
            self.body.remove(el)

    # ---------------------------------------------------------------- appending
    def _append(self, xml):
        el = parse_xml(xml.replace('<w:p>', f'<w:p {W_NS}>', 1) if xml.startswith('<w:p>') else
                       xml.replace('<w:tbl>', f'<w:tbl {W_NS}>', 1))
        self.body.insert(len(self.body) - 1, el)  # before the final sectPr
        return el

    def doc_title(self, text):
        self._append('<w:p><w:pPr><w:spacing w:after="200" w:before="0" w:line="276"/><w:jc w:val="left"/></w:pPr>'
                     f'<w:r><w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr>{_t(text)}</w:r></w:p>')

    def toc_placeholder(self):
        self._append('<w:p><w:pPr><w:spacing w:after="120" w:before="0" w:line="276"/><w:jc w:val="left"/></w:pPr>'
                     f'<w:r><w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>{_t("Contents")}</w:r></w:p>')
        self._toc_anchor = self._append('<w:p><w:pPr><w:spacing w:after="0" w:before="0"/></w:pPr></w:p>')

    def fill_toc(self):
        anchor = self._toc_anchor
        for level, text in self.toc:
            if level == 1:
                xml = ('<w:p><w:pPr><w:spacing w:after="40" w:before="20" w:line="240"/><w:ind w:left="0"/><w:jc w:val="left"/></w:pPr>'
                       f'<w:r><w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>{_t(text)}</w:r></w:p>')
            else:
                xml = ('<w:p><w:pPr><w:spacing w:after="10" w:before="0" w:line="240"/><w:ind w:left="400"/><w:jc w:val="left"/></w:pPr>'
                       f'<w:r><w:rPr>{FONT}<w:b w:val="false"/><w:bCs w:val="false"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>{_t(text)}</w:r></w:p>')
            el = parse_xml(xml.replace('<w:p>', f'<w:p {W_NS}>', 1))
            anchor.addprevious(el)
        anchor.getparent().remove(anchor)

    def h(self, level, text, page_break=False, toc=True):
        style = {1: 'Heading1', 2: 'Heading2', 3: 'Heading3'}[level]
        pb = '<w:pageBreakBefore/>' if page_break else ''
        keep = '<w:keepNext/>'
        self._append(f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{keep}{pb}</w:pPr><w:r>{_t(text)}</w:r></w:p>')
        if toc and level <= 2:
            self.toc.append((level, text))

    def p(self, text, keep_next=False, align='both'):
        kn = '<w:keepNext/>' if keep_next else ''
        self._append(f'<w:p><w:pPr>{kn}<w:spacing w:after="120" w:before="0" w:line="276"/><w:jc w:val="{align}"/></w:pPr>'
                     f'{rich_runs(text)}</w:p>')

    def bullets(self, items, numbered=False):
        num = 3 if numbered else 2
        for item in items:
            level = 0
            if isinstance(item, tuple):
                level, item = item
            self._append(f'<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="{level}"/>'
                         f'<w:numId w:val="{num}"/></w:numPr><w:spacing w:after="60" w:before="0" w:line="276"/>'
                         f'<w:jc w:val="left"/></w:pPr>{rich_runs(item)}</w:p>')
        self._append('<w:p><w:pPr><w:spacing w:after="60" w:before="0"/></w:pPr></w:p>')

    def restart_numbering(self):
        """Add a new w:num that points at the numbered list's abstractNum, so a list starts at 1 again."""
        numbering = self.doc.part.numbering_part.element
        nums = numbering.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}num')
        src = [n for n in nums if n.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numId') == '3'][0]
        new_id = str(max(int(n.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numId')) for n in nums) + 1)
        new = copy.deepcopy(src)
        new.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numId', new_id)
        for child in list(new):
            if child.tag.endswith('lvlOverride'):
                new.remove(child)
        override = parse_xml(f'<w:lvlOverride {W_NS} w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride>')
        new.append(override)
        nums[-1].addnext(new)
        return new_id

    def steps(self, items):
        num = self.restart_numbering()
        for item in items:
            self._append(f'<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/>'
                         f'<w:numId w:val="{num}"/></w:numPr><w:spacing w:after="60" w:before="0" w:line="276"/>'
                         f'<w:jc w:val="left"/></w:pPr>{rich_runs(item)}</w:p>')
        self._append('<w:p><w:pPr><w:spacing w:after="60" w:before="0"/></w:pPr></w:p>')

    def caption(self, text):
        self._append('<w:p><w:pPr><w:spacing w:after="200" w:before="60" w:line="276"/><w:jc w:val="center"/></w:pPr>'
                     f'<w:r><w:rPr>{FONT}<w:i/><w:iCs/><w:color w:val="555555"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>{_t(text)}</w:r></w:p>')

    def _cell(self, text, width, header=False, align='left', bold=False):
        shd = '<w:shd w:fill="F2F2F2" w:color="auto" w:val="clear"/>' if header else ''
        border = ''.join(f'<w:{s} w:val="single" w:color="BFBFBF" w:sz="4"/>' for s in ('top', 'left', 'bottom', 'right'))
        return (f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{width}"/><w:tcBorders>{border}</w:tcBorders>{shd}'
                '<w:tcMar><w:top w:type="dxa" w:w="60"/><w:left w:type="dxa" w:w="100"/><w:bottom w:type="dxa" w:w="60"/>'
                '<w:right w:type="dxa" w:w="100"/></w:tcMar><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="252"/><w:jc w:val="{align}"/></w:pPr>'
                f'{rich_runs(text, size=19, base_bold=header or bold, color="000000" if header else None)}</w:p></w:tc>')

    def table(self, header, rows, widths, caption=None, bold_first=False):
        total = sum(widths)
        widths = [round(w * CONTENT_W / total) for w in widths]
        widths[-1] += CONTENT_W - sum(widths)
        borders = ''.join(f'<w:{s} w:val="single" w:color="auto" w:sz="4"/>' for s in
                          ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
        xml = [f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{CONTENT_W}"/><w:jc w:val="left"/><w:tblBorders>{borders}</w:tblBorders>'
               '<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>']
        xml.append('<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' +
                   ''.join(self._cell(h, w, header=True) for h, w in zip(header, widths)) + '</w:tr>')
        for row in rows:
            xml.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' +
                       ''.join(self._cell(str(c), w, bold=(bold_first and i == 0)) for i, (c, w) in enumerate(zip(row, widths))) + '</w:tr>')
        xml.append('</w:tbl>')
        self._append(''.join(xml))
        if caption:
            self.tab += 1
            self.caption(f'Table {self.tab}: {caption}')

    def code(self, text, title=None, size=16):
        """A code listing: one-cell table with a light grey background and monospaced lines."""
        border = ''.join(f'<w:{s} w:val="single" w:color="BFBFBF" w:sz="4"/>' for s in ('top', 'left', 'bottom', 'right'))
        paras = []
        if title:
            paras.append('<w:p><w:pPr><w:keepNext/><w:spacing w:after="60" w:before="0" w:line="240"/></w:pPr>'
                         f'<w:r><w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="3B6FB6"/><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>{_t(title)}</w:r></w:p>')
        lines = text.rstrip('\n').split('\n')
        for i, line in enumerate(lines):
            keep = '<w:keepNext/>' if len(lines) <= 30 and i < len(lines) - 1 else ''
            paras.append(f'<w:p><w:pPr>{keep}<w:spacing w:after="0" w:before="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                         f'<w:r><w:rPr>{MONO}<w:color w:val="1D2733"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>{_t(line) if line else ""}</w:r></w:p>')
        self._append(f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{CONTENT_W}"/><w:jc w:val="left"/><w:tblLayout w:type="fixed"/></w:tblPr>'
                     f'<w:tblGrid><w:gridCol w:w="{CONTENT_W}"/></w:tblGrid><w:tr><w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{CONTENT_W}"/>'
                     f'<w:tcBorders>{border}</w:tcBorders><w:shd w:fill="F7F8FA" w:color="auto" w:val="clear"/>'
                     '<w:tcMar><w:top w:type="dxa" w:w="80"/><w:left w:type="dxa" w:w="140"/><w:bottom w:type="dxa" w:w="80"/>'
                     f'<w:right w:type="dxa" w:w="140"/></w:tcMar></w:tcPr>{"".join(paras)}</w:tc></w:tr></w:tbl>')
        self._append('<w:p><w:pPr><w:spacing w:after="120" w:before="0"/></w:pPr></w:p>')

    def figure(self, path, caption, width_in=6.27, max_height_in=7.2):
        w, h = Image.open(path).size
        width = width_in
        if h / w * width > max_height_in:
            width = max_height_in * w / h
        par = self.doc.add_paragraph()  # python-docx appends before the final sectPr
        par._p.get_or_add_pPr().append(parse_xml(f'<w:keepNext {W_NS}/>'))
        par._p.get_or_add_pPr().append(parse_xml(f'<w:spacing {W_NS} w:after="0" w:before="120"/>'))
        par._p.get_or_add_pPr().append(parse_xml(f'<w:jc {W_NS} w:val="center"/>'))
        par.add_run().add_picture(path, width=Inches(width))
        # a thin grey border around the picture
        for pic in par._p.iter('{http://schemas.openxmlformats.org/drawingml/2006/picture}spPr'):
            pic.append(parse_xml('<a:ln xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="6350">'
                                 '<a:solidFill><a:srgbClr val="BFBFBF"/></a:solidFill></a:ln>'))
        self.fig += 1
        self.caption(f'Figure {self.fig}: {caption}')
        return self.fig

    def save(self, path):
        self.doc.save(path)
