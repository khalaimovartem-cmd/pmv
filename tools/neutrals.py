"""Italy and Bulgaria: neutral in August 1914, at war from 1915.

Merged into the tables of build.py. Formations are infantry
regiments and cavalry brigades. Totals follow the order of battle of the first Isonzo battle
(18 Italian divisions, 3 cavalry divisions) and the Bulgarian mobilisation of
September 1915 (11 divisions, 1 cavalry division). The split between towns and
the share under arms in peacetime are estimates.
"""
import datetime

TEMPLATES = {  # same columns as in oob.py
    'ITA': {'Reggimento di Fanteria': ([3], [], 0, ['artillery']),
            'Brigata di Cavalleria': ([], [2], 0, [])},
    'BUL': {'Pehoten Polk': ([4], [], 0, ['artillery']),
            'Konna Brigada': ([], [2], 0, [])},
}
PRODUCTION = {'ITA': (2, 1), 'BUL': (2, 1)}

# (tag, state, name, template, experience, count)
PEACETIME = [
    ('ITA', 13, '', 'Reggimento di Fanteria', .1, 8), ('ITA', 13, '', 'Brigata di Cavalleria', .1, 2),
    ('ITA', 217, '', 'Reggimento di Fanteria', .1, 12), ('ITA', 216, '', 'Reggimento di Fanteria', .1, 4),
    ('BUL', 7, '', 'Pehoten Polk', .3, 8), ('BUL', 7, '', 'Konna Brigada', .3, 1),
    ('BUL', 205, '', 'Pehoten Polk', .3, 2), ('BUL', 203, '', 'Pehoten Polk', .3, 4),
    ('BUL', 204, '', 'Pehoten Polk', .3, 4), ('BUL', 202, '', 'Pehoten Polk', .3, 2),
]
MOBILISED = {
    'ITA': [('ITA', 13, '', 'Reggimento di Fanteria', .1, 16), ('ITA', 13, '', 'Brigata di Cavalleria', .1, 4),
            ('ITA', 217, '', 'Reggimento di Fanteria', .1, 32)],
    'BUL': [('BUL', 7, '', 'Pehoten Polk', .3, 22), ('BUL', 7, '', 'Konna Brigada', .3, 1),
            ('BUL', 205, '', 'Pehoten Polk', .3, 4), ('BUL', 203, '', 'Pehoten Polk', .3, 8),
            ('BUL', 204, '', 'Pehoten Polk', .3, 4), ('BUL', 201, '', 'Pehoten Polk', .3, 4),
            ('BUL', 202, '', 'Pehoten Polk', .3, 2)],
}
# Austrian frontier guard raised when Italy attacks. Strength is an estimate.
FRONTIER = [('AUS', 187, '', 'Landsturm-Regiment', .1, 6), ('AUS', 186, '', 'Landsturm-Regiment', .1, 4),
            ('AUS', 185, '', 'Landsturm-Regiment', .1, 2)]

SCHEDULE = {  # event -> (tag, date, comment)
    6: ('ITA', datetime.date(1915, 5, 1), 'Italian mobilisation'),
    4: ('ITA', datetime.date(1915, 5, 23), 'Italy chooses'),
    7: ('BUL', datetime.date(1915, 9, 28), 'Bulgarian mobilisation completed'),
    5: ('BUL', datetime.date(1915, 10, 14), 'Bulgaria chooses'),
}

LEADERS = {
    'ITA': [('ND_vittorio_emanuele_iii', 'Виктор Эммануил III', 'lead'),
            ('ND_cadorna', 'Луиджи Кадорна', 'fm', 2, (3, 2, 1, 2)),
            ('ND_aosta', 'Эммануил Филиберт, герцог Аостский', 'gen', 3, (3, 3, 3, 2)),
            ('ND_frugoni', 'Пьетро Фругони', 'gen', 2, (2, 2, 1, 2))],
    'BUL': [('ND_ferdinand_i', 'Фердинанд I', 'lead'),
            ('ND_zhekov', 'Никола Жеков', 'fm', 3, (3, 3, 3, 2)),
            ('ND_boyadzhiev', 'Климент Бояджиев', 'gen', 3, (3, 3, 2, 2)),
            ('ND_todorov', 'Георги Тодоров', 'gen', 4, (4, 3, 3, 3))],
}
COUNTRIES = {  # same columns as C in build.py
    'ITA': ('ITA - Italy', 13, 'ND_ITA_KINGDOM', 2, .5, .4, (45, 0, 15, 40), 'limited_conscription',
            5000, 120, '1913.10.26', 'Королевство Италия', 'Италия', 'Итальянский'),
    'BUL': ('BUL - Bulgaria', 7, 'ND_BUL_KINGDOM', 2, .5, .5, (30, 0, 10, 60), 'limited_conscription',
            6000, 120, '1914.3.8', 'Царство Болгария', 'Болгария', 'Болгарский'),
}

LOC = {
    'nd_1914.4.t': 'Италия выбирает сторону',
    'nd_1914.4.d': 'Тройственный союз не обязывает Рим поддерживать нападение Вены. '
                   'Антанта обещает Триест, Истрию и часть Далмации, а на площадях требуют войны.',
    'nd_1914.4.a': 'За Триест, с Антантой',
    'nd_1914.4.b': 'Сохранить нейтралитет',
    'nd_1914.4.c': 'Остаться верными Тройственному союзу',
    'nd_1914.5.t': 'Болгария помнит 1913 год',
    'nd_1914.5.d': 'После Второй Балканской войны Македония осталась за Сербией. '
                   'Центральные державы готовы её вернуть, если армия ударит сейчас. '
                   'Дела России на фронте решат, кому поверит царь Фердинанд.',
    'nd_1914.5.a': 'Ударить по Сербии вместе с Центральными державами',
    'nd_1914.5.b': 'Сохранить нейтралитет',
    'nd_1914.5.c': 'Выступить с Антантой против османов',
}


def arrival(name, units, cu):
    """An effect that places units, in the owner's capital if a state is lost."""
    text = f'{name} = {{\n'
    for state in dict.fromkeys(unit[1] for unit in units):
        body = ''.join(cu('\t\t\t', tag, *unit) for tag, place, *unit in units if place == state)
        owner = units[0][0]
        text += (f'\tif = {{\n\t\tlimit = {{ {state} = {{ is_owned_by = {owner} is_controlled_by = {owner} }} }}\n'
                 f'\t\t{state} = {{\n{body}\t\t}}\n\t}}\n'
                 f'\telse = {{\n\t\tcapital_scope = {{\n{body}\t\t}}\n\t}}\n')
    return text + '}\n\n'


def effects(start, cu):
    text = '# Entry of Italy and Bulgaria, see tools/neutrals.py\nnd_1914_neutrals_schedule = {\n'
    for index, (tag, date, comment) in SCHEDULE.items():
        text += (f'\t{tag} = {{ country_event = {{ id = nd_1914.{index} days = {(date-start).days} }} }}'
                 f' # {date} {comment}\n')
    text += '}\n\n'
    text += arrival('nd_1914_mobilise_italy', MOBILISED['ITA'], cu)
    text += arrival('nd_1914_mobilise_bulgaria', MOBILISED['BUL'], cu)
    text += arrival('nd_1914_austrian_frontier_guard', FRONTIER, cu)
    return text


def events(opt, join, lead):
    def event(index, options):
        return (f'\ncountry_event = {{\n\tid = nd_1914.{index}\n\ttitle = nd_1914.{index}.t\n'
                f'\tdesc = nd_1914.{index}.d\n\tis_triggered_only = yes\n{options}}}\n')

    def hidden(index, effect):
        return (f'\ncountry_event = {{\n\tid = nd_1914.{index}\n\thidden = yes\n'
                f'\tis_triggered_only = yes\n\timmediate = {{ {effect} = yes }}\n}}\n')

    peace = '\t\tadd_stability = 0.05\n'
    # Sofia joined after the Russian retreat. Lemberg in Russian hands and
    # Warsaw still holding make the Central Powers a poor bet.
    russia_wins = 'controls_state = 158 controls_state = 10'
    italy = (opt('nd_1914.4.a', 85, join('SOV', 'AUS')
                 + '\t\tif = {\n\t\t\tlimit = { has_war_with = AUS }\n'
                   '\t\t\tAUS = { nd_1914_austrian_frontier_guard = yes }\n\t\t}\n', lead('SOV', 'AUS'))
             + opt('nd_1914.4.b', 12, peace)
             + opt('nd_1914.4.c', 3, join('GER', 'SOV'), lead('GER', 'SOV')))
    bulgaria = (opt('nd_1914.5.a', f'85 modifier = {{ factor = 0.25 SOV = {{ {russia_wins} }} }}'
                    ' modifier = { factor = 0.4 SER = { has_completed_focus = ND_SER_cede_macedonia } }',
                    join('GER', 'SER'), lead('GER', 'SER'))
                + opt('nd_1914.5.b', 12, peace)
                + opt('nd_1914.5.c', f'3 modifier = {{ factor = 8 SOV = {{ {russia_wins} }} }}',
                      join('SOV', 'TUR'),
                      lead('SOV', 'TUR').replace('\t\t}\n', '\t\t\tSOV = { has_war_with = TUR }\n\t\t}\n')))
    return (event(4, italy) + event(5, bulgaria)
            + hidden(6, 'nd_1914_mobilise_italy') + hidden(7, 'nd_1914_mobilise_bulgaria'))
