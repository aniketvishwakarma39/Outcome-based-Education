"""Excel parsing and OBE calculations (no Django dependency)."""
from decimal import Decimal as D, ROUND_HALF_UP
import openpyxl
INT=['A1Q1','A1Q2','A2Q1','A2Q2','EC','CC']
MAX={**{q:5 for q in INT},**{f'ES_Q{i}':1 for i in range(1,11)},**{f'ES_Q{i}':10 for i in range(11,15)},'ES_Q15':20}
MAPPABLE=[q for q in MAX if q not in ('EC','CC')]

def parse(f):
    try: ws=openpyxl.load_workbook(f,data_only=True)['Master_Marks']
    except Exception: raise ValueError('Upload a .xlsx file containing a Master_Marks sheet.')
    rows=list(ws.iter_rows(values_only=True))
    h=next((i for i,r in enumerate(rows) if 'Roll_No' in r),None)
    if h is None: raise ValueError('No Roll_No header row found.')
    col={}
    for i,n in enumerate(rows[h]):
        if n: col.setdefault(str(n).strip(),i)
    need={q:f'{q}_{m}' for q,m in MAX.items()}
    miss=[c for c in ['Roll_No','Student_Name',*need.values()] if c not in col]
    if miss: raise ValueError('Missing columns: '+', '.join(miss))
    out,err,seen=[],[],set()
    for n,r in enumerate(rows[h+1:],h+2):
        if all(v in (None,'') for v in r): continue
        roll=str(r[col['Roll_No']] or '').strip(); name=str(r[col['Student_Name']] or '').strip()
        if not roll or roll in seen: err.append(f'Row {n}: blank or duplicate roll number {roll}')
        if not name: err.append(f'Row {n}: student name missing')
        seen.add(roll); marks={}
        for q,c in need.items():
            v=r[col[c]]
            try:
                x=D(str(v))
                if not x.is_finite() or not 0<=x<=MAX[q]: raise ValueError
                marks[q]=float(x)
            except Exception: err.append(f'Row {n}, {c}: {"missing" if v in (None,"") else "invalid"} mark {v!r} (0 to {MAX[q]})')
        out.append({'roll':roll,'name':name,'marks':marks})
    if err or not out: raise ValueError('\n'.join(err) or 'No student rows found.')
    return out

def f2(x): return 'N/A' if x is None else str(x.quantize(D('0.01'),ROUND_HALF_UP))
def mean(v): v=list(v); return sum(v)/len(v) if v else None
def level(p): return 3 if p>=70 else 2 if p>=60 else 1 if p>=50 else None
def totals(m):
    i=sum(D(str(m[q])) for q in INT); e=sum(D(str(m[q])) for q in MAX if q.startswith('ES'))
    return i,e,i+e

def calculate(students,qmap,matrix,ncos,npos):
    """qmap: {question: co_no}; matrix: {'co-po': 1|2|3}"""
    miss=[q for q in MAPPABLE if q not in qmap]
    if miss: raise ValueError('Map these questions first: '+', '.join(miss))
    if not students: raise ValueError('Import student marks first.')
    if not matrix: raise ValueError('Enter the CO-PO matrix first.')
    cos,pos=range(1,ncos+1),range(1,npos+1); warn=[]
    qs={c:[q for q in MAPPABLE if int(qmap[q])==c] for c in cos}
    mx={c:sum(MAX[q] for q in qs[c]) for c in cos}
    stu,lv=[],{c:[] for c in cos}
    for s in students:
        for c in cos:
            if not mx[c]: continue
            got=sum(D(str(s['marks'][q])) for q in qs[c]); p=got*100/mx[c]; l=level(p)
            if l: lv[c].append(l)
            stu.append([s['roll'],s['name'],f'CO{c}',f'{got:g}/{mx[c]}',f2(p),l or 'Below threshold / Level not defined'])
    avg={c:mean(D(x) for x in lv[c]) for c in cos}
    for c in cos:
        if not mx[c]: warn.append(f'CO{c} has no mapped questions and is excluded from PO attainment.')
        elif len(lv[c])<len(students): warn.append(f'CO{c}: {len(students)-len(lv[c])} student(s) below 50% are excluded from its average.')
    w=lambda c,p:matrix.get(f'{c}-{p}')
    po,mapping={},{}
    for p in pos:
        all_=[c for c in cos if w(c,p)]; use=[c for c in all_ if avg[c] is not None]
        po[p]=sum(avg[c]*w(c,p) for c in use)/sum(w(c,p) for c in use) if use else None
        mapping[p]=mean(D(w(c,p)) for c in all_)
        if len(use)<len(all_): warn.append(f'PO{p} leaves out mapped CO(s) that have no average.')
    overall=mean(v for v in po.values() if v is not None)
    om=mean(v for v in mapping.values() if v is not None)
    head=[f'PO{p}' for p in pos]
    sections=[
     ('Student marks',[['Roll No','Name',*MAX]]+[[s['roll'],s['name'],*[f"{s['marks'][q]:g}" for q in MAX]] for s in students]),
     ('Totals',[['Roll No','Name','Internal /30','End-Sem /70','Total /100']]+[[s['roll'],s['name'],*[f'{x:g}' for x in totals(s['marks'])]] for s in students]),
     ('Student CO attainment',[['Roll No','Name','CO','Marks','%','Level'],*stu]),
     ('Class CO attainment',[['CO','Max marks','Average level','Students counted']]+[[f'CO{c}',mx[c],f2(avg[c]),f'{len(lv[c])} of {len(students)}'] for c in cos]),
     ('CO-PO mapping',[['CO',*head]]+[[f'CO{c}',*[w(c,p) or '' for p in pos]] for c in cos]),
     ('PO attainment',[['PO','Attainment','Mapping average']]+[[f'PO{p}',f2(po[p]),f2(mapping[p])] for p in pos]),
     ('Normalized CO-PO matrix',[['CO',*head,'Att(CO/3)']]+[[f'CO{c}',*[f2(avg[c]*w(c,p)/3) if w(c,p) and avg[c] is not None else '' for p in pos],f2(None if avg[c] is None else avg[c]/3)] for c in cos]),
     ('Overall',[['Measure','Value'],['Overall Attainment',f2(overall)],['Overall Mapping',f2(om)]])]
    return {'sections':sections,'warnings':warn,'po':po,'avg':avg,'max':mx,'overall':overall,'mapping':om}
