"""Heads of state and commanders of August 1914, read from data/nd_1914_generals.csv.

Used by build.py for every country and by gen.py for the people who also have a
political role in the Russian tree. Posts come from orders of battle, skills and
traits are balance estimates.
"""
import csv
import os

import portraits

TABLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     'data', 'nd_1914_generals.csv')
SKILLS = ('attack', 'defense', 'planning', 'logistics')
ROLES = {'fm': 'field_marshal', 'gen': 'corps_commander'}
# These people are politicians too. gen.py writes the whole character.
SHARED = {'ND_kornilov'}

with open(TABLE, encoding='utf-8-sig', newline='') as table:
    PEOPLE = list(csv.DictReader(table))


def of(tag):
    return [person for person in PEOPLE if person['tag'] == tag]


def recruits(tag):
    return ''.join(f'recruit_character = {person["key"]}\n' for person in of(tag))


def army_portrait(key):
    name = portraits.sprite(key)
    return f'army = {{ large = {name} small = {name}_small }}\n'


def civilian_portrait(key):
    return f'civilian = {{ large = {portraits.sprite(key)} }}\n'


def military_role(person):
    skills = ''.join(f'\t{name}_skill = {person[name]}\n' for name in SKILLS)
    traits = f'{{ {person["traits"]} }}' if person['traits'] else '{ }'
    return (f'{ROLES[person["role"]]} = {{\n\ttraits = {traits}\n\tskill = {person["skill"]}\n'
            f'{skills}\tlegacy_id = -1\n}}\n')
