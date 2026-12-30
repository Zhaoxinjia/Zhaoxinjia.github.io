#!/usr/bin/env python3
"""Rebuild bilingual CV PDFs from website data (publications.json / patents.json).

Layout replicates the author-provided 2026-10-30 CVs (A4, navy headings,
hanging-indent publication lists). Fonts: Carlito (Calibri-metric-compatible)
for English, Noto Sans CJK SC for Chinese; paths via CV_FONT_DIR.
"""
import json, os, re, sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                HRFlowable, Table, TableStyle, KeepTogether)

REPO = Path(__file__).resolve().parent.parent
FONT_DIR = Path(os.environ.get('CV_FONT_DIR', REPO / '.tools' / 'fonts'))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / 'static' / 'cv'

NAVY = HexColor('#1f3864'); ACCENT = HexColor('#2e5e8c')
BODY = HexColor('#222222'); GRAY = HexColor('#595959')

pdfmetrics.registerFont(TTFont('Carlito', FONT_DIR / 'carlito-v4-latin-regular.ttf'))
pdfmetrics.registerFont(TTFont('Carlito-Bold', FONT_DIR / 'carlito-v4-latin-700.ttf'))
pdfmetrics.registerFont(TTFont('Carlito-Italic', FONT_DIR / 'carlito-v4-latin-italic.ttf'))
pdfmetrics.registerFont(TTFont('Carlito-BoldItalic', FONT_DIR / 'carlito-v4-latin-700italic.ttf'))
pdfmetrics.registerFontFamily('Carlito', normal='Carlito', bold='Carlito-Bold',
                              italic='Carlito-Italic', boldItalic='Carlito-BoldItalic')
_dejavu = next((p for p in [FONT_DIR / 'DejaVuSans.ttf',
                             Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
                if p.exists()), None)
if _dejavu:
    pdfmetrics.registerFont(TTFont('DejaVu', _dejavu))
pdfmetrics.registerFont(TTFont('NotoSC', FONT_DIR / 'noto-sans-sc-v41-chinese-simplified_latin-regular.ttf'))
pdfmetrics.registerFont(TTFont('NotoSC-Bold', FONT_DIR / 'noto-sans-sc-v41-chinese-simplified_latin-700.ttf'))
pdfmetrics.registerFontFamily('NotoSC', normal='NotoSC', bold='NotoSC-Bold',
                              italic='NotoSC', boldItalic='NotoSC-Bold')

pubs = json.loads((REPO / 'data/publications.json').read_text())
patents = json.loads((REPO / 'data/patents.json').read_text())
by_id = {p['id']: p for p in pubs}
published = [p for p in pubs if p['status'] == 'published']
in_press = [p for p in pubs if p['status'] == 'in_press']

def citation(p, doi=False):
    """Citation markup: bold self name, italic journal, optional DOI suffix."""
    authors = ', '.join(p['authors'])
    authors = authors.replace('Xinjia Zhao', '<b>Xinjia Zhao</b>')
    if p['status'] == 'in_press':
        tail = f"<i>{p['journal']}</i>, {p['year']}, in press."
    else:
        # reuse volume/pages from stored citation after journal markup
        m = re.search(r'</em>(.*?)(?:<a |$)', p['citation']['en'])
        rest = m.group(1).strip() if m else f", {p['year']}."
        tail = f"<i>{p['journal']}</i>{rest}"
    text = f"{authors}. {p['title']} {tail}".replace('α', '<font name=\"DejaVu\">α</font>')
    if doi and p.get('doi'):
        text += f" DOI: {p['doi']}."
    return text

def styles(font, zh=False):
    s = {}
    s['name'] = ParagraphStyle('name', fontName=font + '-Bold', fontSize=20 if zh else 21,
                               leading=24, textColor=NAVY, spaceAfter=4)
    s['subtitle'] = ParagraphStyle('subtitle', fontName=font, fontSize=9.5, leading=12,
                                   textColor=GRAY, spaceAfter=2)
    s['contact'] = ParagraphStyle('contact', fontName=font, fontSize=8.5, leading=11,
                                  textColor=GRAY, spaceAfter=6)
    s['heading'] = ParagraphStyle('heading', fontName=font + '-Bold', fontSize=10.4,
                                  leading=13, textColor=NAVY, spaceBefore=7 if not zh else 8, spaceAfter=2)
    s['body'] = ParagraphStyle('body', fontName=font, fontSize=9, leading=11,
                               textColor=BODY, alignment=TA_LEFT, spaceAfter=2)
    s['bullet'] = ParagraphStyle('bullet', parent=s['body'], leftIndent=10,
                                 firstLineIndent=0, bulletIndent=2, spaceAfter=1.5)
    s['note'] = ParagraphStyle('note', fontName=font, fontSize=8.1 if zh else 8.5,
                               leading=10.5, textColor=GRAY, spaceAfter=4)
    s['pub'] = ParagraphStyle('pub', fontName=font, fontSize=8.5 if zh else 9, leading=10.8,
                              textColor=BODY, leftIndent=21, firstLineIndent=-21,
                              spaceAfter=1.2 if not zh else 2)
    s['pub_small'] = ParagraphStyle('pub_small', parent=s['pub'], fontSize=7.5,
                                    leading=9.4, leftIndent=19, firstLineIndent=-19)
    s['patent'] = ParagraphStyle('patent', parent=s['pub'], fontSize=8.5,
                                 leading=11 if not zh else 12.5)
    return s

def heading(s, text):
    return [Paragraph(text, s['heading']),
            HRFlowable(width='100%', thickness=0.6, color=ACCENT, spaceAfter=5, spaceBefore=0)]

def entry(s, n, text, style='pub'):
    return Paragraph(f'<font color="#2e5e8c"><b>[{n}]</b></font> {text}', s[style])

def footer(text):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont('Carlito' if 'Curriculum' in text else 'NotoSC', 8.1)
        canvas.setFillColor(GRAY)
        canvas.drawCentredString(A4[0] / 2, 34, f"{text} | {doc.page}")
        canvas.restoreState()
    return draw

def build_en():
    s = styles('Carlito')
    story = [Paragraph('Xinjia Zhao', s['name']),
             Paragraph('Research Assistant Professor · Dalian Institute of Chemical Physics, '
                       'Chinese Academy of Sciences', s['subtitle']),
             Paragraph('zhaoxinjia@dicp.ac.cn · ORCID 0000-0001-5101-7273 · Google Scholar · '
                       'zhaoxinjia.github.io', s['contact'])]
    story += heading(s, 'RESEARCH INTERESTS')
    story.append(Paragraph(
        'Nanopore single-molecule sensing and bioanalysis. Proposed the PIToN model for '
        'engineering aerolysin pores, achieving sub-dalton single-molecule discrimination of '
        'protein citrullination; developed new assays for neutral glycans, sialic-acid linkage '
        'isomers, and cisplatin–DNA adducts. Actively controlled, repeatedly readable '
        'single-molecule platforms (molecular ping-pong). Mechanisms resolved by molecular '
        'dynamics combined with finite-element simulation, linking pore chemistry to '
        'ionic-current signatures.', s['body']))
    story += heading(s, 'EDUCATION')
    story.append(Table([
        [Paragraph('<b>2015 – 2021</b>', s['body']),
         Paragraph('Ph.D., Condensed Matter Physics — Institute of Physics, CAS '
                   '(advisor: Prof. Xinghua Lu)', s['body'])],
        [Paragraph('<b>2011 – 2015</b>', s['body']),
         Paragraph('B.S., Physics — Jilin University, School of Physics', s['body'])],
    ], colWidths=[95, 398], style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                               ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                               ('BOTTOMPADDING', (0, 0), (-1, -1), 1)])))
    story += heading(s, 'APPOINTMENTS')
    story.append(Table([
        [Paragraph('<b>2023 – present</b>', s['body']),
         Paragraph('Research Assistant Professor — Dalian Institute of Chemical Physics, CAS '
                   '(group of Prof. Guangyan Qing)', s['body'])],
        [Paragraph('<b>2021 – 2023</b>', s['body']),
         Paragraph('Postdoctoral Researcher — Institute of Physics, CAS '
                   '(advisor: Prof. Xinghua Lu)', s['body'])],
    ], colWidths=[95, 398], style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                               ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                               ('BOTTOMPADDING', (0, 0), (-1, -1), 1)])))
    story += heading(s, 'HONORS AND AWARDS')
    for t in ['2025 First Prize, Science and Technology Award of the China Association for '
              'Instrumental Analysis (CAIA)',
              '2024 Liaoning "Xingliao Yingcai" Postdoctoral Reserve Program',
              '2023 High-level Talent (Young Talents) Program, DICP']:
        story.append(Paragraph(t, s['bullet'], bulletText='•'))
    story += heading(s, 'RESEARCH FUNDING')
    for t in ['2024 – 2025 Principal Investigator, DICP–First Affiliated Hospital of Dalian '
              'Medical University Joint Fund (DMU-1&amp;DICP UN202307): polymer-modified porous '
              'titanium alloy scaffolds for large segmental bone defect repair (¥500,000)',
              '2018 – 2020 Participant, NSFC Major Research Plan (91753136): nanopore detection '
              'of dynamic modifications of biomacromolecules (¥700,000)',
              '2016 – 2019 Participant, NSFC General Program (31571012): nanopore sequencing '
              'with DNA self-assembly labels (¥660,000)']:
        story.append(Paragraph(t, s['bullet'], bulletText='•'))
    story += heading(s, 'PUBLICATIONS')
    story.append(Paragraph(f'<i>{len(published)} published papers and {len(in_press)} manuscript '
                           'in press; # co-first author, * corresponding author.</i>', s['note']))
    n = 0
    for p in in_press + published:
        n += 1
        story.append(entry(s, n, citation(p, doi=(p['status'] == 'in_press'))))
    story += heading(s, 'PATENTS (GRANTED)')
    for pat in [x for x in patents if x['status'] == 'granted']:
        story.append(entry(s, pat['order'],
                           f"{pat['title']['en']}. Patent No. {pat['number']}. Inventors: "
                           f"{', '.join(pat['inventors']['en'])}.", 'patent'))
    story += heading(s, 'PATENT APPLICATIONS')
    for pat in [x for x in patents if x['status'] == 'application']:
        story.append(entry(s, pat['order'],
                           f"{pat['title']['en']}. Application No. {pat['number']}. Inventors: "
                           f"{', '.join(pat['inventors']['en'])}.", 'patent'))
    story += heading(s, 'PROFESSIONAL SERVICE AND MEMBERSHIPS')
    for t in ['2026 – present Full Member, Sigma Xi, The Scientific Research Honor Society '
              '(elected by nomination)',
              '2024 – present Committee member, Cardiovascular Disease Medical-Engineering '
              'Integration Committee, Liaoning Society for Cell Biology']:
        story.append(Paragraph(t, s['bullet'], bulletText='•'))
    story += heading(s, 'TECHNICAL SKILLS')
    story.append(Paragraph(
        'Solid-state nanopore fabrication and low-current ionic recording; molecular ping-pong '
        'control and FPGA-driven instrumentation; molecular dynamics and finite-element '
        'simulation of pore–molecule interactions; scientific data analysis.', s['body']))
    doc = SimpleDocTemplate(str(OUT / 'Xinjia_Zhao_CV_EN.pdf'), pagesize=A4,
                            leftMargin=51, rightMargin=51, topMargin=36, bottomMargin=42,
                            title='Xinjia Zhao — Curriculum Vitae', author='Xinjia Zhao',
                            subject='Curriculum Vitae (English)')
    doc.build(story, onFirstPage=footer('Xinjia Zhao · Curriculum Vitae'),
              onLaterPages=footer('Xinjia Zhao · Curriculum Vitae'))

# Chinese representative papers: (id, CAS quartile label or '')
REPRESENTATIVE = [('pub-25', '综合 1 区 TOP'), ('pub-26', ''), ('pub-19', '材料 2 区 TOP'),
                  ('pub-10', '化学 1 区 TOP'), ('pub-13', '材料 1 区 TOP'),
                  ('pub-23', '化学 3 区'), ('pub-02', '化学 2 区'),
                  ('pub-03', '化学 2 区'), ('pub-01', '化学 2 区')]

def build_zh():
    s = styles('NotoSC', zh=True)
    story = [Paragraph('赵新佳', s['name']),
             Paragraph('助理研究员 · 中国科学院大连化学物理研究所', s['subtitle']),
             Paragraph('zhaoxinjia@dicp.ac.cn · ORCID 0000-0001-5101-7273 · '
                       'zhaoxinjia.github.io', s['contact'])]
    story += heading(s, '教育与工作经历')
    rows = [('2023.02 – 至今', '助理研究员，中国科学院大连化学物理研究所（卿光焱研究员团队）'),
            ('2021.01 – 2023.02', '博士后，中国科学院物理研究所（合作导师：陆兴华研究员）'),
            ('2015.09 – 2021.01', '博士，凝聚态物理，中国科学院物理研究所 表面物理国家重点实验室（导师：陆兴华研究员）'),
            ('2011.09 – 2015.07', '学士，物理学，吉林大学 物理学院')]
    story.append(Table([[Paragraph(f'<b>{a}</b>', s['body']), Paragraph(b, s['body'])]
                        for a, b in rows], colWidths=[96, 391],
                       style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                         ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                         ('BOTTOMPADDING', (0, 0), (-1, -1), 2)])))
    story += heading(s, '研究方向')
    story.append(Paragraph(
        '从事纳米孔单分子检测器件与生物医学分析方法研究，围绕蛋白质翻译后修饰、糖链结构与'
        '药物–核酸相互作用，开展分子识别方法、检测平台与机理研究。', s['body']))
    for t in ['<b>纳米孔分子识别。</b>提出纳米孔工程化 PIToN 模型，实现蛋白质瓜氨酸化修饰的'
              '亚道尔顿级单分子辨识；发展面向中性糖链、唾液酸连接异构体及顺铂–DNA 加合物检测的新方法。',
              '<b>单分子操控平台。</b>研制固态纳米孔核心检测模块，发展分子乒乓与重复捕获技术，'
              '实现同一分子的多次测量，降低单次穿孔事件的随机波动，提高分子表征的一致性。',
              '<b>机制与理论。</b>结合分子动力学模拟与有限元模拟，解析孔道界面相互作用、分子运输与'
              '离子电流信号之间的关系，指导孔道设计与检测条件优化。']:
        story.append(Paragraph(t, s['bullet'], bulletText='•'))
    story += heading(s, '代表性论文')
    story.append(Paragraph(f'（共发表论文 {len(published)} 篇、接收 {len(in_press)} 篇；'
                           '# 共同第一作者，* 通讯作者；分区为中科院大类分区）', s['note']))
    n = 0
    for pid, label in REPRESENTATIVE:
        n += 1
        p = by_id[pid]
        text = citation(p)
        if p['status'] == 'in_press':
            text = text.replace('in press.', '接收。')
        if label:
            text += f'（{label}）'
        if p['status'] == 'in_press' and p.get('doi'):
            text += f" DOI: {p['doi']}."
        story.append(entry(s, n, text))
    story += heading(s, '发明专利（已授权）')
    for pat in [x for x in patents if x['status'] == 'granted']:
        story.append(entry(s, pat['order'],
                           f"{pat['title']['zh']}，专利号 {pat['number']}。发明人："
                           f"{'，'.join(pat['inventors']['zh'])}。", 'patent'))
    story += heading(s, '发明专利申请')
    for pat in [x for x in patents if x['status'] == 'application']:
        story.append(entry(s, pat['order'],
                           f"{pat['title']['zh']}，申请号 {pat['number']}。发明人："
                           f"{'，'.join(pat['inventors']['zh'])}。", 'patent'))
    story += heading(s, '主持与参与科研项目')
    rows = [('2024.01 – 2025.12', '主持，大连化物所–大连医科大学附属第一医院医工联合创新基金'
             '（DMU-1&amp;DICP UN202307）：聚合物修饰的多孔钛合金支架及其在大段骨缺损修复中的应用，50 万元'),
            ('2018.01 – 2020.12', '参与，国家自然科学基金重大研究计划（91753136）：利用纳米孔技术'
             '探测生物大分子动态修饰研究，70 万元'),
            ('2016.01 – 2019.12', '参与，国家自然科学基金面上项目（31571012）：基于 DNA 自组装标记的'
             '纳米孔测序新技术研究，66 万元')]
    story.append(Table([[Paragraph(a, s['body']), Paragraph(b, s['body'])] for a, b in rows],
                       colWidths=[96, 391],
                       style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                         ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                         ('BOTTOMPADDING', (0, 0), (-1, -1), 2)])))
    story += heading(s, '获奖与荣誉')
    rows = [('2025', '中国分析测试协会科学技术奖（CAIA）一等奖'),
            ('2024', '辽宁省“兴辽英才”博士后储备计划'),
            ('2023', '中国科学院大连化学物理研究所高层次人才（青年才俊）引进计划')]
    story.append(Table([[Paragraph(a, s['body']), Paragraph(b, s['body'])] for a, b in rows],
                       colWidths=[96, 391],
                       style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                         ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                         ('BOTTOMPADDING', (0, 0), (-1, -1), 2)])))
    story += heading(s, '学术服务与会员')
    for t in ['2026 – 至今　Sigma Xi（科学研究荣誉学会）正式会员（Full Member，经提名选举）',
              '2024 – 至今　辽宁省细胞生物学学会心血管疾病医工融合专业委员会 委员']:
        story.append(Paragraph(t, s['body']))
    story += heading(s, '其他论文')
    rep_ids = {pid for pid, _ in REPRESENTATIVE}
    others = [p for p in published if p['id'] not in rep_ids]
    story.append(Paragraph(f'（代表性论文之外的 {len(others)} 篇，按发表年份倒序；编号接续上文）',
                           s['note']))
    for p in others:
        n += 1
        story.append(entry(s, n, citation(p), 'pub_small'))
    doc = SimpleDocTemplate(str(OUT / 'Xinjia_Zhao_CV_ZH.pdf'), pagesize=A4,
                            leftMargin=54, rightMargin=54, topMargin=38, bottomMargin=42,
                            title='赵新佳 个人简历', author='Xinjia Zhao',
                            subject='Curriculum Vitae (Chinese)')
    doc.build(story, onFirstPage=footer('赵新佳 · 个人简历'),
              onLaterPages=footer('赵新佳 · 个人简历'))

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    build_en(); build_zh()
    # legacy address mirrors the Chinese CV
    (OUT / 'Xinjia_Zhao_CV.pdf').write_bytes((OUT / 'Xinjia_Zhao_CV_ZH.pdf').read_bytes())
    print('built', OUT)
