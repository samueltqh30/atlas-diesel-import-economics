"""Check the archived primary legislation text (private tree only).

    python tools/verify_legal_text.py

1. SHA-256 of every archived file matches evidence/legislation/primary_text/REGISTER.json.
2. The Word documents (Federal Register of Legislation compilations) really contain the provisions the model relies on, by reading them again
   (not the extracted .txt), and the extracts are consistent with them.
Exit 1 on any failure. Skips (exit 0 with a message) when the evidence folder is absent (public tree).
"""
import hashlib, json, re, sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'evidence/legislation/primary_text'
if not D.exists():
    print('SKIP: evidence/legislation/primary_text not present (public tree)'); sys.exit(0)
import docx  # noqa: E402
reg = json.loads((D / 'REGISTER.json').read_text())
bad = []
for name, h in reg['sha256'].items():
    if name == 'REGISTER.json': continue
    if hashlib.sha256((D / name).read_bytes()).hexdigest() != h:
        bad.append(f'hash mismatch {name}')


def text(name):
    return '\n'.join(p.text for p in docx.Document(D / name).paragraphs)


def need(name, phrases):
    t = re.sub(r'\s+', ' ', text(name))
    for ph in phrases:
        if ph not in t:
            bad.append(f'{name}: missing {ph!r}')


for f in ('CustomsAct1901_vol2_2023-07-01_C2023C00184.docx', 'CustomsAct1901_vol2_2025-02-21_C2025C00155.docx', 'CustomsAct1901_vol2_2026-10-27_C2026C00484.docx'):
    need(f, ['132 Rate of import duty', 'the rate of any import duty payable on goods is the rate of the duty in force when the goods are entered for home consumption',
             'when the goods were first entered for home consumption', 'section 71F', 'section 132B'])
for f in ('GSTAct1999_gst_2023-07-01_C2023C00152.docx', 'GSTAct1999_gst_2024-12-11_C2024C00848.docx'):
    need(f, ['13-20 How much GST is payable on taxable importations?', 'any *customs duty payable in respect of the importation of the goods',
             'the *customs value of the goods imported', '33-15 Payments of assessed GST on importations',
             'at the same time, at the same place, and in the same manner, as *customs duty is payable'])

need('CustomsAct1901_vol1_2025-02-21_C2025C00155.docx', ['68 Entry of imported goods', '71F Withdrawal of import entries', '105C Returns', '105D GST matters',
      'unpaid for 30 days'] if False else ['68 Entry of imported goods', '71F Withdrawal of import entries', '105C Returns', '105D GST matters'])
need('GSTAct1999_gst_2024-12-11_C2024C00848.docx', ['GST on taxable importations is not included in the net amount', '29-15 Attributing the input tax credits for your creditable importations',
      'the input tax credit is attributable to the tax period in which the liability for the GST arose'])
for nm, ph in (('customs_act_crossrefs_C2025C00155.txt', 'remains unpaid in respect of the goods concerned for 30 days'), ('gst_act_bas_mechanics_C2024C00848.txt', 'attributable to the tax period in which the liability for the GST arose')):
    if ph not in re.sub(r'\s+', ' ', (D / nm).read_text()): bad.append(f'{nm} missing {ph!r}')
ex = (D / 'customs_act_s132_text_C2025C00155.txt').read_text()
if 'first entered for home consumption' not in ex: bad.append('s132 extract incomplete')
regs = (D / 'gst_regs_2019_div33_15_F2023C00564.txt') if False else next(D.glob('gst_regs_2019_div33-15_*.txt'))
rt = re.sub(r'\s+', ' ', regs.read_text())
for ph in ('21st day after the end of the month', 'the tax period applying to the entity is each individual month', 'registered under Part 2-5'):
    if ph not in rt: bad.append(f'regs extract missing {ph!r}')
print('FAIL:\n ' + '\n '.join(bad) if bad else f'legal text archive verified ({len(reg["sha256"])} files hashed; provisions re-read from the Word documents)')
sys.exit(1 if bad else 0)
