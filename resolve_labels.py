"""Create uncertainty packets, convert reviewer exports, and finalize labels without losing automated predictions."""
import argparse, collections, json
from pathlib import Path
from experiment import read,write,digest,LABELS

def uncertainty(pairs,labels,out):
 out=Path(out);out.mkdir(exist_ok=False,parents=True);lookup={r['pair_id']:r for r in pairs};items=[];key=[]
 for lab in labels:
  if not lab.get('uncertain'):continue
  r=lookup[lab['pair_id']];rid='U'+str(len(items)+1).zfill(4)
  items.append(dict(review_id=rid,question=r['question'],answer=r['answer_text'],a=r['a'],b=r['b'],label='',notes=''))
  key.append(dict(review_id=rid,pair_id=r['pair_id']))
 template=(Path(__file__).parent/'review-template.html').read_text()
 packet={'packet_id':digest(items)[:20],'reviewer':'','items':items}
 (out/'Uncertainty review.html').write_text(template.replace('/*REVIEW_DATA*/',json.dumps(packet).replace('<','\\u003c')).replace('/*REVIEWER*/','1'))
 write(out/'key-KEEP-PRIVATE.json',key)

def from_review(review,key,out):
 ix={r['review_id']:r for r in review['items']}
 if set(ix)!={r['review_id'] for r in key}:raise ValueError('Packet/key mismatch')
 result=[]
 for k in key:
  r=ix[k['review_id']]
  if r['label'] not in LABELS or r.get('uncertain',False):raise ValueError('Finish and resolve all reviewer labels')
  kind=review.get('reviewer_type','unspecified')
  source='human_uncertainty_review' if kind=='human' else 'ai_uncertainty_review' if kind=='ai' else 'reviewer_uncertainty_review'
  result.append(dict(pair_id=k['pair_id'],label=r['label'],source=source,notes=r['notes'],uncertain=False))
 write(out,result)

def finalize(auto,human,out):
 ix={r['pair_id']:dict(r,automated_label=r['label']) for r in auto}
 if len(ix)!=len(auto):raise ValueError('Duplicate automated pair IDs')
 seen=set()
 for r in human:
  if r['pair_id'] in seen:raise ValueError('Resolve overlapping human judgments before finalization')
  seen.add(r['pair_id'])
  if r['pair_id'] not in ix or r['label'] not in LABELS or r.get('source','').startswith('needs_') or r.get('uncertain',False):raise ValueError('Unknown pair or unresolved reviewer label')
  ix[r['pair_id']].update(label=r['label'],uncertain=False,source=r['source'],notes=r.get('notes',''))
 if any(r.get('uncertain') for r in ix.values()):raise ValueError('Uncertain automated pairs remain unresolved')
 write(out,list(ix.values()))

def main():
 ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='command',required=True)
 a=sp.add_parser('uncertainty');a.add_argument('pairs');a.add_argument('labels');a.add_argument('out')
 a=sp.add_parser('from-review');a.add_argument('review');a.add_argument('key');a.add_argument('out')
 a=sp.add_parser('finalize');a.add_argument('auto');a.add_argument('human',help='Combined, deduplicated adjudication and uncertainty labels');a.add_argument('out')
 args=ap.parse_args()
 if Path(args.out).exists():raise ValueError('Output exists; choose a new name')
 if args.command=='uncertainty':uncertainty(read(args.pairs),read(args.labels),args.out)
 elif args.command=='from-review':from_review(read(args.review),read(args.key),args.out)
 else:finalize(read(args.auto),read(args.human),args.out)
if __name__=='__main__':main()
