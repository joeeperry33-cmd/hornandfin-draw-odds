"""Build data/ok.json from ODWC's printed 2024-25 controlled hunt odds (Outdoor Oklahoma Jan/Feb 2025)."""
import json
hunts=[]
for line in open('scripts/draw/src/ok_odds_2024.tsv'):
    sp,i,name,p,a=line.rstrip('\n').split('\t');p=int(p);a=int(a)
    hunts.append({'id':i,'sp':sp,'name':name,'q':{'res':None,'nr':None,'all':p},'res':None,'nr':None,
      'all':[[None,a,min(p,a)]],'note':f'2024-25: {a:,} applications (all choices) for {p} permits'+(f', about 1 in {a/p:.0f}' if a>p else ', fewer applicants than permits')})
d={'state':'OK','year':2024,'draw':'2024-25 Oklahoma controlled hunts drawing (ODWC)','system':'preference_plus_random',
 'choice_basis':'Applications count every choice listed (1st-3rd for elk, 1st-2nd for pronghorn, 1st-5th for deer), so real first-choice odds are somewhat better. Residents and nonresidents draw together.',
 'split':False,'sources':[{'label':'ODWC: 2024-25 controlled hunt odds (Outdoor Oklahoma, Jan/Feb 2025)','url':'https://www.wildlifedepartment.com/sites/default/files/2025-01/2025%20control%20hunt%20odds.pdf'},
  {'label':'ODWC Controlled Hunts','url':'https://www.wildlifedepartment.com/controlledhunts'}],
 'notes':['Controlled hunts are on WMAs, refuges and Army/Corps land. Unsuccessful applicants earn a preference point per category.','2024-25 totals: 130,364 applications for 5,116 permits (all categories).']}
d['hunts']=hunts
json.dump(d,open('data/ok.json','w'),indent=1)
print(len(hunts),{s:sum(h['sp']==s for h in hunts) for s in ('elk','antelope','deer')})
