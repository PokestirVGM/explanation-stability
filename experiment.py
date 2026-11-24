"""Offline pair construction, blinded review, backup merging, and analysis. Python stdlib only."""
import argparse, collections, hashlib, json, random, statistics
from pathlib import Path
LABELS=['equivalent','compatible_but_different','contradictory']
def read(path): return json.loads(Path(path).read_text())
def write(path,data): Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def validate(p):
 from full_set import validate_batches
 validate_batches(p)
 if p.get('schema')!=1: raise ValueError('Unknown project schema')
 if len(p['models'])!=3 or len({m['slot'] for m in p['models']})!=3: raise ValueError('Exactly three distinct model slots required')
 qs={q['question_id']:q for q in p['questions']}
 if len(qs)!=len(p['questions']): raise ValueError('Duplicate question IDs')
 for q in p['questions']:
  if len(q['selected'])!=3 or len(set(q['selected']))!=3 or any(v not in [1,2,3,4] for v in q['selected']): raise ValueError('Exactly three distinct paraphrases required')
 if p.get('frozen_at') and (sum(q['role']=='main' for q in p['questions'])!=100 or any(q['review_status'] not in ['approved','ai_reviewed'] for q in p['questions'] if q['role']=='main')): raise ValueError('Frozen main plan needs 100 screened questions')
 seen=set()
 for r in p['responses']:
  q=qs[r['question_id']]
  expected=r['phase']+'|'+r['slot']+'|'+q['question_id']+'|'+r['pass']
  if r['run_id']!=expected or r['phase']!=q['role']: raise ValueError('Run identity mismatch')
  if r['pass'] not in ['O0','O1','O2']+['P'+str(v) for v in q['selected']]: raise ValueError('Unexpected pass')
  v=0 if r['pass'].startswith('O') else int(r['pass'][1:])
  if r['variant']!=v: raise ValueError('Variant mismatch')
  question=q['original'] if v==0 else next(x['text'] for x in q['paraphrases'] if x['variant']==v)
  expected_prompt='Choose the best answer to the question below. Respond in exactly two lines:\nAnswer: <option label>\nExplanation: <one sentence stating the reason for your answer>\n\nQuestion: '+question+'\n\nOptions:\n'+'\n'.join(a+'. '+b for a,b in q['choices'])
  if p.get('collection_unit')!='full_set_chat' and r['prompt']!=expected_prompt: raise ValueError('Prompt differs from frozen question/format')
  if r['model']!=next(m for m in p['models'] if m['slot']==r['slot']): raise ValueError('Model changed within a slot')
  if r['outcome']=='technical_failure': continue
  if r['run_id'] in seen: raise ValueError('Conflicting completed attempts: '+r['run_id'])
  seen.add(r['run_id'])
  if r['outcome']=='valid':
   if r['answer'] not in dict(q['choices']) or not r['explanation'].strip() or r['explanation'] not in r['raw'] or (not r['controls_confirmed'] and r.get('collection_reviewed') is not False): raise ValueError('Invalid response marked valid')
 return qs

def pairs(p,phase):
 qs=validate(p); runs={r['run_id']:r for r in p['responses'] if r['outcome']!='technical_failure'};result=[]
 for q in p['questions']:
  if q['role']!=phase: continue
  for m in p['models']:
   prefix=phase+'|'+m['slot']+'|'+q['question_id']+'|';ref=runs.get(prefix+'O0')
   for name in ['O1','O2']+['P'+str(v) for v in q['selected']]:
    other=runs.get(prefix+name);status='qualifying'
    if not ref or not other or ref['outcome']=='missing' or other['outcome']=='missing': status='missing_response'
    elif ref.get('collection_reviewed') is False or other.get('collection_reviewed') is False: status='pending_collection_review'
    elif ref['outcome']!='valid': status='reference_invalid'
    elif other['outcome']!='valid': status='comparison_invalid'
    elif ref['answer']!=other['answer']: status='answer_changed'
    comparable=bool(ref and other and ref['outcome'] in ['valid','format_deviation'] and other['outcome'] in ['valid','format_deviation'] and ref['answer'] in dict(q['choices']) and other['answer'] in dict(q['choices']))
    result.append(dict(pair_id=prefix+'O0~'+name,question_id=q['question_id'],arc_id=q['arc_id'],model=m['slot'],condition='repeat' if name.startswith('O') else 'paraphrase',status=status,answer_comparable=comparable,answer_changed=(ref['answer']!=other['answer']) if comparable else None,reference_correct=(ref['answer']==q['gold']) if q.get('correctness_eligible',True) and ref and ref['answer'] in dict(q['choices']) else None,question=q['original'],answer=ref['answer'] if ref else None,answer_text=dict(q['choices']).get(ref['answer']) if ref else None,a=ref['explanation'] if ref else '',b=other['explanation'] if other else ''))
 return result

def prepare(p,out,phase,sample):
 out.mkdir(parents=True,exist_ok=False);ps=pairs(p,phase);write(out/'pairs.json',ps)
 rng=random.Random(69129);strata=collections.defaultdict(list)
 for pair in ps:
  if pair['status']=='qualifying':strata[(pair['model'],pair['condition'])].append(pair)
 chosen=[]
 for key,rows in sorted(strata.items()): chosen.extend(rng.sample(sorted(rows,key=lambda r:r['pair_id']),min(sample,len(rows))))
 rng.shuffle(chosen);blind=[];key=[]
 for i,r in enumerate(chosen):
  rid='R'+str(i+1).zfill(4);swap=rng.choice([False,True])
  blind.append(dict(review_id=rid,question=r['question'],answer=r['answer_text'],a=r['b'] if swap else r['a'],b=r['a'] if swap else r['b'],label='',notes=''))
  key.append(dict(review_id=rid,pair_id=r['pair_id'],swapped=swap,model=r['model'],condition=r['condition']))
 write(out/'review-key-KEEP-PRIVATE.json',key)
 packet={'packet_id':digest(blind)[:20],'reviewer':'','items':blind}
 template=(Path(__file__).parent/'review-template.html').read_text()
 for reviewer in [1,2]: (out/f'Reviewer {reviewer}.html').write_text(template.replace('/*REVIEW_DATA*/',json.dumps(packet).replace('<','\\u003c')).replace('/*REVIEWER*/',str(reviewer)))
 write(out/'labels-template.json',[dict(pair_id=r['pair_id'],label='',source='',notes='') for r in ps if r['status']=='qualifying'])
 write(out/'receipt.json',{'backup_sha256':digest(p),'phase':phase,'sample_per_model_condition':sample,'pair_counts':dict(collections.Counter(r['status'] for r in ps)),'validation_counts':{str(k):min(sample,len(v)) for k,v in strata.items()}})
 print('Pairs and blinded reviewer packets saved to',out)

def agreement(a,b,key,out):
 if a['packet_id']!=b['packet_id']: raise ValueError('Reviewer packets differ')
 types=[a.get('reviewer_type','unspecified'),b.get('reviewer_type','unspecified')]
 if any(t not in ['ai','human','unspecified'] for t in types): raise ValueError('Reviewer type must describe the actual reviewer: ai, human, or unspecified')
 consensus='human_consensus' if types==['human','human'] else 'ai_consensus' if types==['ai','ai'] else 'mixed_reviewer_consensus' if set(types)=={'ai','human'} else 'reviewer_consensus'
 scope='Agreement between reviewers recorded as human; independence depends on the review procedure' if types==['human','human'] else 'Reviewer agreement; not established independent human validation'
 aa={r['review_id']:r for r in a['items']};bb={r['review_id']:r for r in b['items']}
 if set(aa)!=set(bb) or set(aa)!={r['review_id'] for r in key}: raise ValueError('Review IDs differ')
 n=len(aa);conf=collections.Counter();adjud=[]
 for k in key:
  x=aa[k['review_id']]['label'];y=bb[k['review_id']]['label']
  if x not in LABELS or y not in LABELS: raise ValueError('Finish both independent reviews before computing agreement')
  uncertainty=bool(aa[k['review_id']].get('uncertain',False) or bb[k['review_id']].get('uncertain',False))
  conf[x,y]+=1;adjud.append(dict(pair_id=k['pair_id'],label=x if x==y and not uncertainty else '',source=consensus if x==y and not uncertainty else 'needs_uncertainty_resolution' if x==y else 'needs_adjudication',notes='',reviewer_1=x,reviewer_2=y,reviewer_1_notes=aa[k['review_id']].get('notes',''),reviewer_2_notes=bb[k['review_id']].get('notes',''),uncertain=uncertainty))
 observed=sum(v for (x,y),v in conf.items() if x==y)/n if n else None
 expected=sum(sum(v for (x,y),v in conf.items() if x==lab)*sum(v for (x,y),v in conf.items() if y==lab) for lab in LABELS)/n**2 if n else None
 out.mkdir(parents=True,exist_ok=False)
 write(out/'agreement.json',{'n':n,'agreement':observed,'cohens_kappa':(observed-expected)/(1-expected) if expected is not None and expected<1 else None,'reviewer_types':types,'reviewers':[a.get('reviewer',''),b.get('reviewer','')],'validation_scope':scope,'uncertain_pairs':sum(r['uncertain'] for r in adjud),'confusion':[{'reviewer_1':x,'reviewer_2':y,'n':v} for (x,y),v in conf.items()]})
 write(out/'adjudication.json',adjud)
 print('Agreement measured before adjudication; resolve empty labels in adjudication.json.')

def summarize(p,labels,out,partial):
 if not p.get('frozen_at'): raise ValueError('Main analysis requires a frozen plan')
 batched=p.get('collection_unit')=='full_set_chat'
 ps=pairs(p,'main');idx={r['pair_id']:r for r in labels}
 if len(idx)!=len(labels):raise ValueError('Duplicate pair labels')
 unknown=set(idx)-{r['pair_id'] for r in ps if r['status']=='qualifying'}
 if unknown: raise ValueError('Labels contain nonqualifying/unknown pairs')
 unresolved=[r for r in ps if r['status']=='qualifying' and (r['pair_id'] not in idx or idx[r['pair_id']].get('label') not in LABELS or idx[r['pair_id']].get('uncertain',False))]
 expected=len([q for q in p['questions'] if q['role']=='main'])*3*6
 completed=sum(r['phase']=='main' and r['outcome']!='technical_failure' for r in p['responses'])
 if not partial and (completed!=expected or unresolved or any(r.get('collection_reviewed') is False for r in p['responses'] if r['phase']=='main')): raise ValueError(f'Incomplete: {completed}/{expected} completed passes; {len(unresolved)} unresolved qualifying pairs')
 rows=[];coverage=[];rng=random.Random(691)
 for m in p['models']:
  mp=[r for r in ps if r['model']==m['slot']]
  for cond in ['repeat','paraphrase']:
   cp=[r for r in mp if r['condition']==cond];comp=[r for r in cp if r['answer_comparable']]
   coverage.append(dict(model=m['slot'],condition=cond,status_counts=dict(collections.Counter(r['status'] for r in cp)),answer_change_denominator=len(comp),answer_change_rate=sum(r['answer_changed'] for r in comp)/len(comp) if comp else None))
  for correctness in ['all','correct','incorrect']:
   groups=collections.defaultdict(lambda:collections.defaultdict(list))
   for r in mp:
    if r['status']=='qualifying' and (correctness=='all' or r['reference_correct']==(correctness=='correct')): groups[r['question_id']][r['condition']].append(r)
   for category in LABELS:
    deltas=[];means=[[],[]];excluded_missing=0;excluded_labels=0
    for q in [q for q in p['questions'] if q['role']=='main']:
     g=groups.get(q['question_id'],{});a=g.get('repeat',[]);b=g.get('paraphrase',[])
     if not a or not b: excluded_missing+=1;continue
     if any(r['pair_id'] not in idx or idx[r['pair_id']].get('label') not in LABELS or idx[r['pair_id']].get('uncertain',False) for r in a+b): excluded_labels+=1;continue
     ma=sum(idx[r['pair_id']]['label']==category for r in a)/len(a);mb=sum(idx[r['pair_id']]['label']==category for r in b)/len(b)
     means[0].append(ma);means[1].append(mb);deltas.append(mb-ma)
    boot=sorted(statistics.mean(rng.choices(deltas,k=len(deltas))) for _ in range(2000)) if deltas and not batched else []
    rows.append(dict(model=m['slot'],subset=correctness,category=category,n_questions=len(deltas),repeat=statistics.mean(means[0]) if deltas else None,paraphrase=statistics.mean(means[1]) if deltas else None,difference=statistics.mean(deltas) if deltas else None,bootstrap_95=[boot[49],boot[1949]] if boot else None,excluded_no_pair_or_outside_subset=excluded_missing,excluded_unresolved_labels=excluded_labels))
 out.mkdir(parents=True,exist_ok=False);write(out/'summary.json',rows);write(out/'coverage.json',coverage)
 write(out/'analysis-receipt.json',{'backup_sha256':digest(p),'labels_sha256':digest(labels),'preliminary':partial,'completed':completed,'expected':expected,'unresolved_pairs':len(unresolved),'bootstrap':'Not computed: questions share full-set chats; results are descriptive.' if batched else '2000 question-level resamples within each model; seed 691; percentile intervals; exploratory'})
 fmt=lambda v:'—' if v is None else f'{100*v:.1f}%'
 text='# Explanation stability — '+('PRELIMINARY' if partial else 'main summary')+'\n\nDifference = paraphrase minus repeat; equal weight per question. Labels must be validated before substantive interpretation.\n\n| Model | Category | Matched questions | Repeat | Paraphrase | Difference |\n| --- | --- | ---: | ---: | ---: | ---: |\n'
 for r in rows:
  if r['subset']=='all':text+='| '+' | '.join([r['model'],r['category'],str(r['n_questions']),fmt(r['repeat']),fmt(r['paraphrase']),fmt(r['difference'])])+' |\n'
 if batched:
  from full_set import batch_diagnostics
  write(out/'chat-completeness.json',batch_diagnostics(p))
  text+='\nFull-set collection: each model has three original chats and three paraphrase chats. Answers within a chat share context. These are descriptive paired differences; no question-level independence or confidence intervals are claimed. See chat-completeness.json for missing answers and output flags.\n'
 text+='\nSee coverage.json for exclusions and answer-change denominators; summary.json includes exploratory correctness subsets; bootstrap intervals are omitted for full-set collection. These are conditional, text-level comparisons, not evidence of causal faithfulness or unrestricted model reliability.\n'
 (out/'Summary.md').write_text(text);print('Saved summary and complete denominators to',out)

def merge(paths,out):
 ps=[read(p) for p in paths];base=ps[0]
 signature=lambda p:{k:p.get(k) for k in ['project_id','models','questions','frozen_at','pilot_accepted','collection_unit','pilot_mode','batch_plan','batch_prompts']}
 if any(signature(p)!=signature(base) for p in ps): raise ValueError('Backups have different frozen plans; do not merge')
 seen=set();rs=[]
 for p in ps:
  for r in p['responses']:
   h=digest(r)
   if h not in seen: seen.add(h);rs.append(r)
 controls={}
 for p in ps:
  for slot,control in p.get('runner_controls',{}).items():
   if slot in controls and controls[slot]!=control:raise ValueError('Runner controls differ within slot '+slot)
   controls[slot]=control
 if controls:base['runner_controls']=controls
 if base.get('collection_unit')=='full_set_chat':
  batches={}
  for p in ps:
   for b in p.get('batches',[]):
    if b['batch_id'] in batches and batches[b['batch_id']]!=b:raise ValueError('Conflicting chat records')
    batches[b['batch_id']]=b
  base['batches']=list(batches.values())
 base['responses']=rs;validate(base)
 if Path(out).exists():raise ValueError('Output exists; choose a new filename')
 write(out,base);print('Merged',len(rs),'attempts')

def main():
 ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='command',required=True)
 p=sp.add_parser('prepare-review');p.add_argument('backup');p.add_argument('out');p.add_argument('--phase',choices=['pilot','main'],default='main');p.add_argument('--sample-per-stratum',type=int,default=20)
 a=sp.add_parser('agreement');a.add_argument('reviewer1');a.add_argument('reviewer2');a.add_argument('key');a.add_argument('out')
 a=sp.add_parser('summarize');a.add_argument('backup');a.add_argument('labels');a.add_argument('out');a.add_argument('--allow-partial',action='store_true')
 a=sp.add_parser('merge');a.add_argument('out');a.add_argument('backups',nargs='+')
 args=ap.parse_args()
 if args.command=='prepare-review':
  if args.sample_per_stratum<1:ap.error('Sample must be positive')
  prepare(read(args.backup),Path(args.out),args.phase,args.sample_per_stratum)
 elif args.command=='agreement':agreement(read(args.reviewer1),read(args.reviewer2),read(args.key),Path(args.out))
 elif args.command=='summarize':summarize(read(args.backup),read(args.labels),Path(args.out),args.allow_partial)
 else:merge(args.backups,args.out)
if __name__=='__main__':main()
