# project-stack

Навыки и правила для работы над любым проектом вместе с нейросетями: сайт, приложение, Unreal, скрипты, что угодно. Без привязки к языку и движку. Работает с Claude Code, Codex и Antigravity.

## Поставить в проект

```powershell
python install.py C:\work\my_project
```

Новая папка или готовый проект, разницы нет: чужие файлы не перезаписываются. Потом открой там чат и скажи:

> заполни AGENTS.md под этот проект

или сразу «у меня идея: …».

## Навыки

Нейросеть берёт их сама, когда подходит случай.

| Навык | Зачем |
|---|---|
| [project-architecture](skills/project-architecture/SKILL.md) | Разложить проект так, чтобы нейросеть мало читала и кеш держался около 95% |
| [try-it-rough](skills/try-it-rough/SKILL.md) | Проверить идею грубой пробой за пять минут, пока она ничего не стоила |
| [living-brief](skills/living-brief/SKILL.md) | Написать задание: точное про цель и конец, свободное про путь |
| [run-a-step](skills/run-a-step/SKILL.md) | Довести работу от замечания до версии, которую можно потрогать |
| [gates](skills/gates/SKILL.md) | Ошибка вернулась. Сделать так, чтобы больше не могла |
| [fresh-eyes](skills/fresh-eyes/SKILL.md) | Перед словом «готово»: поймёт ли посторонний, хорошо ли это |

## Что ещё попадает в проект

| Файл | Зачем |
|---|---|
| [AGENTS.md](project/AGENTS.md) | Короткое неизменное начало каждого чата: карта, команды, правила |
| [docs/PROJECT.md](project/docs/PROJECT.md), [docs/NOW.md](project/docs/NOW.md) | Зачем проект и что сейчас. Меняется здесь, а не в начале чата |
| [tools/check.py](project/tools/check.py) | Одна команда для всех проверок. Свои добавляются строкой в [checks.json](project/tools/checks.json) |
| [tools/cache.py](project/tools/cache.py) | Показывает попадание в кеш, число вызовов и из-за чего кеш сорвался |
| [tools/weight.py](project/tools/weight.py) | Находит, что утяжеляет проект: журналы в git, данные внутри кода, огромные файлы |
| [tools/verify_docs.py](project/tools/verify_docs.py) | Не даёт началу чата разрастись, а заданию сослаться на файл, которого нет |
| [tools/step.ps1](project/tools/step.ps1) | Отдаёт задание Codex, проверяет, один раз возвращает на починку. Только Windows |

## Почему такие правила

[LESSONS.md](LESSONS.md): коротко, что помогло и что стоило дороже всего.

Нужны git и Python 3.9 или новее. Пробовали только на Windows. После правок в самом наборе: `python test.py`.
