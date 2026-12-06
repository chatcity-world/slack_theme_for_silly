# Slack UI 다크 모드 파일 만들기: python3 tools/gen-dark.py style.css style-dark.css literal
# style.css 의 색을 역할(글자·배경·테두리·그림자)별로 어둡게 바꿔 style-dark.css 를 만듦. style.css 를 고칠 때마다 다시 실행.
import re,sys,json,colorsys,math
EXTRA='''
/* ===== 다크 모드 파일 — style.css 에서 tools/gen-dark.py 로 자동 생성. 직접 고치지 말 것 ===== */
html { color-scheme: dark; }
/* PC 스크롤바(얇은 막대): 상속되는 속성이라 html 에 한 번만 */
html.slk-dark { scrollbar-color: rgba(255,255,255,.22) transparent; }
html {
  --slk-footer-bg: rgba(34,37,41,.72);
  --slk-footer-border: rgba(255,255,255,.08);
  --slk-footer-shadow: 0 8px 28px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.05);
  --slk-footer-tab-active-bg: #3b2a3d;
  --slk-footer-tab-active-fg: #f2e6f3;
  --slk-footer-tab-fg: #ababad;
  --slk-loadpill-bg: #2b2d31;
  --slk-loadpill-fg: #d1d2d3;
  --slk-loadpill-track: rgba(255,255,255,.14);
  --slk-loadpill-spin: #d1d2d3;
}
/* 팝업·떠 있는 창: 라이트에선 흰 창+그림자로 구분되지만 다크에선 배경과 같은 색이라 경계가 안 보임
   → 창 바탕을 한 단계 밝게(--slk-surface 를 쓰는 안쪽도 같이) + 얇은 밝은 테두리 */
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f) dialog.popup,
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f) #movingDivs > div,
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f) .slk-modal,
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f) .slk-foreign-window {
  --slk-surface: #222224;
  background-color: #222224 !important;
  box-shadow: 0 0 0 1px rgba(255,255,255,.12), 0 18px 48px rgba(0,0,0,.55) !important;
}
/* 입력창 펼친 상태: 라이트용 흰색 그라데이션 테두리 그림(border-image)이 다크에서 두꺼운 흰 테두리로 보임 → 얇은 선으로 */
@layer slk-composer-profile-spacing {
 @media screen and (max-width:1000px) {
  html.slk-dark body.slk-ui.slk-composing #form_sheld #send_form.slk-compose-open {
    border-image: none !important;
    border-color: rgba(255,255,255,.10) !important;
  }
 }
}
/* 채팅 헤더의 떠 있는 버튼 그림자: 진한 검은 번짐 대신 옅게 (채팅 헤더 규칙이 @layer 안이라 같은 레이어에) */
@layer slk-mobile-header-state {
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f#slk-g#slk-h#slk-i#slk-j) #slk-chat-back,
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f#slk-g#slk-h#slk-i#slk-j) #slk-chat-title,
html.slk-dark body.slk-ui:not(#slk-a#slk-b#slk-c#slk-d#slk-e#slk-f#slk-g#slk-h#slk-i#slk-j) #slk-header-utilities {
  box-shadow: 0 4px 16px rgba(0,0,0,.25) !important;
}
}
'''
src=open(sys.argv[1]).read()
OUT=sys.argv[2]
LITERAL=len(sys.argv)>3 and sys.argv[3]=='literal'
COL=re.compile(r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{4}\b|#[0-9a-fA-F]{3}\b|rgba?\([^()]*\)|hsla?\([^()]*\)')
TEXT={'color','-webkit-text-fill-color','caret-color','text-decoration-color','fill','stroke','column-rule-color','-webkit-text-stroke-color','text-emphasis-color'}
def role(prop):
    p=prop.lower()
    if p.startswith('--'):
        if 'shadow' in p or 'glow' in p: return 'sh'
        if 'border' in p or 'line' in p or 'divider' in p or 'ring' in p or 'outline' in p: return 'bd'
        if 'bg' in p or 'background' in p or 'surface' in p or 'tint' in p or 'fill' in p or 'grad' in p or 'hover' in p or 'pane' in p: return 'bg'
        if 'color' in p or 'ink' in p or 'text' in p or 'muted' in p or 'fg' in p or 'font' in p: return 'tx'
        return 'bg'
    if p in TEXT: return 'tx'
    if p.startswith('border') or p.startswith('outline'): return 'bd'
    if 'shadow' in p or p=='filter': return 'sh'
    if p in ('accent-color',): return 'ac'
    return 'bg'
def parse(c):
    c=c.lower().replace(' ','')
    if c.startswith('#'):
        h=c[1:]
        if len(h) in (3,4): h=''.join(x*2 for x in h)
        r,g,b=int(h[0:2],16),int(h[2:4],16),int(h[4:6],16); a=int(h[6:8],16)/255 if len(h)==8 else 1.0
        return r,g,b,a
    m=re.match(r'(rgba?|hsla?)\((.*)\)',c)
    if not m: return None
    parts=re.split(r'[,/]',m.group(2))
    try:
        if m.group(1).startswith('rgb'):
            vals=[]
            for x in parts[:3]:
                vals.append(float(x[:-1])*2.55 if x.endswith('%') else float(x))
            a=parts[3] if len(parts)>3 else '1'
            a=float(a[:-1])/100 if a.endswith('%') else float(a)
            return vals[0],vals[1],vals[2],a
        else:
            h=float(parts[0].replace('deg',''));s=float(parts[1].rstrip('%'))/100;l=float(parts[2].rstrip('%'))/100
            r,g,b=colorsys.hls_to_rgb(h/360,l,s); a=parts[3] if len(parts)>3 else '1'
            a=float(a[:-1])/100 if a.endswith('%') else float(a)
            return r*255,g*255,b*255,a
    except Exception: return None
def lin(c): c/=255; return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def delin(c): c=max(0,min(1,c)); v=12.92*c if c<=0.0031308 else 1.055*c**(1/2.4)-0.055; return max(0,min(255,round(v*255)))
def to_oklab(r,g,b):
    r,g,b=lin(r),lin(g),lin(b)
    l=0.4122214708*r+0.5363325363*g+0.0514459929*b; m=0.2119034982*r+0.6806995451*g+0.1073969566*b; s=0.0883024619*r+0.2817188376*g+0.6299787005*b
    l,m,s=[math.copysign(abs(x)**(1/3),x) for x in (l,m,s)]
    return 0.2104542553*l+0.7936177850*m-0.0040720468*s, 1.9779984951*l-2.4285922050*m+0.4505937099*s, 0.0259040371*l+0.7827717662*m-0.8086757660*s
def from_oklab(L,a,b):
    l=L+0.3963377774*a+0.2158037573*b; m=L-0.1055613458*a-0.0638541728*b; s=L-0.0894841775*a-1.2914855480*b
    l,m,s=l**3,m**3,s**3
    return delin(4.0767416621*l-3.3077115913*m+0.2309699292*s), delin(-1.2684380046*l+2.6097574011*m-0.3413193965*s), delin(-0.0041960863*l-0.7034186147*m+1.7076147010*s)
def fmt(r,g,b,a):
    if a>=0.999: return '#%02x%02x%02x'%(r,g,b)
    return 'rgba(%d,%d,%d,%s)'%(r,g,b,('%.3f'%a).rstrip('0').rstrip('.'))
def dark(rl,c):
    r,g,b,a=c
    L,A,B=to_oklab(r,g,b); C=math.hypot(A,B)
    neutral=C<0.035
    if a<0.999:
        if rl=='sh':
            if L>0.9: return fmt(255,255,255,a*0.08)   # 흰 빛 그림자 → 아주 약하게
            return fmt(0,0,0,min(1,a*1.6))             # 검은 그림자 → 조금 진하게
        if neutral and L<0.3:
            if rl=='bg' and a>=0.3: return fmt(0,0,0,min(0.7,a+0.15))  # 팝업 뒤 어둡게 하는 막(딤)은 검게 유지
            return fmt(255,255,255,a)  # 검은 반투명 틴트/테두리 → 흰 반투명
        if neutral and L>0.9:
            if rl=='tx': return fmt(255,255,255,a)
            if a>=0.5: return fmt(*PAGE_BG,a+(1-a)*0.6)  # 진한 흰 유리(헤더 뒤 띠 등) → 페이지 배경과 같은 색
            if a>=0.05: return fmt(255,255,255,min(a,0.08))  # 옅은 흰 유리(떠 있는 버튼) → 배경보다 살짝 밝게
            return fmt(*PAGE_BG,a)
        # 색 있는 반투명: 그대로(조금 밝게)
        L2=max(L,0.6) if rl=='tx' else L
        r2,g2,b2=from_oklab(L2,A,B); return fmt(r2,g2,b2,a)
    if rl=='sh': return fmt(r,g,b,a) if not (neutral and L>0.85) else fmt(0,0,0,0.5)
    if rl=='ac': return fmt(r,g,b,a)
    if rl=='tx':
        if L>0.93: return fmt(r,g,b,a)                 # 색 버튼 위 흰 글자 그대로
        if neutral: L2=0.97-L*0.5
        else: L2=max(L,0.72); A*=1.0; B*=1.0
        r2,g2,b2=from_oklab(L2,A,B); return fmt(r2,g2,b2,a)
    if rl=='bd':
        if neutral or L>0.85:
            L2=0.30+(1-L)*0.6 if L>0.5 else min(0.75,0.97-L*0.5)
            r2,g2,b2=from_oklab(L2,A*0.5,B*0.5); return fmt(r2,g2,b2,a)
        r2,g2,b2=from_oklab(max(L,0.55),A,B); return fmt(r2,g2,b2,a)
    # bg
    if neutral or L>0.86:
        if L>0.6: L2=0.205+(1-L)*0.9
        else: L2=min(0.45,L+0.05) if L<0.3 else L
        r2,g2,b2=from_oklab(L2,A*0.4,B*0.4); return fmt(r2,g2,b2,a)
    return fmt(r,g,b,a)   # 보라·초록·파랑 버튼 등 강조 배경은 그대로
_pb=dark('bg',(255,255,255,1.0)).lstrip('#'); PAGE_BG=(int(_pb[0:2],16),int(_pb[2:4],16),int(_pb[4:6],16))
varmap={}
def key(rl,c):
    k=re.sub(r'[^0-9a-z]+','_',c.lower()).strip('_')
    return f'--slk-d-{rl}-{k}'
stats={'decl':0,'occ':0}
def tr_value(prop,val):
    rl=role(prop)
    # url() 안은 건드리지 않음
    parts=re.split(r'(url\([^)]*\))',val)
    out=[]
    for i,pt in enumerate(parts):
        if i%2==1: out.append(pt); continue
        def rep(m):
            c=m.group(0); p=parse(c)
            if p is None: return c
            k=key(rl,c)
            if k not in varmap: varmap[k]=dark(rl,p)
            stats['occ']+=1
            return varmap[k] if LITERAL else f'var({k}, {c})'
        out.append(COL.sub(rep,pt))
    return ''.join(out)
# walk declarations inside rule blocks (not selectors / at-rule preludes)
out=[];i=0;n=len(src);depth=0
# simple tokenizer: copy comments/strings verbatim; when inside a {...} block that holds declarations, transform "prop: value" segments
res=[];pos=0
DECL=re.compile(r'(^|[{;\s])(--[\w-]+|-?[a-zA-Z][\w-]*)(\s*:\s*)([^;{}]*)')
MASK=re.compile(r'(-webkit-)?mask(-image)?\s*:\s*(url|var|image-set)',re.I)
THUMB=re.compile(r'thumb|slider-handle|slider_handle',re.I)
KNOB=re.compile(r'(toggle|switch|slk-sw)[^,]*::?(before|after)\s*$',re.I)
ICON=re.compile(r'((^|[\s>])i(\.[\w-]+|\[[^\]]*\]|:[\w-]+(\([^)]*\))?)*|>\s*a|\.fa-[\w-]+|note-link-span)::?before\s*$')
def _all(rx,sel):
    ps=[x.strip() for x in sel.split(',') if x.strip()]
    return bool(ps) and all(rx.search(x) for x in ps)
KEEP=re.compile(r'#slk-pc-(sidebar|rail|traffic|search|header-chrome)\b')
AUB=re.compile(r'var\(--slk-aubergine(\s*,[^()]*)?\)')
def process_block(text,sel=''):
    # text: content between { } without nested braces
    sel=re.sub(r'\0COMMENT\d+\0','',sel)
    if _all(KEEP,sel): return text   # PC 보라 사이드바·레일·상단 크롬: 라이트와 똑같이
    props={x.group(2).lower() for x in DECL.finditer(text)}
    bgonly=bool(props) and props<= {'background','background-color','opacity'} and _all(re.compile(r'::?before\s*$'),sel)   # ::before 색만 칠하는 규칙 = 아이콘 색
    masked=bool(MASK.search(text)) or _all(ICON,sel) or bgonly   # 아이콘(마스크/의사요소): 배경색 = 아이콘 색 → 글자처럼 밝게
    thumb=bool(THUMB.search(sel)) or _all(KNOB,sel)    # 슬라이더·스위치 손잡이: 흰색 그대로
    def d(m):
        prop,val=m.group(2),m.group(4)
        if not COL.search(val) and 'aubergine' not in val: return m.group(0)
        stats['decl']+=1
        pl=prop.lower()
        if role(pl)=='tx' or (masked and pl in ('background','background-color')):
            val=AUB.sub(lambda _: dark('tx',(74,21,75,1.0)),val)   # 보라 글자/아이콘 → 밝은 보라
        if pl in ('background','background-color') and (masked or thumb):
            return m.group(1)+prop+m.group(3)+tr_value('color' if masked else 'accent-color',val)
        return m.group(1)+prop+m.group(3)+tr_value(prop,val)
    return DECL.sub(d,text)
# split by comments first
segs=re.split(r'(/\*.*?\*/)',src,flags=re.S)
buf=[]
for i,sg in enumerate(segs):
    buf.append(sg if i%2==0 else '\0COMMENT%d\0'%i)
s=''.join(buf)
# process innermost blocks: {...} without braces inside
def inner(m):
    body=m.group(1)
    st=m.string; a=m.start()
    b=max(st.rfind('}',0,a),st.rfind('{',0,a),st.rfind(';',0,a))
    return '{'+process_block(body,st[b+1:a])+'}'
s2=re.sub(r'\{([^{}]*)\}',inner,s)
for i,sg in enumerate(segs):
    if i%2==1: s2=s2.replace('\0COMMENT%d\0'%i,sg)
# 다크에서 따로 정한 기본값(자동 변환 대신)
FIXED={'var(--slk-dialogue-bg, #212121)':'var(--slk-dialogue-bg, #343434)'}
if LITERAL:
    for a_,b_ in FIXED.items(): s2=s2.replace(a_,b_)
    s2=re.sub(r'color-scheme\s*:\s*(only\s+)?light',lambda m:'color-scheme: '+(m.group(1) or '')+'dark',s2)  # 스크롤바·입력창·키보드도 다크로
    s2+=EXTRA
open(OUT,'w').write(s2)
print(stats,'vars',len(varmap))
