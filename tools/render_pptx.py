#!/usr/bin/env python3
"""スライド仕様(YAML)から、PowerPoint で編集できる .pptx を作る。

使い方:
  python3 tools/render_pptx.py <資料のディレクトリ> [--chapter 章のID | --only ID ...] [--out 出力先.pptx] [--preview 画像の置き場]
  python3 tools/render_pptx.py --patterns                      描ける型の一覧を出す

読むものは tools/render.py と同じである。題、要点、限定、ノート、参照の置き換え、図の配置は、render.py の計算をそのまま使う。
ここで行うのは、その結果を PowerPoint の図形、表、プレースホルダーに置き換えることだけである。設計は docs/records/pptx-output.md。

出すもの(既定は <資料のディレクトリ>/build/): deck.pptx(--chapter では deck-<章>.pptx)と、同じ名前の .check.json(書いた後に開き直して確かめた結果)。
--preview は、LibreOffice で PDF と PNG にする(目視のため。PowerPoint の表示とは同じにならない)。
文字と図は画像にしない。文字を下限より小さくしない。収まらない内容と描けない型は、診断として報告し、終了コードを1にする。
"""
import argparse
import collections
import copy
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render as R   # noqa: E402

try:
    from lxml import etree
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import qn
    from pptx.util import Emu
except ImportError:
    sys.exit('作れない: python-pptx がない。pip install python-pptx')

FONT = '游ゴシック'       # テーマの字体。Windows と Office に付く
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
MARK = '・'
SEP = '　　'               # 脚注の項目の間
FOOT_W = R.CW - 64         # 脚注の幅(右端のページ番号を除く)
MAIN_H = 440               # レイアウトに置く、中身の枠の高さ
STATEMENT_LH, LIST_LH, SUB_LH, PLAIN_LH = 1.45, 1.25, 1.25, 1.45
LIST_FS, LIST_IND, LIST_GAP, SUB_GAP = 28, 1.1, 9, 2        # GAP: 項目の前の間
CELL_PAD, CELL_LH = 12, 1.4

E = lambda s: html.escape(str(s), quote=True)
px = lambda v: int(round(v * 9525))        # 1280px = 13.333インチ
sz = lambda v: int(round(v * 75))          # px → 1/100pt


# ---------------------------------------------------------------- 文字の幅と行の数

def ruler(text, size, bold=False):
    """文字列の幅(px)。開く側の字体が分からないため、和文は1字を1文字分の幅とし、欧文は確認用の字体の幅と0.6字分の大きい方とする。
    和文と欧文の間には、0.2字分の空きを見込む(LibreOffice は空ける)"""
    text = str(text)
    wide = [unicodedata.east_asian_width(c) in 'WFA' for c in text]
    w = sum(1.0 if k else max(0.6, R.font_width(c, 1)) for c, k in zip(text, wide))
    w += 0.2 * sum(a != b and ' ' not in text[i:i + 2] for i, (a, b) in enumerate(zip(wide, wide[1:])))
    return w * size * (1.03 if bold else 1.0)


def count_lines(text, fs, width, bold=False):
    """PowerPoint の折り返し(幅いっぱいまで詰め、禁則は前の字ごと次の行へ送る)で何行になるか"""
    n = 0
    for para in str(text).split('\n'):
        cur, n = '', n + 1
        for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.,&%+\-_/#]*|.', para):
            if not cur or ruler((cur + t).rstrip(), fs, bold) <= width + 0.5:
                cur += t
                continue
            k = len(cur)
            head = t
            while k > 1 and (head[0] in R.NO_START or cur[k - 1] in R.NO_END):
                k -= 1
                head = cur[k] + head
            cur, n = cur[k:] + t, n + 1
    return n


# ---------------------------------------------------------------- 土台(テーマ、マスター、レイアウト)

def solid(color, theme):
    c = color.lstrip('#').upper()
    c = c * 2 if len(c) == 3 else c
    return f'<a:solidFill><a:schemeClr val="{theme[c]}"/></a:solidFill>' if c in theme else f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'


def ppr(tag, theme, *, fs=None, lh=None, bold=False, color=R.INK, algn='l', before=0, marl=0, indent=0, bullet=False, rpr=True):
    """段落の書式。行の間隔は、字体によって行の高さが変わらないよう、固定の値(ポイント)で書く"""
    x = f'<{tag} {NS if tag == "a:pPr" else ""} marL="{px(marl)}" indent="{px(indent)}" algn="{algn}" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
    x += f'<a:lnSpc><a:spcPts val="{sz(fs * lh)}"/></a:lnSpc><a:spcBef><a:spcPts val="{sz(before)}"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft>'
    x += f'<a:buFont typeface="+mj-lt"/><a:buChar char="{MARK}"/>' if bullet else '<a:buNone/>'
    if rpr:
        x += (f'<a:defRPr sz="{sz(fs)}" b="{int(bold)}" kern="1200">{solid(color, theme)}<a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/>'
              '<a:cs typeface="+mn-cs"/></a:defRPr>')
    return x + f'</{tag}>'


def ph_xml(n, spec, theme):
    """レイアウトとマスターに置く、プレースホルダー1つ"""
    name, typ, idx, (x, y, w, h), levels, anchor, prompt = spec
    lst = ''.join(ppr(f'a:lvl{i}pPr', theme, **lv) for i, lv in enumerate(levels, 1))
    t = f'type="{typ}" ' if typ else ''
    i = f'idx="{idx}" ' if idx else ''
    body = (f'<a:p><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="ja-JP"/><a:t>‹#›</a:t></a:fld></a:p>' if typ == 'sldNum'
            else f'<a:p><a:r><a:rPr lang="ja-JP" altLang="en-US"/><a:t>{E(prompt)}</a:t></a:r></a:p>')
    return parse_xml(
        f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{n}" name="{E(name)}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph {t}{i}/></p:nvPr></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{px(x)}" y="{px(y)}"/><a:ext cx="{px(w)}" cy="{px(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        f'<p:txBody><a:bodyPr vert="horz" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
        f'<a:lstStyle>{lst}</a:lstStyle>{body}</p:txBody></p:sp>')


TITLE_H, POINT_LINE = R.TITLE_FS * R.TITLE_LH, R.POINT_FS * R.POINT_LH
FOOT_LINE, FOOT_TOP = R.FOOT_FS * R.FOOT_LH, R.H - R.BOTTOM - R.FOOT_MIN
POINT_Y = R.TOP + TITLE_H + 8
MAIN_Y = POINT_Y + POINT_LINE + R.GAP_MAIN
PT, SUB, NUM, FOOT = 10, 11, 14, 12          # プレースホルダーの番号(要点、中身の文、章の番号、脚注)
L_TITLE = [dict(fs=R.TITLE_FS, lh=R.TITLE_LH, bold=True)]
L_POINT = [dict(fs=R.POINT_FS, lh=R.POINT_LH, bold=True)]
L_NOTE = [dict(fs=R.BODY, lh=PLAIN_LH, color=R.TEXT2)]
L_LIST = [dict(fs=LIST_FS, lh=LIST_LH, before=LIST_GAP, marl=LIST_FS * LIST_IND, indent=-LIST_FS * LIST_IND, bullet=True),
          dict(fs=R.BODY, lh=SUB_LH, before=SUB_GAP, color=R.TEXT2, marl=LIST_FS * LIST_IND + 40)]
L_PLAIN = [dict(fs=R.BODY, lh=PLAIN_LH, before=5, marl=R.BODY * 1.1, indent=-R.BODY * 1.1, bullet=True)]
L_INDEX = [dict(fs=26, lh=1.5, bold=True, before=10, marl=64, indent=-64), dict(fs=R.BODY, lh=PLAIN_LH, before=2, marl=128, indent=-64)]
P_TITLE = ('題', 'title', None, (R.MX, R.TOP, R.CW, TITLE_H), L_TITLE, 't', '題')
P_POINT = ('要点', 'body', PT, (R.MX, POINT_Y, R.CW, POINT_LINE), L_POINT, 't', '要点')
P_FOOT = ('脚注', 'body', FOOT, (R.MX, FOOT_TOP + 7, FOOT_W, R.FOOT_MIN - 7), [dict(fs=R.FOOT_FS, lh=R.FOOT_LH, color=R.TEXT3)], 't', '限定、出どころ、出典')
P_NUM = ('ページ番号', 'sldNum', 13, (R.W - R.MX - 60, R.H - R.BOTTOM - FOOT_LINE, 60, FOOT_LINE), [dict(fs=R.FOOT_FS, lh=R.FOOT_LH, color=R.TEXT3, algn='r')], 'b', '')


def sub(levels, y=MAIN_Y, h=MAIN_H, name='中身の文', prompt='中身の文'):
    return (name, 'body', SUB, (R.MX, y, R.CW, h), levels, 't', prompt)


LAYOUTS = {   # 名前 → プレースホルダー。ページ番号は全てに置く
    '図(要点は題の下)': [P_TITLE, P_POINT, sub(L_NOTE, 560, 60, '図の説明', '図の説明'), P_FOOT],
    '図(要点は図の下)': [P_TITLE, ('要点', 'body', PT, (R.MX, 540, R.CW, POINT_LINE * 2), L_POINT, 't', '要点'), sub(L_NOTE, 480, 60, '図の説明', '図の説明'), P_FOOT],
    '言い切り': [P_TITLE, ('要点', 'body', PT, (R.MX, 260, R.CW, R.POINT_BODY_FS * STATEMENT_LH * 2), [dict(fs=R.POINT_BODY_FS, lh=STATEMENT_LH, bold=True)], 't', '要点'),
              sub(L_NOTE, 390, 80, '補足', '補足'), P_FOOT],
    '箇条書き': [P_TITLE, P_POINT, sub(L_LIST), P_FOOT],
    'まとめ': [P_TITLE, P_POINT, sub(L_PLAIN), P_FOOT],
    '章扉': [('章の番号', 'body', NUM, (R.MX, 230, R.CW, 34), [dict(fs=26, lh=1.3, color=R.TEXT3)], 't', '第n章'),
           ('題', 'title', None, (R.MX, 270, R.CW, 63), [dict(fs=48, lh=1.3, bold=True)], 't', '章の題'),
           sub([dict(fs=30, lh=1.45), dict(fs=R.KICKER_FS, lh=1.3, color=R.TEXT3)], 385, 80, '章で答える問い', '章で答える問い')],
    '一覧': [P_TITLE, sub(L_INDEX, R.TOP + TITLE_H + R.GAP_MAIN, 530)],
}


def scheme(deck):
    """テーマの色。資料の表現規約の色の割り当てを、上から6つまでアクセントに入れる"""
    vals = dict(dk1=R.INK, lt1='#FFFFFF', dk2=R.TEXT2, lt2='#F3F4F6')
    acc = list(dict.fromkeys(str(c) for c in deck.colors.values()))
    acc = (acc + [c for c in ('#6B7280', R.GRAY_LINE, '#D1D5DB', R.PART, R.TEXT3, '#F9FAFB') if c not in acc])[:6]
    vals.update({f'accent{i}': c for i, c in enumerate(acc, 1)})
    vals.update(hlink=R.TEXT2, folHlink=R.TEXT3)
    names = {'dk1': 'tx1', 'lt1': 'bg1', 'dk2': 'tx2', 'lt2': 'bg2'}
    theme = {}
    for k, v in vals.items():
        if not k.endswith('ink'):
            theme.setdefault(v.lstrip('#').upper(), names.get(k, k))
    return vals, theme


def base(deck):
    """python-pptx の付属の土台から、テーマ、マスター、レイアウトを作り直す。(Presentation, {レイアウトの名前: レイアウト}, 色の対応) を返す"""
    vals, theme = scheme(deck)
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(R.W), px(R.H)
    master = prs.slide_master
    for lay in list(prs.slide_layouts)[len(LAYOUTS):]:
        prs.slide_layouts.remove(lay)
    part = next(r.target_part for r in master.part.rels.values() if r.reltype.endswith('/theme'))
    root = etree.fromstring(part.blob)
    root.set('name', 'PPTX-Planner')
    for k, v in vals.items():
        el = root.find('.//' + qn('a:clrScheme') + '/' + qn('a:' + k))
        el[:] = [parse_xml(f'<a:srgbClr {NS} val="{v.lstrip("#").upper()}"/>')]
    for tag in ('a:majorFont', 'a:minorFont'):
        f = root.find('.//' + qn(tag))
        for c in list(f):
            if c.tag in (qn('a:latin'), qn('a:ea')) or c.get('script') == 'Jpan':
                c.set('typeface', FONT)
                c.attrib.pop('panose', None)
    part._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)

    def fill(obj, name, phs):
        obj._element.cSld.set('name', name) if name else None
        tree = obj.shapes._spTree
        for el in list(tree)[2:]:
            tree.remove(el)
        for n, spec in enumerate(phs, 2):
            tree.append(ph_xml(n, spec, theme))
    fill(master, None, [P_TITLE, ('中身の文', 'body', 1, (R.MX, MAIN_Y, R.CW, MAIN_H), L_PLAIN, 't', '中身の文'), (*P_NUM[:2], 4, *P_NUM[3:])])
    tx = master._element.find(qn('p:txStyles'))
    for tag, levels in (('p:titleStyle', L_TITLE), ('p:bodyStyle', L_PLAIN)):
        st = tx.find(qn(tag))
        for i, lv in enumerate(levels, 1):
            new = parse_xml(ppr(f'a:lvl{i}pPr', theme, **lv).replace(f'<a:lvl{i}pPr', f'<a:lvl{i}pPr {NS}', 1))
            old = st.find(qn(f'a:lvl{i}pPr'))
            st.replace(old, new)
    out = {}
    for lay, (name, phs) in zip(list(prs.slide_layouts), LAYOUTS.items()):
        lay._element.attrib.pop('type', None)
        fill(lay, name, phs + [P_NUM])
        out[name] = lay
    # 日本語の禁則
    pe = prs.part._element
    kin = parse_xml(f'<p:kinsoku {NS} lang="ja-JP" invalStChars="{E("、。，．・：；？！゛゜ヽヾゝゞ々ー’”）〕］｝〉》」』】°‰′″℃￠％ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ!%),.:;?]}｡｣､･ｧｨｩｪｫｬｭｮｯｰﾞﾟ")}" '
                    f'invalEndChars="{E("‘“（〔［｛〈《「『【￥＄$([{｢￡")}"/>')
    pe.insert(list(pe).index(pe.find(qn('p:defaultTextStyle'))), kin)
    return prs, out, theme


# ---------------------------------------------------------------- 1枚を書く部品

class Page:
    """スライド1枚。置いた文字の枠を fits に記録し、書いた後の確認(収まるか)に使う"""

    def __init__(self, prs, layouts, theme, name, item):
        self.theme, self.item, self.ctx = theme, item, item['ctx']
        self.slide = prs.slides.add_slide(layouts[name])
        self.sh = self.slide.shapes
        self.ph = {}
        lay = {p.placeholder_format.idx: p for p in layouts[name].placeholders}
        for p in self.slide.placeholders:
            i = p.placeholder_format.idx
            p.name = lay[i].name
            self.ph[i] = p
        self.lay, self.used, self.fits = lay, set(), []
        # ページ番号(python-pptx は、レイアウトのページ番号を写さない)
        el = copy.deepcopy(lay[13]._element)
        el.nvSpPr.cNvPr.set('id', str(max(s.shape_id for s in self.sh) + 1))
        for tag in ('a:xfrm', 'a:prstGeom'):
            el.spPr.remove(el.spPr.find(qn(tag)))
        ls = el.txBody.find(qn('a:lstStyle'))
        ls[:] = []
        el.txBody.find('.//' + qn('a:t')).text = str(item['no'])
        self.sh._spTree.append(el)

    def fit(self, name, box, paras):
        """paras: (文, 大きさ, 行の高さ, 太字, 折り返しの幅, 前の間)"""
        self.fits.append((name, tuple(box), paras))

    def runs(self, p, text, rpr=''):
        for k, seg in enumerate(str(text).split('\n')):
            if k:
                p.append(parse_xml(f'<a:br {NS}/>'))
            p.append(parse_xml(f'<a:r {NS}><a:rPr lang="ja-JP" altLang="en-US"{rpr and " " + rpr[0]}>{rpr and rpr[1]}</a:rPr><a:t>{html.escape(seg, quote=False)}</a:t></a:r>'))

    def place(self, idx, paras, x=None, y=None, w=None, h=None, border=False):
        """プレースホルダーに書く。書式はレイアウトに任せ、位置もレイアウトと違うときだけ書く。paras: (文, 段の深さ, 太字にするか) の並び"""
        p, ref = self.ph[idx], self.lay[idx]
        self.used.add(idx)
        box = [px(v) if v is not None else d for v, d in ((x, ref.left), (y, ref.top), (w, ref.width), (h, ref.height))]
        if any(abs(a - b) > 9525 for a, b in zip(box, (ref.left, ref.top, ref.width, ref.height))):
            p.left, p.top, p.width, p.height = box
        levels = next(s[4] for s in LAYOUTS[self.slide.slide_layout.name] if (s[2] or 0) == idx)
        body = p._element.txBody
        for el in body.findall(qn('a:p')):
            body.remove(el)
        fits = []
        pad = (0, 0)
        if border:
            pad = (22, 10)
            p._element.spPr.append(parse_xml(self.ln(R.INK, 5)))
            bp = body.find(qn('a:bodyPr'))
            for k, v in zip(('lIns', 'tIns', 'rIns', 'bIns'), (22, 10, 22, 10)):
                bp.set(k, str(px(v)))
        for text, lv, bold in paras:
            gap = '<a:spcBef><a:spcPts val="0"/></a:spcBef>' if not fits and any(v.get('before') for v in levels) else ''      # 先頭の段落の前は空けない
            el = parse_xml(f'<a:p {NS}>' + (f'<a:pPr lvl="{lv}">{gap}</a:pPr>' if lv or gap else '') + '</a:p>')
            self.runs(el, text, ('b="1"', '') if bold else '')
            body.append(el)
            s = levels[min(lv, len(levels) - 1)]
            fits.append((text, s['fs'], s['fs'] * s['lh'], bold or s.get('bold', False), box[2] / 9525 - 2 * pad[0] - s.get('marl', 0), s.get('before', 0)))
        self.fit(p.name, (box[0] / 9525 + pad[0], box[1] / 9525 + pad[1], box[2] / 9525 - 2 * pad[0], box[3] / 9525 - 2 * pad[1]), fits)
        return p

    def ln(self, color, w, dash=None, dbl=False, tail=False, ns=True):
        size = 'med' if w >= 5 else 'lg'
        if not w or color == 'none':
            return f'<a:ln {NS if ns else ""}><a:noFill/></a:ln>'
        return (f'<a:ln {NS if ns else ""} w="{px(w)}"{" cmpd=" + chr(34) + "dbl" + chr(34) if dbl else ""}>{solid(color, self.theme)}'
                + (f'<a:prstDash val="{"sysDash" if dash == "4 4" else "dash"}"/>' if dash else '')
                + ('<a:miter lim="800000"/>' if not tail else '<a:round/>') + (f'<a:tailEnd type="triangle" w="{size}" len="{size}"/>' if tail else '') + '</a:ln>')

    def shape(self, kind, x, y, w, h, name, fill=None, stroke='none', sw=0, dash=None, dbl=False, rx=0):
        s = self.sh.add_shape(kind, px(x), px(y), px(w), px(h))
        st = s._element.find(qn('p:style'))
        s._element.remove(st)
        if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
            s.adjustments[0] = min(0.5, rx / min(w, h))
        s._element.spPr.append(parse_xml(f'<a:noFill {NS}/>' if fill in (None, 'none') else solid(fill, self.theme).replace('<a:solidFill', f'<a:solidFill {NS}', 1)))
        s._element.spPr.append(parse_xml(self.ln(stroke, sw, dash, dbl)))
        s.name = name
        return s

    def write(self, s, paras, insets=(0, 0, 0, 0), anchor='ctr', wrap=True, curve=0):
        """図形か文字の枠に、段落を書く。paras: {text, fs, lh(px), bold, color, algn, before, marl, bullet} の並び"""
        body = s._element.txBody
        bp = body.find(qn('a:bodyPr'))
        bp[:] = [parse_xml(f'<a:noAutofit {NS}/>')]
        for k, v in zip(('lIns', 'tIns', 'rIns', 'bIns'), insets):
            bp.set(k, str(px(v)))
        bp.set('anchor', anchor)
        bp.set('wrap', 'square' if wrap else 'none')
        for el in body.findall(qn('a:p')):
            body.remove(el)
        x, y, w, h = [v / 9525 for v in (s.left, s.top, s.width, s.height)]
        x, y, w, h = x + curve, y + curve, w - 2 * curve, h - 2 * curve
        inner = w - insets[0] - insets[2]
        fits = []
        for q in paras:
            el = parse_xml(f'<a:p {NS}/>')
            el.append(parse_xml(ppr('a:pPr', self.theme, fs=q['fs'], lh=q['lh'] / q['fs'], algn=q.get('algn', 'l'), before=q.get('before', 0),
                                    marl=q.get('marl', 0), indent=-q.get('marl', 0), bullet=q.get('bullet', False), rpr=False)))
            self.runs(el, q['text'], (f'sz="{sz(q["fs"])}" b="{int(q.get("bold", False))}"', solid(q.get('color', R.INK), self.theme)))
            body.append(el)
            fits.append((q['text'], q['fs'], q['lh'], q.get('bold', False), inner - q.get('marl', 0), q.get('before', 0)))
        self.fit(s.name, (x + insets[0], y + insets[1], inner, h - insets[1] - insets[3]), fits)

    def textbox(self, x, y, w, h, paras, name, anchor='t', wrap=True):
        s = self.sh.add_textbox(px(x), px(y), px(w), px(h))
        s.name = name
        self.write(s, paras, anchor=anchor, wrap=wrap)
        return s

    def finish(self):
        """使わなかったプレースホルダーを消し、ノートを書く"""
        for i, p in self.ph.items():
            if i not in self.used:
                p._element.getparent().remove(p._element)
        if self.ctx.notes:
            tf = self.slide.notes_slide.notes_text_frame
            tf.text = self.ctx.notes
            for r in tf._txBody.iter(qn('a:rPr')):
                r.set('lang', 'ja-JP')


# ---------------------------------------------------------------- 図の部品 → PowerPoint の図形

def paragraphs(ops):
    """行ごとの文字の部品を、折り返す前の段落に戻す。行頭の「・」は、段落の行頭の記号にする"""
    out, mark = [], None
    for o in ops:
        t = o['t']
        para = getattr(t, 'para', None)
        if para is None and str(t) == MARK:
            mark = o
            continue
        if para is not None and out and out[-1]['para'] is para:
            out[-1]['ys'].append(o['y'])
            out[-1]['rows'].append(str(t))
            continue
        cy = o['y'] - o['fs'] * 0.35
        out.append(dict(para=para, text=para.text if para else str(t), width=para.width if para else None, ys=[o['y']], rows=[str(t)], cy=cy,
                        fs=o['fs'], bold=o['bold'], color=o['color'], anchor=o['anchor'], x=o['x'],
                        marl=o['x'] - mark['x'] if mark else 0, bullet=bool(mark)))
        mark = None
    for q in out:
        ys = q['ys']
        q['lh'] = ys[1] - ys[0] if len(ys) > 1 else q['fs'] * 1.25
        q['top'] = q['cy'] - q['lh'] / 2
        q['bottom'] = q['top'] + q['lh'] * len(ys)
        q['algn'] = {'start': 'l', 'middle': 'ctr', 'end': 'r'}[q['anchor']]
    return out


def draw_figure(pg, ox, oy):
    """render.py が置いた図の部品を、同じ位置の図形に置き換える"""
    ops = pg.ctx.figure.ops
    inside = collections.defaultdict(list)
    for k, o in ops:
        if k == 'text' and o['inside']:
            inside[o['inside']].append(o)
    boxes = []
    for k, o in ops:      # 図形と、その中の文字
        if k not in ('rect', 'diamond'):
            continue
        ps = paragraphs(inside.get(o['id'], []) if o['id'] else [])
        x, y, w, h = ox + o['x'], oy + o['y'], o['w'], o['h']
        kind = MSO_SHAPE.DIAMOND if k == 'diamond' else MSO_SHAPE.ROUNDED_RECTANGLE if o['rx'] else MSO_SHAPE.RECTANGLE
        label = ps[0]['text'].replace('\n', '')[:20] if ps else '枠'
        s = pg.shape(kind, x, y, w, h, f'枠: {label}' if ps else label, o['fill'], o['stroke'], o['sw'], o['dash'], rx=o.get('rx', 0))
        if o['id']:
            boxes.append((s, x, y, w, h))
        if not ps:
            continue
        top, bottom = ps[0]['top'] - o['y'], ps[-1]['bottom'] - o['y']
        middle = len(ps) == 1 and abs((top + bottom) / 2 - h / 2) < 4      # 1つの文だけを中央に置く。複数なら、隣の枠と高さを揃えるため上から置く
        for i, q in enumerate(ps):
            q['before'] = max(0, q['top'] - ps[i - 1]['bottom']) if i else 0
        if k == 'diamond':      # PowerPoint は、ひし形の文を中央の半分の幅で折り返す。その幅は使えないため、計算した行で改行する
            for q in ps:
                q['text'] = '\n'.join(q['rows'])
            pg.write(s, ps, wrap=False)
            continue
        curve = 0.293 * o['rx']      # 角の丸い枠では、文の範囲が角の分だけ内側に寄る
        starts = [q['x'] - q['marl'] for q in ps if q['anchor'] == 'start']
        if ps[0]['anchor'] == 'middle' and starts:      # 中央の名前の下に、左から書く一覧がある
            ins = [max(4, min(starts) - o['x'] - 4)] * 2
        elif ps[0]['anchor'] == 'middle':
            side = min([(w - q['width']) / 2 for q in ps if q['width']] or [4])
            ins = [side, side]
        else:
            left = min(q['x'] - q['marl'] for q in ps) - o['x']
            ins = [left, max(4, min([w - left - q['marl'] - q['width'] for q in ps if q['width']] or [left]))]
        ins = [max(0, v - curve) for v in ins]
        pg.write(s, ps, (ins[0], 0 if middle else max(0, top - curve), ins[1], 0), 'ctr' if middle else 't', curve=curve)
    for q in paragraphs([o for k, o in ops if k == 'text' and not o['inside']]):     # 図形の外の文字
        tw, wrap = q['width'] or R.tw(q['text'], q['fs'], q['bold']), bool(q['width'])
        if wrap and q['anchor'] == 'middle':      # 線の札など。折り返す幅のままでは隣の図形に掛かるため、行の長さまで狭める
            rows = max(R.tw(t, q['fs'], q['bold']) for t in q['rows']) + 4
            if count_lines(q['text'], q['fs'], rows, q['bold']) == len(q['rows']):
                tw, wrap = rows, len(q['rows']) > 1
        x = ox + q['x'] - {'l': 0, 'ctr': tw / 2, 'r': tw}[q['algn']]
        pg.textbox(x, oy + q['top'], tw, q['bottom'] - q['top'], [q], f'文字: {q["text"][:20]}', wrap=wrap)
    for k, o in ops:
        if k == 'line':
            draw_line(pg, boxes, [(ox + a, oy + b) for a, b in o['pts']], o)
        elif k == 'curve':
            draw_curve(pg, boxes, [(ox + a, oy + b) for a, b in o['pts']], o)
        elif k == 'raw':
            pg.ctx.diag('unrendered', 'PowerPoint の図形に置き換えられない部品がある', 'error', 'body')


def draw_line(pg, boxes, pts, o):
    """線。端が図形の辺の中央に近ければ、その図形につなぐ(図形を動かすと線が付いてくる)"""
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    straight = len(pts) == 2 or abs(y0 - y1) < 0.5
    if not straight and not (len(pts) == 4 and pts[0][1] == pts[1][1] and pts[2][1] == pts[3][1]):
        pg.ctx.diag('unrendered', '折れ線を、図形をつなぐ線に置き換えられない', 'error', 'body')
        return

    a, b = site(boxes, x0, y0), site(boxes, x1, y1)
    if a and b:
        (x0, y0), (x1, y1) = a[2:], b[2:]
    else:
        a = b = None
    c = connect(pg, MSO_CONNECTOR.STRAIGHT if straight else MSO_CONNECTOR.ELBOW, (x0, y0), (x1, y1), a, b, o)
    if not straight and x1 != x0:      # 折れる位置
        c._element.spPr.find(qn('a:prstGeom')).find(qn('a:avLst')).append(
            parse_xml(f'<a:gd {NS} name="adj1" fmla="val {round((pts[1][0] - x0) / (x1 - x0) * 100000)}"/>'))


def draw_curve(pg, boxes, pts, o):
    """graphviz が引いた線。まっすぐに近ければ、図形をつなぐ直線にする。曲がる線は、同じ形の曲線として描く。
    曲線を、図形をつなぐ線にはしない。PowerPoint が決める道筋になり、ほかの部品や札に重なることがあるため。"""
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    size = math.hypot(x1 - x0, y1 - y0) or 1
    if max(abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / size for x, y in pts) <= 4:
        a, b = site(boxes, x0, y0, 6), site(boxes, x1, y1, 6)
        connect(pg, MSO_CONNECTOR.STRAIGHT, a[2:] if a else (x0, y0), b[2:] if b else (x1, y1), a, b, o)
        return
    left, top = min(x for x, _ in pts), min(y for _, y in pts)
    w, h = max(1, max(x for x, _ in pts) - left), max(1, max(y for _, y in pts) - top)
    s = pg.shape(MSO_SHAPE.RECTANGLE, left, top, w, h, '矢印(曲線)' if o['arrow'] else '線(曲線)')
    pt = lambda p: f'<a:pt x="{px(p[0] - left)}" y="{px(p[1] - top)}"/>'
    path = f'<a:moveTo>{pt(pts[0])}</a:moveTo>' + ''.join(
        f'<a:cubicBezTo>{"".join(map(pt, pts[k:k + 3]))}</a:cubicBezTo>' for k in range(1, len(pts) - 2, 3))
    sp = s._element.spPr
    old = sp.find(qn('a:prstGeom'))
    old.addnext(parse_xml(f'<a:custGeom {NS}><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                          f'<a:pathLst><a:path w="{px(w)}" h="{px(h)}" fill="none">{path}</a:path></a:pathLst></a:custGeom>'))
    sp.remove(old)
    line = sp.find(qn('a:ln'))
    line.addnext(parse_xml(pg.ln(o['color'], o['w'], o['dash'], tail=o['arrow'])))
    sp.remove(line)


def site(boxes, x, y, near=20):
    """点に最も近い、図形の辺の中央。(図形, 辺の番号, x, y)。near(px)より遠ければ None"""
    found = [(math.hypot(x - sx, y - sy), n, (s, i, sx, sy)) for n, (s, bx, by, bw, bh) in enumerate(boxes)
             for i, (sx, sy) in enumerate(((bx + bw / 2, by), (bx, by + bh / 2), (bx + bw / 2, by + bh), (bx + bw, by + bh / 2)))]
    best = min(found, key=lambda f: f[:2], default=None)
    return best[2] if best and best[0] <= near else None


def connect(pg, kind, p0, p1, a, b, o):
    """線を置き、端に図形(a と b。site の結果)があれば、その図形につなぐ"""
    c = pg.sh.add_connector(kind, px(p0[0]), px(p0[1]), px(p1[0]), px(p1[1]))
    c.name = '矢印' if o['arrow'] else '線'
    st = c._element.find(qn('p:style'))
    if st is not None:
        c._element.remove(st)
    c._element.spPr.append(parse_xml(pg.ln(o['color'], o['w'], o['dash'], tail=o['arrow'])))
    cx = c._element.find('.//' + qn('p:cNvCxnSpPr'))
    for tag, end in (('stCxn', a), ('endCxn', b)):
        if end:
            cx.append(parse_xml(f'<a:{tag} {NS} id="{end[0].shape_id}" idx="{end[1]}"/>'))
    return c


def draw_pie(pg, ox, oy):
    """円グラフ。PowerPoint のグラフとして置き、データを編集できるようにする。項目の名前に値の表記を含め、凡例に示す"""
    g = pg.ctx.pie
    data = CategoryChartData()
    data.categories = g['names']
    data.add_series('値', g['values'])
    w, h, n = R.W - R.MX - ox, pg.ctx.figure.size[1], len(g['names'])
    gf = pg.sh.add_chart(XL_CHART_TYPE.PIE, px(ox), px(oy), px(w), px(h), data)
    gf.name = '円グラフ'
    ch = gf.chart
    ch.has_title, ch.has_legend = False, True
    ch.legend.include_in_layout = False
    ch.font.size = Emu(px(g['fs']))
    for i, c in enumerate(g['colors']):
        em = i == g['highlight']
        ch.plots[0].series[0].points[i].format.fill.solid()
        el = ch.plots[0].series[0].points[i].format.fill._xPr
        for old in list(el):
            el.remove(old)
        el.append(parse_xml(solid(c, pg.theme).replace('<a:solidFill', f'<a:solidFill {NS}', 1)))
        # 強調があれば、ほかの面の境の線を引かない(後の面の白い線が、強調の枠に重なるため)
        el.append(parse_xml(pg.ln(R.INK, 5) if em else pg.ln('#FFFFFF', 0 if g['highlight'] is not None else 2)))
    cs = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'

    def layout(parent, after, x, y, cw, chh, inner=''):
        for old in parent.findall(qn('c:layout')):
            parent.remove(old)
        el = parse_xml(f'<c:layout {cs}><c:manualLayout>{inner}<c:xMode val="edge"/><c:yMode val="edge"/><c:x val="{x / w:.4f}"/><c:y val="{y / h:.4f}"/>'
                       f'<c:w val="{cw / w:.4f}"/><c:h val="{chh / h:.4f}"/></c:manualLayout></c:layout>')
        parent.insert(0, el) if after is None else after.addnext(el)
    layout(ch._chartSpace.chart.plotArea, None, g['cx'] - g['r'], g['cy'] - g['r'], 2 * g['r'], 2 * g['r'], '<c:layoutTarget val="inner"/>')
    leg, lx, ly = ch.legend._element, g['legend_x'], g['cy'] - n * g['pitch'] / 2
    at = leg.find(qn('c:legendPos'))
    if at is None:
        at = parse_xml(f'<c:legendPos {cs} val="r"/>')
        leg.insert(0, at)
    layout(leg, at, lx, max(0, ly), w - lx, min(h, n * g['pitch']))
    if g['highlight'] is not None:
        at.addnext(parse_xml(f'<c:legendEntry {cs} {NS}><c:idx val="{g["highlight"]}"/><c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr>'
                             f'<a:defRPr sz="{sz(g["fs"])}" b="1"/></a:pPr><a:endParaRPr lang="ja-JP"/></a:p></c:txPr></c:legendEntry>'))
    for i, t in enumerate(g['names']):
        pg.fit(f'凡例の{i + 1}行', (ox + lx, oy + ly + i * g['pitch'], w - lx, g['pitch']), [(t, g['fs'], g['fs'] * 1.25, i == g['highlight'], w - lx - 48, 0)])


# ---------------------------------------------------------------- 図でない型(文と表)

def body_statement(pg, top, height):
    """言い切り。値、引用、要点、補足を上から並べ、縦の中央に置く"""
    b, ctx = pg.ctx.body, pg.ctx
    hl, point = b.get('highlight'), ctx.point_in_body
    blocks = []      # (高さ, 上の間, 描く関数)

    def text(t, fs, lh, before, *, bold=False, color=R.INK, border=None, name='文', fitw=False):
        pad = {None: (0, 0), 'pt': (22, 10), 'val': (28, 10)}[border]
        w = min(R.CW, R.tw(t, fs, bold) + 2 * pad[0] + 4) if fitw else R.CW
        h = count_lines(t, fs, w - 2 * pad[0], bold) * fs * lh + 2 * pad[1]

        def draw(y):
            s = pg.shape(MSO_SHAPE.RECTANGLE, R.MX, y, w, h, f'{name}: {t[:20]}', None, R.INK if border else 'none', 5 if border else 0)
            pg.write(s, [dict(text=t, fs=fs, lh=fs * lh, bold=bold, color=color)], (*pad, *pad), 't')
        blocks.append((h, before if blocks else 0, draw))
    if b.get('value') is not None:
        v, vl, unit = ctx.value(b['value'], 'value')
        text(f'{vl}{R.fmt_unit(unit)}{b.get("bound", "")}' if v is not None else '(値なし)', 96, 1.1, 0, bold=True, border='val' if hl == 'value' else None, name='値', fitw=True)
        if b.get('text'):
            text(ctx.text(b['text']), 26, 1.3, 4, color=R.TEXT2, name='値の説明')
    elif b.get('quote_of'):
        text(f'「{ctx.text(b.get("text") or (ctx.fact(b["quote_of"], "quote_of") or {}).get("quote") or "")}」', 28, 1.6, 0, border='pt' if hl == 'text' else None, name='引用')
        if b.get('attribution'):
            text(ctx.text(b['attribution']), R.FIG, 1.3, 10, color=R.TEXT3, name='引用元')
    elif b.get('text') and not point:
        text(ctx.text(b['text']), R.POINT_BODY_FS, STATEMENT_LH, 0, bold=True, border='pt' if hl == 'text' else None)
    if point:
        pad = (22, 10) if hl == 'point' else (0, 0)
        h = count_lines(point, R.POINT_BODY_FS, R.CW - 2 * pad[0], True) * R.POINT_BODY_FS * STATEMENT_LH + 2 * pad[1]
        blocks.append((h, 26 if blocks else 0, lambda y, h=h: pg.place(PT, [(point, 0, False)], y=y, h=h, border=hl == 'point')))
    if b.get('caveat'):
        t = ctx.text(b['caveat'])
        if hl == 'caveat':
            text(t, R.BODY, PLAIN_LH, 24, bold=True, border='pt', name='補足', fitw=True)
        else:
            h = count_lines(t, R.BODY, R.CW) * R.BODY * PLAIN_LH
            blocks.append((h, 22, lambda y, h=h: pg.place(SUB, [(t, 0, False)], y=y, h=h)))
    total = sum(h + g for h, g, _ in blocks)
    y = top + max(0, (height - total) / 2)
    for h, g, draw in blocks:
        draw(y + g)
        y += g + h
    return total


def body_list(pg, top, height):
    b, ctx = pg.ctx.body, pg.ctx
    y = top
    if b.get('title'):
        em = b.get('highlight') == 'title'
        t = ctx.text(b['title'])
        s = pg.shape(MSO_SHAPE.RECTANGLE, R.MX, y, R.tw(t, 26, True) + 32, 42, f'見出し: {t[:20]}', None, R.INK if em else 'none', 5 if em else 0)
        pg.write(s, [dict(text=t, fs=26, lh=34, bold=True)], (14 if em else 0, 0, 4, 0))
        y += 42 + 14
    hi = R.parse_index(b.get('highlight'), 'items')
    paras, frame_box, yy = [], None, y
    ind = LIST_FS * LIST_IND
    for i, it in enumerate(b.get('items') or []):
        t = ctx.text(it.get('text') if isinstance(it, dict) else it)
        n = count_lines(t, LIST_FS, R.CW - ind, hi == i)
        yy += LIST_GAP if i else 0
        paras.append((t, 0, hi == i))
        if hi == i:
            frame_box = (yy, n, min(R.CW, (R.tw(t, LIST_FS, True) if n == 1 else R.CW) + ind + 14))
        yy += n * LIST_FS * LIST_LH
        for x in (it.get('sub') or []) if isinstance(it, dict) else []:
            x = ctx.text(x)
            paras.append((x, 1, False))
            yy += count_lines(x, R.BODY, R.CW - ind - 40) * R.BODY * SUB_LH + SUB_GAP
    pg.place(SUB, paras, y=y, h=yy - y)
    if frame_box:
        fy, n, w = frame_box
        pg.shape(MSO_SHAPE.RECTANGLE, R.MX - 10, fy - 3, w + 10, n * LIST_FS * LIST_LH + 8, '強調の枠', None, R.INK, 5)
    return yy - top


def col_widths(cells, total):
    """表の列の幅。文が1行に収まる幅を目安に、余りは比で広げ、足りなければ長い列だけを縮める"""
    n = len(cells[0])
    want = [max(R.tw(r[j], R.BODY, True) for r in cells) + 2 * CELL_PAD + 4 for j in range(n)]
    if sum(want) <= total:
        return [w * total / sum(want) for w in want]
    out, left, rest = [0] * n, total, list(range(n))
    while rest:
        share = left / len(rest)
        small = [j for j in rest if want[j] <= share]
        for j in small or rest:
            out[j] = want[j] if small else share
        left -= sum(out[j] for j in small)
        rest = [j for j in rest if j not in small] if small else []
    return out


def body_table(pg, top, height):
    b, ctx = pg.ctx.body, pg.ctx
    cols, hl = b.get('columns') or [], str(b.get('highlight') or '')
    ref = lambda c: ctx.text('{' + str(c) + '}' if re.fullmatch(r'F\d+', str(c)) else c)
    raw = [r for r in b.get('rows') or [] if isinstance(r, list) and len(r) == len(cols)]
    if not cols or not raw:
        return 0
    cells = [[ctx.text(c.get('name') if isinstance(c, dict) else c) for c in cols]] + [[ref(c) for c in r] for r in raw]
    al = [(c.get('align') if isinstance(c, dict) else None) or ('right' if all(re.match(r'(\{?F\d+)', str(r[j])) for r in raw) else 'left') for j, c in enumerate(cols)]
    hc, hr, m = R.parse_index(hl, 'columns'), R.parse_index(hl, 'rows'), re.fullmatch(r'cells\[(\d+)\]\[(\d+)\]', hl)
    nr, nc = len(cells), len(cols)
    area = ((0, hc, nr - 1, hc) if hc is not None else (hr + 1, 0, hr + 1, nc - 1) if hr is not None
            else (int(m.group(1)) + 1, int(m.group(2))) * 2 if m else None)       # 強調する範囲(上、左、下、右)
    ws = col_widths(cells, R.CW)
    lh = R.BODY * CELL_LH
    strong = lambda i, j: i == 0 or (area and hc is None and area[0] <= i <= area[2] and area[1] <= j <= area[3])
    hs = [max(count_lines(c, R.BODY, ws[j] - 2 * CELL_PAD, strong(i, j)) for j, c in enumerate(r)) * lh + 2 * CELL_PAD for i, r in enumerate(cells)]
    gf = pg.sh.add_table(nr, nc, px(R.MX), px(top), px(R.CW), px(sum(hs)))
    gf.name = '表'
    tbl = gf.table
    tbl.horz_banding = False
    gf._element.find('.//' + qn('a:tableStyleId')).text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'     # 飾りのない様式
    for j, w in enumerate(ws):
        tbl.columns[j].width = px(w)
    y = top
    for i, r in enumerate(cells):
        tbl.rows[i].height = px(hs[i])
        x = R.MX
        for j, c in enumerate(r):
            cell = tbl.cell(i, j)
            tb = cell._tc.get_or_add_txBody()
            for el in tb.findall(qn('a:p')):
                tb.remove(el)
            el = parse_xml(f'<a:p {NS}/>')
            el.append(parse_xml(ppr('a:pPr', pg.theme, fs=R.BODY, lh=CELL_LH, algn='r' if al[j] == 'right' else 'l', rpr=False)))
            bold = bool(strong(i, j))
            pg.runs(el, c, (f'sz="{sz(R.BODY)}" b="{int(bold)}"', solid(R.INK, pg.theme)))
            tb.append(el)
            pr = cell._tc.get_or_add_tcPr()
            pr.set('anchor', 'ctr')
            for k in ('marL', 'marR', 'marT', 'marB'):
                pr.set(k, str(px(CELL_PAD)))
            # 強調の枠は、隣のセルにも同じ線を書く(PowerPoint は、隣り合うセルの片方の線だけを使うことがある)
            inn = lambda a, b_: area is not None and area[0] <= a <= area[2] and area[1] <= b_ <= area[3]
            for tag, near in (('lnL', (i, j - 1)), ('lnR', (i, j + 1)), ('lnT', (i - 1, j)), ('lnB', (i + 1, j))):
                edge = inn(i, j) != inn(*near)
                col, w = (R.INK, 5) if edge else ('#D1D5DB', 1) if tag in ('lnT', 'lnB') and not (tag == 'lnT' and i == 0) else ('none', 0)
                pr.append(parse_xml(pg.ln(col, w).replace('<a:ln ', f'<a:{tag} ', 1).replace('</a:ln>', f'</a:{tag}>')))
            pr.append(parse_xml(solid('#F3F4F6', pg.theme).replace('<a:solidFill', f'<a:solidFill {NS}', 1) if i == 0 else f'<a:noFill {NS}/>'))
            pg.fit(f'表の{i + 1}行{j + 1}列', (x + CELL_PAD, y + CELL_PAD, ws[j] - 2 * CELL_PAD, hs[i] - 2 * CELL_PAD), [(c, R.BODY, lh, bold, ws[j] - 2 * CELL_PAD, 0)])
            x += ws[j]
        y += hs[i]
    return sum(hs)


TEXT_TYPES = {'statement': ('言い切り', body_statement), 'plain-list': ('箇条書き', body_list), 'table': ('図(要点は題の下)', body_table)}
FIGURE_TYPES = {'step-flow', 'cause-chain', 'before-after', 'versus', 'tree', 'flowchart', 'pie-chart', 'er-diagram', 'architecture-diagram'}
PATTERNS = sorted(FIGURE_TYPES | set(TEXT_TYPES))


# ---------------------------------------------------------------- スライド

def head(pg, parts):
    """題、右端の札と印、題の直下の要点。中身の上端(px)を返す"""
    right = R.W - R.MX
    if parts['mark']:
        t = R.PROVENANCE[parts['mark']][0]
        w = R.tw(t, R.NOTE) + 28
        s = pg.shape(MSO_SHAPE.ROUNDED_RECTANGLE, right - w, R.TOP + 7, w, 34, f'出どころの印: {t}', None, R.TEXT2, 4 if parts['mark'] == 'practice' else 2,
                     '8 6' if parts['mark'] == 'proposal' else None, parts['mark'] == 'practice', rx=14)
        pg.write(s, [dict(text=t, fs=R.NOTE, lh=R.NOTE * 1.3, algn='ctr')], (2, 0, 2, 0), wrap=False)
        right -= w + 16
    if parts['kicker']:
        w = R.tw(parts['kicker'], R.KICKER_FS) + 4
        pg.textbox(right - w, R.TOP + 12, w, 26, [dict(text=parts['kicker'], fs=R.KICKER_FS, lh=26, color=R.TEXT3, algn='r')], '札', wrap=False)
        right -= w + 16
    tw = right - R.MX
    n = count_lines(parts['title'], R.TITLE_FS, tw, True)
    pg.place(0, [(parts['title'], 0, False)], w=tw, h=n * TITLE_H)
    y = R.TOP + n * TITLE_H
    if parts['point'] and parts['pos'] == 'below-title':
        k = count_lines(parts['point'], R.POINT_FS, R.CW, True)
        pg.place(PT, [(parts['point'], 0, False)], y=y + 8, h=k * POINT_LINE)
        y += 8 + k * POINT_LINE
    return y + R.GAP_MAIN


def foot(pg, items):
    """脚注。中身に使える下端(px)を返す"""
    if not items:
        return FOOT_TOP - 10
    t = SEP.join(f'{k}: {v}' for k, v in items)
    n = count_lines(t, R.FOOT_FS, FOOT_W)
    h = max(R.FOOT_MIN, 7 + n * FOOT_LINE)
    y = R.H - R.BOTTOM - h
    pg.place(FOOT, [(t, 0, False)], y=y + 7, h=h - 7)
    c = pg.sh.add_connector(MSO_CONNECTOR.STRAIGHT, px(R.MX), px(y), px(R.MX + FOOT_W), px(y))
    c.name = '脚注の線'
    c._element.remove(c._element.find(qn('p:style')))
    c._element.spPr.append(parse_xml(pg.ln('#D1D5DB', 1)))
    return y - 10


def content(mk, item):
    ctx, parts = item['ctx'], item['frag'].parts
    typ = ctx.type if ctx.mode == 'spec' else None
    if typ not in PATTERNS:
        why = f'型 {typ} は、まだ PowerPoint の図形で描けない(描ける型: {", ".join(PATTERNS)})' if typ else 'スライド仕様がない、または保留である'
        ctx.diag('unrendered', why, 'error', 'body.type')
        typ = None      # 題、要点、脚注だけを置く
    name = TEXT_TYPES[typ][0] if typ in TEXT_TYPES else None
    below = parts['pos'] == 'below-body' and bool(parts['point'])
    if name is None or (below and name != '言い切り'):
        name = '図(要点は図の下)' if below else '図(要点は題の下)'
    pg = mk(name)
    top = head(pg, parts)
    bottom = foot(pg, parts['foot'])
    point_h = (R.GAP_BELOW + count_lines(parts['point'], R.POINT_FS, R.CW, True) * POINT_LINE) if below else 0
    aft = parts['after']
    aft_h = 18 + count_lines(aft, R.BODY, R.CW) * R.BODY * PLAIN_LH if aft else 0
    room = bottom - top - point_h - aft_h
    h = 0
    if typ in TEXT_TYPES:
        h = TEXT_TYPES[typ][1](pg, top, room)
        y = top + ((room - h) / 2 if typ == 'statement' else 0)
    elif typ:
        ex = ctx.text(ctx.body['example']) if typ == 'cause-chain' and ctx.body.get('example') else None
        exh = count_lines(ex, R.BODY, R.CW) * R.BODY * PLAIN_LH if ex else 0
        fw, fh = ctx.figure.size if ctx.figure else (0, 0)
        h = fh + (24 + exh if ex else 0)
        y = top if below else top + max(0, (room - h) / 2)
        if fw:      # 図の中身がなければ、render.py が診断を出している
            (draw_pie if typ == 'pie-chart' else draw_figure)(pg, R.MX + (R.CW - fw) / 2, y)
        if ex:
            exw = min(R.CW, R.tw(ex, R.BODY) + 4)
            pg.textbox(R.MX + (R.CW - exw) / 2, y + fh + 24, exw, exh, [dict(text=ex, fs=R.BODY, lh=R.BODY * PLAIN_LH, color=R.TEXT2)], '例')
    else:
        y = top
    if ctx.point_in_body and typ != 'statement':
        ctx.diag('unrendered', '要点を中身として描く位置は、statement だけに対応している', 'error', 'point')
    if h > room + 1:
        ctx.diag('overflow', f'中身の高さ {h:.0f}px が、使える高さ {room:.0f}px を越える', 'error', 'body')
    if aft:
        if SUB in pg.used:      # 中身の文を持つ型では、その枠を使い終えている
            pg.textbox(R.MX, y + h + 18, R.CW, aft_h - 18, [dict(text=aft, fs=R.BODY, lh=R.BODY * PLAIN_LH, color=R.TEXT2)], '説明')
        else:
            pg.place(SUB, [(aft, 0, False)], y=y + h + 18, h=aft_h - 18)
    if below:
        pg.place(PT, [(parts['point'], 0, False)], y=y + h + aft_h + R.GAP_BELOW, h=point_h - R.GAP_BELOW)
    return pg


def auto(mk, deck, item):
    """自動で作るスライド"""
    ctx, parts, kind = item['ctx'], item['frag'].parts, item['kind']
    if kind in ('章扉', '付録の扉'):
        pg = mk('章扉')
        ch = next((c for c in deck.chapters if c['id'] == item['chapter']), None)
        title, q = (ch.get('title') or '(題なし)', ch.get('question')) if ch else ('付録', None)
        n = count_lines(title, 48, R.CW, True) * 48 * 1.3
        qh = 26 + count_lines(q, 30, R.CW) * 30 * 1.45 if q else 0
        total = 40 + n + (52 + qh if q else 0)
        y = R.TOP + R.GAP_MAIN + (FOOT_TOP - 10 - R.TOP - R.GAP_MAIN - total) / 2
        if ch:
            pg.place(NUM, [(f'第{deck.chapters.index(ch) + 1}章', 0, False)], y=y)
        pg.place(0, [(title, 0, False)], y=y + 40, h=n)
        if q:
            pg.place(SUB, [('この章で分かること', 1, False), (q, 0, False)], y=y + 40 + n + 52, h=qh)
        return pg
    if kind in ('章のまとめ', '節のまとめ'):
        pg = mk('まとめ')
        top = head(pg, parts)
        room = foot(pg, parts['foot']) - top
        h = sum(count_lines(t, R.BODY, R.CW - R.BODY * 1.1) * R.BODY * PLAIN_LH + 5 for t in ctx.items)
        if ctx.items:
            pg.place(SUB, [(t, 0, False) for t in ctx.items], y=top, h=h)
        if h > room:
            ctx.diag('overflow', f'並べた文の高さ {h:.0f}px が、使える高さ {room:.0f}px を越える', 'error', 'body')
        return pg
    pg = mk('一覧')
    top = head(pg, parts)
    room = FOOT_TOP - 10 - top
    if kind == '目次':
        rows = []
        for i, ch in enumerate(deck.chapters, 1):
            rows.append((f'{i}\t{ch.get("title", "")}', 0, False))
            rows += [(f'{i}.{j}\t{s.get("title", "")}', 1, False) for j, s in enumerate([s for s in ch.get('sections') or [] if isinstance(s, dict)], 1)]
        rows += [(f'\t{n}', 0, False) for n, on in (('付録', any(s.get('chapter') == 'appendix' for s in deck.storyline)), ('出典の一覧', bool(deck.storyline))) if on]
        est = sum(49 if lv == 0 else 37 for _, lv, _ in rows)
        p = pg.place(SUB, rows, y=top, h=room)
        if est > room:      # 1段に収まらなければ2段に組む
            bp = p._element.txBody.find(qn('a:bodyPr'))
            bp.set('numCol', '2')
            bp.set('spcCol', str(px(48)))
            half = (R.CW - 48) / 2
            nm, box, ps = pg.fits.pop()
            pg.fit(nm, (box[0], box[1], box[2], room * 2), [(t, fs, lh, b_, w - R.CW + half, g) for t, fs, lh, b_, w, g in ps])
    elif kind == '出典の一覧':
        s = pg.ph[SUB]
        s.left, s.top, s.width, s.height = (px(v) for v in (R.MX, top, R.CW, room))
        pg.used.add(SUB)
        pg.write(s, [dict(text=t, fs=R.BODY, lh=R.BODY * PLAIN_LH, before=8 if i else 0) for i, t in enumerate(ctx.items)], anchor='t')
    elif kind == '出どころの印の説明':
        y = top
        for k, (m, mean) in R.PROVENANCE.items():
            w = R.tw(m, R.NOTE) + 28
            s = pg.shape(MSO_SHAPE.ROUNDED_RECTANGLE, R.MX, y + 3, w, 34, f'出どころの印: {m}', None, R.TEXT2, 4 if k == 'practice' else 2,
                         '8 6' if k == 'proposal' else None, k == 'practice', rx=14)
            pg.write(s, [dict(text=m, fs=R.NOTE, lh=R.NOTE * 1.3, algn='ctr')], (2, 0, 2, 0), wrap=False)
            pg.textbox(R.MX + 92, y, R.CW - 92, 40, [dict(text=mean, fs=28, lh=40)], f'意味: {m}')
            y += 62
    else:
        ctx.diag('unrendered', f'区分「{kind}」のスライドを描けない', 'error')
    return pg


# ---------------------------------------------------------------- 書いた後の確認

def slide_texts(slide, number=True):
    """スライドに書かれた文字を、段落ごとに取り出す(グラフは項目の名前)。number: ページ番号の欄も含める"""
    names = [str(c) for s in slide.shapes if getattr(s, 'has_chart', False) and s.has_chart for c in s.chart.plots[0].categories]
    return names + [''.join(t.text or '' for t in p.iter(qn('a:t'))) for p in slide._element.iter(qn('a:p')) if number or p.find(qn('a:fld')) is None]


def verify(path, pages, deck):
    """書いたファイルを開き直し、確認用の HTML と同じ文字があるか、収まるか、重ならないか、文字の大きさの下限を守るかを確かめる"""
    prs = Presentation(path)
    slides = list(prs.slides)
    if len(slides) != len(pages):
        sys.exit(f'書いたファイルの枚数 {len(slides)} が、{len(pages)} と違う')
    letters = lambda s: collections.Counter(re.sub(rf'[\s{MARK}]', '', s))
    floor = min(deck.min['note'], deck.min['footnote'], deck.min['figure'])
    for s, pg in zip(slides, pages):
        ctx, item = pg.ctx, pg.item
        if any(d['target'] == 'body.type' for d in ctx.diags):     # 描けない型は、中身がないと報告済み
            continue
        a, b = letters(R.visible_text(item['frag'])), letters(''.join(slide_texts(s)))
        if a != b:
            lost, more = ''.join((a - b).elements()), ''.join((b - a).elements())
            ctx.diag('text-parity', f'確認用の描画と文字が違う。ない字「{lost[:40]}」、余る字「{more[:40]}」', 'error')
        if (s.notes_slide.notes_text_frame.text if s.has_notes_slide else '') != (ctx.notes or ''):
            ctx.diag('text-parity', 'ノートが、確認用の描画と違う', 'error', 'notes')
        size = [int(e.get('sz')) / 75 for e in s._element.iter(qn('a:rPr')) if e.get('sz')]
        if size and min(size) < floor - 0.1:
            ctx.diag('font-min', f'文字の大きさ {min(size):.1f}px が、下限 {floor:.1f}px より小さい', 'error')
        solids = []
        for sh in s.shapes:
            x, y, w, h = (v / 9525 for v in (sh.left, sh.top, sh.width, sh.height))
            if x < -0.5 or y < -0.5 or x + w > R.W + 0.5 or y + h > R.H + 0.5:
                ctx.diag('overflow', f'「{sh.name}」が、スライドの外に出ている', 'error', sh.name)
        for name, (x, y, w, h), paras in pg.fits:
            need = 0
            for text, fs, lh, bold, width, before in paras:
                need += count_lines(text.replace('\t', ''), fs, width, bold) * lh + (before if need else 0)
            if need > h + 2:
                ctx.diag('overflow', f'「{name}」の文字の高さ {need:.0f}px が、枠の高さ {h:.0f}px を越える', 'error', name)
            solids.append((name, x, y, w, min(h, need) if need else h))
        for i, (n1, x1, y1, w1, h1) in enumerate(solids):
            for n2, x2, y2, w2, h2 in solids[i + 1:]:
                ox, oy = min(x1 + w1, x2 + w2) - max(x1, x2), min(y1 + h1, y2 + h2) - max(y1, y2)
                if ox > 2 and oy > 2:
                    ctx.diag('overlap', f'「{n1}」と「{n2}」の文字の範囲が重なる', 'error', n1)


def preview(path, out, pages):
    """LibreOffice で PDF と PNG にする。テーマの字体がなければ、字の幅が同じ IPAGothic を充てる"""
    if not shutil.which('soffice') or not shutil.which('pdftoppm'):
        sys.exit('画像にできない: LibreOffice(soffice)か pdftoppm がない')
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        conf = Path(t) / 'fonts.conf'
        conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include>/etc/fonts/fonts.conf</include>'
                        f'<match target="pattern"><test name="family"><string>{FONT}</string></test>'
                        '<edit name="family" mode="assign" binding="strong"><string>IPAGothic</string></edit></match></fontconfig>', encoding='utf-8')
        env = dict(os.environ, FONTCONFIG_FILE=str(conf), HOME=t)
        res = subprocess.run(['soffice', '--headless', f'-env:UserInstallation=file://{t}/lo', '--convert-to', 'pdf', '--outdir', str(out), str(path)],
                             capture_output=True, text=True, env=env, timeout=600)
        pdf = out / (Path(path).stem + '.pdf')
        if res.returncode or not pdf.is_file():
            sys.exit('LibreOffice で開けない\n' + res.stderr[-1000:])
        subprocess.run(['pdftoppm', '-png', '-r', '96', str(pdf), str(Path(t) / 'p')], check=True)
        pngs = sorted(Path(t).glob('p-*.png'))
        if len(pngs) != len(pages):
            sys.exit(f'PDF の枚数 {len(pngs)} が、スライドの枚数 {len(pages)} と違う')
        for f, p in zip(pngs, pages):
            shutil.copy(f, out / f'{p.item["no"]:02d}-{p.item["id"]}.png')
    print(pdf)
    return outside(pdf, pages)


def outside(pdf, pages):
    """LibreOffice が描いた文字の位置を PDF から読み、書くときに見積もった枠の外に出た文字を数えて知らせる"""
    res = subprocess.run(['pdftotext', '-bbox', str(pdf), '-'], capture_output=True, text=True, check=True).stdout
    total = 0
    for pg, body in zip(pages, re.findall(r'<page [^>]*>(.*?)</page>', res, re.S)):
        k = 4 / 3
        want = collections.Counter(re.sub(r'\s', '', ''.join(slide_texts(pg.slide, number=False))))
        got = collections.Counter(re.sub(r'\s', '', ''.join(html.unescape(w) for w in re.findall(r'>([^<]*)</word>', body))))
        lost = ''.join((want - got).elements())
        if lost:      # スライドの外に出た文字は、PDF に残らない
            total += len(lost)
            print(f'画像の確認: {pg.item["no"]} {pg.item["id"]} で、描かれない文字がある: {lost[:40]}')
        boxes = [b for _, b, _ in pg.fits] + [(R.W - R.MX - 80, FOOT_TOP, 90, R.FOOT_MIN)]
        out = []
        for x0, y0, x1, y1, w in re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', body):
            x0, x1, cy = float(x0) * k, float(x1) * k, (float(y0) + float(y1)) / 2 * k
            hang = 30 if w[-1:] in '、。' else 6       # 句読点は、枠の右にはみ出させてよい(ぶら下げ)
            if w.strip() and not any(x - 6 <= x0 and x1 <= x + bw + hang and y - 2 <= cy <= y + bh + 2 for x, y, bw, bh in boxes):
                out.append(html.unescape(w))
        if out:
            total += len(out)
            print(f'画像の確認: {pg.item["no"]} {pg.item["id"]} で、枠の外に出た文字がある: {" ".join(out)[:60]}')
    print(f'画像の確認: 枠の外に出た文字 {total} か所')
    return total


def build(root, out, chapter=None, only=None, quiet=False):
    """.pptx を書き、確かめる。(書いた Page の並び) を返す"""
    old = R.use_ruler(ruler)
    try:
        deck = R.Deck(root, 'full')
        seq = R.deck_order(deck)
        for n, it in enumerate(seq, 1):
            it['no'] = n
            deck.page_of[it['id']] = n
        use = [it for it in seq if (not chapter or it['chapter'] == chapter) and (not only or it['id'] in only)]
        if not use:
            sys.exit('描くスライドがない')
        prs, layouts, theme = base(deck)
        if [it['no'] for it in use] == list(range(use[0]['no'], use[0]['no'] + len(use))):
            prs.part._element.set('firstSlideNum', str(use[0]['no']))      # 章だけの出力でも、全体の資料と同じページ番号にする
        elif only and not quiet:
            print('注意: 続かないスライドだけを出すため、ページ番号は1から振り直される', file=sys.stderr)
        pages = []
        for it in use:
            it['frag'], it['ctx'] = it['fn'](it['no'])
            R.scan_text(deck, it['ctx'], it['frag'])
            mk = lambda name, it=it: Page(prs, layouts, theme, name, it)
            pg = content(mk, it) if it['kind'] in ('本編', '付録') else auto(mk, deck, it)
            pg.finish()
            pages.append(pg)
        cp = prs.core_properties
        cp.author = cp.last_modified_by = cp.title = cp.subject = cp.keywords = cp.comments = cp.category = ''
        out.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out)
        verify(out, pages, deck)
        return pages
    finally:
        R.use_ruler(old)


def main(argv=None):
    ap = argparse.ArgumentParser(description='スライド仕様から、編集できる .pptx を作る')
    ap.add_argument('deck', nargs='?', help='資料のディレクトリ')
    ap.add_argument('--chapter', help='この章だけを出す。付録は appendix')
    ap.add_argument('--only', nargs='*', help='このIDのスライドだけを出す')
    ap.add_argument('--out', help='出力先の .pptx')
    ap.add_argument('--preview', metavar='置き場', help='LibreOffice で PDF と PNG にする')
    ap.add_argument('--patterns', action='store_true', help='描ける型の一覧を出して終わる')
    a = ap.parse_args(argv)
    if a.patterns:
        print('\n'.join(PATTERNS))
        return 0
    if not a.deck:
        ap.error('資料のディレクトリが要る')
    root = Path(a.deck).resolve()
    out = Path(a.out).resolve() if a.out else root / 'build' / (f'deck-{a.chapter}.pptx' if a.chapter else 'deck.pptx')
    pages = build(root, out, a.chapter, a.only)
    rows = [{'id': p.item['id'], 'no': p.item['no'], 'kind': p.item['kind'], 'type': p.ctx.type, 'layout': p.slide.slide_layout.name,
             'diagnostics': p.ctx.diags} for p in pages]
    n = collections.Counter(d['severity'] for r in rows for d in r['diagnostics'])
    out.with_suffix('.check.json').write_text(json.dumps({'tool': 'tools/render_pptx.py', 'inputs_hash': R.inputs_hash(root), 'count': len(rows),
                                                          'font': FONT, 'patterns': PATTERNS, 'summary': dict(n), 'slides': rows}, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in rows:
        for d in r['diagnostics']:
            print(f'{d["severity"]:7s} {r["no"]:3d} {r["id"]:16s} {d["kind"]:12s} {d["message"]}')
    print(f'PPTX: {len(rows)} 枚。診断: エラー {n["error"]}、警告 {n["warning"]}、情報 {n["info"]}')
    print(out)
    if a.preview:
        return 1 if preview(out, a.preview, pages) or n['error'] else 0
    return 1 if n['error'] else 0


if __name__ == '__main__':
    sys.exit(main())
