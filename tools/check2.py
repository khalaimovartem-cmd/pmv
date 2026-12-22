import re,os,sys
from spec import F
R=(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/november_dawn')+'/'
rd=lambda p:open(R+p,encoding='utf-8-sig').read()
fo=rd('common/national_focus/nd_rus_focus.txt');ideas=set(re.findall(r'^\t\t(\w+) = \{',rd('common/ideas/nd_rus_ideas.txt'),re.M))
eff=rd('common/scripted_effects/nd_rus_effects.txt');ev=rd('events/nd_rus_events.txt');dec=rd('common/decisions/nd_rus_decisions.txt')
al=fo+eff+ev+dec;loc=set(re.findall(r'^ ([\w.]+):',rd('localisation/russian/nd_rus_focus_l_russian.yml')+rd('localisation/russian/nd_1914_l_russian.yml'),re.M));e=[]
fid=re.findall(r'\n\t\tid = (ND_RUS_\w+)',fo)
if sorted(fid)!=sorted('ND_RUS_'+k for k in F): e.append('ids')
u=set(re.findall(r'(?:idea|has_idea|add_ideas|remove_ideas|remove_idea|add_idea) = (ND_\w+)',al))|set(re.findall(r'ND_RUS_\w+',re.search(r'add_ideas = \{([^}]*)',eff)[1]))
print('ideas undefined',u-ideas,'unused',ideas-u)
print('focus refs bad',{x for x in re.findall(r'(?:focus|has_completed_focus) = (ND_\w+)',al)}-set(fid))
ids=set(re.findall(r'\tid = (nd_rus\.\d+)',ev));print('events',ids^set(re.findall(r'country_event = \{ id = (nd_rus\.\d+)',al)))
need=set(fid)|{x+'_desc' for x in fid}|ideas|{i+'_desc' for i in ideas}|set(re.findall(r'(?:title|desc|name) = (nd_rus\.\S+)',ev))|set(re.findall(r'custom_effect_tooltip = (\w+)',al))|set(re.findall(r'name = (ND_RUS_\w+_bonus)',fo))|set(re.findall(r'(nd_rus_opinion_\w+)',al))
print('no loc',need-loc)
fl=set(re.findall(r'(?:has_country_flag|flag) = (nd_rus_\w+)',al));st=set(re.findall(r'set_country_flag = (nd_rus_\w+)',al));print('flags checked never set',fl-st)
