import sys,os,re,struct
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from spec import F
import generals
from conditions import COND, AI_FALLBACK, TIPS, city, lost
from datetime import date
O=ROOT+'/build/focus/november_dawn'
P='ND_RUS_'
hist='general_mobilization sacred_union galicia_first war_economy warsaw_ivangorod prohibition caucasus_front foreign_orders carpathian_battle private_industry straits great_retreat special_council prorogue_duma tsar_stavka shell_program rebuild_army sturmer_cabinet rail_order brusilov evacuate_industry zemgor arkhangelsk_port murman_railway turkestan_draft remove_rasputin grain_levy provisional_government order_no1 war_to_victory coalition_government june_offensive july_days proclaim_republic land_committees october decree_on_peace decree_on_land brest_peace red_army war_commissariat cheka workers_control red_terror military_specialists moscow_capital mass_army war_communism red_cavalry against_denikin food_levy armoured_trains comintern perekop vsnkh to_warsaw goelro nep'.split()
loc={}
# ---------- ideas: id -> (name, desc, modifiers, targeted(tag,val)|None, picture)
I={}
def idea(id,name,desc,mods='',t=None,pic='generic_morale_bonus'):
    I[P+id]=(mods,t,pic); loc[P+id]=name; loc[P+id+'_desc']=desc
def tidea(foc,days,mods='',t=None,pic='generic_morale_bonus'):
    n=foc+'_idea'
    I[P+n]=(mods,t,pic); return f'add_timed_idea = {{ idea = {P}{n} days = {days} }}'
def pidea(foc,mods,pic='generic_morale_bonus'):
    n=foc+'_idea'; I[P+n]=(mods,None,pic); return f'add_ideas = {P}{n}'
idea('autocracy','Самодержавие','Вся власть сходится к царю. Порядок держится, но решения принимаются медленно.','political_power_factor = -0.10; stability_factor = 0.05; drift_defence_factor = 0.20')
idea('slow_mobilization','Неполная мобилизация','Запасные едут в полки через полстраны, планы запаздывают.','conscription_factor = -0.10; planning_speed = -0.15',pic='generic_manpower_bonus')
for n,(a,b,d) in enumerate([(-.05,-.10,'Запасы мирного времени тают быстрее, чем ожидал штаб.'),(-.10,-.20,'Снарядов всё ещё мало, но заводы уже получили заказы.'),(-.18,-.35,'Батареи молчат: на орудие остаётся несколько выстрелов в день.')],1):
    idea(f'shell_hunger_{n}','Снарядный голод '+'I'*n,d,f'army_attack_factor = {a:.2f}; army_artillery_attack_factor = {b:.2f}',pic='generic_production_bonus')
idea('rail_crisis_1','Расстройство транспорта I','Железные дороги не справляются с военными и гражданскими перевозками.','supply_consumption_factor = 0.05; production_speed_buildings_factor = -0.05',pic='generic_production_bonus')
idea('rail_crisis_2','Расстройство транспорта II','Узлы забиты, паровозы стоят без ремонта, составы теряются в пути.','supply_consumption_factor = 0.12; production_speed_buildings_factor = -0.10',pic='generic_production_bonus')
idea('food_crisis','Продовольственный кризис','Хлеб в стране есть, но до городов он не доезжает.','stability_weekly = -0.002; war_support_weekly = -0.002; consumer_goods_factor = 0.05',pic='generic_production_bonus')
idea('dual_power','Двоевластие','Правительство отвечает за страну, а солдаты и рабочие слушают Совет.','political_power_factor = -0.25; stability_factor = -0.15')
idea('army_decay_1','Разложение армии I','Приказы обсуждают, дезертиров всё больше.','army_org_factor = -0.10; army_morale_factor = -0.10; army_attack_factor = -0.05')
idea('army_decay_2','Разложение армии II','Полки отказываются идти в атаку и братаются с противником.','army_org_factor = -0.25; army_morale_factor = -0.25; army_attack_factor = -0.15')
idea('shell_council','Особое совещание по обороне','Казна, Дума и промышленники вместе распределяют военные заказы.','industrial_capacity_factory = 0.05',pic='generic_production_bonus')
idea('constitutional_monarchy','Конституционная монархия','Кабинет отвечает перед Думой, царь царствует, но не правит.','political_power_factor = 0.05; stability_factor = 0.05')
idea('democratic_republic','Демократическая республика','Власть получила то, чего не хватало с февраля: избирателей.','stability_factor = 0.15; war_support_factor = 0.05')
idea('june_failure','Провал июньского наступления','Полки, которые шли в атаку, больше не верят приказам.','army_org_factor = -0.15')
idea('turkestan_revolt','Восстание в Туркестане','Войска нужны не только на фронте, но и в степи.','stability_factor = -0.05; conscription_factor = -0.03')
# ---------- helpers
def fac(st,t,n=1):
    return f'{st} = {{ add_extra_state_shared_building_slots = {n} add_building_construction = {{ type = {t} level = {n} instant_build = yes }} }}'
def fort(st,n): return f'{st} = {{ add_building_construction = {{ type = bunker level = {n} instant_build = yes province = {{ all_provinces = yes limit_to_border = yes }} }} }}'
def eq(t,n,p='SOV'): return f'add_equipment_to_stockpile = {{ type = {t} amount = {n} producer = {p} }}'
def tech(name,cat,uses=1):
    cats=' '.join('category = '+c for c in cat.split())
    loc[P+name+'_bonus']='Исследования: '+N[name][0]
    return f'add_tech_bonus = {{ name = {P}{name}_bonus bonus = 0.5 uses = {uses} {cats} }}'
def pop(i,v): return f'add_popularity = {{ ideology = {i} popularity = {v} }}'
# Trotsky's discipline also ends the soldiers' committees of tools/civil_war.py.
def swap_or(old,mods): return f'if = {{ limit = {{ has_idea = nd_civ_{old} }} remove_ideas = nd_civ_{old} }}\n'+pidea('war_commissariat',mods,M)
ops={}
def opin(tags,val):
    m='nd_rus_opinion_'+('plus' if val>0 else 'minus')+f'_{abs(val)}'; ops[m]=val
    return '\n'.join(f'{t} = {{ add_opinion_modifier = {{ target = SOV modifier = {m} }} }}' for t in tags.split())
pp=lambda v:f'add_political_power = {v}'
st=lambda v:f'add_stability = {v}'
ws=lambda v:f'add_war_support = {v}'
cp=lambda v:f'add_command_power = {v}'
xp=lambda v:f'army_experience = {v}'
mp=lambda v:f'add_manpower = {v}'
ev=lambda n,d=None:f'country_event = {{ id = nd_rus.{n}'+(f' days = {d}' if d else '')+' }'
# ---------- names and descriptions
N={}
for l in '''
general_mobilization|Всеобщая мобилизация|Империя поднимает запасных, но огромные расстояния тормозят сбор армий.
save_paris|Спасти Париж|Главные силы идут в Восточную Пруссию, чтобы оттянуть немцев от Франции.
galicia_first|Главный удар по Австрии|Юго-Западный фронт получает приоритет и наступает на Львов.
caucasus_front|Кавказский фронт|Турция открывает второй театр в горах.
warsaw_ivangorod|Варшавско-Ивангородская операция|Немецкое наступление на Варшаву встречают резервами из-за Вислы.
carpathian_battle|Карпатское сражение|Зимний штурм перевалов открывает дорогу на Венгрию ценой огромных потерь.
strategic_defence|Стратегическая оборона|Армия зарывается в землю и копит снаряды.
straits|Проливы и Царьград|Союзники признают притязания на Константинополь.
erzurum|Эрзерумская операция|Зимний удар по главной турецкой крепости на Кавказе.
great_retreat|Великое отступление|Польский выступ сдают, чтобы спасти армию от окружения.
hold_fortresses|Ни шагу назад|Новогеоргиевск и Ковно держат до последнего.
tsar_stavka|Николай II во главе Ставки|Царь лично принимает командование и отвечает за каждую неудачу.
grand_duke_stavka|Оставить великого князя|Николай Николаевич сохраняет пост вопреки двору.
rebuild_army|Восстановление армии|Зима уходит на обучение пополнений и новые винтовки.
assault_units|Ударные части|Гренадерские взводы учатся брать окопы гранатами и ножницами.
brusilov|Брусиловский прорыв|Удар сразу на многих участках без долгой артподготовки.
western_front_strike|Удар Западного фронта|Резервы отдают Эверту для наступления на Вильно.
romanian_front|Румынский фронт|Новый союзник удлиняет фронт на сотни вёрст.
campaign_1917|План кампании 1917 года|Общий с союзниками удар должен закончить войну.
war_economy|Экономика военного времени|Заводы получают первые военные заказы, запасы мирного времени тают.
foreign_orders|Заграничные заказы|Винтовки и снаряды покупают в Англии, США и Японии.
state_arsenals|Казённые заводы|Главное артиллерийское управление держит производство в своих руках.
private_industry|Частная инициатива|Промышленники создают военно-промышленные комитеты.
rail_order|Порядок на железных дорогах|Военные и гражданские перевозки сводят в один план.
aviation|Русская авиация|Сикорский строит «Илью Муромца», первые эскадры идут на фронт.
arkhangelsk_port|Архангельский порт|Единственный открытый путь из Европы завален грузами.
special_council|Особое совещание по обороне|Министры, Дума и промышленники вместе распределяют заказы.
zemgor|Земгор|Земства и города берут на себя госпитали, обувь и часть снабжения.
murman_railway|Мурманская железная дорога|Стальной путь к незамерзающему порту через тундру и болота.
shell_program|Снарядная программа|Новые заводы дают миллионы трёхдюймовых снарядов.
evacuate_industry|Эвакуация заводов|Станки из Риги и Варшавы уходят на восток.
rolling_stock|Паровозы и вагоны|Заказы в Америке и ремонт спасают перевозки.
heavy_artillery|Тяжёлая артиллерия особого назначения|Резерв Верховного командования собирает крупные калибры в кулак.
motor_plants|Автомобильные заводы|Казна даёт кредит заводам АМО и другим.
grain_levy|Продразвёрстка|Министр Риттих распределяет обязательные поставки хлеба по губерниям.
free_grain|Свободные цены на хлеб|Твёрдые цены отменяют, хлеб возвращается на рынок.
sacred_union|Священное единение|Дума голосует за военные кредиты, забастовки стихают.
prohibition|Сухой закон|Продажу водки запрещают до конца войны, бюджет теряет крупный доход.
keep_vodka|Сохранить винную монополию|Казна сохраняет доход и рискует порядком в тылу.
polish_appeal|Воззвание к полякам|Великий князь обещает единую Польшу под скипетром царя.
national_units|Национальные части|Латышские стрелки и другие части воюют за свою землю.
progressive_bloc|Соглашение с Прогрессивным блоком|Царь принимает программу думского большинства.
prorogue_duma|Роспуск Думы на каникулы|Заседания прерывают, оппозиция уходит в общественные союзы.
ministry_of_trust|Министерство доверия|Ведомства получают люди, которым верит общество.
responsible_ministry|Ответственное министерство|Кабинет отвечает перед Думой, монархия становится конституционной.
land_for_soldiers|Земля фронтовикам|Солдатам обещают наделы после войны.
sturmer_cabinet|Кабинет Штюрмера|Премьером становится человек двора, Дума говорит об измене.
okhrana|Усиление охранки|Полиция получает деньги и агентов в столицах.
turkestan_draft|Мобилизация инородцев|Жителей Туркестана призывают на тыловые работы.
remove_rasputin|Устранить Распутина|Заговорщики из высшего света решают судьбу старца.
petrograd_garrison|Надёжный гарнизон Петрограда|Запасные батальоны выводят из столицы, их сменяют фронтовые части.
separate_peace|Сепаратный мир|Двор ищет выход из войны без союзников.
empire_endured|Империя выстояла|Мартовские беспорядки улеглись, трон уцелел.
provisional_government|Временное правительство|Комитет Думы берёт власть и делит её с Советом.
order_no1|Принять Приказ № 1|Солдатские комитеты получают голос в каждой части.
restore_discipline|Восстановить единоначалие|Правительство отказывается признать комитеты в действующей армии.
war_to_victory|Война до победного конца|Нота Милюкова подтверждает союзникам прежние цели войны.
democratic_peace|Мир без аннексий|Россия воюет только для защиты и зовёт к переговорам.
coalition_government|Коалиционное правительство|Социалисты входят в кабинет, Керенский получает военное министерство.
shock_battalions|Ударные батальоны|Добровольцы и смертники идут в прорыв первыми.
june_offensive|Июньское наступление|Керенский уговаривает полки атаковать в Галиции.
hold_the_front|Держать фронт|Атак не будет, армия бережёт остатки порядка.
july_days|Июльские дни|Вооружённая демонстрация в Петрограде подавлена.
kornilov|Выступление Корнилова|Главнокомандующий ведёт конный корпус на столицу.
militarized_rear|Милитаризация тыла|Заводы и железные дороги переходят на военное положение.
last_offensive|Последнее наступление|Новая власть обещает союзникам удар до зимы.
proclaim_republic|Провозгласить республику|Монархия отменена, вопрос о строе решён до выборов.
land_committees|Земельные комитеты|Крестьянам передают землю под учёт, не дожидаясь закона.
constituent_assembly|Учредительное собрание|Избранные депутаты принимают конституцию.
october|Октябрьский переворот|Военно-революционный комитет занимает столицу.
decree_on_land|Декрет о земле|Помещичья земля переходит крестьянам без выкупа.
decree_on_peace|Декрет о мире|Новая власть предлагает всем воюющим перемирие.
brest_peace|Брестский мир|Мир покупают ценой западных губерний.
revolutionary_war|Революционная война|Левые коммунисты отвергают мир и ждут восстания в Германии.
red_army|Красная армия|Вместо распавшихся полков набирают новую армию.
workers_control|Рабочий контроль|Фабзавкомы проверяют счета, хозяева бегут, станки пока работают.
cheka|Всероссийская чрезвычайная комиссия|Дзержинский получает дом на Гороховой, несколько помощников и почти неограниченные права.
war_communism|Военный коммунизм|Торговля запрещена, заводы национализированы, всё распределяют по карточкам.
red_terror|Красный террор|Заложники, списки в газетах, ночные грузовики.
soviet_coalition|Коалиция с левыми эсерами|Крестьянская партия получает настоящую долю власти и требует её всё время.
food_levy|Продразвёрстка|Продотряды с пулемётом описывают амбары, город получает свой фунт хлеба.
vsnkh|Высший совет народного хозяйства|Заводы, рудники и дороги управляются из одного кабинета.
moscow_capital|Столица в Москве|Поезд с погашенными огнями вывозит Совнарком из Петрограда подальше от фронта.
war_commissariat|Наркомвоен Троцкий|Поезд председателя Реввоенсовета два с половиной года почти не остановится.
goelro|План ГОЭЛРО|Кржижановский показывает съезду карту страны, на которой загораются лампочки.
comintern|Коммунистический Интернационал|Делегаты из трёх десятков стран ждут мировой революции к осени.
military_specialists|Военные специалисты|Бывшие полковники командуют, комиссары ставят вторую подпись.
military_opposition|Военная оппозиция|Ворошилов и его товарищи не доверяют золотопогонникам и хотят выборных командиров.
nep|Новая экономическая политика|Продналог вместо развёрстки, на рынках снова есть белый хлеб.
mass_army|Всеобщая воинская повинность|Добровольцев мало, и республика призывает миллионы.
red_cavalry|Пролетарий, на коня!|Конный корпус Будённого вырастает в Первую Конную армию.
armoured_trains|Бронепоезда республики|Путиловский, Сормовский и Коломенский заводы одевают паровозы в броню.
against_denikin|Все на борьбу с Деникиным!|Коммунисты мобилизованы, лучшие дивизии сняты с Урала, латыши стоят под Орлом.
to_warsaw|Даёшь Варшаву!|Тухачевский пишет, что путь мирового пожара лежит через труп белой Польши.
perekop|Перекоп|Бойцы Фрунзе идут вброд через Сиваш, Крым закрыт валом и проволокой.
'''.strip().split('\n'):
    k,a,b=l.split('|'); N[k]=(a,b)
assert set(N)==set(F)
f3=lambda s:'\n'.join(s)
PETROGRAD=city('Санкт-Петербург'); WARSAW=city('Варшава'); RIGA=city('Рига'); BRYANSK=city('Брянск'); KIEV=city('Киев')
MOSCOW=city('Москва','Смоленск') # Smolensk stands in until Moscow is on the map
swap=lambda a,b:f'if = {{ limit = {{ has_idea = {P}{a} }} swap_ideas = {{ remove_idea = {P}{a} add_idea = {P}{b} }} }}'
rem=lambda *a:'\n'.join(f'if = {{ limit = {{ has_idea = {P}{x} }} remove_ideas = {P}{x} }}' for x in a)
unit=lambda s,t,n,x=.3:f'{s} = {{ create_unit = {{ division = "division_template = \\"{t}\\" start_experience_factor = {x} start_equipment_factor = 1" owner = SOV count = {n} }} }}'
M='generic_manpower_bonus'; Q='generic_production_bonus'
# focus: (rewards, icon, filter); opening conditions are in conditions.py
G='GFX_goal_generic_'
R={
'general_mobilization':([rem('slow_mobilization'),ws(.05),xp(10)],'allies_build_infantry','MANPOWER'),
'save_paris':([tidea('save_paris',120,'planning_speed = 0.20',('GER',.10)),opin('FRA',25)],'position_armies','WAR_SUPPORT'),
'galicia_first':([tidea('galicia_first',120,'planning_speed = 0.20',('AUS',.10))],'position_armies','WAR_SUPPORT'),
'caucasus_front':([lambda:tech('caucasus_front','mountaineers_tech'),tidea('caucasus_front',180,'',('TUR',.10)),'hidden_effect = { '+ev(18,60)+' }'],'territory_or_war','RESEARCH'),
'warsaw_ivangorod':([xp(15),tidea('warsaw_ivangorod',120,'army_defence_factor = 0.10'),fort(WARSAW,1)],'fortify_city','ARMY_XP'),
'carpathian_battle':([tidea('carpathian_battle',120,'attrition = 0.10',('AUS',.15)),mp(-80000)],'major_war','WAR_SUPPORT'),
'strategic_defence':([tidea('strategic_defence',240,'army_defence_factor = 0.10; max_dig_in_factor = 0.15; army_attack_factor = -0.10')],'fortify_city','WAR_SUPPORT'),
'straits':([pp(30),ws(.05)],'demand_territory','WAR_SUPPORT'),
'erzurum':([tidea('erzurum',120,'winter_attrition_factor = -0.25',('TUR',.15))],'territory_or_war','WAR_SUPPORT'),
'great_retreat':([tidea('great_retreat',150,'army_speed_factor = 0.10; army_org_factor = 0.05; army_attack_factor = -0.10'),st(-.05)],'position_armies','STABILITY'),
'hold_fortresses':([f'if = {{ limit = {{ controls_state = {WARSAW} }} {fort(WARSAW,2)} }}',tidea('hold_fortresses',150,'army_core_defence_factor = 0.15; army_speed_factor = -0.10')],'fortify_city','WAR_SUPPORT'),
'tsar_stavka':([pidea('tsar_stavka','army_org_factor = 0.05; political_power_factor = -0.10')],'military_sphere','POLITICAL'),
'grand_duke_stavka':([pp(-75),pidea('grand_duke_stavka','army_morale_factor = 0.05; planning_speed = 0.10')],'military_sphere','POLITICAL'),
'rebuild_army':([tidea('rebuild_army',365,'training_time_army_factor = -0.15; army_org_factor = 0.05',pic=M),xp(25)],'allies_build_infantry','ARMY_XP'),
'assault_units':([lambda:tech('assault_units','infantry_weapons'),xp(15)],'special_forces','RESEARCH'),
'brusilov':([tidea('brusilov',120,'breakthrough_factor = 0.10; planning_speed = 0.25',('AUS',.20)),ws(.05)],'major_war','WAR_SUPPORT'),
'western_front_strike':([tidea('western_front_strike',120,'attrition = 0.10',('GER',.15))],'major_war','WAR_SUPPORT'),
'romanian_front':([tidea('romanian_front',365,'army_defence_factor = 0.05'),opin('ROM',50),cp(20)],'position_armies','POLITICAL'),
'campaign_1917':([tidea('campaign_1917',180,'army_attack_factor = 0.10; max_planning = 0.10'),cp(30)],'major_war','WAR_SUPPORT'),
'war_economy':([pp(50),fac(PETROGRAD,'arms_factory')],'construct_mil_factory','INDUSTRY'),
'foreign_orders':([pp(-50),eq('infantry_equipment_0',10000),eq('artillery_equipment_1',300),'custom_effect_tooltip = nd_rus_foreign_orders_tt','hidden_effect = { '+' '.join(ev(10,d) for d in(90,180,270,360))+' }'],'trade','INDUSTRY'),
'state_arsenals':([fac(BRYANSK,'arms_factory',2),fac(PETROGRAD,'arms_factory'),pidea('state_arsenals','production_factory_max_efficiency_factor = 0.05; political_power_factor = -0.05',Q)],'construct_mil_factory','INDUSTRY'),
'private_industry':([fac(MOSCOW,'arms_factory'),fac(MOSCOW,'industrial_complex'),pidea('private_industry','industrial_capacity_factory = 0.05; democratic_drift = 0.02',Q)],'construct_civ_factory','INDUSTRY'),
'rail_order':([swap('rail_crisis_2','rail_crisis_1'),'set_country_flag = nd_rus_rail_order',pidea('rail_order','production_speed_rail_way_factor = 0.15',Q)],'construct_infrastructure','INDUSTRY'),
'aviation':([lambda:tech('aviation','light_air',2),'air_experience = 15'],'build_airforce','RESEARCH'),
'arkhangelsk_port':([eq('infantry_equipment_0',3000)],'construct_naval_dockyard','INDUSTRY'),
'special_council':([swap('shell_hunger_3','shell_hunger_2'),f'add_ideas = {P}shell_council'],'production2','INDUSTRY'),
'zemgor':([pidea('zemgor','attrition = -0.05; supply_consumption_factor = -0.05; democratic_drift = 0.02')],'national_unity','INDUSTRY'),
'murman_railway':([eq('infantry_equipment_0',8000),eq('artillery_equipment_1',400)],'construct_infrastructure','INDUSTRY'),
'shell_program':([swap('shell_hunger_2','shell_hunger_1'),fac(KIEV,'arms_factory',2)],'production','INDUSTRY'),
'evacuate_industry':(['\n'.join(f'if = {{ limit = {{ controls_state = {s} {s} = {{ arms_factory > 0 }} }} {s} = {{ remove_building = {{ type = arms_factory level = 1 }} }} }}' for s in(WARSAW,RIGA)),fac(MOSCOW,'arms_factory',2),pp(-25)],'construct_mil_factory','INDUSTRY'),
'rolling_stock':([rem('rail_crisis_1','rail_crisis_2'),eq('train_equipment_1',50)],'construct_infrastructure','INDUSTRY'),
'heavy_artillery':([rem('shell_hunger_1','shell_hunger_2','shell_hunger_3'),lambda:tech('heavy_artillery','artillery',2),pidea('heavy_artillery','army_artillery_attack_factor = 0.05',Q)],'army_artillery','RESEARCH'),
'motor_plants':([fac(MOSCOW,'industrial_complex'),lambda:tech('motor_plants','motorized_equipment')],'army_motorized','INDUSTRY'),
'grain_levy':([rem('food_crisis'),st(-.03),pidea('grain_levy','consumer_goods_factor = -0.03',Q)],'consumer_goods','STABILITY'),
'free_grain':([rem('food_crisis'),pp(-50),pidea('free_grain','consumer_goods_factor = 0.03',Q)],'trade','STABILITY'),
'sacred_union':([st(.05),ws(.10)],'national_unity','STABILITY'),
'prohibition':([pidea('prohibition','stability_factor = 0.05; consumer_goods_factor = 0.03')],'consumer_goods','STABILITY'),
'keep_vodka':([pidea('keep_vodka','consumer_goods_factor = -0.03; stability_factor = -0.03'),pp(50)],'consumer_goods','POLITICAL'),
'polish_appeal':([mp(30000),st(.02),'set_country_flag = nd_rus_polish_autonomy'],'propaganda','MANPOWER'),
'national_units':(['nd_rus_raise_national_units = yes',pidea('national_units','conscription_factor = 0.03',M)],'allies_build_infantry','MANPOWER'),
'progressive_bloc':([pop('democratic',.10),pp(75)],'national_unity','POLITICAL'),
'prorogue_duma':([pp(100),st(-.05)],'political_pressure','POLITICAL'),
'ministry_of_trust':([st(.05),pidea('ministry_of_trust','political_power_factor = 0.10')],'national_unity','POLITICAL'),
'responsible_ministry':([rem('autocracy'),f'add_ideas = {P}constitutional_monarchy',pop('democratic',.10)],'national_unity','POLITICAL'),
'land_for_soldiers':([ws(.05),pidea('land_for_soldiers','army_morale_factor = 0.05',M),pp(-75)],'propaganda','WAR_SUPPORT'),
'sturmer_cabinet':([pp(120),ws(-.05)],'political_pressure','POLITICAL'),
'okhrana':([pop('communism',-.05),pidea('okhrana','drift_defence_factor = 0.15')],'political_pressure','STABILITY'),
'turkestan_draft':([mp(100000),ev(12,30)],'allies_build_infantry','MANPOWER'),
'remove_rasputin':([st(.03),pp(-25)],'dangerous_deal','STABILITY'),
'petrograd_garrison':(['nd_rus_raise_garrison = yes',cp(-20)],'military_sphere','STABILITY'),
'separate_peace':([ws(-.15),'GER = { country_event = { id = nd_rus.30 } }'],'dangerous_deal','POLITICAL'),
'empire_endured':([st(.10),ws(.05),pp(150)],'national_unity','STABILITY'),
'provisional_government':([pp(100),pop('democratic',.15)],'national_unity','POLITICAL'),
'order_no1':([st(.05),pidea('order_no1','army_org_factor = -0.10')],'propaganda','STABILITY'),
'restore_discipline':([st(-.05),cp(25)],'military_sphere','POLITICAL'),
'war_to_victory':([ws(.05),opin('ENG FRA',25),ev(13,7)],'major_war','WAR_SUPPORT'),
'democratic_peace':([st(.05),opin('ENG FRA',-25),pidea('democratic_peace','army_core_defence_factor = 0.05')],'neutrality_focus','STABILITY'),
'coalition_government':([pp(75)],'national_unity','POLITICAL'),
'shock_battalions':(['nd_rus_raise_shock_battalions = yes',xp(10)],'special_forces','ARMY_XP'),
'june_offensive':([tidea('june_offensive',45,'army_attack_factor = 0.15'),'custom_effect_tooltip = nd_rus_june_tt','hidden_effect = { '+ev(11,45)+' }'],'major_war','WAR_SUPPORT'),
'hold_the_front':([tidea('hold_the_front',180,'army_defence_factor = 0.10; army_attack_factor = -0.15')],'fortify_city','STABILITY'),
'july_days':([pop('communism',-.10),pp(50),'nd_rus_kerensky_premier = yes'],'political_pressure','STABILITY'),
'kornilov':(['nd_rus_kornilov_coup = yes'],'military_sphere','POLITICAL'),
'militarized_rear':([pidea('militarized_rear','industrial_capacity_factory = 0.10; stability_factor = -0.05; supply_consumption_factor = -0.05',Q)],'production2','INDUSTRY'),
'last_offensive':([tidea('last_offensive',120,'army_attack_factor = 0.10; planning_speed = 0.20'),cp(30)],'major_war','WAR_SUPPORT'),
'proclaim_republic':(['set_cosmetic_tag = ND_RUS_REPUBLIC',pp(75)],'national_unity','POLITICAL'),
'land_committees':([st(.05),mp(-50000)],'consumer_goods','STABILITY'),
'constituent_assembly':([rem('dual_power'),f'add_ideas = {P}democratic_republic',pop('democratic',.20)],'national_unity','POLITICAL'),
'october':([pp(100),pop('communism',.20)],'political_pressure','POLITICAL'),
'decree_on_land':([st(.10),pidea('decree_on_land','conscription_factor = 0.05',M)],'political_pressure','STABILITY'),
'decree_on_peace':([ws(-.10),opin('ENG FRA',-50),'custom_effect_tooltip = nd_rus_armistice_tt'],'neutrality_focus','POLITICAL'),
'brest_peace':([st(-.05),'country_event = { id = nd_civ.20 }'],'dangerous_deal','POLITICAL'),
'revolutionary_war':([pidea('revolutionary_war','army_core_defence_factor = 0.15; army_org_factor = -0.10'),'GER = { '+pop('communism',.05)+' }'],'major_war','WAR_SUPPORT'),
'red_army':([rem('order_no1_idea'),xp(30),pidea('red_army','conscription_factor = 0.10; training_time_army_factor = -0.10',M)],'allies_build_infantry','MANPOWER'),
'workers_control':([pp(50),pidea('workers_control','industrial_capacity_factory = -0.05; stability_factor = 0.05',Q)],'production2','INDUSTRY'),
'cheka':([st(.05),pidea('cheka','political_power_factor = 0.10; drift_defence_factor = 0.30')],'political_pressure','STABILITY'),
'war_communism':([pidea('war_communism','industrial_capacity_factory = 0.10; consumer_goods_factor = -0.10; stability_factor = -0.08',Q)],'production2','INDUSTRY'),
'red_terror':([st(.05),ws(.05),pidea('red_terror','conscription_factor = 0.03; stability_factor = 0.05; political_power_factor = -0.05')],'political_pressure','STABILITY'),
'soviet_coalition':([st(.10),pp(-50),pidea('soviet_coalition','stability_factor = 0.10; political_power_factor = -0.15')],'national_unity','POLITICAL'),
'food_levy':([rem('food_crisis'),pidea('food_levy','supply_consumption_factor = -0.10; conscription_factor = -0.03',M)],'consumer_goods','INDUSTRY'),
'vsnkh':([fac(city('Тула'),'arms_factory'),fac(city('Москва'),'arms_factory')],'construct_mil_factory','INDUSTRY'),
'moscow_capital':([f"if = {{ limit = {{ controls_state = {city('Москва')} }} set_capital = {{ state = {city('Москва')} }} }}",pp(50),st(.03)],'national_unity','POLITICAL'),
'war_commissariat':([cp(40),swap_or('soldier_committees','army_org_factor = 0.10; planning_speed = 0.10')],'military_sphere','ARMY_XP'),
'goelro':([tech('goelro','electronics',2),fac(city('Санкт-Петербург'),'industrial_complex'),fac(city('Москва'),'industrial_complex')],'electrification','RESEARCH'),
'comintern':([pp(75),pidea('comintern','war_support_factor = 0.05; political_power_factor = 0.05')],'propaganda','WAR_SUPPORT'),
'military_specialists':([xp(30),pidea('military_specialists','army_org_factor = 0.08; planning_speed = 0.15; max_planning_factor = 0.10',M)],'military_sphere','ARMY_XP'),
'military_opposition':([ws(.05),pidea('military_opposition','army_morale_factor = 0.15; army_attack_factor = 0.05; planning_speed = -0.15',M)],'political_pressure','ARMY_XP'),
'nep':([rem('war_communism_idea','food_levy_idea','food_crisis'),st(.15),pidea('nep','consumer_goods_factor = -0.10; production_speed_buildings_factor = 0.15',Q)],'trade','STABILITY'),
'mass_army':([mp(250000),pidea('mass_army','conscription_factor = 0.15; training_time_army_factor = -0.10',M),'custom_effect_tooltip = nd_rus_red_regiments_tt','hidden_effect = { nd_rus_raise_red_army = yes }'],'allies_build_infantry','MANPOWER'),
'red_cavalry':(['custom_effect_tooltip = nd_rus_red_cavalry_tt','hidden_effect = { nd_rus_raise_red_cavalry = yes }',pidea('red_cavalry','cavalry_attack_factor = 0.15; army_speed_factor = 0.05',M)],'special_forces','ARMY_XP'),
'armoured_trains':([eq('train_equipment_1',30),eq('artillery_equipment_1',200),tidea('armoured_trains',540,'army_artillery_attack_factor = 0.10',pic=Q)],'army_artillery','INDUSTRY'),
'against_denikin':([tidea('against_denikin',240,'army_speed_factor = 0.10; planning_speed = 0.15',('WRS',.25)),ws(.05)],'major_war','WAR_SUPPORT'),
'to_warsaw':([tidea('to_warsaw',180,'army_speed_factor = 0.20; supply_consumption_factor = 0.10',('POL',.20)),ws(.05)],'major_war','WAR_SUPPORT'),
'perekop':([tidea('perekop',180,'army_attack_factor = 0.10',('WRS',.25)),xp(25)],'territory_or_war','WAR_SUPPORT'),
}
assert set(R)==set(F),set(F)^set(R)
assert set(COND)<=set(F),set(COND)-set(F)
loc.update(TIPS)
def crisis(t,l):
    out=[]
    for nm,v in(('tension',t),('trust',l)):
        if v:
            k=f"nd_rus_{nm}_{'up' if v>0 else 'down'}_{abs(v)}"
            loc[k]=('Революционное напряжение: ' if nm=='tension' else 'Доверие армии: ')+('§R' if (v>0)==(nm=='tension') else '§G')+('+' if v>0 else '−')+f'{abs(v)}§!'
            out.append('custom_effect_tooltip = '+k)
    if out:
        s='hidden_effect = {\n'
        s+=f'set_temp_variable = {{ nd_tension_change = {t} }}\nset_temp_variable = {{ nd_trust_change = {l} }}\nnd_rus_change_crisis = yes\n}}'
        out.append(s)
    return out
def pretty(s):
    out=[];d=0
    for ln in s.split('\n'):
        ln=ln.strip()
        if ln.startswith('}'): d-=1
        out.append('\t'*d+ln if ln else '')
        n=ln.split('#')[0]; d+=n.count('{')-n.count('}')+(1 if ln.startswith('}') else 0)
    assert d==0,(d,s[:300]); return '\n'.join(out)+'\n'
def w(p,s,bom=False):
    p=O+'/'+p; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8-sig' if bom else 'utf-8',newline='\n').write(s)
s='''# Generated from the design document. Loaded for SOV by load_focus_tree in nd_1914_effects.txt.
focus_tree = {
id = nd_rus_focus_tree
country = {
factor = 0
}
default = no
continuous_focus_position = { x = 50 y = 1400 }
initial_show_position = { x = 16 y = 0 }
'''
for k,f in F.items():
    rw,ic,fl=R[k]; loc[P+k]=N[k][0]; loc[P+k+'_desc']=N[k][1]
    if P+k+'_idea' in I: loc[P+k+'_idea']=N[k][0]; loc[P+k+'_idea_desc']=N[k][1]
    s+=f"\nfocus = {{\nid = {P}{k}\nicon = {G}{ic}\nx = {f['x']}\ny = {f['y']}\ncost = {f['d']//7}\n"
    for g in f['pre']: s+='prerequisite = { '+' '.join(f'focus = {P}{p}' for p in g)+' }\n'
    if f['ex']: s+='mutually_exclusive = { '+' '.join(f'focus = {P}{e}' for e in f['ex'])+' }\n'
    a=[]
    if f['x']<36: a.append('NOT = { has_country_flag = nd_rus_february_happened }')
    elif f['x']<=42: a+=['has_country_flag = nd_rus_february_happened','NOT = { has_country_flag = nd_rus_october_happened }']
    else: a.append('has_country_flag = nd_rus_october_happened')
    a+=[c for c,_ in COND.get(k,())]
    s+='available = {\n'+'\n'.join(a)+'\n}\n'
    s+=f'search_filters = {{ FOCUS_FILTER_{fl} }}\n'
    s+='ai_will_do = {\nbase = '+('10' if k in hist else '5')+'\n'
    if k not in hist:
        s+='modifier = {\nfactor = 0\nis_historical_focus_on = yes\n'
        if k in AI_FALLBACK: s+='NOT = {\nAND = {\n'+AI_FALLBACK[k]+'\n}\n}\n'
        s+='}\n'
    s+='}\ncompletion_reward = {\n'+'\n'.join((r() if callable(r) else r) for r in rw)+'\n'+'\n'.join(crisis(f['t'],f['l']))+'\n}\n}\n'
s+='}'
w('common/national_focus/nd_rus_focus.txt',pretty(re.sub(r'\n\n+(?!focus)','\n',s)))
# ideas
s='ideas = {\ncountry = {\n'
for k,(m,t,p) in I.items():
    s+=f'{k} = {{\npicture = {p}\nallowed = {{ always = no }}\nallowed_civil_war = {{ always = yes }}\nremoval_cost = -1\n'
    if m: s+='modifier = {\n'+m.replace('; ','\n')+'\n}\n'
    if t: s+=f'targeted_modifier = {{ tag = {t[0]} attack_bonus_against = {t[1]:.2f} }}\n'
    s+='}\n'
w('common/ideas/nd_rus_ideas.txt',pretty(s+'}\n}'))
w('common/opinion_modifiers/nd_rus_opinion_modifiers.txt',pretty('opinion_modifiers = {\n'+'\n'.join(f'{k} = {{ value = {v} }}' for k,v in ops.items())+'\n}'))
days=lambda y,m,d,start=date(1914,8,6):(date(y,m,d)-start).days
sched=[(5,1917,3,8),(6,1917,11,7)] # the two revolution checks; other events follow the course of the war
LVOV=city('Львов')
MONTHS=lambda n:f'check_variable = {{ nd_rus_war_months > {n} }}'
def either(*c): return 'OR = {\n'+'\n'.join(('AND = {\n'+x[0]+'\n}') if x[0].count('=')>2 and not x[0].startswith('OR') else x[0] for x in c)+'\n}'
def once(flag,n,*limit): return f'if = {{\nlimit = {{\nNOT = {{ has_country_flag = nd_rus_{flag} }}\n'+'\n'.join(limit)+f'\n}}\nset_country_flag = nd_rus_{flag}\n{ev(n)}\n}}'
eff=f'''# Crisis of the Russian Empire: variables, monthly change, revolutions.
# nd_rus_setup and one of the schedules are called once at the start (scope: SOV).

nd_rus_setup = {{
set_variable = {{ nd_rus_tension = 20 }}
set_variable = {{ nd_rus_army_trust = 65 }}
set_variable = {{ nd_rus_war_months = 0 }}
add_ideas = {{ {P}autocracy {P}slow_mobilization {P}shell_hunger_1 {P}rail_crisis_1 }}
}}
{chr(10).join(f"# days are counted from {start}{chr(10)}nd_rus_schedule_{start.year} = {{{chr(10)}" + chr(10).join(f"{ev(n,days(y,m,d,start))} # {d}.{m}.{y}" for n,y,m,d in sched) + chr(10)+"}" for start in (date(1914,8,6),date(1916,1,1),date(1917,3,1)))}

# Input: temp variables nd_tension_change and nd_trust_change
nd_rus_change_crisis = {{
add_to_variable = {{ nd_rus_tension = nd_tension_change }}
add_to_variable = {{ nd_rus_army_trust = nd_trust_change }}
clamp_variable = {{ var = nd_rus_tension min = 0 max = 100 }}
clamp_variable = {{ var = nd_rus_army_trust min = 0 max = 100 }}
set_temp_variable = {{ nd_tension_change = 0 }}
set_temp_variable = {{ nd_trust_change = 0 }}
nd_rus_update_army_decay = yes
}}

nd_rus_update_army_decay = {{
if = {{
limit = {{ check_variable = {{ nd_rus_army_trust < 20 }} }}
{rem('army_decay_1')}
if = {{ limit = {{ NOT = {{ has_idea = {P}army_decay_2 }} }} add_ideas = {P}army_decay_2 }}
}}
else_if = {{
limit = {{ check_variable = {{ nd_rus_army_trust < 40 }} }}
{rem('army_decay_2')}
if = {{ limit = {{ NOT = {{ has_idea = {P}army_decay_1 }} }} add_ideas = {P}army_decay_1 }}
}}
else = {{
{rem('army_decay_1','army_decay_2')}
}}
}}

nd_rus_monthly = {{
set_temp_variable = {{ nd_tension_change = 0 }}
set_temp_variable = {{ nd_trust_change = -2 }}
if = {{
limit = {{ has_country_flag = nd_rus_october_happened }}
set_temp_variable = {{ nd_tension_change = 0 }}
add_to_variable = {{ nd_rus_soviet_months = 1 }}
}}
else_if = {{
limit = {{ has_country_flag = nd_rus_february_happened }}
set_temp_variable = {{ nd_tension_change = 6 }}
}}
else = {{
if = {{
limit = {{ date > 1915.12.31 }}
set_temp_variable = {{ nd_tension_change = 3 }}
}}
else = {{
set_temp_variable = {{ nd_tension_change = 1 }}
}}
if = {{
limit = {{ date > 1915.2.28 NOT = {{ has_completed_focus = {P}special_council }} }}
add_to_temp_variable = {{ nd_tension_change = 1 }}
}}
if = {{
limit = {{ date > 1916.6.30 NOT = {{ has_completed_focus = {P}rolling_stock }} }}
add_to_temp_variable = {{ nd_tension_change = 1 }}
}}
if = {{
limit = {{ has_idea = {P}food_crisis }}
add_to_temp_variable = {{ nd_tension_change = 2 }}
}}
}}
if = {{
limit = {{ date > 1915.2.28 NOT = {{ has_completed_focus = {P}shell_program }} }}
add_to_temp_variable = {{ nd_trust_change = -1 }}
}}
nd_rus_change_crisis = yes
if = {{ limit = {{ has_war = yes }} add_to_variable = {{ nd_rus_war_months = 1 }} }}
nd_rus_check_front = yes
nd_rus_check_rear = yes
}}

# Events that follow the control of states. Called when a state changes hands and every month.
nd_rus_check_front = {{
if = {{
limit = {{ NOT = {{ has_country_flag = nd_rus_february_happened }} }}
{once('lvov_taken',14,f'has_war_with = AUS controls_state = {LVOV}')}
{once('warsaw_lost',3,f'NOT = {{ controls_state = {WARSAW} }}')}
{once('salient_broken',15,either((f'has_country_flag = nd_rus_lvov_taken NOT = {{ controls_state = {LVOV} }}',),lost('Варшава','Ивангород','Люблин','Ломжа','Белосток')))}
}}
}}

# Events that follow losses, supply and the length of the war.
nd_rus_check_rear = {{
if = {{
limit = {{ NOT = {{ has_country_flag = nd_rus_february_happened }} }}
{once('shell_crisis',1,'OR = { '+MONTHS(3)+' casualties_k > 300 }')}
{once('rail_crisis',7,f'has_idea = {P}rail_crisis_1 NOT = {{ has_country_flag = nd_rus_rail_order }}',either((MONTHS(12),),lost('Вильно','Брест-Литовск','Варшава')))}
{once('duma_crisis',17,'has_country_flag = nd_rus_shell_crisis',f'OR = {{ {MONTHS(10)} AND = {{ {MONTHS(6)} has_country_flag = nd_rus_salient_broken }} }}')}
{once('command_crisis',16,'has_country_flag = nd_rus_duma_crisis',either((MONTHS(14),),lost('Варшава','Ковно','Брест-Литовск')))}
{once('bread_crisis',8,f'OR = {{ {MONTHS(25)} AND = {{ {MONTHS(12)} has_idea = {P}rail_crisis_2 {lost("Киев","Полтава","Екатеринослав","Херсон")[0]} }} }}')}
}}
}}

nd_rus_raise_national_units = {{
if = {{
limit = {{ controls_state = {RIGA} }}
{unit(RIGA,'Strelkovyi Polk',4)}
}}
else = {{
{unit(PETROGRAD,'Strelkovyi Polk',4)}
}}
}}

nd_rus_raise_garrison = {{
{unit(PETROGRAD,'Pekhotnyi Polk',8,.5)}
}}

nd_rus_raise_shock_battalions = {{
{unit(PETROGRAD,'Strelkovyi Polk',4,.5)}
}}

# The capital and the towns behind the southern front; a lost town sends nobody.
nd_rus_raise_red_army = {{
{chr(10).join(f"if = {{ limit = {{ controls_state = {city(n)} }} {chr(10)}{unit(city(n),'Krasnoarmeyskiy Polk',k,.25)}{chr(10)}}}" for n,k in (('Москва',12),('Курск',10),('Тула',8)))}
}}

nd_rus_raise_red_cavalry = {{
{chr(10).join(f"if = {{ limit = {{ controls_state = {city(n)} }} {chr(10)}{unit(city(n),'Krasnaya Konnaya Brigada',k,.4)}{chr(10)}}}" for n,k in (('Елец',6),('Старый Оскол',4)))}
}}

nd_rus_february = {{
set_country_flag = nd_rus_february_happened
{rem('autocracy','constitutional_monarchy','tsar_stavka_idea','grand_duke_stavka_idea','okhrana_idea')}
add_ideas = {P}dual_power
promote_character = ND_lvov
set_politics = {{ ruling_party = democratic elections_allowed = no }}
set_cosmetic_tag = ND_RUS_PROVISIONAL
set_variable = {{ nd_rus_tension = 50 }}
set_temp_variable = {{ nd_tension_change = 0 }}
set_temp_variable = {{ nd_trust_change = -5 }}
nd_rus_change_crisis = yes
}}

nd_rus_kerensky_premier = {{
promote_character = ND_kerensky
}}

# A higher army trust leaves fewer rebels.
nd_rus_kornilov_coup = {{
set_country_flag = nd_rus_kornilov_victory
{rem('dual_power')}
promote_character = ND_kornilov
set_party_name = {{ ideology = fascism long_name = ND_KORNILOV_PARTY name = ND_KORNILOV_PARTY }}
add_popularity = {{ ideology = fascism popularity = 0.30 }}
set_politics = {{ ruling_party = fascism elections_allowed = no }}
if = {{
limit = {{ check_variable = {{ nd_rus_army_trust > 39 }} }}
start_civil_war = {{ ideology = communism size = 0.2 }}
}}
else_if = {{
limit = {{ check_variable = {{ nd_rus_army_trust > 19 }} }}
start_civil_war = {{ ideology = communism size = 0.35 }}
}}
else = {{
start_civil_war = {{ ideology = communism size = 0.5 }}
}}
}}

nd_rus_october = {{
set_country_flag = nd_rus_october_happened
set_variable = {{ nd_rus_soviet_months = 0 }}
{rem('dual_power')}
promote_character = ND_lenin
add_popularity = {{ ideology = communism popularity = 0.20 }}
set_politics = {{ ruling_party = communism elections_allowed = no }}
set_cosmetic_tag = ND_RUS_SOVIET
nd_civ_start = yes
}}

nd_rus_leave_war = {{
nd_civ_leave_entente = yes
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in('GER','AUS','TUR','BUL'))}
}}'''
w('common/scripted_effects/nd_rus_effects.txt',pretty(eff))
w('common/on_actions/nd_rus_on_actions.txt',pretty('''on_actions = {
on_monthly_SOV = {
effect = {
if = {
limit = { has_global_flag = nd_scenario_1914 }
nd_rus_monthly = yes
}
}
}
# ROOT is the new controller, FROM the old one
on_state_control_changed = {
effect = {
if = {
limit = {
has_global_flag = nd_scenario_1914
OR = {
tag = SOV
FROM = { tag = SOV }
}
}
SOV = { nd_rus_check_front = yes }
}
}
}
}'''))
# events
E=[]
def cev(n,title=None,desc=None,opts=(),imm='',hidden=False):
    s=f'country_event = {{\nid = nd_rus.{n}\n'
    if hidden: s+='hidden = yes\nis_triggered_only = yes\nimmediate = {\n'+imm+'\n}\n}'
    else:
        s+=f'title = nd_rus.{n}.t\ndesc = nd_rus.{n}.d\nis_triggered_only = yes\n'
        loc[f'nd_rus.{n}.t']=title; loc[f'nd_rus.{n}.d']=desc
        if imm: s+='immediate = {\n'+imm+'\n}\n'
        for c,(txt,e,ai) in zip('abc',opts):
            loc[f'nd_rus.{n}.{c}']=txt; s+=f'\noption = {{\nname = nd_rus.{n}.{c}\nai_chance = {{ base = {ai} }}\n{e}\n}}\n'
        s+='}'
    E.append(s)
C=lambda t,l:'\n'.join(crisis(t,l))
nofeb='NOT = { has_country_flag = nd_rus_february_happened }'
cev(1,'Снарядный голод','Запас снарядов, рассчитанный на короткую войну, израсходован за первые месяцы боёв. Командиры батарей получают приказ беречь каждый выстрел.',[('Орудия замолкают',swap('shell_hunger_1','shell_hunger_3'),1)])
cev(7,'Кризис на железных дорогах','Беженцы, эвакуация и военные эшелоны забили узловые станции. Грузы для фронта стоят неделями.',[('Составы стоят',swap('rail_crisis_1','rail_crisis_2'),1)])
cev(3,'Падение Варшавы','Русские войска оставили Варшаву. В Думе требуют назвать виновных.',[('Тяжёлая утрата',C(5,0),1)])
cev(8,'Хлебные очереди','Крестьяне придерживают зерно, вагонов не хватает, и у булочных Петрограда с ночи стоят очереди.',[('Хлеба!',f'add_ideas = {P}food_crisis',1)])
cev(5,None,None,(),f'if = {{ limit = {{ check_variable = {{ nd_rus_tension > 49 }} }} {ev(20)} }}\nelse = {{ {ev(21)} }}',True)
cev(20,'Февральская революция','Забастовка в Петрограде переросла в восстание, запасные батальоны перешли на сторону толпы. Царь отрёкся от престола, власть берёт комитет Думы, а рядом заседает Совет.',[('Старого порядка больше нет','nd_rus_february = yes',1)])
cev(21,'Беспорядки улеглись','Очереди и забастовки не стали восстанием: гарнизон остался верен, а хлеб подвезли вовремя.',[('Трон устоял','set_country_flag = nd_rus_february_averted',1)])
cev(6,None,None,(),f'if = {{\nlimit = {{ has_country_flag = nd_rus_february_happened NOT = {{ has_country_flag = nd_rus_kornilov_victory }} }}\nif = {{ limit = {{ check_variable = {{ nd_rus_tension > 49 }} }} {ev(22)} }}\nelse = {{ {ev(23)} }}\n}}',True)
cev(22,'Октябрьский переворот','Военно-революционный комитет занял мосты, вокзалы и телеграф. Ночью пал Зимний дворец.',[('Вся власть Советам','nd_rus_october = yes',1)])
cev(23,'Большевики отступают','Гарнизон не поддержал выступление, и восстание отложили. Страна готовится к выборам.',[('К Учредительному собранию','set_country_flag = nd_rus_october_averted\n'+pop('communism',-.10),1)])
cev(10,None,None,(),f"if = {{ limit = {{ {nofeb} }} {eq('infantry_equipment_0',3000)} }}",True)
cev(11,'Провал июньского наступления','Первые дни принесли успех, но резервы отказались сменять передовые полки. Противник ответил контрударом.',[('Полки уходят с позиций',f'set_country_flag = nd_rus_june_failed\nadd_timed_idea = {{ idea = {P}june_failure days = 90 }}',1)])
cev(12,'Восстание в Туркестане','Указ о призыве на тыловые работы поднял степь: жгут списки призывников, нападают на чиновников.',[('Послать войска',f'add_timed_idea = {{ idea = {P}turkestan_revolt days = 180 }}\n'+cp(-15),70),('Приостановить призыв',mp(-60000)+'\n'+pp(-50),30)])
cev(13,'Апрельский кризис','Нота Милюкова попала в газеты. На улицах Петрограда требуют мира и отставки министра.',[('Милюков уходит в отставку',pp(-50),80),('Министр остаётся',st(-.05)+'\n'+C(5,0),20)],'set_country_flag = nd_rus_april_crisis')
cev(14,'Взятие Львова','Русские войска вошли в столицу Галиции. Юго-Западный фронт просит разрешения идти к карпатским перевалам.',[('К перевалам!',ws(.03)+'\n'+C(-2,3),1)])
cev(15,'Прорыв в Польше','Противник прорвал фронт, и армиям в Польше грозит окружение. Ставка решает, отходить или держать крепости.',[('Решать нужно сейчас',C(0,-3),1)])
cev(16,'Вопрос о Верховном командовании','Неудачи и усталость от войны ударили по Ставке. При дворе советуют царю самому возглавить армию, министры умоляют его этого не делать.',[('Слово за государем',pp(-15),1)])
cev(17,'Дума требует перемен','Снарядов нет, потери растут, и думское большинство требует созвать заседания, допустить общество к снабжению армии и сменить министров.',[('Депутатов придётся выслушать',C(2,0),1)])
cev(18,'Сарыкамыш','Энвер-паша повёл армию через заснеженные перевалы и потерял её в горах. Кавказская армия может наступать.',[('Путь на Эрзерум открыт','set_country_flag = nd_rus_sarikamish\n'+xp(10),1)])
cev(30,'Предложение из Петрограда','Русский двор тайно предлагает выйти из войны на прежних границах. Освободятся десятки дивизий.',[('Принять мир',"FROM = { nd_rus_leave_war = yes country_event = { id = nd_rus.32 } }",80),('Отказать',"FROM = { country_event = { id = nd_rus.33 } }",20)])
cev(31,'Мир в Брест-Литовске','Советская делегация готова подписать мир и уступить западные губернии.',[('Продиктовать условия',"FROM = { nd_rus_leave_war = yes nd_civ_brest_borders = yes country_event = { id = nd_rus.34 } }",95),('Продолжать наступление',"FROM = { country_event = { id = nd_rus.33 } }",5)])
cev(32,'Сепаратный мир подписан','Берлин принял условия. Для России война окончена, для союзников это измена.',[('Мир любой ценой',opin('ENG FRA',-50),1)])
cev(33,'Берлин отвергает мир','Германия считает, что возьмёт больше силой.',[('Война продолжается',pp(50),1)])
cev(34,'Мир подписан','Польша, Литва, Прибалтика, Финляндия и Украина потеряны. Взамен получена передышка.',[('Нам нужна передышка',pp(50)+'\ncountry_event = { id = nd_civ.7 days = 10 }',1)])
w('events/nd_rus_events.txt',pretty('add_namespace = nd_rus\n\n'+'\n\n'.join(E)))
# characters
s='characters = {\n'
for k,nm,ideo in(('lvov','Георгий Львов','liberalism'),('kerensky','Александр Керенский','socialism'),('kornilov','Лавр Корнилов','fascism_ideology'),('lenin','Владимир Ленин','leninism')):
    gens=[g for g in generals.PEOPLE if g['key']=='ND_'+k] # Kornilov commands troops before 1917
    army=generals.army_portrait('ND_'+k) if gens else ''; role=''.join(map(generals.military_role,gens))
    loc['ND_'+k]=nm; s+=f'ND_{k} = {{\nname = ND_{k}\nportraits = {{\n{generals.civilian_portrait('ND_'+k)}{army}}}\ncountry_leader = {{\nideology = {ideo}\ntraits = {{ }}\nexpire = "1965.1.1.1"\nid = -1\n}}\n{role}}}\n'
w('common/characters/nd_rus_characters.txt',pretty(s+'}'))
# decisions
w('common/decisions/categories/nd_rus_categories.txt',pretty('''nd_rus_crisis_category = {
icon = generic_political_actions
allowed = { original_tag = SOV }
visible = { has_global_flag = nd_scenario_1914 }
visible_when_empty = yes
priority = 100
}'''))
w('common/decisions/nd_rus_decisions.txt',pretty(f'''nd_rus_crisis_category = {{
nd_rus_armistice = {{
icon = generic_political_discourse
allowed = {{ original_tag = SOV }}
visible = {{ has_completed_focus = {P}decree_on_peace }}
available = {{ has_war_with = GER }}
cost = 25
fire_only_once = yes
ai_will_do = {{ base = 10 }}
complete_effect = {{
nd_civ_armistice = yes
}}
}}
}}'''))
loc.update({'nd_rus_crisis_category':'Положение империи','nd_rus_crisis_category_desc':'Революционное напряжение: [?nd_rus_tension|0] из 100\\nДоверие армии: [?nd_rus_army_trust|0] из 100\\n\\n8 марта 1917 года при напряжении 50 и выше начнётся революция. Доверие ниже 40 разлагает армию.',
'nd_rus_armistice':'Перемирие','nd_rus_armistice_desc':'Остановить бои на 90 дней, пока идут переговоры.','nd_rus_armistice_tt':'Открывается решение §Y«Перемирие»§!',
'nd_rus_foreign_orders_tt':'Каждые 90 дней, всего четыре раза, приходит ещё 3000 винтовок','nd_rus_red_regiments_tt':'Появляются до 30 красных полков у Москвы, Курска и Тулы','nd_rus_red_cavalry_tt':'Появляются до 10 бригад красной конницы',
'nd_rus_june_tt':'Через 45 дней наступление выдохнется: организация −15% на 90 дней',
'ND_KORNILOV_PARTY':'Ставка','nd_rus_opinion_plus_25':'Союзнический долг','nd_rus_opinion_plus_50':'Братья по оружию','nd_rus_opinion_minus_25':'Сомнения в союзнике','nd_rus_opinion_minus_50':'Измена союзникам',
'nd_rus_historical_plan':'Российская империя, исторический путь','nd_rus_historical_plan_desc':'Порядок фокусов для исторической партии.'})
for k,a,adj in(('PROVISIONAL','Россия','Российский'),('REPUBLIC','Российская республика','Российский'),('SOVIET','Советская Россия','Советский')):
    loc.update({f'ND_RUS_{k}':a,f'ND_RUS_{k}_DEF':a,f'ND_RUS_{k}_ADJ':adj})
w('common/ai_strategy_plans/nd_rus_plans.txt',pretty('nd_rus_historical_plan = {\nname = nd_rus_historical_plan\ndesc = nd_rus_historical_plan_desc\nenable = {\noriginal_tag = SOV\nhas_global_flag = nd_scenario_1914\nis_historical_focus_on = yes\n}\nai_national_focuses = {\n'+'\n'.join(P+h for h in hist)+'\n}\nweight = {\nfactor = 1.0\n}\n}'))
for k,v in loc.items(): assert '"' not in v,k
w('localisation/russian/nd_rus_focus_l_russian.yml','l_russian:\n'+''.join(f' {k}: "{v}"\n' for k,v in loc.items()),True)
# flags (uncompressed 32-bit TGA, bottom-up, BGRA)
def flag(n,bands):
    for sub,W,H in(('',82,52),('medium/',41,26),('small/',10,7)):
        d=b''.join(bytes(bands[min(len(bands)-1,(H-1-r)*len(bands)//H)][::-1])*0+b''.join(bytes((*bands[min(len(bands)-1,(H-1-r)*len(bands)//H)][::-1],255)) for _ in range(W)) for r in range(H))
        p=f'{O}/gfx/flags/{sub}{n}.tga'; os.makedirs(os.path.dirname(p),exist_ok=True)
        open(p,'wb').write(bytes([0,0,2,0,0,0,0,0])+struct.pack('<HHHH',0,0,W,H)+bytes([32,8])+d)
tri=[(255,255,255),(0,57,166),(213,43,30)]
flag('ND_RUS_PROVISIONAL',tri); flag('ND_RUS_REPUBLIC',tri); flag('ND_RUS_SOVIET',[(190,20,20)])
print(len(F),'focuses',len(I),'ideas',len(E),'events',len(loc),'loc')
# table of focuses
import csv
with open(ROOT+'/data/nd_rus_focuses.csv','w',encoding='utf-8-sig',newline='') as f_:
    t=csv.writer(f_,lineterminator='\n'); t.writerow('id,x,y,cost,days,prerequisite_and_groups,mutually_exclusive,start_condition,tension,army_trust,historical_ai'.split(','))
    for k,f in F.items():
        t.writerow([P+k,f['x'],f['y'],f['d']//7,f['d'],' AND '.join('('+' OR '.join(P+p for p in g)+')' for g in f['pre']),' '.join(P+e for e in f['ex']),'; '.join(x for _,x in COND.get(k,())),f['t'],f['l'],int(k in hist)])
