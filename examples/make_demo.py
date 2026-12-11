"""Create a synthetic DOCX package; never reads a user's manuscript."""
from pathlib import Path
from zipfile import ZipFile
import io
import sys
from PIL import Image


def create(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    stream = io.BytesIO()
    Image.new('RGB', (120, 80), (160, 160, 160)).save(stream, 'PNG')
    w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    r = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    doc = f'''<w:document xmlns:w="{w}" xmlns:r="{r}"
      xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
      xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
      xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>
      <w:p><w:r><w:t>虚构示例</w:t></w:r></w:p>
      <w:p><w:pPr><w:pStyle w:val="ChineseBody"/></w:pPr><w:r><w:t>这是一段虚构报道。</w:t></w:r></w:p>
      <w:p><w:pPr><w:pStyle w:val="EnglishBody"/></w:pPr><w:r><w:t>This is a fictional report.</w:t></w:r></w:p>
      <w:p><w:hyperlink r:id="source"><w:r><w:t>Source</w:t></w:r></w:hyperlink></w:p>
      <w:p><w:r><w:drawing><wp:inline><wp:extent cx="1200000" cy="800000"/>
      <wp:docPr id="1" name="synthetic" descr="虚构示例图片"/>
      <a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>
      <pic:nvPicPr><pic:cNvPr id="1" name="synthetic.png"/><pic:cNvPicPr/></pic:nvPicPr>
      <pic:blipFill><a:blip r:embed="image"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
      <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="1200000" cy="800000"/></a:xfrm>
      <a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
      </pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>
      <w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>'''
    relationships = f'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
      <Relationship Id="source" Type="{r}/hyperlink" Target="https://example.org/report" TargetMode="External"/>
      <Relationship Id="image" Type="{r}/image" Target="media/synthetic.png"/>
      <Relationship Id="styles" Type="{r}/styles" Target="styles.xml"/></Relationships>'''
    content_types = '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
      <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
      <Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>
      <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
      <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
      </Types>'''
    styles = f'''<w:styles xmlns:w="{w}"><w:style w:type="paragraph" w:styleId="ChineseBody"><w:name w:val="Chinese Body"/><w:rPr><w:rFonts w:ascii="Example Font"/><w:sz w:val="28"/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="EnglishBody"><w:name w:val="English Body"/></w:style></w:styles>'''
    with ZipFile(directory / 'article.docx', 'w') as package:
        for name, data in {'[Content_Types].xml': content_types, 'word/document.xml': doc,
                           'word/styles.xml': styles, 'word/_rels/document.xml.rels': relationships,
                           '_rels/.rels': f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="document" Type="{r}/officeDocument" Target="word/document.xml"/></Relationships>',
                           'word/media/synthetic.png': stream.getvalue()}.items():
            package.writestr(name, data)
    return directory / 'article.docx'


if __name__ == '__main__':
    print(create(sys.argv[1]))
