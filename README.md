# November Dawn

Мод для Hearts of Iron IV: Восточный фронт Первой мировой войны. Первый сценарий начинается 6 августа 1914 года, позже добавятся другие даты.

Версия 0.3.0, рассчитана на игру 1.20.x. **В самой игре мод ещё не запускался.**

## Что где лежит

| Путь | Что это |
| --- | --- |
| `november_dawn/`, `november_dawn.mod` | сам мод |
| `ПРОЧТИ_МЕНЯ.txt` | установка, что проверить в игре, допущения |
| `data/nd_1914_oob_*.csv` | расстановка армий на август 1914 |
| `data/nd_rus_focuses.csv` | таблица фокусов Российской империи |
| `tools/` | скрипты сборки и проверки |

## Установка

Скопируй `november_dawn.mod` и папку `november_dawn` в `Документы\Paradox Interactive\Hearts of Iron IV\mod`. Подробности в `ПРОЧТИ_МЕНЯ.txt`.

## Сборка и проверка

Нужны Python 3 и Pillow (`pip install pillow`).

```
python tools/gen.py      # древо фокусов, в build/focus
python tools/build.py    # весь мод, в build/out
python tools/check.py
python tools/check_focus.py
python tools/check2.py
```

Сборка пишет только в `build/` и не трогает `november_dawn/`. Если правишь файлы мода вручную, перенеси правку и в скрипты, иначе в следующей сборке её не будет. Проверки смотрят на `november_dawn/`; другую папку можно передать аргументом, например `build/out/november_dawn`.
