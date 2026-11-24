"""Optional local NLI and embedding scoring. Downloads pinned models on first use.
Run only after pilot rules are accepted. Scores are proposals, not human validation.
"""
import argparse, importlib.metadata, json
from pathlib import Path
from experiment import read, write, digest
NLI='cross-encoder/nli-deberta-v3-base'
NLI_REV='6c749ce3425cd33b46d187e45b92bbf96ee12ec7'
EMBED='sentence-transformers/all-MiniLM-L6-v2'
EMBED_REV='1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
def proposed_label(a,b,threshold=.8):
 x=max(range(3),key=lambda i:a[i]);y=max(range(3),key=lambda i:b[i])
 label='contradictory' if 0 in (x,y) else 'equivalent' if x==y==1 else 'compatible_but_different'
 uncertain=min(max(a),max(b))<threshold or ({x,y}=={0,1})
 return label,uncertain

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('pairs');ap.add_argument('out');ap.add_argument('--threshold',type=float,default=.8);args=ap.parse_args()
 if not 0<args.threshold<1:ap.error('threshold must be between 0 and 1')
 out=Path(args.out)
 if out.exists():raise ValueError('Output already exists')
 import torch
 from transformers import AutoTokenizer,AutoModelForSequenceClassification
 from sentence_transformers import SentenceTransformer
 ps=[r for r in read(args.pairs) if r['status']=='qualifying']
 tok=AutoTokenizer.from_pretrained(NLI,revision=NLI_REV)
 model=AutoModelForSequenceClassification.from_pretrained(NLI,revision=NLI_REV);model.eval()
 emb=SentenceTransformer(EMBED,revision=EMBED_REV,device='cpu')
 result=[]
 for index,r in enumerate(ps,1):
  aa=[r['a'],r['b']];bb=[r['b'],r['a']]
  lengths=[len(tok(a,b)['input_ids']) for a,b in zip(aa,bb)]
  features=tok(aa,bb,padding=True,truncation=True,max_length=512,return_tensors='pt')
  with torch.no_grad(): probs=model(**features).logits.softmax(dim=-1).tolist()
  if len(probs[0])!=3:raise ValueError('Unexpected NLI output schema')
  label,uncertain=proposed_label(*probs,args.threshold)
  embedding_truncated=any(len(emb.tokenizer(t)['input_ids'])>emb.max_seq_length for t in aa)
  vec=emb.encode(aa,normalize_embeddings=True)
  result.append(dict(pair_id=r['pair_id'],label=label,uncertain=uncertain or max(lengths)>512,source='automated_nli',nli_a_to_b=dict(zip(['contradiction','entailment','neutral'],probs[0])),nli_b_to_a=dict(zip(['contradiction','entailment','neutral'],probs[1])),cosine_similarity=float(vec[0]@vec[1]) if not embedding_truncated else None,nli_truncated=max(lengths)>512,embedding_truncated=embedding_truncated,notes=''))
  if index%100==0:print(f'Scored {index}/{len(ps)} pairs.',flush=True)
 write(out,result)
 write(str(out)+'.receipt.json',{'pairs_sha256':digest(read(args.pairs)),'nli':NLI,'nli_revision':NLI_REV,'embedding':EMBED,'embedding_revision':EMBED_REV,'threshold':args.threshold,'label_order':['contradiction','entailment','neutral'],'versions':{p:importlib.metadata.version(p) for p in ['torch','transformers','sentence-transformers']}})
 print('Saved',len(result),'proposed labels;',sum(r['uncertain'] for r in result),'require review. Validate separately using the blinded sample.')
if __name__=='__main__':main()
