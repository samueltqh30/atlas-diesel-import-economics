"""Render docs/examples/synthetic_cargo_example.md to the employer-facing 4-page PDF (pandoc + wkhtmltopdf).

    python tools/render_example_pdf.py   ->  docs/examples/ATLAS_Illustrative_Cargo_Demonstration.pdf

Page 1 question and inputs; page 2 outputs and decision-boundary chart; page 3 stress cases, reading and the dashboard screenshot.
Commercial inputs are invented round numbers; the customs duty rate is authentic. No AIP, RBA or other market data.
"""
import sys
sys.dont_write_bytecode = True
import subprocess
from pathlib import Path

EX = Path(__file__).resolve().parents[1] / 'docs/examples'
PDF = 'ATLAS_Illustrative_Cargo_Demonstration.pdf'
head = """<style>body{font:10.5pt/1.4 Arial,sans-serif;margin:0!important;max-width:none!important;padding:0!important} table{border-collapse:collapse;font-size:9pt;width:100%;page-break-inside:avoid}
tr,img,blockquote{page-break-inside:avoid} td,th{border:1px solid #bbb;padding:2px 7px;text-align:left} th{background:#eef2f6}
img{max-width:100%} blockquote{color:#222;background:#fde8e6;border:1px solid #b3382c;margin:8px 0;padding:6px 12px}
h1{font-size:19pt;margin:0 0 6px} h2{font-size:13pt;margin:14px 0 6px;page-break-after:avoid} p{margin:5px 0} .pb{page-break-before:always}
figure{margin:6px 0;page-break-inside:avoid} figcaption{font-size:8.5pt;color:#555} header#title-block-header{margin-bottom:6px} .shot img{width:100%}</style>"""
(EX / '_head.html').write_text(head)
cover = ("This is a short demonstration of what the ATLAS engine and workbench compute for a hypothetical 35,000 MT Singapore to Sydney diesel cargo. "
         "I am an NUS Chemical Engineering student (Samuel Tan Qing Hui) and this is an independent project. The commercial inputs are round numbers I made up; "
         "the customs duty rate is the real statutory rate. It uses no third-party market data and no historical results, it is not professional trading experience, and it is not advice.\n\n")
src = (EX / 'synthetic_cargo_example.md').read_text()
src = src.replace('\nRegenerate (scratch)', '\nRegenerate (scratch)')
brk = '\n<div class="pb"></div>\n\n'
for h in ('## 3. Model outputs', '## 5. Coherent stress cases'):
    assert h in src, h
    src = src.replace('\n' + h, brk + h, 1)
src = src.replace('![Workbench screenshot (illustrative inputs)](dashboard_synthetic_example.png)',
                  '<div class="shot">\n\n![Workbench with the illustrative inputs (screenshot of the app; the red banner was added for this document)](dashboard_synthetic_example.png)\n\n</div>')
(EX / '_tmp.md').write_text(cover + src)
subprocess.run(['pandoc', str(EX / '_tmp.md'), '-f', 'markdown', '-t', 'html', '-s', '--metadata', 'title=ATLAS: illustrative cargo demonstration', '-H', str(EX / '_head.html'),
                '--resource-path', str(EX), '-o', str(EX / '_tmp.html')], check=True)
subprocess.run(['wkhtmltopdf', '--enable-local-file-access', '-q', '--page-size', 'A4', '--zoom', '1.0', '-T', '14mm', '-B', '16mm', '-L', '14mm', '-R', '14mm',
               
                str(EX / '_tmp.html'), str(EX / PDF)], check=False)
for f in ('_head.html', '_tmp.md', '_tmp.html'):
    (EX / f).unlink(missing_ok=True)
print('rendered', PDF)
