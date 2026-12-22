import re,glob,os,sys
R=(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/november_dawn')+'/'
rd=lambda p:re.sub(r'#.*','',open(p,encoding='utf-8-sig').read())
al=lambda d:''.join(rd(x) for x in sorted(glob.glob(R+d+'/nd_*.txt')))
f=al('common/national_focus'); loc=set(re.findall(r'^ ([\w.]+):',''.join(open(x,encoding='utf-8-sig').read() for x in glob.glob(R+'localisation/russian/**/*.yml',recursive=True)),re.M))
ids=re.findall(r'^\t\tid = (\w+)',f,re.M); refs=set(re.findall(r'\bfocus = (\w+)',f))
allt=''.join(rd(x) for x in glob.glob(R+'**/*.txt',recursive=True))
refs|=set(re.findall(r'has_completed_focus = (\w+)',allt))|set(re.findall(r'^\t\t(ND_\w+)$',al('common/ai_strategy_plans'),re.M))|set(re.findall(r'relative_position_id = (\w+)',f))
ideas=set(re.findall(r'^\t\t(ND_\w+) = \{',al('common/ideas'),re.M))
ui=set(re.findall(r'(?:idea|add_ideas|remove_ideas|has_idea|add_idea|remove_idea) = (ND_\w+)',allt))
ev=set(re.findall(r'^\tid = ([\w.]+)',''.join(rd(x) for x in glob.glob(R+'events/*.txt')),re.M)); ue=set(re.findall(r'(?:country|news)_event = \{ id = ([\w.]+)',allt))|set(re.findall(r'country_event = (nd_[\w.]+)',allt))
eff=set(re.findall(r'^(nd_\w+) = \{',''.join(rd(x) for x in glob.glob(R+'common/scripted_effects/*.txt')),re.M)); ue2=set(re.findall(r'\b(nd_\w+) = yes',allt))
om=set(re.findall(r'^\t(nd_\w+) = \{',al('common/opinion_modifiers'),re.M)); uo=set(re.findall(r'modifier = (nd_\w+)',allt))
ui|=set(re.findall(r'\bND_\w+',' '.join(re.findall(r'add_ideas = \{([^}]*)',allt))))
tt=set(re.findall(r'(?:custom_effect_tooltip|tooltip) = (nd_\w+|ND_\w+)',allt)); ch=set(re.findall(r'(?:recruit|promote)_character = (ND_\w+)',allt)); cd=set(re.findall(r'^\t(ND_\w+) = \{',''.join(rd(x) for x in glob.glob(R+'common/characters/*.txt')),re.M))
print(len(ids),'focuses; tree ids',re.findall(r'^\tid = (\w+)',f,re.M),'dups',len(ids)-len(set(ids)))
bad=0
for n,b in dict(focus=refs-set(ids),focusloc={x for i in ids for x in(i,i+'_desc')}-loc,ideas=ui-ideas,idealoc=ideas-loc,events=ue-ev,unfired=ev-ue,effects=ue2-eff,opinion=uo-om,tooltips=tt-loc,chars=ch-cd,cosmetic=set(re.findall(r'set_cosmetic_tag = (\w+)',allt))-loc,templates=set(re.findall(r'division_template = ..([^"\\]+)\\"',allt))-set(re.findall(r'name = "([^"]+)"',allt))).items():
    print(n,sorted(b)); bad+=bool(b) and n!='unfired'
trees=set(re.findall(r'load_focus_tree = (nd_\w+)',allt))^set(re.findall(r'^\tid = (nd_\w+_focus_tree)',f,re.M)); print('trees not loaded or missing',sorted(trees)); sys.exit(bool(bad or trees))
