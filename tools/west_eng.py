"""Focus tree of the British Empire, Western Front."""
from focus_lib import *

T = Tree('ENG', 'Британская империя', 'strain', 'Напряжение империи', True, 5, 12)
T.closed_by = 'nd_eng_peace'
T.crisis_text = ('Напряжение растёт каждый месяц войны: добровольцы кончаются, хлеб везут мимо подводных лодок, Ирландия ждёт обещанного. '
                 'От 45 страна ворчит, от 70 трещит. На четвёртом году войны при напряжении 88 и выше кабинет выйдет из войны.')

# ---- national spirits
T.idea('old_contemptibles', 'Презренная маленькая армия', 'Профессионалы делают пятнадцать прицельных выстрелов в минуту. Их сто тысяч, и пополнить их некем.',
       'army_defence_factor = 0.15; army_org_factor = 0.10; conscription_factor = -0.20; training_time_army_factor = 0.20', MEN, start=True)
T.idea('command_of_the_sea', 'Господство на море', 'Гранд-Флит стоит в Скапа-Флоу. Всё, что плывёт к берегам Европы, плывёт с его разрешения.',
       'consumer_goods_factor = -0.03; war_support_factor = 0.05; local_resources_factor = 0.05', WORK, start=True)
T.idea('small_war', 'Дела идут как обычно', 'Магазины открыты, скачки не отменены, заводы делают велосипеды.', 'industrial_capacity_factory = -0.15; stability_factor = 0.05', WORK, start=True)
T.idea('new_armies', 'Новые армии', 'Приятели с одной улицы записались вместе, вместе учатся и вместе пойдут в атаку.', 'conscription_factor = 0.10; army_morale_factor = 0.05; army_defence_factor = 0.05', MEN)
T.idea('grumbling', 'Ворчание', 'Очереди, рост цен и списки погибших на две газетные страницы.', 'stability_factor = -0.05; industrial_capacity_factory = -0.03')
T.idea('cracking', 'Империя трещит', 'Забастовки на Клайде, мятеж в Дублине, лодки в проливе.', 'stability_factor = -0.12; war_support_factor = -0.10; industrial_capacity_factory = -0.08; conscription_factor = -0.10', WORK)
T.idea('ireland', 'Ирландский вопрос', 'После казней в Килменхэме даже те, кто смеялся над восстанием, сняли шляпы.', 'conscription_factor = -0.03; stability_factor = -0.04', MEN)
T.idea('uboats', 'Лодки у берегов', 'Каждый четвёртый пароход, вышедший в океан, не возвращается.', 'consumer_goods_factor = 0.05; local_resources_factor = -0.10; supply_consumption_factor = 0.05', WORK)
T.two_levels(('grumbling', 45), ('cracking', 70))
T.monthly = f'''set_temp_variable = {{ nd_eng_change = 1 }}
{when(T.after(18), 'add_to_temp_variable = { nd_eng_change = 1 }')}
{when('has_idea = ND_ENG_uboats', 'add_to_temp_variable = { nd_eng_change = 1 }')}
{when('NOT = { FRA = { controls_state = ' + str(city('Кале')) + ' } }', 'add_to_temp_variable = { nd_eng_change = 1 }')}'''

# ---- events that open focuses
MONS = T.once('mons', 1, T.after(1), 'Отступление от Монса',
    'Двести миль за тринадцать дней. Солдаты спят на ходу, у Ле-Като целый корпус остановился и дал бой, потому что идти дальше уже не мог.',
    [('Ещё не конец', ws(.02), 1)], picture='british_train')
SHELLS = T.once('shell_scandal', 2, T.after(9), 'Снарядный скандал',
    'Полковник Репингтон телеграфирует в «Таймс»: атака провалилась, потому что не было фугасных снарядов. Лорд Нортклифф печатает это на первой странице.',
    [('Кабинет не переживёт этой недели', lines(pp(-25), T.change(2)), 1)], picture='ypres_gun')
VOLUNTEERS = T.once('volunteers', 3, T.after(16), 'Добровольцы кончились',
    'За год записалось два с половиной миллиона. Теперь на призывных пунктах пусто, а лорд Дерби насчитал шестьсот пятьдесят тысяч холостяков, которые просто не пришли.',
    [('Спор о призыве расколет либералов', pp(-15), 1)], picture='london_crowd')
EASTER = T.once('easter', 4, T.after(20), 'Пасхальное восстание',
    'Отряд Патрика Пирса занял почтамт в Дублине и читает прохожим декларацию независимости. Через неделю от улицы остались одни стены.',
    [('Расстрелять вожаков', lines('add_ideas = ND_ENG_ireland', T.change(3)), 60), ('Помиловать', lines(stab(-.03), pp(-30)), 40)])
SOMME = T.once('somme_day', 5, T.after(23), 'Первый день на Сомме',
    'Батальоны приятелей вышли из окопов ровной линией. К вечеру выбыло пятьдесят семь тысяч человек. На некоторых улицах Лидса и Аккрингтона занавешены все окна.',
    [('Продолжать наступление', lines(T.change(3), mp(-50000), xp(25)), 1)], picture='somme_wood')
UBOATS = T.once('uboat_war', 6, any_of(T.after(30), 'GER = { has_country_flag = nd_ger_america }'), 'Хлеба на шесть недель',
    'Адмирал Джеллико показывает американцу Симсу графики потерь и говорит, что войну не продолжить, если так пойдёт дальше.',
    [('Искать противоядие', 'add_ideas = ND_ENG_uboats', 1)])
MANPOWER = T.once('manpower', 7, T.after(41), 'Последние резервы',
    'Дивизии сокращены с двенадцати батальонов до девяти. Хейг просит шестьсот тысяч человек, премьер отвечает, что пошлёт их, когда узнает, на что их потратят.',
    [('Спор штабов и кабинета', pp(-20), 1)], picture='peronne')
T.once('peace', 8, lines(T.after(37), T.level(88)), 'Письмо лорда Лансдауна победило',
    'Кабинет пал. Новое правительство согласно с маркизом: империя не переживёт ещё одного года такой победы.',
    [('Выйти из войны', 'nd_west_britain_peace = yes', 90), ('Собрать новую коалицию', lines(T.change(-10), stab(-.10)), 10)], picture='london_crowd')
T.decision('kings_pledge', 'Обет короля', 'Георг V не пьёт до конца войны и зовёт подданных последовать примеру. Следуют не все.', 50, T.change(-4), 120)

GER = T.war('GER', 'Германия')
FRANCE = T.tip('Франция воюет вместе с нами', 'is_in_faction_with = FRA')
def give(tag, effect): return f'if = {{ limit = {{ country_exists = {tag} }} {tag} = {{ {effect} }} }}'
f = T.focus
# ---------------------------------------------------------------- war on land
f('war_book', 5, 0, 1, '', '', 'Военная книга', 'Телеграммы написаны заранее, осталось вписать имя противника. Впервые такой план исполнен по минутам.',
  lambda t: [ws(.05), pp(30)], 'position_armies', 'WAR_SUPPORT')
f('to_maubeuge', 3, 1, 2, 'war_book', 'to_antwerp', 'План Вильсона', 'Экспедиционные силы встанут на левом фланге французов у Мобёжа. Всё решено ещё в 1911 году, кабинету рассказали не всё.',
  lambda t: [t.timed(90, 'supply_consumption_factor = -0.10; army_speed_factor = 0.10', ('GER', .05)), t.opinion('FRA', 25)], 'major_war', 'WAR_SUPPORT')
f('to_antwerp', 7, 1, 2, 'war_book', 'to_maubeuge', 'Через Шельду', 'Сэр Джон Френч предлагает высадиться рядом с бельгийцами и ударить во фланг.',
  lambda t: [t.timed(90, 'army_defence_factor = 0.10'), t.opinion('BEL', 25), t.opinion('FRA', -10), give('BEL', 'add_timed_idea = { idea = ND_ENG_to_antwerp_idea days = 90 }')], 'position_armies', 'WAR_SUPPORT')
f('naval_division', 8, 2, 2, 'to_maubeuge|to_antwerp', '', 'Моряки в окопах Антверпена', 'Черчилль приезжает сам, в плаще и морской фуражке, и просит назначить его командующим.',
  lambda t: [mp(8000), t.timed(60, 'army_defence_factor = 0.05'), t.opinion('BEL', 25), 'hidden_effect = { nd_west_naval_division = yes }', t.note('rnd', 'Три бригады Королевской морской дивизии высаживаются в Антверпене, а если он потерян, в Дюнкерке')], 'position_armies', 'WAR_SUPPORT',
  [MONS, T.tip('Антверпен ещё держится', 'NOT = { GER = { ' + controls('Антверпен') + ' } }')])
f('ypres_salient', 4, 3, 3, 'to_maubeuge|to_antwerp', '', 'Не отдать Ипр', 'Старая армия умирает здесь, у суконных рядов, но дорога к портам остаётся закрытой.',
  lambda t: [t.timed(180, 'army_defence_factor = 0.15; max_dig_in_factor = 0.15'), mp(-10000), xp(25)], 'fortify_city', 'WAR_SUPPORT', [GER, T.tip('Идёт третий месяц войны', T.after(2))])
f('indian_corps', 9, 3, 3, 'war_book', '', 'Индийский корпус', 'Сикхи и гуркхи сходят в Марселе в тропической форме. Впереди фландрская зима.',
  lambda t: [mp(50000), t.opinion('FRA', 15), t.timed(120, 'army_defence_factor = 0.05'), xp(10)], 'allies_build_infantry', 'MANPOWER', [FRANCE])
f('westerners', 3, 4, 5, 'ypres_salient', 'easterners', 'Решает Франция', 'Робертсон и Хейг стоят на своём: войну выиграют там, где стоит германская армия.',
  lambda t: [t.lasting('planning_speed = 0.10; army_attack_factor = 0.03'), t.opinion('FRA', 25)], 'major_war', 'WAR_SUPPORT', [T.tip('Идёт пятый месяц войны', T.after(4))])
f('easterners', 7, 4, 5, 'ypres_salient', 'westerners', 'Найти мягкое подбрюшье', 'Дарданеллы, Салоники, Палестина. Китченер считает, что стену во Франции можно обойти.',
  lambda t: [mp(-40000), pp(75), t.lasting('war_support_factor = 0.05; local_resources_factor = 0.05', WORK)], 'dangerous_deal', 'WAR_SUPPORT', [T.tip('Идёт пятый месяц войны', T.after(4))], v=2)
f('trench_school', 9, 5, 5, 'westerners|easterners', '', 'Школа в Этапле', '«Бычья арена» учит штыку, гранате и ненависти к сержантам.',
  lambda t: [t.tech('infantry_weapons'), xp(20), t.lasting('training_time_army_factor = -0.10', MEN)], 'special_forces', 'RESEARCH')
f('big_push', 4, 6, 5, 'westerners|easterners', '', 'Большой натиск', 'Неделя обстрела, полтора миллиона снарядов. Генералы уверены, что после такого живых в окопах не останется.',
  lambda t: [t.timed(180, 'army_artillery_attack_factor = 0.15; planning_speed = 0.20', ('GER', .10))], 'major_war', 'WAR_SUPPORT', [GER, T.tip('Идёт второй год войны', T.after(17))], v=2)
f('landships', 7, 6, 7, 'trench_school', '', 'Комитет сухопутных кораблей', 'Суинтон, Черчилль и инженеры из Линкольна строят «Большого Вилли». Рабочим говорят, что это цистерна для воды.',
  lambda t: [t.tech('armor', 2), t.factory('Линкольн', n=2)], 'build_tank', 'RESEARCH', [T.tip('Идёт второй год войны', T.after(13))])
f('flanders', 3, 7, 5, 'big_push', 'bite_and_hold', 'К базам подводных лодок', 'Хейг хочет дойти до Остенде. Дожди начинаются в первый день, и болото возвращает себе всё, что осушали восемьсот лет.',
  lambda t: [t.timed(150, 'army_attack_factor = 0.12; planning_speed = 0.20; attrition = 0.10', ('GER', .10)), mp(-60000)], 'major_war', 'WAR_SUPPORT', [GER, T.tip('Идёт третий год войны', T.after(30))], v=6)
f('bite_and_hold', 5, 7, 5, 'big_push', 'flanders', 'Откусить и удержать', 'Плумер готовит каждый шаг месяцами: девятнадцать мин под Мессинским хребтом слышны в Лондоне.',
  lambda t: [t.lasting('army_artillery_attack_factor = 0.08; army_defence_factor = 0.05; planning_speed = -0.05'), xp(20)], 'army_artillery', 'WAR_SUPPORT', [T.tip('Идёт третий год войны', T.after(30))], v=1)
f('cambrai', 7, 8, 5, 'landships', '', 'Танковый корпус', 'Триста танков без артподготовки выходят на твёрдую землю у Камбре. В Лондоне впервые с начала войны звонят колокола.',
  lambda t: [t.lasting('army_armor_attack_factor = 0.15; breakthrough_factor = 0.08'), t.tech('armor')], 'build_tank', 'WAR_SUPPORT', [T.tip('Идёт третий год войны', T.after(36))])
f('backs_to_the_wall', 4, 9, 3, 'flanders|bite_and_hold', '', 'Спиной к стене', '«Веря в правоту нашего дела, каждый из нас должен драться до конца». Приказ Хейга читают в ротах, где осталось по тридцать человек.',
  lambda t: [t.timed(120, 'army_core_defence_factor = 0.10; army_defence_factor = 0.15; army_org_factor = 0.05'), mp(80000)], 'fortify_city', 'WAR_SUPPORT', [MANPOWER], v=2)
f('amiens', 5, 10, 5, 'backs_to_the_wall', '', 'Чёрный день противника', 'Канадцы, австралийцы и пятьсот танков выходят из тумана у Амьена.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.12; breakthrough_factor = 0.12; army_speed_factor = 0.10; planning_speed = 0.20', ('GER', .10))], 'major_war', 'WAR_SUPPORT', [GER], v=-4)
# ---------------------------------------------------------------- men
f('kitchener', 12, 0, 2, '', '', 'Ты нужен своей стране', 'Палец с плаката показывает на каждого. Китченер один говорит о войне на три года и просит миллион человек.',
  lambda t: [mp(100000), ws(.05), t.remove('old_contemptibles'), t.add('new_armies')], 'propaganda', 'MANPOWER')
f('pals', 11, 1, 5, 'kitchener', 'regular_cadres', 'Батальоны приятелей', 'Записался вместе, служишь вместе. Банковские клерки Ливерпуля, футболисты «Хартс», трамвайщики Глазго.',
  lambda t: [mp(150000), t.lasting('army_morale_factor = 0.05; stability_factor = 0.02', MEN)], 'allies_build_infantry', 'MANPOWER')
f('regular_cadres', 13, 1, 5, 'kitchener', 'pals', 'Сохранить кадры', 'Старые сержанты остаются в Англии и учат новых. Во Франции придётся держаться тем, что есть.',
  lambda t: [mp(60000), t.lasting('training_time_army_factor = -0.15; army_org_factor = 0.05', MEN)], 'military_sphere', 'MANPOWER')
f('dominions', 14, 2, 5, 'pals|regular_cadres', '', 'Зов доминионов', 'Канада, Австралия, Новая Зеландия и Ньюфаундленд посылают людей, которых никто не заставлял.',
  lambda t: [mp(80000), t.lasting('conscription_factor = 0.03; army_attack_factor = 0.03', MEN)], 'national_unity', 'MANPOWER', v=-2)
f('conscription', 11, 4, 5, 'pals|regular_cadres', 'voluntary_principle', 'Закон о военной службе', 'Впервые в истории англичанина призывают в армию. Парламент голосует, министр внутренних дел уходит в отставку.',
  lambda t: [mp(200000), t.lasting('conscription_factor = 0.15; stability_factor = -0.03', MEN), pp(-50)], 'allies_build_infantry', 'MANPOWER', [VOLUNTEERS], v=4)
f('voluntary_principle', 13, 4, 5, 'pals|regular_cadres', 'conscription', 'Никакого принуждения', 'Либералы не хотят побеждать пруссаков, становясь пруссаками.',
  lambda t: [stab(.05), pp(50), t.lasting('industrial_capacity_factory = 0.05; conscription_factor = -0.05', WORK)], 'neutrality_focus', 'MANPOWER', [VOLUNTEERS], v=-4)
f('womens_corps', 12, 5, 5, 'conscription|voluntary_principle', '', 'Женский вспомогательный корпус', 'Поварихи, телефонистки и шофёры отпускают на передовую двенадцать тысяч мужчин.',
  lambda t: [mp(30000), t.lasting('supply_consumption_factor = -0.03; war_support_factor = 0.02', MEN)], 'allies_build_infantry', 'MANPOWER', v=-1)
f('raise_the_age', 12, 7, 3, 'womens_corps', '', 'Призыв до пятидесяти лет', 'Закон прошёл за неделю. На Ирландию его не решились распространить, хотя записали и её.',
  lambda t: [mp(150000), stab(-.03)], 'allies_build_infantry', 'MANPOWER', [MANPOWER], v=4)
# ---------------------------------------------------------------- economy
f('business_as_usual', 19, 0, 3, '', '', 'Дела идут как обычно', 'Казначейство печатает банкноты в один фунт и просит не прятать золото.',
  lambda t: [pp(50), t.lasting('consumer_goods_factor = -0.02', WORK)], 'trade', 'INDUSTRY')
f('ministry_of_munitions', 19, 1, 5, 'business_as_usual', '', 'Министерство боеприпасов', 'Ллойд Джордж начинает с двух столов в пустом кабинете. Через год под ним два миллиона рабочих.',
  lambda t: [t.remove('small_war'), t.lasting('industrial_capacity_factory = 0.10', WORK), t.factory('Лондон', n=2)], 'production', 'INDUSTRY', [SHELLS])
f('gretna', 17, 2, 5, 'ministry_of_munitions', '', 'Чёртова каша', 'Девушки мешают кордит голыми руками на самом большом заводе в мире. От тротила у них желтеет кожа.',
  lambda t: [t.factory('Чатем'), t.factory('Колчестер'), t.lasting('army_artillery_attack_factor = 0.05', WORK)], 'construct_mil_factory', 'INDUSTRY', v=1)
f('dilution', 21, 2, 5, 'ministry_of_munitions', 'skilled_unions', 'Разбавление труда', 'Там, где был один мастер, теперь три ученицы и один мастер. Клайд бастует, вожаков высылают в Эдинбург.',
  lambda t: [t.lasting('production_factory_max_efficiency_factor = 0.08; stability_factor = -0.02', WORK)], 'production2', 'INDUSTRY', v=3)
f('skilled_unions', 23, 2, 5, 'ministry_of_munitions', 'dilution', 'Договор с профсоюзами', 'Казначейское соглашение: никаких забастовок в обмен на право вернуть всё, как было.',
  lambda t: [stab(.04), t.lasting('industrial_capacity_factory = 0.03; democratic_drift = 0.01', WORK)], 'consumer_goods', 'INDUSTRY', v=-3)
f('heavy_artillery', 17, 3, 5, 'gretna', '', 'Шестидюймовая гаубица', 'Виккерс, Армстронг и Королевский арсенал готовят орудия, которых в 1914 году было восемьдесят девять на всю армию.',
  lambda t: [t.tech('artillery', 2), t.guns(350)], 'army_artillery', 'RESEARCH')
f('royal_flying_corps', 15, 3, 5, 'gretna', '', 'Королевский лётный корпус', 'Тренчард требует летать над чужими окопами каждый день. Новичок живёт на фронте три недели.',
  lambda t: [t.tech('light_air', 2), 'air_experience = 25', t.factory('Кройдон')], 'build_airforce', 'RESEARCH')
f('stokes_mortar', 19, 3, 3, 'gretna|dilution|skilled_unions', '', 'Труба мистера Стокса', 'Инженер с завода сельскохозяйственных машин принёс кусок трубы с бойком на дне. Военное министерство отказалось дважды.',
  lambda t: [t.tech('infantry_weapons'), xp(15)], 'special_forces', 'RESEARCH')
f('convoys', 21, 5, 3, 'dilution|skilled_unions', 'shoot_on_sight', 'Конвои', 'Адмиралы уверяют, что купцы не умеют держать строй. Первый конвой из Гибралтара приходит без потерь.',
  lambda t: [t.remove('uboats'), t.lasting('consumer_goods_factor = -0.02', WORK)], 'position_armies', 'WAR_SUPPORT', [UBOATS], v=-8)
f('shoot_on_sight', 23, 5, 3, 'dilution|skilled_unions', 'convoys', 'Суда-ловушки и мины', 'Охотиться за лодками, а не беречь пароходы. Штаб считает это единственным достойным флота способом.',
  lambda t: [ws(.05), t.lasting('war_support_factor = 0.03')], 'major_war', 'WAR_SUPPORT', [UBOATS], v=2)
f('allotments', 20, 6, 5, 'convoys|shoot_on_sight', '', 'Картошка в Гайд-парке', 'Пашут теннисные корты, архиепископ разрешил копать по воскресеньям.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03', WORK), stab(.02)], 'consumer_goods', 'STABILITY', v=-5)
f('ration_books', 22, 6, 5, 'convoys|shoot_on_sight', '', 'Карточки для всех', 'Король Георг получил свою продовольственную книжку первым.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; stability_factor = 0.02', WORK)], 'consumer_goods', 'STABILITY', v=-5)
f('zeebrugge', 23, 7, 3, 'convoys|shoot_on_sight', '', 'Рейд на Зебрюгге', 'В ночь на святого Георгия старые крейсеры топят в устье канала, под носом у батарей.',
  lambda t: [ws(.08), xp(10), cp(15)], 'territory_or_war', 'WAR_SUPPORT', [GER, T.tip('Германия держит Брюгге', 'GER = { ' + controls('Брюгге') + ' }')], v=-3)
# ---------------------------------------------------------------- politics
f('scrap_of_paper', 30, 0, 2, '', '', 'Клочок бумаги', 'Канцлер Бетман сказал британскому послу, что не верит, будто можно воевать из-за клочка бумаги. Лучшего плаката нельзя было придумать.',
  lambda t: [ws(.08), stab(.03)], 'propaganda', 'WAR_SUPPORT')
f('defence_of_the_realm', 28, 1, 5, 'scrap_of_paper', 'free_press', 'Закон о защите королевства', 'Нельзя кормить диких зверей хлебом, звонить в колокола и говорить о флоте в пивной. Пивные закрываются в девять.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.03; drift_defence_factor = 0.15; stability_factor = -0.01', WORK)], 'political_pressure', 'POLITICAL')
f('free_press', 32, 1, 5, 'scrap_of_paper', 'defence_of_the_realm', 'Не трогать газеты', 'Свободная страна может позволить себе плохие новости.',
  lambda t: [stab(.05), t.lasting('democratic_drift = 0.02; war_support_factor = -0.03')], 'neutrality_focus', 'POLITICAL', v=-2)
f('war_loan', 30, 2, 5, 'defence_of_the_realm|free_press', '', 'Военный заём под пять процентов', '«Дома нельзя купить за пятнадцать шиллингов, а пулю можно».',
  lambda t: [pp(75), t.lasting('industrial_capacity_factory = 0.03; stability_weekly = -0.0002', WORK)], 'trade', 'INDUSTRY')
f('coalition', 30, 3, 3, 'war_loan', '', 'Коалиция Асквита', 'Консерваторы входят в кабинет, Черчилль уходит в отставку и вскоре в окопы.',
  lambda t: [stab(.05), pp(60)], 'national_unity', 'POLITICAL', [SHELLS], v=-3)
f('home_rule', 33, 4, 5, 'coalition', 'martial_law', 'Гомруль сейчас', 'Ллойд Джордж ездит между Редмондом и Карсоном и обещает каждому своё.',
  lambda t: [t.remove('ireland'), pp(-60), stab(.04), t.lasting('conscription_factor = 0.02')], 'national_unity', 'STABILITY', [EASTER], v=-5)
f('martial_law', 31, 4, 5, 'coalition', 'home_rule', 'Военное положение в Дублине', 'Генерал Максвелл получает все полномочия и пользуется ими.',
  lambda t: [t.lasting('drift_defence_factor = 0.10; political_power_factor = 0.03; stability_factor = -0.02'), xp(5)], 'political_pressure', 'STABILITY', [EASTER], v=2)
f('lloyd_george', 28, 5, 3, 'coalition', 'asquith_stays', 'Валлийский волшебник', 'Ллойд Джордж свергает Асквита за одну неделю декабря и собирает военный кабинет из пяти человек.',
  lambda t: [t.leader('ND_lloyd_george', 'Дэвид Ллойд Джордж', 'liberalism'), t.lasting('political_power_factor = 0.10; industrial_capacity_factory = 0.05; war_support_factor = 0.05'), ws(.05)], 'political_pressure', 'POLITICAL',
  [SOMME], v=-3)
f('asquith_stays', 26, 5, 3, 'coalition', 'lloyd_george', 'Асквит остаётся', 'Премьер потерял на Сомме сына и не потерял выдержки.',
  lambda t: [stab(.06), pp(40)], 'national_unity', 'POLITICAL', [SOMME], v=-1)
f('balfour_and_house', 26, 6, 5, 'lloyd_george|asquith_stays', '', 'Миссия Бальфура', 'Старый консерватор едет в Вашингтон просить денег, хлеба и дивизий.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; local_resources_factor = 0.05', WORK), ws(.03)], 'dangerous_deal', 'POLITICAL', [UBOATS], v=-4)
f('lansdowne_letter', 32, 7, 5, 'lloyd_george|asquith_stays', 'knock_out_blow', 'Письмо Лансдауна', '«Мы не проиграем эту войну, но её продолжение приведёт к гибели цивилизованного мира».',
  lambda t: [stab(.05), ws(-.08), pop('democratic', .03)], 'neutrality_focus', 'POLITICAL', [T.tip('Идёт четвёртый год войны', T.after(39))], v=-10)
f('knock_out_blow', 28, 7, 5, 'lloyd_george|asquith_stays', 'lansdowne_letter', 'До нокаута', 'Премьер обещает драться до конца, и страна, вздохнув, соглашается.',
  lambda t: [ws(.10), t.lasting('war_support_factor = 0.05; army_attack_factor = 0.03')], 'major_war', 'WAR_SUPPORT', [T.tip('Идёт четвёртый год войны', T.after(39))], v=1)
f('votes_for_women', 30, 8, 5, 'lansdowne_letter|knock_out_blow', '', 'Право голоса', 'Восемь миллионов женщин получают то, за что перед войной сажали в тюрьму.',
  lambda t: [stab(.07), pop('democratic', .05), t.lasting('stability_factor = 0.04')], 'national_unity', 'STABILITY', v=-8)
f('homes_for_heroes', 28, 9, 5, 'votes_for_women', '', 'Страна, достойная героев', 'Обещаны дома, школы и пенсии. Выполнят не всё, но сейчас важно, что обещаны.',
  lambda t: [stab(.05), ws(.05)], 'propaganda', 'STABILITY', v=-6)

T.plan = '''war_book kitchener to_maubeuge scrap_of_paper pals business_as_usual indian_corps naval_division ypres_salient defence_of_the_realm dominions war_loan westerners trench_school
ministry_of_munitions coalition gretna dilution conscription big_push landships stokes_mortar heavy_artillery martial_law royal_flying_corps womens_corps lloyd_george convoys flanders
allotments balfour_and_house cambrai knock_out_blow ration_books raise_the_age backs_to_the_wall zeebrugge votes_for_women amiens homes_for_heroes'''.split()
