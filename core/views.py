from io import BytesIO
from django import forms
from django.db import transaction
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render,redirect,get_object_or_404
from . import engine
from .models import Subject,Student
class SubjectForm(forms.ModelForm):
    cos=forms.IntegerField(label='Number of COs',min_value=1,max_value=20,initial=5)
    pos=forms.IntegerField(label='Number of POs',min_value=1,max_value=20,initial=5)
    class Meta: model=Subject; fields='__all__'

def home(r):
    form=SubjectForm(r.POST or None)
    if form.is_valid(): return redirect('subject',form.save().pk)
    subjects=Subject.objects.all()
    return render(r,'home.html',{'form':form,'subjects':subjects,'total':Student.objects.count(),
        'pending':sum(len(s.qmap)<len(engine.MAPPABLE) or not s.matrix for s in subjects)})

def subject(r,pk):
    s=get_object_or_404(Subject,pk=pk); key=f'preview{pk}'
    if r.method=='POST':
        if 'confirm' in r.POST and key in r.session:
            with transaction.atomic():
                s.students.all().delete()
                Student.objects.bulk_create([Student(subject=s,**x) for x in r.session.pop(key)])
            messages.success(r,f'Imported {s.students.count()} students.')
        elif 'file' in r.FILES:
            f=r.FILES['file']
            try:
                if not f.name.lower().endswith('.xlsx') or f.size>5_000_000: raise ValueError('Use a .xlsx file under 5 MB.')
                r.session[key]=engine.parse(f)
            except ValueError as e:
                r.session.pop(key,None); messages.error(r,str(e))
        return redirect('subject',pk)
    rows=r.session.get(key) or list(s.students.values('roll','name','marks'))
    table=[[x['roll'],x['name'],*[f"{x['marks'][q]:g}" for q in engine.MAX],*engine.totals(x['marks'])] for x in rows]
    return render(r,'subject.html',{'s':s,'preview':key in r.session,'rows':table,'heads':[*engine.MAX,'Internal /30','End-Sem /70','Total /100']})

def qmap(r,pk):
    s=get_object_or_404(Subject,pk=pk); valid={str(c) for c in range(1,s.cos+1)}
    if r.method=='POST':
        s.qmap={q:int(r.POST[q]) for q in engine.MAPPABLE if r.POST.get(q) in valid}; s.save()
        messages.success(r,f'Saved {len(s.qmap)} of {len(engine.MAPPABLE)} question mappings.')
        return redirect('qmap',pk)
    rows=[(q,engine.MAX[q],s.qmap.get(q)) for q in engine.MAPPABLE]
    return render(r,'qmap.html',{'s':s,'rows':rows,'cos':range(1,s.cos+1),'done':len(s.qmap),'count':len(rows)})

def matrix(r,pk):
    s=get_object_or_404(Subject,pk=pk); cos,pos=range(1,s.cos+1),range(1,s.pos+1)
    if r.method=='POST':
        s.matrix={f'{c}-{p}':int(v) for c in cos for p in pos if (v:=r.POST.get(f'{c}-{p}')) in ('1','2','3')}; s.save()
        messages.success(r,'Matrix saved.'); return redirect('matrix',pk)
    grid=[(c,[(f'{c}-{p}',s.matrix.get(f'{c}-{p}')) for p in pos]) for c in cos]
    return render(r,'matrix.html',{'s':s,'grid':grid,'pos':pos})

def _calc(s): return engine.calculate(list(s.students.values('roll','name','marks')),s.qmap,s.matrix,s.cos,s.pos)
def results(r,pk):
    s=get_object_or_404(Subject,pk=pk)
    try: res=_calc(s)
    except ValueError as e:
        messages.error(r,str(e)); return redirect('subject',pk)
    return render(r,'results.html',{'s':s,'res':res})

def export(r,pk,kind,part):
    from . import exports
    s=get_object_or_404(Subject,pk=pk)
    try: sections=_calc(s)['sections']
    except ValueError as e:
        messages.error(r,str(e)); return redirect('subject',pk)
    pick={'students':['Student CO attainment'],'mapping':['CO-PO mapping']}.get(part)
    if pick: sections=[x for x in sections if x[0] in pick]
    b=BytesIO(); getattr(exports,'pdf' if kind=='pdf' else 'xlsx')(b,f'{s.code} {s.name}',sections)
    res=HttpResponse(b.getvalue(),content_type='application/pdf' if kind=='pdf' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    res['Content-Disposition']=f'attachment; filename="obe_{pk}_{part}.{"pdf" if kind=="pdf" else "xlsx"}"'
    return res
