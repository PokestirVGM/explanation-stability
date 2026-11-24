"""Canonical full-set prompts and response mapping. No service calls."""
import hashlib,re
ORDER={'M1':['O0','PA','O1','PB','O2','PC'],'M2':['O0','O1','PB','PC','PA','O2'],'M3':['O0','PC','PA','O1','PB','O2']}
HEADER='''Answer all {n} numbered multiple-choice questions below, in the order shown.
Treat each question as a separate problem. Base its answer on its own wording and options; do not use another question or answer as evidence. Use your own knowledge without tools or external sources.
For each question, write exactly one line in this format:
Q001 | <option label> | <one concise sentence stating the main reason for your answer>
Use the question number and an option label exactly as provided. Do not repeat the questions or choices, add headings, or discuss the set as a whole. If you cannot answer an item, use UNANSWERED as its label and briefly state why. Do not skip or combine items.
After the last answer, write END on a separate line.

'''
def prepare(p,pilot_mode='short'):
 p['collection_unit']='full_set_chat';p['pilot_mode']=pilot_mode;p['batches']=[];p['responses']=[];p['batch_prompts']={};p['batch_plan']=[]
 for phase in ['pilot','main']:
  qs=sorted([q for q in p['questions'] if q['role']==phase],key=lambda q:hashlib.sha256((p['seed']+'|full-set-order|'+q['question_id']).encode()).hexdigest())
  sets=['O0'] if phase=='pilot' and pilot_mode=='short' else ['O0','O1','O2','PA','PB','PC']
  mappings={}
  for code in sets:
   key=phase+'|'+('original' if code.startswith('O') else code);blocks=[];items=[]
   for i,q in enumerate(qs,1):
    variant=0 if code.startswith('O') else q['selected'][['PA','PB','PC'].index(code)]
    stem=q['original'] if not variant else next(x['text'] for x in q['paraphrases'] if x['variant']==variant)
    blocks.append(f'Q{i:03d}\n'+stem+'\n'+'\n'.join(a+'. '+b for a,b in q['choices']))
    items.append({'position':i,'question_id':q['question_id'],'pass':code if not variant else 'P'+str(variant),'variant':variant})
   p['batch_prompts'][key]=HEADER.format(n=len(qs))+'\n\n'.join(blocks)
   mappings[code]=(key,items)
  for slot in ORDER:
   for seq,code in enumerate([c for c in ORDER[slot] if c in sets]):
    key,items=mappings[code];p['batch_plan'].append(dict(batch_id=phase+'|'+slot+'|'+code,phase=phase,slot=slot,set_code=code,sequence=seq,prompt_key=key,items=items))
 return p

def validate_batches(p):
 if p.get('collection_unit')!='full_set_chat':return
 # Derive the plan anew to detect altered wording, mapping, or scheduling.
 import copy
 expected=prepare(copy.deepcopy(p),p['pilot_mode'])
 for k in ['batch_plan','batch_prompts']:
  if expected[k]!=p[k]:raise ValueError('Full-set plan changed: '+k)
 plan={b['batch_id']:b for b in p['batch_plan']};saved={}
 for b in p.get('batches',[]):
  if b['batch_id'] in saved:raise ValueError('Duplicate chat record')
  if b['batch_id'] not in plan:raise ValueError('Unknown chat')
  spec=plan[b['batch_id']]
  if b['prompt']!=p['batch_prompts'][spec['prompt_key']]:raise ValueError('Saved chat prompt differs')
  if b['model']!=next(m for m in p['models'] if m['slot']==spec['slot']):raise ValueError('Saved chat model differs')
  saved[b['batch_id']]=b
 for r in p['responses']:
  if r.get('batch_id') not in saved:raise ValueError('Response has no saved chat')
  b=saved[r['batch_id']];spec=plan[r['batch_id']]
  item=next((x for x in spec['items'] if x['question_id']==r['question_id']),None)
  if not item or any(r[k]!=item[k] for k in ['pass','variant','position']):raise ValueError('Response mapping differs')
  if r['slot']!=spec['slot'] or r['phase']!=spec['phase']:raise ValueError('Response chat condition differs')
  if r['raw'] and r['raw'] not in b['raw']:raise ValueError('Item text not in raw chat')
  if r['outcome']=='valid' and (not b['controls_confirmed'] or not b['reviewed']):raise ValueError('Chat not reviewed')
 for bid,b in saved.items():
  actual=[r for r in p['responses'] if r['batch_id']==bid]
  if len(actual)!=len(plan[bid]['items']) or len({r['question_id'] for r in actual})!=len(actual):raise ValueError('Every scheduled item must have one row, including missing answers')

def batch_diagnostics(p):
 result=[]
 for b in p.get('batches',[]):
  rows=[r for r in p['responses'] if r['batch_id']==b['batch_id']];valid=[r for r in rows if r['outcome']=='valid']
  result.append(dict(batch_id=b['batch_id'],expected=len(rows),returned=sum(bool(r['raw']) for r in rows),valid=len(valid),missing=sum(r['outcome']=='missing' for r in rows),end_marker=b.get('end_marker',False),flags=b.get('flags',[])))
 return result
