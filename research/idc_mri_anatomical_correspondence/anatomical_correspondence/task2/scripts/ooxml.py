"""Minimal stdlib writers for .xlsx and .docx (Office Open XML).

Written because no openpyxl / python-docx / xlsxwriter is installed in any project environment and
installing packages requires approval (AGENTS.md). Supports what the Task 2 deliverables need:
xlsx - multiple sheets, inline strings, numbers, formulas with cached values, styles, column widths,
       frozen panes, autofilters, conditional formatting (cellIs equal), row heights, defined names.
docx - title/headings/paragraphs with bold runs, bullet lists, tables with header shading,
       inline PNG images with captions, page setup (US Letter, 1-inch margins).
"""
import zipfile, struct, datetime, re
from xml.sax.saxutils import escape as _esc

_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")


def esc(s):
    return _esc(_BAD.sub("", str(s)), {'"': "&quot;"})


def col_letter(i):  # 0-based
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


# ============================================================================ XLSX
class Formula:
    def __init__(self, f, cached):
        self.f, self.cached = f.lstrip("="), cached


class Sheet:
    def __init__(self, name):
        self.name = name[:31]
        self.rows = {}        # r -> {c: (value, style)}
        self.widths = {}
        self.heights = {}
        self.freeze = None    # (row, col) = first unfrozen cell, 0-based
        self.autofilter = None
        self.cond = []        # (sqref, value, dxf)

    def set(self, r, c, v, style=0):
        self.rows.setdefault(r, {})[c] = (v, style)

    def table(self, r0, header, rows, hstyle=1, styles=None):
        for j, h in enumerate(header):
            self.set(r0, j, h, hstyle)
        for i, row in enumerate(rows, start=1):
            for j, v in enumerate(row):
                self.set(r0 + i, j, v, (styles or {}).get(j, 2))
        return r0 + len(rows)

    def xml(self):
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
               '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">']
        maxr = max(self.rows) if self.rows else 0
        maxc = max((max(v) for v in self.rows.values() if v), default=0)
        out.append('<dimension ref="A1:%s%d"/>' % (col_letter(maxc), maxr + 1))
        out.append('<sheetViews><sheetView workbookViewId="0"%s>' % (' tabSelected="1"' if getattr(self, "selected", False) else ""))
        if self.freeze:
            r, c = self.freeze
            tl = "%s%d" % (col_letter(c), r + 1)
            pane = "bottomRight" if r and c else ("bottomLeft" if r else "topRight")
            attrs = (' xSplit="%d"' % c if c else "") + (' ySplit="%d"' % r if r else "")
            out.append('<pane%s topLeftCell="%s" activePane="%s" state="frozen"/><selection pane="%s" activeCell="%s" sqref="%s"/>' % (attrs, tl, pane, pane, tl, tl))
        out.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>')
        if self.widths:
            out.append("<cols>" + "".join('<col min="%d" max="%d" width="%.1f" customWidth="1"/>' % (c + 1, c + 1, w) for c, w in sorted(self.widths.items())) + "</cols>")
        out.append("<sheetData>")
        for r in sorted(self.rows):
            ht = self.heights.get(r)
            out.append('<row r="%d"%s>' % (r + 1, ' ht="%.1f" customHeight="1"' % ht if ht else ""))
            for c in sorted(self.rows[r]):
                v, s = self.rows[r][c]
                ref = "%s%d" % (col_letter(c), r + 1)
                if v is None or v == "":
                    out.append('<c r="%s" s="%d"/>' % (ref, s))
                elif isinstance(v, Formula):
                    if isinstance(v.cached, (int, float)):
                        out.append('<c r="%s" s="%d"><f>%s</f><v>%s</v></c>' % (ref, s, esc(v.f), v.cached))
                    else:
                        out.append('<c r="%s" s="%d" t="str"><f>%s</f><v>%s</v></c>' % (ref, s, esc(v.f), esc(v.cached)))
                elif isinstance(v, bool):
                    out.append('<c r="%s" s="%d" t="inlineStr"><is><t>%s</t></is></c>' % (ref, s, "Y" if v else "N"))
                elif isinstance(v, (int, float)):
                    out.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, s, v))
                else:
                    out.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, s, esc(v)))
            out.append("</row>")
        out.append("</sheetData>")
        if self.autofilter:
            out.append('<autoFilter ref="%s"/>' % self.autofilter)
        prio = 1
        for sqref, value, dxf in self.cond:
            out.append('<conditionalFormatting sqref="%s"><cfRule type="cellIs" dxfId="%d" priority="%d" operator="equal"><formula>"%s"</formula></cfRule></conditionalFormatting>' % (sqref, dxf, prio, esc(value)))
            prio += 1
        out.append('<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/><pageSetup orientation="landscape"/>')
        out.append("</worksheet>")
        return "".join(out)


# style indices used by callers
XS_DEFAULT, XS_HEADER, XS_WRAP, XS_TITLE, XS_NOTE, XS_BOLD, XS_INT, XS_BOLDWRAP, XS_SECTION = range(9)
DXF_DIRECT, DXF_COND, DXF_PENDING, DXF_NOTCOMP, DXF_CORE, DXF_FAIL = range(6)

XLSX_STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="5">
<font><sz val="10"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="14"/><color rgb="FF1F3864"/><name val="Calibri"/><family val="2"/></font>
<font><i/><sz val="9"/><color rgb="FF595959"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="10"/><name val="Calibri"/><family val="2"/></font>
</fonts>
<fills count="4">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF3B4A5C"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFE7ECF2"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left/><right/><top/><bottom style="thin"><color rgb="FFBFBFBF"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="9">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="4" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="1" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="top"/></xf>
<xf numFmtId="0" fontId="4" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="4" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
<dxfs count="6">
<dxf><fill><patternFill><bgColor rgb="FFDCEBFA"/></patternFill></fill></dxf>
<dxf><fill><patternFill><bgColor rgb="FFDDF3EC"/></patternFill></fill></dxf>
<dxf><fill><patternFill><bgColor rgb="FFFCEFD2"/></patternFill></fill></dxf>
<dxf><fill><patternFill><bgColor rgb="FFECECEC"/></patternFill></fill></dxf>
<dxf><font><b/></font></dxf>
<dxf><font><b/><color rgb="FF9C0006"/></font><fill><patternFill><bgColor rgb="FFFFC7CE"/></patternFill></fill></dxf>
</dxfs>
</styleSheet>"""


class Workbook:
    def __init__(self, title, creator="IDC MRI segmentation pilot"):
        self.sheets, self.title, self.creator, self.names = [], title, creator, []

    def add(self, name):
        s = Sheet(name); self.sheets.append(s); return s

    def save(self, path):
        n = len(self.sheets)
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
              '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
              '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>']
        ct += ['<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(n)]
        ct.append("</Types>")
        wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><bookViews><workbookView activeTab="0"/></bookViews><sheets>']
        wb += ['<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (esc(s.name), i + 1, i + 1) for i, s in enumerate(self.sheets)]
        wb.append("</sheets>")
        dn = [(("_xlnm._FilterDatabase", i, "'%s'!%s" % (s.name.replace("'", "''"), "$" + re.sub(r"([A-Z]+)(\d+)", r"\1$\2", s.autofilter).replace(":", ":$")))) for i, s in enumerate(self.sheets) if s.autofilter]
        if dn:
            wb.append("<definedNames>" + "".join('<definedName name="%s" localSheetId="%d" hidden="1">%s</definedName>' % (a, b, esc(c)) for a, b, c in dn) + "</definedNames>")
        wb.append('<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
        rels += ['<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1) for i in range(n)]
        rels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' % (n + 1))
        root = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>')
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                '<dc:title>%s</dc:title><dc:creator>%s</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created></cp:coreProperties>' % (esc(self.title), esc(self.creator), now))
        app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
               '<Application>stdlib ooxml.py</Application></Properties>')
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", "".join(ct)); z.writestr("_rels/.rels", root)
            z.writestr("docProps/core.xml", core); z.writestr("docProps/app.xml", app)
            z.writestr("xl/workbook.xml", "".join(wb)); z.writestr("xl/_rels/workbook.xml.rels", "".join(rels))
            z.writestr("xl/styles.xml", XLSX_STYLES)
            for i, s in enumerate(self.sheets):
                z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), s.xml())


# ============================================================================ DOCX
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
DOCX_STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles %s>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:b/><w:color w:val="1F3864"/><w:sz w:val="34"/><w:szCs w:val="34"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="200"/></w:pPr><w:rPr><w:color w:val="595959"/><w:sz w:val="20"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="1F3864"/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="160" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="2F5496"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="160"/></w:pPr><w:rPr><w:i/><w:color w:val="404040"/><w:sz w:val="18"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="40"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr></w:style>
<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
</w:styles>""" % W
NUMBERING = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering %s><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
             '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="240"/></w:pPr></w:lvl>'
             '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>') % W


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(32)
    w, h = struct.unpack(">II", head[16:24])
    return w, h


class Document:
    def __init__(self, title):
        self.body, self.images, self.title = [], [], title

    @staticmethod
    def _runs(text, size=None):
        """**bold** markup -> runs."""
        out = []
        for i, part in enumerate(re.split(r"\*\*", text)):
            if not part:
                continue
            rpr = ("<w:b/>" if i % 2 else "") + ('<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (size, size) if size else "")
            out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % ("<w:rPr>%s</w:rPr>" % rpr if rpr else "", esc(part)))
        return "".join(out)

    def p(self, text, style=None, keep_next=False):
        ppr = ('<w:pStyle w:val="%s"/>' % style if style else "") + ("<w:keepNext/>" if keep_next else "")
        self.body.append('<w:p>%s%s</w:p>' % ("<w:pPr>%s</w:pPr>" % ppr if ppr else "", self._runs(text)))

    def h1(self, t): self.p(t, "Heading1")
    def h2(self, t): self.p(t, "Heading2")
    def bullet(self, t): self.p(t, "ListBullet")

    def table(self, header, rows, widths_in, font=17, shade="D9E2F3"):
        tw = [int(w * 1440) for w in widths_in]
        x = ['<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>' % sum(tw)]
        for b in ("top", "bottom", "insideH"):
            x.append('<w:%s w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>' % b)
        x.append('</w:tblBorders><w:tblCellMar><w:top w:w="30" w:type="dxa"/><w:left w:w="70" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>')
        x += ['<w:gridCol w:w="%d"/>' % w for w in tw]
        x.append("</w:tblGrid>")
        for ri, row in enumerate([header] + list(rows)):
            x.append("<w:tr>%s" % ('<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if ri == 0 else "<w:trPr><w:cantSplit/></w:trPr>"))
            for ci, cell in enumerate(row):
                sh = '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % shade if ri == 0 else ""
                txt = "**%s**" % cell if ri == 0 else str(cell)
                paras = "".join('<w:p><w:pPr><w:pStyle w:val="TableText"/></w:pPr>%s</w:p>' % self._runs(line, font) for line in txt.split("\n"))
                x.append('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s</w:tcPr>%s</w:tc>' % (tw[ci], sh, paras))
            x.append("</w:tr>")
        x.append("</w:tbl>")
        self.body.append("".join(x))
        self.body.append('<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')

    def image(self, path, width_in, caption=None):
        self.images.append(path)
        rid = "rIdImg%d" % len(self.images)
        pw, ph = png_size(path)
        cx = int(width_in * 914400); cy = int(cx * ph / pw)
        n = len(self.images)
        self.body.append(
            '<w:p><w:pPr><w:keepNext/><w:spacing w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"><wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Picture %d"/>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="%d" name="image%d.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            '<pic:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>' % (cx, cy, n, n, n, n, rid, cx, cy))
        if caption:
            self.p(caption, "Caption")

    def page_break(self):
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def save(self, path):
        sect = ('<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="540" w:footer="540" w:gutter="0"/></w:sectPr>')
        doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body>%s%s</w:body></w:document>' % (W, "".join(self.body), sect)
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
              '<Default Extension="png" ContentType="image/png"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        root = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
        rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rIdNum" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>']
        rels += ['<Relationship Id="rIdImg%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image%d.png"/>' % (i + 1, i + 1) for i in range(len(self.images))]
        rels.append("</Relationships>")
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                '<dc:title>%s</dc:title><dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created></cp:coreProperties>' % (esc(self.title), now))
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", root); z.writestr("docProps/core.xml", core)
            z.writestr("word/document.xml", doc); z.writestr("word/styles.xml", DOCX_STYLES); z.writestr("word/numbering.xml", NUMBERING)
            z.writestr("word/_rels/document.xml.rels", "".join(rels))
            for i, p in enumerate(self.images):
                z.write(p, "word/media/image%d.png" % (i + 1))
