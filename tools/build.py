import os, re, math, shutil, textwrap
from PIL import Image, ImageDraw
from build_map import build, CAPITALS
from oob import SPLIT, TEMPLATES, units
import neutrals, generals, tech, chronicle, portraits, buildings, advisors, staff, off_map, ai, abilities, unit_templates, scenario_1916, scenario_1917, civil_war, city_events, front_events
# own focus trees; when a tree is ready, add its country here. SOV: gen.py, the others: gen_trees.py
TREES={'SOV':'nd_rus_focus_tree','GER':'nd_ger_focus_tree','AUS':'nd_aus_focus_tree','SER':'nd_ser_focus_tree',
       'ROM':'nd_rom_focus_tree','BUL':'nd_bul_focus_tree','ITA':'nd_ita_focus_tree'}
TEMPLATES.update(neutrals.TEMPLATES)
# output goes to build/, the working copy in november_dawn/ is not touched; run gen.py first
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=ROOT+'/build/out'; shutil.rmtree(OUT,ignore_errors=True); M=OUT+'/november_dawn'
def w(p,t,bom=False,base=M):
    p=os.path.join(base,p); os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,'w',encoding='utf-8-sig' if bom else 'utf-8',newline='\n').write(t.strip('\n')+'\n')

def tpl(name,spec):
    inf,cav,art,sup=spec
    cells=[('infantry',x,y) for x,n in enumerate(inf) for y in range(n)]+[('cavalry',x,y) for x,n in enumerate(cav) for y in range(n)]
    cells+=[('artillery_brigade',len(inf),y) for y in range(art)]
    r=''.join(f'\t\t{u} = {{ x = {x} y = {y} }}\n' for u,x,y in cells); q=''.join(f'\t\t{u} = {{ x = 0 y = {y} }}\n' for y,u in enumerate(sup))
    return f'division_template = {{\n\tname = "{name}"\n\tregiments = {{\n{r}\t}}\n'+(f'\tsupport = {{\n{q}\t}}\n' if sup else '')+'}\n'

desc='''version="0.12.0"
tags={
	"Historical"
	"Map"
}
name="November Dawn"
supported_version="1.20.*"
replace_path="events"
replace_path="common/bookmarks"
replace_path="common/on_actions"
replace_path="common/technologies"
replace_path="common/decisions"
replace_path="history/states"
replace_path="history/countries"
replace_path="history/units"
replace_path="map/strategicregions"
replace_path="map/supplyareas"
replace_path="common/ai_strategy"
replace_path="common/ai_strategy_plans"
replace_path="common/ai_templates"
'''
w('descriptor.mod',desc)
w('november_dawn.mod',desc+'path="mod/november_dawn"\n',base=OUT)

w('common/defines/nd_defines.lua','''
-- November Dawn: allow start dates before 1936.
-- A future bookmark EARLIER than START_DATE needs this value moved back.
NDefines.NGame.HANDS_OFF_START_TAG = "SWE"
NDefines.NGame.START_DATE = "1914.8.1.12"
NDefines.NGame.END_DATE = "1922.1.1.1"
NDefines.NDiplomacy.TENSION_TIME_SCALE_START_DATE = "1914.8.1.12"
''')

# Units are regiments, four to a division. Stacking and command limits are
# counted in units, so they grow with the scale.
# A commander leads 36 regiments, an army of four or five corps. Every country keeps
# room for growth with its own generals: tools/check_generals.py.
w('common/defines/nd_army_scale.lua','''
-- November Dawn: one unit = one infantry regiment or cavalry brigade.
NDefines.NMilitary.CORPS_COMMANDER_DIVISIONS_CAP = 36
NDefines.NMilitary.FIELD_MARSHAL_DIVISIONS_CAP = 36
NDefines.NMilitary.COMBAT_STACKING_START = 24
NDefines.NMilitary.COMBAT_STACKING_EXTRA = 12
''')

# A map to fight on: who holds the ground, where the front runs, whose counter it is.
# The country fill is constant at every height, as in the base game when zoomed out;
# up close the base game leaves only a thin band along the border.
w('common/defines/nd_graphics.lua','''
-- November Dawn: a calmer map, so that counters and the front are easy to see.
NDefines_Graphics.NGraphics.GRADIENT_BORDERS_CAMERA_DISTANCE_OVERRIDE_COUNTRY = 0.19
NDefines_Graphics.NGraphics.BORDER_WIDTH = 1.7
-- Provinces are small here: their borders and trees go away earlier with height.
NDefines_Graphics.NGraphics.PROVINCE_BORDER_FADE_NEAR = 140
NDefines_Graphics.NGraphics.PROVINCE_BORDER_FADE_FAR = 230
NDefines_Graphics.NGraphics.TREE_FADE_NEAR = 110.0
NDefines_Graphics.NGraphics.TREE_FADE_FAR = 180.0
-- Tint of unit panels on the map: clearly green for friends, clearly red for enemies.
NDefines_Graphics.NGraphics.FRIEND_COLOR = { 0.6, 0.95, 0.6 }
NDefines_Graphics.NGraphics.ENEMY_COLOR = { 1.0, 0.55, 0.5 }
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
			if = {
				limit = { has_start_date > 1915.12.31 has_start_date < 1917.1.1 }
				SOV = { nd_setup_1916 = yes }
			}
			if = {
				limit = { has_start_date > 1917.1.1 }
				SOV = { nd_setup_1917 = yes }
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
		nd_1914_aviation = yes
		nd_off_map_setup = yes
		SOV = { nd_rus_setup = yes nd_rus_schedule_1914 = yes nd_staff_setup = yes }
	}
}

nd_minor_army_setup = {
	set_politics = { ruling_party = neutrality last_election = "1912.4.14" election_frequency = 48 elections_allowed = no }
	set_popularities = { democratic = 30 fascism = 0 communism = 0 neutrality = 70 }
	set_stability = 0.6
	set_war_support = 0.9
	add_equipment_to_stockpile = { type = infantry_equipment_0 amount = 3000 }
'''+textwrap.indent(tpl(*next(iter(TEMPLATES['SER'].items()))),'\t')+'''}

# Vanilla national trees are replaced: countries in TREES have their own tree, the others get the generic one.
nd_load_focus_trees = {
'''+''.join(f'\tif = {{ limit = {{ country_exists = {c} }} {c} = {{ load_focus_tree = {TREES.get(c,"generic_focus")} }} }}\n' for c in CAPITALS)+'''}

nd_1914_focus_trees = {
	nd_load_focus_trees = yes
'''+''.join(f'\t{c} = {{ nd_{c.lower()}_setup = yes }}\n' for c in TREES if c!='SOV')+'''}

nd_1914_factions = {
	SOV = {
		create_faction_from_template = faction_template_nd_entente
'''+''.join(f'\t\tadd_to_faction = {c}\n' for c in('SER','MNT'))+'''	}
	GER = {
		create_faction_from_template = faction_template_nd_central_powers
		add_to_faction = AUS
	}
	# Ottoman Empire (joins in autumn 1914), Italy, Bulgaria (1915) and Romania (1916) start neutral.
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
t+=tech.aviation(CAPITALS)
w('common/scripted_effects/nd_1914_effects.txt',t)

# ---- units: eastern front from the order-of-battle table, other fronts estimated, all by regiments
import csv, datetime, collections
START=datetime.date(1914,8,6)
EST=[
('AUS',192,'Infanterietruppendivision',.15,8),('AUS',192,'Landwehr-Honved-Division',.15,2),('AUS',175,'Infanterietruppendivision',.15,2),
('ROM',3,'Divizie de Infanterie',.1,5),('ROM',3,'Divizie de Cavalerie',.1,1),('ROM',210,'Divizie de Infanterie',.1,5),('ROM',210,'Divizie de Cavalerie',.1,1),('ROM',214,'Divizie de Infanterie',.1,3),('ROM',206,'Divizie de Infanterie',.1,2),
('SER',4,'Pesadijska Divizija',.4,6),('SER',197,'Pesadijska Divizija',.4,3),('SER',200,'Pesadijska Divizija',.4,2),('MNT',6,'Pesadijska Divizija',.3,3)]
def cu(ind,tag,name,template,xp,n=1):
    title=f'name = \\"{name}\\" ' if name else ''
    return f'{ind}create_unit = {{ division = "{title}division_template = \\"{template}\\" start_experience_factor = {xp} start_equipment_factor = 1" owner = {tag} count = {n} }}\n'
def block(items,ind='\t'):
    by=collections.OrderedDict()
    for tag,st,*u in items: by.setdefault((tag,st),[]).append(u)
    return ''.join(f'{ind}{st} = {{\n'+''.join(cu(ind+'\t',tag,*u) for u in us)+f'{ind}}}\n' for (tag,st),us in by.items())
def item(r): return (r['tag'],r['state_id'],r['unit'],r['template'],float(r['start_experience']))
rows=units()
SCHLESWIG='1. Landwehr-Division' # arrives by event nd_1914.3
w1=[item(r) for r in rows if r['wave']=='1' and r['division']!=SCHLESWIG]
late=[item(r) for r in rows if r['division']==SCHLESWIG]
# estimated fronts have no named divisions, equal regiments are grouped
est=[(tag,st,'',template,xp,n*k) for tag,st,name,xp,n in EST for template,k in collections.Counter(SPLIT[name]).items()]+neutrals.PEACETIME
w2=collections.OrderedDict()
for r in sorted((r for r in rows if r['wave']=='2'),key=lambda r:r['arrival']):
    assert r['tag']=='SOV'
    w2.setdefault((datetime.date.fromisoformat(r['arrival'])-START).days,[]).append(item(r))
# German divisions from the Western Front, one visible event per date
w3=collections.OrderedDict()
for r in sorted((r for r in rows if r['wave']=='3'),key=lambda r:r['arrival']):
    assert r['tag']=='GER'
    w3.setdefault(datetime.date.fromisoformat(r['arrival']),[]).append(item(r))
WEST=[ # title, text; one per date in data/nd_1914_ger_arrivals.csv
('Два корпуса с Запада','XI и Гвардейский резервный корпуса сняты из Бельгии и выгружаются у Эльбинга и Мариенбурга. Под Танненбергом они уже не понадобились, но впереди Мазурские озёра.'),
('Полки добровольцев','XXV резервный корпус собран из добровольцев и запасных. Он обучен наспех и высаживается у Алленштейна.'),
('Конница идёт на Вислу','Окопы на Западе не оставили дела кавалерии. Пять дивизий переброшены к Позену и Торну.'),
('Четыре корпуса для Лодзи','После Ипра ставка отпускает на Восток II, XIII, III резервный и XXIV резервный корпуса. Эшелоны идут в Торн, Бромберг, Бреслау и Катовиц.'),
('Зимняя армия','XXI корпус и три новых резервных корпуса тайно сосредоточены в Восточной Пруссии. Гинденбург готовит удар в снегах Мазурии.'),
('Ударный кулак Макензена','Гвардия, X и XXXXI резервный корпуса прибывают в Силезию. Они составят 11-ю армию для прорыва у Горлице.'),
('Подкрепления 11-й армии','Ещё две дивизии с Запада выгружаются в Катовице, чтобы наступление в Галиции не выдохлось.'),
('Альпийский корпус','Отборная горная пехота и 187-я дивизия сняты с Запада для похода в Карпаты.'),
('Баварцы для Румынии','12-я баварская дивизия прибывает на помощь армиям, действующим против Румынии.'),
('Контрудар в Галиции','Русское наступление заставило ставку вернуть на Восток две бранденбургские дивизии.')]
assert len(WEST)==len(w3)
t="""# One infantry regiment or cavalry brigade = one unit in game.
# EAST: generated by tools/oob.py from data/nd_1914_oob_divisions.csv (wave 1).
# Units are created by state, so no province ids are needed.

nd_1914_units = {
	nd_1914_units_east = yes
	nd_1914_units_other_fronts = yes
	nd_1914_schedule = yes
	nd_1914_neutrals_schedule = yes
}

nd_1914_units_east = {
"""+block(w1)+"""}

# ESTIMATES by the author of the skeleton: Serbia, Montenegro, Romania, Italy, Bulgaria and Austrian Balkan forces.
nd_1914_units_other_fronts = {
"""+block(est)+"""}

# Dated events: Russian second wave, then the entry of the neutrals.
nd_1914_schedule = {
	SOV = {
"""+''.join(f'\t\tcountry_event = {{ id = nd_1914.{10+i} days = {d} }} # {START+datetime.timedelta(d)}\n' for i,d in enumerate(w2))+f"""	}}
	GER = {{
		country_event = {{ id = nd_1914.3 days = 16 }} # Schleswig Landwehr
"""+''.join(f'\t\tcountry_event = {{ id = nd_1914.{30+i} days = {(d-START).days} }} # {d}\n' for i,d in enumerate(w3))+f"""	}}
	TUR = {{ country_event = {{ id = nd_1914.1 days = {(datetime.date(1914,10,29)-START).days} }} }} # 29 October 1914
	ROM = {{ country_event = {{ id = nd_1914.2 days = {(datetime.date(1916,8,27)-START).days} }} }} # 27 August 1916
}}

"""
def arrive(tag,items):
    r=''
    by=collections.OrderedDict()
    for _,st,*u in items: by.setdefault(st,[]).append(u)
    for st,us in by.items():
        b=''.join(cu('\t\t\t',tag,*u) for u in us)
        r+=f'\tif = {{\n\t\tlimit = {{ {st} = {{ is_owned_by = {tag} is_controlled_by = {tag} }} }}\n\t\t{st} = {{\n{b}\t\t}}\n\t}}\n\telse = {{\n\t\tcapital_scope = {{\n{b}\t\t}}\n\t}}\n'
    return r
for i,(d,items) in enumerate(w2.items()):
    t+=f'# Reserve arriving {START+datetime.timedelta(d)}; a lost state is replaced by the Russian capital\nnd_1914_reinforcements_{i+1} = {{\n'+arrive('SOV',items)+'}\n\n'
for i,(d,items) in enumerate(w3.items()):
    t+=f'# From the Western Front, {d}; a lost state is replaced by the German capital\nnd_1914_ger_arrivals_{i+1} = {{\n'+arrive('GER',items)+'}\n\n'
t+=neutrals.effects(START,cu)
w('common/scripted_effects/nd_1914_units.txt',t)
tot=collections.Counter()
for u in w1+est: tot[u[0]]+=u[5] if len(u)>5 else 1
print('west',{str(d):len(v) for d,v in w3.items()})
print('start',dict(tot),'wave2',{d:len(v) for d,v in w2.items()})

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
 (2,'ROM',opt('nd_1914.2.a',neutrals.weight(85,x0='ND_ROM_honour_1883',x0_2='ND_ROM_golden_neutrality'),'\t\tnd_rom_enter_entente = yes\n',lead('SOV','AUS'))
  +opt('nd_1914.2.b',neutrals.weight(10,x5='ND_ROM_golden_neutrality',x0_1='ND_ROM_treaty_of_bucharest'),'\t\tadd_stability = 0.05\n')
  +opt('nd_1914.2.c',neutrals.weight(5,x0='ND_ROM_treaty_of_bucharest',x20='ND_ROM_honour_1883'),'\t\tnd_rom_enter_central = yes\n',lead('GER','SOV')))):
    ev+=f"""
country_event = {{
	id = nd_1914.{i}
	title = nd_1914.{i}.t
	desc = nd_1914.{i}.d
	is_triggered_only = yes
{neutrals.undecided(k) if k in TREES else ''}{opts}}}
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
{''.join(cu('                ',u[0],*u[2:]) for u in late)}			}}
		}}
		else = {{
			capital_scope = {{
{''.join(cu('                ',u[0],*u[2:]) for u in late)}			}}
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
for i in range(len(w3)): ev+=f"""
country_event = {{
	id = nd_1914.{30+i}
	title = nd_1914.{30+i}.t
	desc = nd_1914.{30+i}.d
	is_triggered_only = yes
	trigger = {{ OR = {{ has_war_with = SOV has_war_with = ROM }} }}
	immediate = {{ hidden_effect = {{ nd_1914_ger_arrivals_{i+1} = yes }} }}
	option = {{ name = nd_1914.30.a }}
}}
"""
ev+=neutrals.events(opt,lead)
w('events/nd_1914_events.txt',ev)

# ---- OOB: templates and production only
F={'SOV':(8,3),'GER':(17,13),'AUS':(5,2),'TUR':(2,1),'ROM':(2,1)}|neutrals.PRODUCTION
for tag,(fi,fa) in F.items():
    prod=''.join(f"""	add_equipment_production = {{
		equipment = {{ type = {e} creator = "{tag}" }}
		requested_factories = {n}
		progress = 0.1
		efficiency = 50
	}}
""" for e,n in(('infantry_equipment_0',fi),('artillery_equipment_1',fa)))
    w(f'history/units/ND_{tag}_1914.txt','# Templates and production. Divisions are placed in common/scripted_effects/nd_1914_units.txt\n\n'
      +'\n'.join(tpl(n,sp) for n,sp in TEMPLATES[tag].items())+'\nunits = {\n}\n\ninstant_effect = {\n'+prod+'}\n')

# ---- the later scenarios: files that do not need the map
scenario_1916.early(w,tpl,TEMPLATES)
scenario_1917.early(w,tpl,TEMPLATES)

# ---- countries
t='# Leaders and generals of the 1914 scenario. Portraits are placeholders.\ncharacters = {\n'
for c in generals.PEOPLE:
    k=c['key']
    if k in generals.SHARED: continue
    t+=f'\t{k} = {{\n\t\tname = {k}\n\t\tportraits = {{\n'
    if c['role']=='lead':
        t+='\t\t\t'+generals.civilian_portrait(k)+'\t\t}\n\t\tcountry_leader = {\n\t\t\tideology = despotism\n\t\t\ttraits = { }\n\t\t\texpire = "1965.1.1.1"\n\t\t\tid = -1\n\t\t}\n'
    else:
        t+='\t\t\t'+generals.army_portrait(k)+'\t\t}\n'+textwrap.indent(generals.military_role(c),'\t\t')
    t+='\t}\n'
w('common/characters/nd_1914_characters.txt',t+'}\n')

C={ # file, capital, cosmetic, slots, stab, ws, pops(d,f,c,n), ideas, rifles, guns, election, name, def, adj
'SOV':('SOV - ND Russia',18,'ND_RUS_EMPIRE',3,.5,.7,(20,0,10,70),'extensive_conscription war_economy',25000,600,'1912.11.28','Российская империя','Российская империя','Российский'),
'GER':('GER - Germany',1,'ND_GER_EMPIRE',4,.8,.9,(30,0,15,55),'extensive_conscription war_economy',30000,1800,'1912.1.12','Германская империя','Германская империя','Германский'),
'AUS':('AUS - Austria',2,'ND_AUS_HUNGARY',3,.45,.7,(20,0,10,70),'extensive_conscription war_economy',12000,350,'1911.6.13','Австро-Венгрия','Австро-Венгрия','Австро-венгерский'),
'TUR':('TUR - Turkey',16,'ND_OTTOMAN_EMPIRE',2,.4,.5,(15,0,0,85),'limited_conscription partial_economic_mobilisation',6000,150,'1914.4.1','Османская империя','Османская империя','Османский'),
'ROM':('ROM - Romania',3,'ND_ROM_KINGDOM',2,.6,.4,(40,0,2,58),'limited_conscription',5000,120,'1914.6.1','Королевство Румыния','Румыния','Румынский')}|neutrals.COUNTRIES
scenario_1916.STOCK.update({t:(*v[8:10],buildings.TRAINS[t],v[7]) for t,v in C.items()})
for tag,(f,cap,cos,sl,st,ws,(d,fa,co,ne),ideas,ri,gu,el,*_) in C.items():
    recruits = generals.recruits(tag) + advisors.recruits(tag)
    if tag == 'SOV':
        recruits += ''.join(f'recruit_character = ND_{k}\n' for k in ('lvov','kerensky','lenin')) + civil_war.recruits('SOV')
    # Later leaders join here: the game lets a character be recruited only by the history files.
    recruits += {'GER': 'recruit_character = ND_ebert\npromote_character = ND_wilhelm_ii\n',
                 'AUS': 'recruit_character = ND_emperor_karl\npromote_character = ND_franz_joseph\n',
                 'ROM': 'recruit_character = ND_ferdinand_of_romania\npromote_character = ND_carol_i\n',
                 'BUL': 'recruit_character = ND_boris_iii\nrecruit_character = ND_stamboliyski\npromote_character = ND_ferdinand_i\n',
                 'ITA': 'recruit_character = ND_turati\npromote_character = ND_vittorio_emanuele_iii\n'}.get(tag, '')
    assert cap == CAPITALS[tag]
    assert d+fa+co+ne==100
    w(f'history/countries/{f}.txt',f'''
# November Dawn. Replaces the vanilla file with the same name.
# Undated part = 1914. A dated block runs only when the start date is not earlier than its date.

capital = {cap}
oob = "ND_{tag}_1914"

set_research_slots = {sl}
set_stability = {st}
set_war_support = {ws}

{tech.start(tag)}
add_ideas = {{ {ideas} }}

add_equipment_to_stockpile = {{ type = infantry_equipment_0 amount = {ri} producer = {tag} }}
add_equipment_to_stockpile = {{ type = artillery_equipment_1 amount = {gu} producer = {tag} }}
{buildings.trains(tag)}
'''+recruits+f'''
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
'''+scenario_1916.country(tag)+scenario_1917.country(tag))

for tag, capital in CAPITALS.items():
    if tag not in C:
        w(f'history/countries/{tag} - ND.txt',f"""
capital = {capital}

{generals.recruits(tag)}{advisors.recruits(tag)}
set_politics = {{ ruling_party = neutrality elections_allowed = no }}
set_popularities = {{ neutrality = 100 }}
set_stability = 0.6
set_war_support = 0.4

{tech.start(tag)}{buildings.trains(tag)}{scenario_1916.country(tag)}{scenario_1917.country(tag)}""")

# ---- colours: the game reads only these two file names, so both are full copies with Russia in green
GREEN='color = rgb { 58 110 62 }\n\tcolor_ui = rgb { 78 143 82 }'
game=lambda n: open(f'{ROOT}/data/game/{n}',encoding='utf-8-sig').read()
colours,n=re.subn(r'(?m)^SOV = \{[^{}]*\{[^{}]*\}[^{}]*\{[^{}]*\}\s*\}',lambda m:f'SOV = {{\n\t{GREEN}\n}}',game('colors.txt'))
assert n==1
w('common/countries/colors.txt',colours.rstrip()+'\n'+civil_war.colours())
w('common/countries/cosmetic.txt',game('cosmetic.txt').rstrip()+'\n\n'
  +''.join(f'ND_RUS_{k} = {{\n\t{GREEN}\n}}\n' for k in ('EMPIRE','PROVISIONAL','REPUBLIC'))
  +'ND_RUS_SOVIET = {\n\tcolor = rgb { 125 13 24 }\n\tcolor_ui = rgb { 163 17 31 }\n}\n')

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
 ('GFX_faction_logo_nd_entente','gfx/interface/faction_logos/nd_entente.dds'),('GFX_faction_logo_nd_central_powers','gfx/interface/faction_logos/nd_central_powers.dds'),*portraits.sprites()))+'}\n')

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
}|neutrals.LOC
D['nd_1914.30.a']='На позиции'
for i,(title,text) in enumerate(WEST): D[f'nd_1914.{30+i}.t']=title; D[f'nd_1914.{30+i}.d']=text
R={'SWE_neutrality':'Швеция', 'DEN_neutrality':'Дания', 'ITA_neutrality':'Италия',
   'MNT_neutrality':'Черногория', 'SER_neutrality':'Сербия', 'BUL_neutrality':'Болгария',
   'ALB_neutrality':'Албания', 'NOR_neutrality':'Норвегия'}
for tag,v in C.items():
    cos=v[2]; n,df,ad=v[-3:]
    for k in (cos,): D[k]=n; D[k+'_DEF']=df; D[k+'_ADJ']=ad
    k=tag+'_neutrality'; R[k]=n; R[k+'_DEF']=df; R[k+'_ADJ']=ad
for c in generals.PEOPLE:
    if c['key'] not in generals.SHARED: D[c['key']]=c['name']
loc('localisation/russian/nd_1914_l_russian.yml',D)
loc('localisation/russian/replace/nd_replace_l_russian.yml',R)

# ---- technologies, equipment and their window
tech.write(w, loc, M)
buildings.write(w, loc, M)
off_map.write(w, loc)

# ---- political advisors
advisors.write(w, loc, M)

# ---- General Staff window of the Russian Empire
staff.write(w, loc, M)

# ---- active abilities of commanders
abilities.write(w, loc, M)

# ---- computer players: fronts, production, templates
ai.write(w)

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
i=bands(['#009246','#ffffff','#ce2b37'],True); d=ImageDraw.Draw(i); cx,cy,u=W//2,H//2,H//24
d.polygon([(cx-5*u,cy-6*u),(cx+5*u,cy-6*u),(cx+5*u,cy+2*u),(cx,cy+7*u),(cx-5*u,cy+2*u)],fill='#1f4fa3')
d.polygon([(cx-4*u,cy-5*u),(cx+4*u,cy-5*u),(cx+4*u,cy+2*u),(cx,cy+6*u),(cx-4*u,cy+2*u)],fill='#ce2b37')
d.rectangle((cx-u,cy-5*u,cx+u,cy+4*u),fill='white'); d.rectangle((cx-4*u,cy-2*u,cx+4*u,cy),fill='white'); fl['ITA']=i
fl['BUL']=bands(['#ffffff','#00966e','#d62612'])
for tag,im in fl.items():
    for sub,sz in(('',(82,52)),('medium/',(41,26)),('small/',(10,7))):
        for nm in(tag+'_neutrality',C[tag][2],C[tag][2]+'_neutrality'):
            p=f'{M}/gfx/flags/{sub}{nm}.tga'; os.makedirs(os.path.dirname(p),exist_ok=True)
            im.resize(sz,Image.LANCZOS).convert('RGBA').save(p)
def flag_file(name,cols):
    im=bands(['#%02x%02x%02x'%c for c in cols])
    for sub,sz in(('',(82,52)),('medium/',(41,26)),('small/',(10,7))):
        im.resize(sz,Image.LANCZOS).convert('RGBA').save(f'{M}/gfx/flags/{sub}{name}.tga')
civil_war.write_countries(w,loc,tpl,tech,flag_file)
def dds(im,p): os.makedirs(os.path.dirname(M+'/'+p),exist_ok=True); im.convert('RGBA').save(M+'/'+p)
P=Image.new('RGBA',(624,840),'#4b4a45'); d=ImageDraw.Draw(P); d.ellipse((202,190,422,470),fill='#8d897d'); d.pieslice((82,500,542,1180),180,360,fill='#8d897d')
dds(P.resize((156,210),Image.LANCZOS),'gfx/leaders/ND/nd_placeholder.dds'); dds(P.crop((62,120,562,790)).resize((38,51),Image.LANCZOS),'gfx/leaders/ND/nd_placeholder_small.dds')
portraits.write(M)
for k,c in(('entente','#3c64be'),('central_powers','#6e6e6e')):
    im=Image.new('RGBA',(400,400),(0,0,0,0)); d=ImageDraw.Draw(im); d.ellipse((20,20,380,380),fill=c,outline='#d8c27a',width=24); dds(im.resize((100,100),Image.LANCZOS),f'gfx/interface/faction_logos/nd_{k}.dds')
sheet=Image.new('RGB',(92*len(C)+10,72),'#888')
for i,t_ in enumerate(C): sheet.paste(Image.open(f'{M}/gfx/flags/{t_}_neutrality.tga').convert('RGB'),(10+i*92,10))
sheet.resize((sheet.width*2,144)).save(ROOT+'/build/flags_preview.png')

# ---- focus trees, maintained separately
FT=ROOT+'/build/focus/november_dawn'
assert os.path.isdir(FT),'run tools/gen.py and tools/gen_trees.py first'
for d_,_,fs in os.walk(FT):
    for n in fs:
        src=os.path.join(d_,n); dst=os.path.join(M,os.path.relpath(src,FT))
        assert not os.path.exists(dst),dst
        os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copyfile(src,dst)

world=build(M,scenario_1917.states)
chronicle.build(M,w,loc)
city_events.build(w,loc)
front_events.build(w,loc)  # after the cities, it writes their spirits too
arrivals={'nd_1914.2':('ROM',datetime.date(1916,8,27))}|{f'nd_1914.{30+i}':('GER',d) for i,d in enumerate(w3)}
scenario_1916.write(w,loc,world,arrivals)
scenario_1917.write(w,loc,world,arrivals)
unit_templates.write(w, M)
