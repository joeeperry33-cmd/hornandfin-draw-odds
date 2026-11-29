"""Build data/ok.json from ODWC's printed 2025-26 controlled hunt odds (Outdoor Oklahoma Jan/Feb 2026)."""
import json
hunts=[]
for line in open('scripts/draw/src/ok_odds_2025.tsv'):
    sp,i,name,p,a=line.rstrip('\n').split('\t');p=int(p);a=int(a)
    hunts.append({'id':i,'sp':sp,'name':name,'q':{'res':None,'nr':None,'all':p},'res':None,'nr':None,
      'all':[[None,a,min(p,a)]],'note':f'2025-26: {a:,} applications (all choices) for {p} permits'+(f', about 1 in {a/p:.0f}' if a>p else ', fewer applicants than permits')})
d={'state':'OK','year':2025,'draw':'2025-26 Oklahoma controlled hunts drawing (ODWC)','system':'preference_plus_random',
 'choice_basis':'Applications count every choice listed (1st-3rd for elk, 1st-2nd for pronghorn, 1st-5th for deer), so real first-choice odds are somewhat better. Residents and nonresidents draw together.',
 'split':False,'sources':[{'label':'ODWC: 2025-26 controlled hunt odds (Outdoor Oklahoma, Jan/Feb 2026)','url':'https://wildlifedepartment.com/Magazine/2026/2026JanFeb.pdf'},
  {'label':'ODWC Controlled Hunts','url':'https://www.wildlifedepartment.com/controlledhunts'}],
 'notes':['Controlled hunts are on WMAs, refuges and Army/Corps land. Unsuccessful applicants earn a preference point per category.','2025-26 totals: 139,757 applications for 5,106 permits (all categories). Elk 37,906 applicants for 306 permits; pronghorn 13,501 for 40.']}
d['hunts']=hunts
json.dump(d,open('data/ok.json','w'),indent=1)
print(len(hunts),{s:sum(h['sp']==s for h in hunts) for s in ('elk','antelope','deer')})
