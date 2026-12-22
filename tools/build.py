import os, math, shutil
from PIL import Image, ImageDraw
from build_map import build, CAPITALS
# output goes to build/, the working copy in november_dawn/ is not touched; run gen.py first
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=ROOT+'/build/out'; shutil.rmtree(OUT,ignore_errors=True); M=OUT+'/november_dawn'
def w(p,t,bom=False,base=M):
    p=os.path.join(base,p); os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,'w',encoding='utf-8-sig' if bom else 'utf-8',newline='\n').write(t.strip('\n')+'\n')

desc='''version="0.4.0"
tags={
	"Historical"
	"Map"
}
name="November Dawn"
supported_version="1.20.*"
replace_path="common/bookmarks"
replace_path="common/on_actions"
replace_path="common/decisions"
replace_path="history/states"
replace_path="history/countries"
replace_path="history/units"
replace_path="map/strategicregions"
replace_path="map/supplyareas"
replace_path="common/ai_strategy"
replace_path="common/ai_strategy_plans"
'''
w('descriptor.mod',desc)
w('november_dawn.mod',desc+'path="mod/november_dawn"\n',base=OUT)

w('common/defines/nd_defines.lua','''
-- November Dawn: allow start dates before 1936.
-- A future bookmark EARLIER than START_DATE needs this value moved back.
NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = 0.55
NDefines.NGame.HANDS_OFF_START_TAG = "SWE"
NDefines.NGame.START_DATE = "1914.8.1.12"
NDefines.NGame.END_DATE = "1922.1.1.1"
NDefines.NDiplomacy.TENSION_TIME_SCALE_START_DATE = "1914.8.1.12"
''')

w('common/bookmarks/nd_1914_august.txt','''
# One file per scenario. To add a date: copy this file, change the date and the keys.
bookmarks = {
	bookmark = {
		name = ND_BOOKMARK_1914_NAME
		desc = ND_BOOKMARK_1914_DESC
		date = 1914.8.6.12
		picture = GFX_select_date_1936 # vanilla picture, placeholder
		default_country = SOV
		default = yes

		SOV = { history = ND_1914_SOV_DESC ideology = neutrality }
		GER = { history = ND_1914_GER_DESC ideology = neutrality }
		AUS = { history = ND_1914_AUS_DESC ideology = neutrality }
		TUR = { history = ND_1914_TUR_DESC ideology = neutrality }
		ROM = { history = ND_1914_ROM_DESC ideology = neutrality }

		"---" = { history = ND_1914_OTHER_DESC }

		effect = { randomize_weather = 19140806 }
	}
}
''')

w('common/on_actions/nd_on_actions.txt','''
# Picks the setup by start date. Every new scenario gets its own branch here.
on_actions = {
	on_startup = {
		effect = {
			if = {
				limit = { has_start_date < 1914.12.31 }
				SOV = { nd_setup_1914 = yes }
			}
		}
	}
}
''')

# ---- Ownership and cores are defined in the 1914 state histories.
t='''# November Dawn, 6 August 1914
nd_setup_1914 = {
	if = {
		limit = { NOT = { has_global_flag = nd_scenario_1914 } }
		set_global_flag = nd_scenario_1914
		SER = { nd_minor_army_setup = yes }
		MNT = { nd_minor_army_setup = yes }
		nd_1914_focus_trees = yes
		nd_1914_factions = yes
		nd_1914_wars = yes
		nd_1914_units = yes
		SOV = { nd_rus_setup = yes }
	}
}

nd_minor_army_setup = {
	set_politics = { ruling_party = neutrality last_election = "1912.4.14" election_frequency = 48 elections_allowed = no }
	set_popularities = { democratic = 30 fascism = 0 communism = 0 neutrality = 70 }
	set_stability = 0.6
	set_war_support = 0.9
	set_technology = {
		infantry_weapons = 1
		tech_support = 1
		tech_engineers = 1
		gw_artillery = 1
		basic_train = 1
	}
	add_equipment_to_stockpile = { type = infantry_equipment_0 amount = 3000 }
	division_template = {
		name = "Pesadijska Divizija"
		regiments = {
			infantry = { x = 0 y = 0 }
			infantry = { x = 0 y = 1 }
			infantry = { x = 0 y = 2 }
			infantry = { x = 1 y = 0 }
			infantry = { x = 1 y = 1 }
			infantry = { x = 1 y = 2 }
			infantry = { x = 2 y = 0 }
			infantry = { x = 2 y = 1 }
			infantry = { x = 2 y = 2 }
			infantry = { x = 3 y = 0 }
			infantry = { x = 3 y = 1 }
			infantry = { x = 3 y = 2 }
			artillery_brigade = { x = 4 y = 0 }
		}
		support = {
			artillery = { x = 0 y = 0 }
		}
	}
}

# Vanilla national trees are replaced: SOV has its own tree, the others get the generic one.
# When a custom tree is ready, change the id for its country here.
nd_1914_focus_trees = {
'''+''.join(f'\t{c} = {{ load_focus_tree = {"nd_rus_focus_tree" if c=="SOV" else "generic_focus"} }}\n' for c in('SOV','GER','AUS','TUR','ROM'))+'''}

nd_1914_factions = {
	SOV = {
		create_faction_from_template = faction_template_nd_entente
'''+''.join(f'\t\tadd_to_faction = {c}\n' for c in('SER','MNT'))+'''	}
	GER = {
		create_faction_from_template = faction_template_nd_central_powers
		add_to_faction = AUS
	}
	# Ottoman Empire (joins in autumn 1914) and Romania (1916) start neutral.
}

nd_1914_wars = {
'''
for a,b in [('AUS','SER'),('GER','SOV'),('AUS','SOV'),('AUS','MNT')]:
    t+=f'''	if = {{
		limit = {{ {a} = {{ NOT = {{ has_war_with = {b} }} }} }}
		{a} = {{ declare_war_on = {{ target = {b} type = annex_everything }} }}
	}}
'''
t+='}\n'
w('common/scripted_effects/nd_1914_effects.txt',t)

# ---- units: eastern front from the order-of-battle table, other fronts estimated, all 1:1
import csv, datetime, collections
START=datetime.date(1914,8,6)
rows=[r for r in csv.DictReader(open(ROOT+'/data/nd_1914_oob_by_state.csv',encoding='utf-8-sig'))]
TPL={ # tag: name -> (infantry columns, cavalry columns, artillery battalions, support)
'SOV':{'Pekhotnaya Diviziya':([4]*4,[],2,['engineer']),'Strelkovaya Brigada':([4,4],[],1,[]),'Kavaleriyskaya Diviziya':([],[2,2],0,['artillery']),'Kavaleriyskaya Brigada':([],[2],0,[])},
'GER':{'Infanterie-Division':([3]*4,[],3,['engineer']),'Reserve-Division':([3]*4,[],1,['artillery','engineer']),'Landwehr-Division':([3]*4,[],0,['artillery']),'Landwehr-Brigade':([3,3],[],0,[]),'Kavallerie-Division':([],[2,2],0,['artillery'])},
'AUS':{'Infanterietruppendivision':([4,4,3,3],[],2,['engineer']),'Landwehr-Honved-Division':([3]*4,[],1,['artillery']),'Kavallerietruppendivision':([],[2,2],0,['artillery']),'Landsturm-Brigade':([3,3],[],0,[])},
'TUR':{'Piyade Firkasi':([3]*3,[],1,['engineer']),'Suvari Firkasi':([],[2,2],0,[])},
'ROM':{'Divizie de Infanterie':([3]*4,[],2,['engineer']),'Divizie de Cavalerie':([],[2,2],0,['artillery'])}}
def tpl(name,spec):
    inf,cav,art,sup=spec
    cells=[('infantry',x,y) for x,n in enumerate(inf) for y in range(n)]+[('cavalry',x,y) for x,n in enumerate(cav) for y in range(n)]
    cells+=[('artillery_brigade',len(inf),y) for y in range(art)]
    r=''.join(f'\t\t{u} = {{ x = {x} y = {y} }}\n' for u,x,y in cells); q=''.join(f'\t\t{u} = {{ x = 0 y = {y} }}\n' for y,u in enumerate(sup))
    return f'division_template = {{\n\tname = "{name}"\n\tregiments = {{\n{r}\t}}\n'+(f'\tsupport = {{\n{q}\t}}\n' if sup else '')+'}\n'
# Map the original mobilisation districts to the new city IDs. The two
# Caucasus divisions arrive directly at their table destination, Lublin.
districts = {
    45:175, 88:151, 89:162, 91:158, 764:176,
    5:5, 67:139, 86:130, 188:115, 763:118, 807:128,
    10:10, 11:11, 90:80, 92:82, 93:87, 94:68, 95:56, 97:69, 98:73,
    111:22, 195:18, 199:93, 814:55, 78:112, 189:50, 192:108, 231:82, 808:12,
}
EST=[
('AUS',192,'Infanterietruppendivision',.15,8),('AUS',192,'Landwehr-Honved-Division',.15,2),('AUS',175,'Infanterietruppendivision',.15,2),
('ROM',3,'Divizie de Infanterie',.1,5),('ROM',3,'Divizie de Cavalerie',.1,1),('ROM',210,'Divizie de Infanterie',.1,5),('ROM',210,'Divizie de Cavalerie',.1,1),('ROM',214,'Divizie de Infanterie',.1,3),('ROM',206,'Divizie de Infanterie',.1,2),
('SER',4,'Pesadijska Divizija',.4,6),('SER',197,'Pesadijska Divizija',.4,3),('SER',200,'Pesadijska Divizija',.4,2),('MNT',6,'Pesadijska Divizija',.3,3)]
def cu(ind,tag,name,xp,n): return f'{ind}create_unit = {{ division = "division_template = \\"{name}\\" start_experience_factor = {xp} start_equipment_factor = 1" owner = {tag} count = {n} }}\n'
def block(items,ind='\t'):
    by=collections.OrderedDict()
    for tag,st,name,xp,n in items: by.setdefault((tag,st),[]).append((name,xp,n))
    return ''.join(f'{ind}{st} = {{\n'+''.join(cu(ind+'\t',tag,*u) for u in us)+f'{ind}}}\n' for (tag,st),us in by.items())
w1=[(r['tag'],districts[int(r['state_id'])],r['template'],float(r['start_experience']),int(r['count'])) for r in rows if r['wave']=='1' and r['state_id']!='909']
w2=collections.OrderedDict()
for r in sorted((r for r in rows if r['wave']=='2'),key=lambda r:r['arrival']):
    assert r['tag']=='SOV'
    w2.setdefault((datetime.date.fromisoformat(r['arrival'])-START).days,[]).append(('SOV',districts[int(r['state_id'])],r['template'],float(r['start_experience']),int(r['count'])))
for tag,_,name,_,_ in w1+EST+sum(w2.values(),[]):
    assert tag in('SER','MNT') or name in TPL[tag],name
t="""# Scale 1:1, one historical division = one division in game.
# EAST: generated from order-of-battle/nd_1914_oob_by_state.csv (wave 1).
# Units are created by state, so no province ids are needed.

nd_1914_units = {
	nd_1914_units_east = yes
	nd_1914_units_other_fronts = yes
	nd_1914_schedule = yes
}

nd_1914_units_east = {
"""+block(w1)+"""}

# ESTIMATES by the author of the skeleton: Serbia, Montenegro, Romania and Austrian Balkan forces.
nd_1914_units_other_fronts = {
"""+block(EST)+"""}

# Dated events: Russian second wave, then the entry of the neutrals.
nd_1914_schedule = {
	SOV = {
"""+''.join(f'\t\tcountry_event = {{ id = nd_1914.{10+i} days = {d} }} # {START+datetime.timedelta(d)}\n' for i,d in enumerate(w2))+f"""	}}
	GER = {{ country_event = {{ id = nd_1914.3 days = 16 }} }} # Schleswig Landwehr
	TUR = {{ country_event = {{ id = nd_1914.1 days = {(datetime.date(1914,10,29)-START).days} }} }} # 29 October 1914
	ROM = {{ country_event = {{ id = nd_1914.2 days = {(datetime.date(1916,8,27)-START).days} }} }} # 27 August 1916
}}

"""
for i,(d,items) in enumerate(w2.items()):
    t+=f'# Reserve arriving {START+datetime.timedelta(d)}; a lost state is replaced by the Russian capital\nnd_1914_reinforcements_{i+1} = {{\n'
    by=collections.OrderedDict()
    for tag,st,name,xp,n in items: by.setdefault(st,[]).append((name,xp,n))
    for st,us in by.items():
        b=''.join(cu('\t\t\t','SOV',*u) for u in us)
        t+=f'\tif = {{\n\t\tlimit = {{ {st} = {{ is_owned_by = SOV is_controlled_by = SOV }} }}\n\t\t{st} = {{\n{b}\t\t}}\n\t}}\n\telse = {{\n\t\tcapital_scope = {{\n{b}\t\t}}\n\t}}\n'
    t+='}\n\n'
w('common/scripted_effects/nd_1914_units.txt',t)
tot=collections.Counter()
for tag,_,name,_,n in w1+EST: tot[tag]+=n
print('start',dict(tot),'wave2',sum(x[4] for v in w2.values() for x in v),{d:sum(x[4] for x in v) for d,v in w2.items()})

def join(leader,enemy): return f"""		{leader} = {{ add_to_faction = ROOT }}
		if = {{
			limit = {{ NOT = {{ has_war_with = {enemy} }} }}
			declare_war_on = {{ target = {enemy} type = annex_everything }}
		}}
"""
def opt(k,ai,body,trig=''): return f"""
	option = {{
		name = {k}
{trig}		ai_chance = {{ base = {ai} }}
{body}	}}
"""
lead=lambda c,e:f"\t\ttrigger = {{\n\t\t\tis_in_faction = no\n\t\t\t{c} = {{ is_faction_leader = yes }}\n\t\t\tcountry_exists = {e}\n\t\t}}\n"
ev='# Dated events of the 1914 scenario. Dates are set in nd_1914_schedule.\nadd_namespace = nd_1914\n'
for i,k,opts in((1,'TUR',opt('nd_1914.1.a',90,join('GER','SOV'),lead('GER','SOV'))+opt('nd_1914.1.b',10,'\t\tadd_stability = 0.05\n')),
 (2,'ROM',opt('nd_1914.2.a',85,join('SOV','AUS'),lead('SOV','AUS'))+opt('nd_1914.2.b',10,'\t\tadd_stability = 0.05\n')+opt('nd_1914.2.c',5,join('GER','SOV'),lead('GER','SOV')))):
    ev+=f"""
country_event = {{
	id = nd_1914.{i}
	title = nd_1914.{i}.t
	desc = nd_1914.{i}.d
	is_triggered_only = yes
{opts}}}
"""
ev+=f"""
country_event = {{
	id = nd_1914.3
	hidden = yes
	is_triggered_only = yes
	immediate = {{
		if = {{
			limit = {{ 5 = {{ is_owned_by = GER is_controlled_by = GER }} }}
			5 = {{
{cu('                ','GER','Landwehr-Division',.1,1)}			}}
		}}
		else = {{
			capital_scope = {{
{cu('                ','GER','Landwehr-Division',.1,1)}			}}
		}}
	}}
}}
"""
for i in range(len(w2)): ev+=f"""
country_event = {{
	id = nd_1914.{10+i}
	hidden = yes
	is_triggered_only = yes
	immediate = {{ nd_1914_reinforcements_{i+1} = yes }}
}}
"""
w('events/nd_1914_events.txt',ev)

# ---- OOB: templates and production only
F={'SOV':(8,3),'GER':(10,4),'AUS':(5,2),'TUR':(2,1),'ROM':(2,1)}
for tag,(fi,fa) in F.items():
    prod=''.join(f"""	add_equipment_production = {{
		equipment = {{ type = {e} creator = "{tag}" }}
		requested_factories = {n}
		progress = 0.1
		efficiency = 50
	}}
""" for e,n in(('infantry_equipment_0',fi),('artillery_equipment_1',fa)))
    w(f'history/units/ND_{tag}_1914.txt','# Templates and production. Divisions are placed in common/scripted_effects/nd_1914_units.txt\n\n'
      +'\n'.join(tpl(n,sp) for n,sp in TPL[tag].items())+'\nunits = {\n}\n\ninstant_effect = {\n'+prod+'}\n')

# ---- countries
L={ # key: (ru name, tag, role, skill a d p l)
'SOV':[('ND_nicholas_ii','Николай II','lead'),('ND_grand_duke_nicholas','Великий князь Николай Николаевич','fm',3,(2,3,2,3)),('ND_ivanov','Николай Иванов','fm',3,(2,3,2,3)),('ND_brusilov','Алексей Брусилов','gen',5,(5,3,5,3)),('ND_rennenkampf','Павел фон Ренненкампф','gen',2,(3,1,2,1)),('ND_samsonov','Александр Самсонов','gen',2,(2,2,1,1))],
'GER':[('ND_wilhelm_ii','Вильгельм II','lead'),('ND_moltke','Гельмут фон Мольтке Младший','fm',3,(3,2,3,2)),('ND_hindenburg','Пауль фон Гинденбург','fm',4,(3,4,4,3)),('ND_ludendorff','Эрих Людендорф','gen',5,(5,3,5,4)),('ND_prittwitz','Максимилиан фон Притвиц','gen',2,(1,3,1,2)),('ND_mackensen','Август фон Макензен','gen',4,(4,3,4,3))],
'AUS':[('ND_franz_joseph','Франц Иосиф I','lead'),('ND_conrad','Франц Конрад фон Гётцендорф','fm',3,(4,1,4,1)),('ND_potiorek','Оскар Потиорек','gen',2,(2,1,2,1)),('ND_dankl','Виктор Данкль','gen',3,(3,2,3,2)),('ND_auffenberg','Мориц фон Ауффенберг','gen',3,(3,2,3,2))],
'TUR':[('ND_mehmed_v','Мехмед V','lead'),('ND_enver','Энвер-паша','fm',2,(3,1,2,1)),('ND_liman','Отто Лиман фон Сандерс','gen',4,(2,5,3,3))],
'ROM':[('ND_carol_i','Кароль I','lead'),('ND_averescu','Александру Авереску','gen',4,(3,4,3,3)),('ND_prezan','Константин Презан','gen',3,(2,4,3,2))]}
t='# Leaders and generals of the 1914 scenario. Portraits are placeholders.\ncharacters = {\n'
for tag,cs in L.items():
    for c in cs:
        k=c[0]; t+=f'\t{k} = {{\n\t\tname = {k}\n\t\tportraits = {{\n'
        if c[2]=='lead':
            t+='\t\t\tcivilian = { large = GFX_nd_portrait_placeholder }\n\t\t}\n\t\tcountry_leader = {\n\t\t\tideology = despotism\n\t\t\ttraits = { }\n\t\t\texpire = "1965.1.1.1"\n\t\t\tid = -1\n\t\t}\n'
        else:
            a,d,p,l=c[4]; r='field_marshal' if c[2]=='fm' else 'corps_commander'
            t+=f'\t\t\tarmy = {{ large = GFX_nd_portrait_placeholder small = GFX_nd_portrait_placeholder_small }}\n\t\t}}\n\t\t{r} = {{\n\t\t\ttraits = {{ }}\n\t\t\tskill = {c[3]}\n\t\t\tattack_skill = {a}\n\t\t\tdefense_skill = {d}\n\t\t\tplanning_skill = {p}\n\t\t\tlogistics_skill = {l}\n\t\t\tlegacy_id = -1\n\t\t}}\n'
        t+='\t}\n'
w('common/characters/nd_1914_characters.txt',t+'}\n')

C={ # file, capital, cosmetic, slots, stab, ws, pops(d,f,c,n), ideas, rifles, guns, election, name, def, adj
'SOV':('SOV - ND Russia',18,'ND_RUS_EMPIRE',3,.5,.7,(20,0,10,70),'extensive_conscription war_economy',25000,600,'1912.11.28','Российская империя','Российская империя','Российский'),
'GER':('GER - Germany',1,'ND_GER_EMPIRE',4,.8,.9,(30,0,15,55),'extensive_conscription war_economy',25000,900,'1912.1.12','Германская империя','Германская империя','Германский'),
'AUS':('AUS - Austria',2,'ND_AUS_HUNGARY',3,.45,.7,(20,0,10,70),'extensive_conscription war_economy',12000,350,'1911.6.13','Австро-Венгрия','Австро-Венгрия','Австро-венгерский'),
'TUR':('TUR - Turkey',16,'ND_OTTOMAN_EMPIRE',2,.4,.5,(15,0,0,85),'limited_conscription partial_economic_mobilisation',6000,150,'1914.4.1','Османская империя','Османская империя','Османский'),
'ROM':('ROM - Romania',3,'ND_ROM_KINGDOM',2,.6,.4,(40,0,2,58),'limited_conscription',5000,120,'1914.6.1','Королевство Румыния','Румыния','Румынский')}
for tag,(f,cap,cos,sl,st,ws,(d,fa,co,ne),ideas,ri,gu,el,*_) in C.items():
    leaders = [c[0] for c in L[tag]]
    if tag == 'SOV':
        leaders.extend(['ND_lvov','ND_kerensky','ND_kornilov','ND_lenin'])
    assert cap == CAPITALS[tag]
    assert d+fa+co+ne==100
    w(f'history/countries/{f}.txt',f'''
# November Dawn. Replaces the vanilla file with the same name.
# Undated part = 1914. For later scenarios add blocks such as 1916.6.1 = {{ ... }};
# a dated block runs only when the start date is later than its date.

capital = {cap}
oob = "ND_{tag}_1914"

set_research_slots = {sl}
set_stability = {st}
set_war_support = {ws}

set_technology = {{
	infantry_weapons = 1
	tech_support = 1
	tech_engineers = 1
	gw_artillery = 1
	basic_train = 1
}}

add_ideas = {{ {ideas} }}

add_equipment_to_stockpile = {{ type = infantry_equipment_0 amount = {ri} producer = {tag} }}
add_equipment_to_stockpile = {{ type = artillery_equipment_1 amount = {gu} producer = {tag} }}

'''+''.join(f'recruit_character = {leader}\n' for leader in leaders)+f'''
set_popularities = {{
	democratic = {d}
	fascism = {fa}
	communism = {co}
	neutrality = {ne}
}}
set_politics = {{
	ruling_party = neutrality
	last_election = "{el}"
	election_frequency = 48
	elections_allowed = no
}}

set_cosmetic_tag = {cos}
''')

for tag, capital in CAPITALS.items():
    if tag not in C:
        w(f'history/countries/{tag} - ND.txt',f"""
capital = {capital}
set_politics = {{ ruling_party = neutrality elections_allowed = no }}
set_popularities = {{ neutrality = 100 }}
set_stability = 0.6
set_war_support = 0.4
""")

# ---- factions
w('common/factions/templates/nd_faction_templates.txt',''.join(f'''faction_template_nd_{k} = {{
	name = ND_FACTION_{k.upper()}
	icon = GFX_faction_logo_nd_{k}
	color = {{ {col} }}
	manifest = nd_manifest_{k}
	goals = {{
	}}
	default_rules = {{
		call_to_war_rule_independent_only
		joining_rule_non_communist
		faction_peace_rule_conquest_focus
		change_leader_rule_manpower
	}}
}}

''' for k,col in(('entente','60 100 190'),('central_powers','110 110 110'))))
w('common/factions/goals/nd_faction_manifests.txt',''.join(f'''nd_manifest_{k} = {{
	name = ND_MANIFEST_{k.upper()}
	description = ND_MANIFEST_{k.upper()}_DESC
	is_manifest = yes
	ratio_progress = {{
		total_amount = 10
		completed_amount = 5
	}}
}}

''' for k in('entente','central_powers')))

w('interface/nd_sprites.gfx','spriteTypes = {\n'+''.join(f'\tspriteType = {{\n\t\tname = "{n}"\n\t\ttexturefile = "{p}"\n\t}}\n' for n,p in(
 ('GFX_nd_portrait_placeholder','gfx/leaders/ND/nd_placeholder.dds'),('GFX_nd_portrait_placeholder_small','gfx/leaders/ND/nd_placeholder_small.dds'),
 ('GFX_faction_logo_nd_entente','gfx/interface/faction_logos/nd_entente.dds'),('GFX_faction_logo_nd_central_powers','gfx/interface/faction_logos/nd_central_powers.dds')))+'}\n')

# ---- localisation
def loc(p,d): w(p,'l_russian:\n'+''.join(f' {k}: "{v}"\n' for k,v in d.items()),bom=True)
D={'ND_BOOKMARK_1914_NAME':'Август 1914','ND_BOOKMARK_1914_DESC':'Австро-Венгрия объявила войну России, и Европа окончательно раскололась на два лагеря. От Балтики до Карпат разворачиваются армии трёх империй.',
'ND_1914_SOV_DESC':'Мобилизация идёт быстрее, чем ожидал Берлин. Союзники просят наступать немедленно, но снарядов и дорог не хватает.',
'ND_1914_GER_DESC':'Главные силы брошены на запад. Восточную Пруссию прикрывает одна 8-я армия, пока Россия не развернулась полностью.',
'ND_1914_AUS_DESC':'Двуединая монархия воюет сразу с Сербией и Россией. Галиция открыта для удара, а армия говорит на десятке языков.',
'ND_1914_TUR_DESC':'Тайный союз с Германией уже подписан, но Порта пока нейтральна. Впереди выбор: Кавказ, проливы или мир.',
'ND_1914_ROM_DESC':'Король связан договором с Центральными державами, а общество смотрит на Трансильванию. Бухарест выжидает.',
'ND_1914_OTHER_DESC':'Другие страны на карте Восточного фронта. Сценарий охватывает территорию от Балтики до Чёрного моря.',
'ND_FACTION_ENTENTE':'Антанта','ND_FACTION_CENTRAL_POWERS':'Центральные державы',
'ND_MANIFEST_ENTENTE':'Сдержать Центральные державы','ND_MANIFEST_ENTENTE_DESC':'Союзники сражаются до общей победы и не заключают сепаратного мира.',
'ND_MANIFEST_CENTRAL_POWERS':'Прорвать окружение','ND_MANIFEST_CENTRAL_POWERS_DESC':'Разбить противников по очереди, прежде чем скажется их перевес.',
'nd_1914.1.t':'Порта перед выбором','nd_1914.1.d':'Флот под османским флагом готов выйти в Чёрное море. Берлин напоминает о тайном союзе, а казна и армия истощены Балканскими войнами.','nd_1914.1.a':'Выступить на стороне Германии','nd_1914.1.b':'Сохранить нейтралитет',
'nd_1914.2.t':'Час Румынии','nd_1914.2.d':'Союзники обещают Трансильванию, если Бухарест выступит сейчас. Центральные державы предлагают Бессарабию.','nd_1914.2.a':'За Трансильванию, с Антантой','nd_1914.2.b':'Сохранить нейтралитет','nd_1914.2.c':'Вернуть Бессарабию с Центральными державами',
}
R={'SWE_neutrality':'Швеция', 'DEN_neutrality':'Дания', 'ITA_neutrality':'Италия',
   'MNT_neutrality':'Черногория', 'SER_neutrality':'Сербия', 'BUL_neutrality':'Болгария',
   'ALB_neutrality':'Албания', 'NOR_neutrality':'Норвегия'}
for tag,v in C.items():
    cos=v[2]; n,df,ad=v[-3:]
    for k in (cos,): D[k]=n; D[k+'_DEF']=df; D[k+'_ADJ']=ad
    k=tag+'_neutrality'; R[k]=n; R[k+'_DEF']=df; R[k+'_ADJ']=ad
for cs in L.values():
    for c in cs: D[c[0]]=c[1]
loc('localisation/russian/nd_1914_l_russian.yml',D)
loc('localisation/russian/replace/nd_replace_l_russian.yml',R)

# ---- flags
S=8; W,H=82*S,52*S
def bands(cols,vert=False):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im); n=len(cols)
    for i,c in enumerate(cols): d.rectangle((W*i//n,0,W*(i+1)//n,H) if vert else (0,H*i//n,W,H*(i+1)//n),fill=c)
    return im
fl={'SOV':bands(['#ffffff','#0039a6','#d52b1e']),'GER':bands(['#000000','#ffffff','#dd0000']),'ROM':bands(['#002b7f','#fcd116','#ce1126'],True)}
a=bands(['#c8102e','#ffffff','#c8102e']); ImageDraw.Draw(a).rectangle((W//2,H*2//3,W,H),fill='#436f4d'); fl['AUS']=a
o=bands(['#c8102e']); d=ImageDraw.Draw(o); cx,cy,r=W*.42,H*.5,H*.3
d.ellipse((cx-r,cy-r,cx+r,cy+r),fill='white'); d.ellipse((cx-r*.55,cy-r*.8,cx+r*1.05,cy+r*.8),fill='#c8102e')
sx,sy,sr=W*.60,H*.5,H*.13
d.polygon([(sx-sr*(1 if i%2==0 else .4)*math.cos(math.pi*i/5),sy+sr*(1 if i%2==0 else .4)*math.sin(math.pi*i/5)) for i in range(10)],fill='white'); fl['TUR']=o
for tag,im in fl.items():
    for sub,sz in(('',(82,52)),('medium/',(41,26)),('small/',(10,7))):
        for nm in(tag+'_neutrality',C[tag][2],C[tag][2]+'_neutrality'):
            p=f'{M}/gfx/flags/{sub}{nm}.tga'; os.makedirs(os.path.dirname(p),exist_ok=True)
            im.resize(sz,Image.LANCZOS).convert('RGBA').save(p)
def dds(im,p): os.makedirs(os.path.dirname(M+'/'+p),exist_ok=True); im.convert('RGBA').save(M+'/'+p)
P=Image.new('RGBA',(624,840),'#4b4a45'); d=ImageDraw.Draw(P); d.ellipse((202,190,422,470),fill='#8d897d'); d.pieslice((82,500,542,1180),180,360,fill='#8d897d')
dds(P.resize((156,210),Image.LANCZOS),'gfx/leaders/ND/nd_placeholder.dds'); dds(P.crop((62,120,562,790)).resize((38,51),Image.LANCZOS),'gfx/leaders/ND/nd_placeholder_small.dds')
for k,c in(('entente','#3c64be'),('central_powers','#6e6e6e')):
    im=Image.new('RGBA',(400,400),(0,0,0,0)); d=ImageDraw.Draw(im); d.ellipse((20,20,380,380),fill=c,outline='#d8c27a',width=24); dds(im.resize((100,100),Image.LANCZOS),f'gfx/interface/faction_logos/nd_{k}.dds')
sheet=Image.new('RGB',(82*5+60,72),'#888')
for i,t_ in enumerate(C): sheet.paste(Image.open(f'{M}/gfx/flags/{t_}_neutrality.tga').convert('RGB'),(10+i*92,10))
sheet.resize((sheet.width*2,144)).save(ROOT+'/build/flags_preview.png')

# ---- SOV focus tree, maintained separately
FT=ROOT+'/build/focus/november_dawn'
assert os.path.isdir(FT),'run tools/gen.py first'
for d_,_,fs in os.walk(FT):
    for n in fs:
        src=os.path.join(d_,n); dst=os.path.join(M,os.path.relpath(src,FT))
        assert not os.path.exists(dst),dst
        os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copyfile(src,dst)

build(M)
