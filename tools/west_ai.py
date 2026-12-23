"""Computer players of the Western Front: the calendar of battles for ai.py.

Between the offensives a front holds its line. A country that has lost a city of LAST_LINE is off
the historical path, then the game's own judgement decides where to attack.
"""
import west_setup as west
import ai

ai.CITIES = west.CITIES
ai.TAGS = tuple(west.CAPITALS)
WAR_ENDS = '1918.11.11'
ai.SECTORS = {
    'meuse_forts': 'Льеж Юи Намюр Тонгерен Вервье',
    'brabant': 'Тинен Лёвен Брюссель Вавр Нивель Мехелен',
    'antwerp': 'Антверпен Мехелен Дендермонде Гент',
    'sambre': 'Шарлеруа Монс Мобёж Филипвиль Динан Живе',
    'march_south': 'Ле-Като Камбре Сен-Кантен Гиз Ирсон Валансьен',
    'marne': 'Мо Шато-Тьерри Эперне Шалон-сюр-Марн Монмирай Куломье Витри-ле-Франсуа',
    'ardennes': 'Арлон Виртон Либрамон Буйон Бастонь Седан Монмеди Лонгви',
    'aisne': 'Суассон Лан Реймс Фим Нуайон Ретель',
    'lorraine': 'Морханж Саарбург Шато-Сален Люневиль Нанси',
    'alsace': 'Мюлуз Альткирх Тан Кольмар',
    'flanders': 'Ипр Диксмёйде Ньивпорт Руселаре Поперинге Азбрук',
    'coast': 'Кале Дюнкерк Остенде Брюгге',
    'artois': 'Аррас Ланс Бетюн Дуэ Лилль Армантьер',
    'champagne': 'Сюип Сент-Мену Вузье Шалон-сюр-Марн Ретель',
    'verdun': 'Верден Этен Варен-ан-Аргон Стене',
    'saint_mihiel': 'Сен-Миель Понт-а-Муссон Бриэ',
    'somme': 'Перонн Альбер Бапом Руа Сен-Кантен',
    'cambrai': 'Камбре Бапом Ле-Като',
    'amiens': 'Амьен Мондидье Альбер Руа Нуайон',
    'villers': 'Виллер-Котре Шато-Тьерри Суассон Компьень',
    'pursuit': 'Монс Мобёж Турне Валансьен Авен-сюр-Эльп Гент',
    'sedan': 'Седан Стене Вузье Шарлевиль-Мезьер Монмеди',
}
ai.CAMPAIGNS = [ai.Campaign(*row) for row in (
    # Germany
    ('liege', 'GER', 'BEL', '1914.8.2', '1914.8.17', 'rush', 'meuse_forts', 'Liege'),
    ('schlieffen_belgium', 'GER', 'BEL', '1914.8.18', '1914.9.27', 'rush', 'brabant sambre', 'Through Belgium'),
    ('schlieffen_france', 'GER', 'FRA', '1914.8.16', '1914.9.9', 'rush', 'sambre march_south ardennes marne', 'To the Marne'),
    ('schlieffen_britain', 'GER', 'ENG', '1914.8.18', '1914.9.9', 'rush', 'sambre march_south', 'Mons and Le Cateau'),
    ('antwerp', 'GER', 'BEL', '1914.9.28', '1914.10.12', 'rush', 'antwerp', 'Antwerp'),
    ('yser', 'GER', 'BEL', '1914.10.16', '1914.11.10', 'balanced', 'flanders coast', 'The Yser'),
    ('race', 'GER', 'FRA', '1914.9.18', '1914.11.12', 'balanced', 'somme artois flanders', 'Race to the sea'),
    ('ypres_1914', 'GER', 'ENG', '1914.10.14', '1914.11.17', 'balanced', 'flanders artois', 'First Ypres'),
    ('ypres_1915', 'GER', 'ENG', '1915.4.22', '1915.5.25', 'balanced', 'flanders', 'Second Ypres'),
    ('verdun', 'GER', 'FRA', '1916.2.21', '1916.7.11', 'balanced', 'verdun', 'Verdun'),
    ('michael', 'GER', 'ENG', '1918.3.21', '1918.4.8', 'rush', 'amiens somme', 'Michael'),
    ('michael_french', 'GER', 'FRA', '1918.3.21', '1918.4.8', 'rush', 'amiens', 'Michael'),
    ('georgette', 'GER', 'ENG', '1918.4.9', '1918.4.29', 'rush', 'flanders artois', 'Georgette'),
    ('bluecher', 'GER', 'FRA', '1918.5.27', '1918.7.17', 'rush', 'villers aisne marne', 'Bluecher and the second Marne'),
    # France
    ('alsace', 'FRA', 'GER', '1914.8.7', '1914.8.24', 'balanced', 'alsace lorraine ardennes', 'Plan XVII'),
    ('marne', 'FRA', 'GER', '1914.9.5', '1914.9.17', 'rush', 'marne aisne', 'The Marne'),
    ('race', 'FRA', 'GER', '1914.9.18', '1914.10.20', 'balanced', 'somme artois', 'Race to the sea'),
    ('champagne_1914', 'FRA', 'GER', '1914.12.20', '1915.3.17', 'careful', 'champagne', 'First Champagne'),
    ('artois_1915', 'FRA', 'GER', '1915.5.9', '1915.6.18', 'balanced', 'artois', 'Second Artois'),
    ('champagne_1915', 'FRA', 'GER', '1915.9.25', '1915.11.6', 'balanced', 'champagne artois', 'Second Champagne'),
    ('somme', 'FRA', 'GER', '1916.7.1', '1916.10.20', 'balanced', 'somme', 'The Somme'),
    ('douaumont', 'FRA', 'GER', '1916.10.24', '1916.12.18', 'balanced', 'verdun', 'Douaumont retaken'),
    ('nivelle', 'FRA', 'GER', '1917.4.16', '1917.5.9', 'balanced', 'aisne champagne', 'Nivelle'),
    ('malmaison', 'FRA', 'GER', '1917.10.23', '1917.11.3', 'careful', 'aisne', 'La Malmaison'),
    ('second_marne', 'FRA', 'GER', '1918.7.18', '1918.8.7', 'rush', 'villers marne', 'Villers-Cotterets'),
    ('hundred_days', 'FRA', 'GER', '1918.8.8', WAR_ENDS, 'rush', 'aisne somme saint_mihiel sedan', 'Hundred Days'),
    # Britain
    ('aisne', 'ENG', 'GER', '1914.9.5', '1914.9.28', 'balanced', 'marne aisne', 'The Marne and the Aisne'),
    ('neuve_chapelle', 'ENG', 'GER', '1915.3.10', '1915.3.20', 'careful', 'artois', 'Neuve Chapelle'),
    ('festubert', 'ENG', 'GER', '1915.5.9', '1915.5.25', 'careful', 'artois', 'Aubers and Festubert'),
    ('loos', 'ENG', 'GER', '1915.9.25', '1915.10.14', 'balanced', 'artois', 'Loos'),
    ('somme', 'ENG', 'GER', '1916.7.1', '1916.11.18', 'balanced', 'somme', 'The Somme'),
    ('arras', 'ENG', 'GER', '1917.4.9', '1917.5.16', 'balanced', 'artois', 'Arras and Vimy'),
    ('messines', 'ENG', 'GER', '1917.6.7', '1917.6.17', 'balanced', 'flanders', 'Messines'),
    ('passchendaele', 'ENG', 'GER', '1917.7.31', '1917.11.10', 'balanced', 'flanders', 'Third Ypres'),
    ('cambrai', 'ENG', 'GER', '1917.11.20', '1917.12.7', 'rush', 'cambrai', 'Cambrai'),
    ('amiens', 'ENG', 'GER', '1918.8.8', '1918.9.26', 'rush', 'amiens somme artois', 'Amiens and Albert'),
    ('hindenburg_line', 'ENG', 'GER', '1918.9.27', WAR_ENDS, 'rush', 'cambrai pursuit', 'Hindenburg Line and Mons'),
    # Belgium
    ('sorties', 'BEL', 'GER', '1914.8.25', '1914.9.13', 'careful', 'brabant antwerp', 'Sorties from Antwerp'),
    ('houthulst', 'BEL', 'GER', '1918.9.28', WAR_ENDS, 'rush', 'flanders pursuit coast', 'Advance in Flanders'),
)]
ai.HOLD = {
    'GER': {'FRA': WAR_ENDS, 'ENG': WAR_ENDS, 'BEL': WAR_ENDS},
    'FRA': {'GER': WAR_ENDS}, 'ENG': {'GER': WAR_ENDS}, 'BEL': {'GER': WAR_ENDS},
}
ai.LAST_LINE = {'GER': 'Кёльн Ахен Трир Мец Страсбург Саарбрюккен', 'FRA': 'Париж Руан Дижон Верден'}
ai.RETREATS = [('great_retreat', 'FRA', 'GER', '1914.8.25', '1914.9.4', 'Great Retreat'),
               ('mons', 'ENG', 'GER', '1914.8.17', '1914.9.4', 'Mons to the Marne'),
               ('to_the_yser', 'BEL', 'GER', '1914.9.14', '1914.11.10', 'From Antwerp to the Yser'),
               ('kaiserschlacht', 'ENG', 'GER', '1918.3.21', '1918.4.29', 'March retreat')]
ai.HELP = [('ENG', 'FRA', None, None, 'The British stand on the French left'),
           ('FRA', 'BEL', None, None, 'French corps in Flanders'), ('ENG', 'BEL', None, None, 'The Ypres salient')]
ai.DONT = [('BEL', 'FRA', None, None), ('BEL', 'ENG', None, None)]
ai.REGIMENTS = {4: ('ENG',), 3: ('GER', 'FRA', 'BEL', 'HOL', 'SWI')}


def scripts():
    """The scripts of ai.py for this map: file name -> text."""
    out = {}
    ai.write(lambda path, text, **_: out.update({path: text.replace('tools/ai.py', 'tools/west_ai.py')}))
    # The Western Front froze in autumn 1914, a month earlier than the monthly orders of the East begin.
    path = 'common/on_actions/nd_ai_on_actions.txt'
    assert 'date > 1914.10.31' in out[path]
    out[path] = out[path].replace('date > 1914.10.31', 'date > 1914.9.20')
    return out
