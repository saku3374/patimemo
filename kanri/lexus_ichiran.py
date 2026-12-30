import re,csv,html,sys,datetime as dt,glob,os
X=sys.argv[1]; CSVS=sorted(sys.argv[2:])  # lexus_YYYYMMDD.csv
NAME="みんレポ一覧"
def rd(p): return open(p,encoding='utf-8').read()
def wr(p,s): open(p,'w',encoding='utf-8').write(s)
# names from 貼り付け用 (sheet5)
ss=rd(f'{X}/xl/sharedStrings.xml'); sis=re.findall(r'<si>(.*?)</si>',ss,re.S)
def st(i): return html.unescape(''.join(re.findall(r'<t[^>]*>([^<]*)</t>',sis[i])))
s5=rd(f'{X}/xl/worksheets/sheet5.xml'); cells={}
for ref,a,inner in re.findall(r'<c r="([A-Z]+\d+)"([^>]*?)(?:/>|>(.*?)</c>)',s5,re.S):
    if not inner: continue
    if 't="s"' in a: v=st(int(re.search(r'<v>(\d+)',inner).group(1)))
    elif 't="inlineStr"' in a: v=html.unescape(''.join(re.findall(r'<t[^>]*>([^<]*)</t>',inner)))
    else:
        m=re.search(r'<v>([^<]*)',inner); v=m.group(1) if m else None
    cells[ref]=v
name={}
for ref,v in cells.items():
    m=re.fullmatch(r'C(\d+)',ref)
    if m and v and re.fullmatch(r'\d+(\.0)?',v) and int(m.group(1))>=4:
        name[int(float(v))]=cells.get('A'+m.group(1)) or ''
DAI=list(range(279,427))
data=[]
for p in CSVS:
    rows={}
    with open(p,encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            try: n=int(r['台番'])
            except: continue
            def num(x):
                x=(x or '').strip().replace(',','')
                return int(x) if re.fullmatch(r'-?\d+',x) else None
            rows[n]=(num(r.get('差枚')),num(r.get('G数')))
            d=r['日付'].strip()
    data.append((dt.date.fromisoformat(d),rows))
data.sort(key=lambda t:t[0],reverse=True)  # newest left
wp0=f'{X}/xl/workbook.xml'; W0=rd(wp0)
_m=re.search(r'<sheet name="'+NAME+r'" sheetId="\d+" r:id="(rId\d+)"/>',W0)
EXIST=None
if _m:
    _R=rd(f'{X}/xl/_rels/workbook.xml.rels')
    EXIST=f'{X}/xl/'+re.search(r'Id="'+_m.group(1)+r'"[^>]*Target="([^"]+)"',_R).group(1)
    _o=rd(EXIST)
    def _s(ref): return int(re.search(r'<c r="'+ref+r'" s="(\d+)"',_o).group(1))
    HB,NUM,TXT,PCT=_s('A1'),_s('C3'),_s('B9'),_s('C6')
    nd=int(re.search(r'dxfId="(\d+)"',_o).group(1))
# styles: bold header xf, plain number xf
stp=f'{X}/xl/styles.xml'; S=rd(stp)
if EXIST: S=None
if S is not None:
  fm=re.search(r'<fonts count="(\d+)"([^>]*)>(.*?)</fonts>',S,re.S); nf=int(fm.group(1))
  S=S[:fm.start()]+f'<fonts count="{nf+1}"{fm.group(2)}>{fm.group(3)}<font><b/><sz val="11"/><name val="Yu Gothic"/><family val="3"/><charset val="128"/></font></fonts>'+S[fm.end():]
  cm=re.search(r'<cellXfs count="(\d+)">(.*?)</cellXfs>',S,re.S); nx=int(cm.group(1))
  xfs=(f'<xf numFmtId="0" fontId="{nf}" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
       f'<xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>'
       f'<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>'
       f'<xf numFmtId="9" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>')
  S=S[:cm.start()]+f'<cellXfs count="{nx+4}">{cm.group(2)}{xfs}</cellXfs>'+S[cm.end():]
  HB,NUM,TXT,PCT=nx,nx+1,nx+2,nx+3
  dm=re.search(r'<dxfs count="(\d+)">(.*?)</dxfs>',S,re.S); nd=int(dm.group(1))
  dx=('<dxf><font><b/><color rgb="FFFFFFFF"/></font><fill><patternFill><bgColor rgb="FFC00000"/></patternFill></fill></dxf>'
      '<dxf><fill><patternFill><bgColor rgb="FFFFC7CE"/></patternFill></fill></dxf>'
      '<dxf><font><color rgb="FFFFFFFF"/></font><fill><patternFill><bgColor rgb="FF2F5597"/></patternFill></fill></dxf>'
      '<dxf><fill><patternFill><bgColor rgb="FFDDEBF7"/></patternFill></fill></dxf>')
  S=S[:dm.start()]+f'<dxfs count="{nd+4}">{dm.group(2)}{dx}</dxfs>'+S[dm.end():]
  wr(stp,S)
def cl(n):
    s=''
    while n: n,r=divmod(n-1,26); s=chr(65+r)+s
    return s
def T(ref,t,sid): return f'<c r="{ref}" s="{sid}" t="inlineStr"><is><t>{html.escape(t,quote=False)}</t></is></c>'
def N(ref,v,sid): return f'<c r="{ref}" s="{sid}"><v>{v}</v></c>' if v is not None else ''
rows={}
def put(r,c): rows.setdefault(r,[]).append(c)
WD='月火水木金土日'
put(1,T('A1','日付',HB)); put(2,T('A2','曜日',HB)); put(3,T('A3','総差枚',HB)); put(4,T('A4','平均差枚',HB)); put(5,T('A5','平均G',HB)); put(6,T('A6','勝率',HB))
put(8,T('A8','差枚',HB)); put(8,T('B8','機種',HB)); put(158,T('A158','G数',HB)); put(158,T('B158','機種',HB))
for i,(d,rw) in enumerate(data):
    c=cl(3+i)
    put(1,T(f'{c}1',d.strftime('%y/%m/%d'),HB)); put(2,T(f'{c}2',WD[d.weekday()],HB))
    sa=[rw[n][0] for n in DAI if n in rw and rw[n][0] is not None]; gs=[rw[n][1] for n in DAI if n in rw and rw[n][1] is not None]
    put(3,N(f'{c}3',sum(sa),NUM)); put(4,N(f'{c}4',round(sum(sa)/len(DAI)),NUM)); put(5,N(f'{c}5',round(sum(gs)/len(DAI)),NUM))
    put(6,N(f'{c}6',round(sum(1 for x in sa if x>0)/len(DAI),4),PCT))
    put(8,T(f'{c}8',f'{d.month}/{d.day}',HB)); put(158,T(f'{c}158',f'{d.month}/{d.day}',HB))
for k,n in enumerate(DAI):
    r1,r2=9+k,159+k
    for r in (r1,r2):
        put(r,N(f'A{r}',n,HB)); put(r,T(f'B{r}',name.get(n,''),TXT))
    for i,(d,rw) in enumerate(data):
        c=cl(3+i); v=rw.get(n,(None,None))
        put(r1,N(f'{c}{r1}',v[0],NUM)); put(r2,N(f'{c}{r2}',v[1],NUM))
body=''.join(f'<row r="{r}">'+''.join(rows[r])+'</row>' for r in sorted(rows))
cf=(f'<conditionalFormatting sqref="C9:AZ156">'
    f'<cfRule type="cellIs" dxfId="{nd}" priority="1" operator="greaterThanOrEqual"><formula>3000</formula></cfRule>'
    f'<cfRule type="cellIs" dxfId="{nd+1}" priority="2" operator="between"><formula>1000</formula><formula>2999</formula></cfRule>'
    f'<cfRule type="cellIs" dxfId="{nd+2}" priority="3" operator="lessThanOrEqual"><formula>-3000</formula></cfRule>'
    f'<cfRule type="cellIs" dxfId="{nd+3}" priority="4" operator="between"><formula>-2999</formula><formula>-1000</formula></cfRule>'
    f'</conditionalFormatting>')
sheet=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
 '<sheetViews><sheetView workbookViewId="0"><pane xSplit="2" ySplit="8" topLeftCell="C9" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>'
 '<sheetFormatPr defaultRowHeight="15"/><cols><col min="1" max="1" width="6" customWidth="1"/><col min="2" max="2" width="13" customWidth="1"/><col min="3" max="60" width="8" customWidth="1"/></cols>'
 f'<sheetData>{body}</sheetData>{cf}<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/></worksheet>')
if EXIST:
    wr(EXIST,sheet); print('rebuilt',[d for d,_ in data]); sys.exit(0)
nums=[int(m) for m in re.findall(r'sheet(\d+)\.xml',' '.join(os.listdir(f'{X}/xl/worksheets')))]
sn=max(nums)+1; wr(f'{X}/xl/worksheets/sheet{sn}.xml',sheet)
rp=f'{X}/xl/_rels/workbook.xml.rels'; R=rd(rp)
rid='rId'+str(max(int(x) for x in re.findall(r'Id="rId(\d+)"',R))+1)
R=R.replace('</Relationships>',f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{sn}.xml"/></Relationships>'); wr(rp,R)
cp=f'{X}/[Content_Types].xml'; C=rd(cp)
C=C.replace('</Types>',f'<Override PartName="/xl/worksheets/sheet{sn}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'); wr(cp,C)
wp=f'{X}/xl/workbook.xml'; W=rd(wp)
sheets=re.findall(r'<sheet [^>]*/>',W); pos=[i for i,x in enumerate(sheets) if 'name="レクサス島図"' in x][0]+1
sid=max(int(x) for x in re.findall(r'sheetId="(\d+)"',W))+1
anchor=sheets[pos-1]
W=W.replace(anchor,anchor+f'<sheet name="{NAME}" sheetId="{sid}" r:id="{rid}"/>',1)
W=re.sub(r'localSheetId="(\d+)"',lambda m:f'localSheetId="{int(m.group(1))+1 if int(m.group(1))>=pos else m.group(1)}"',W)
W=re.sub(r'activeTab="(\d+)"',lambda m:f'activeTab="{int(m.group(1))+1 if int(m.group(1))>=pos else m.group(1)}"',W)
wr(wp,W)
print('sheet',sn,rid,'pos',pos,'dates',[d for d,_ in data])
