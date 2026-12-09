# Пример с пошаговым описанием: создание экспорта LIFT с нуля {#worked-example-building-a-lift-export-from-scratch}

Если вы экспортируете данные другого приложения в формате LIFT (задача, описанная в разделе [Создание LIFT-документов, соответствующих стандарту](lift-export-interop.md)), `sil-lift` может сформировать документ объект за объектом и сериализовать его, вместо того чтобы вручную генерировать XML. Здесь подробно описан один скрипт, который:

- создаёт запись, содержащую все элементы, присущие настоящему словарю: несколько систем написания, произношение, значение с примером, иллюстрацию, характеристику семантической области и поле, специфичное для приложения;
- записывает контролируемые словари в сопутствующий файл `.lift-ranges`;
- проверяет и сохраняет.

## Сценарий {#the-script}

```python
from pathlib import Path

import sil_lift

lex = sil_lift.Lexicon(producer="my-exporter")

# Одна запись, построенная на основе исходной модели.
entry = sil_lift.Entry(id="kanga", guid="6b9e7c2a-3f4d-4a1b-8c5e-2d9f0a1b2c3d")
entry.lexical_unit["seh"] = "nkhuku"
entry.lexical_unit["pt"] = "galinha"

pron = sil_lift.Pronunciation()
pron.forms["en"] = "Speaker: Ana"  # Конвенция обозначения говорящего в проекте Combine
pron.media.append(sil_lift.URLRef(href="audio/nkhuku.wav"))
entry.pronunciations.append(pron)

sense = sil_lift.Sense(id="kanga_s1")
sense.grammatical_info = sil_lift.GrammaticalInfo(value="Noun")
sense.glosses.append(sil_lift.Form(lang="en", text=sil_lift.Text(["chicken"])))
sense.definition["en"] = "a domestic fowl kept for its eggs and meat"

example = sil_lift.Example()
example.forms["seh"] = "Ndinafuna nkhuku."
translation = sil_lift.Translation()
translation.forms["en"] = "I want a chicken."
example.translations.append(translation)
sense.examples.append(example)

photo = sil_lift.URLRef(href="pictures/hen.jpg")
photo.label["en"] = "Курица"
sense.illustrations.append(photo)

sense.traits.append(sil_lift.Trait(name="semantic-domain-ddp4", value="1.6.1.2"))

scientific = sil_lift.Field(type="scientific-name")  # дополнительное поле, специфичное для приложения
scientific.content["en"] = "Gallus gallus domesticus"
sense.fields.append(scientific)

entry.senses.append(sense)
lex.entries.append(entry)

# Контролируемые словари, на которые ссылается запись, в сопутствующем файле .lift-ranges.
ranges = sil_lift.RangesFile()
ranges.add_range("grammatical-info").add_element("Noun").label["en"] = "noun"
ranges.add_range("semantic-domain-ddp4").add_element("1.6.1.2").label["en"] = "Bird"
lex.add_ranges_file(ranges, href="birds.lift-ranges")

# Проверить документ в том виде, в каком он есть, прежде чем записывать его на диск.
problems = list(lex.iter_problems())
print(f"validation: {len(problems)} проблема(ы)")

out = Path("export")
out.mkdir(exist_ok=True)
lex.save(out / "birds.lift")
print("=== birds.lift ===")
print((out / "birds.lift").read_text(encoding="utf-8"), end="")
print("=== birds.lift-ranges ===")
print((out / "birds.lift-ranges").read_text(encoding="utf-8"), end="")
```

## Что он производит {#what-it-produces}

`validation: 0 problem(s)`, а затем `.lift` и его сопутствующий код рядом:

```
=== birds.lift ===
<?xml version="1.0" encoding="UTF-8"?>
<lift version="0.13" producer="my-exporter">
<header>
  <ranges>
    <range id="grammatical-info" href="birds.lift-ranges"/>
    <range id="semantic-domain-ddp4" href="birds.lift-ranges"/>
  </ranges>
</header>
<entry id="kanga" guid="6b9e7c2a-3f4d-4a1b-8c5e-2d9f0a1b2c3d" dateCreated="2026-09-02T19:19:17Z" dateModified="2026-09-02T19:19:17Z">
  <lexical-unit>
    <form lang="seh">
      <text>nkhuku</text>
    </form>
    <form lang="pt">
      <text>galinha</text>
    </form>
  </lexical-unit>
  <pronunciation>
    <form lang="en">
      <text>Говорящая: Ана</text>
    </form>
    <media href="audio/nkhuku.wav"/>
  </pronunciation>
  <sense id="kanga_s1">
    <grammatical-info value="Noun"/>
    <gloss lang="en">
      <text>курица</text>
    </gloss>
    <definition>
      <form lang="en">
        <text>домашняя птица, которую разводят ради яиц и мяса</text>
      </form>
    </definition>
    <example>
      <form lang="seh">
        <text>Ndinafuna nkhuku.</text>
      </form>
      <translation>
        <form lang="en">
          <text>Я хочу курицу.</text>
        </form>
      </translation>
    </example>
    <illustration href="pictures/hen.jpg">
      <label>
        <form lang="en">
          <text>Курица</text>
        </form>
      </label>
    </illustration>
    <trait name="semantic-domain-ddp4" value="1.6.1.2"/>
    <field type="scientific-name">
      <form lang="en">
        <text>Gallus gallus domesticus</text>
      </form>
    </field>
  </sense>
</entry>
</lift>
=== birds.lift-ranges ===
<?xml version="1.0" encoding="UTF-8"?>
<lift-ranges>
<range id="grammatical-info">
  <range-element id="Noun">
    <label>
      <form lang="en">
        <text>существительное</text>
      </form>
    </label>
  </range-element>
</range>
<range id="semantic-domain-ddp4">
  <range-element id="1.6.1.2">
    <label>
      <form lang="en">
        <text>Птица</text>
      </form>
    </label>
  </range-element>
</range>
</lift-ranges>
```

## Примечания по API {#notes-on-the-api}

### Создание документа {#building-the-document}

- Поля «Multitext» (`lexical_unit`, `definition`, метка `URLRef`, содержимое `Field`) сопоставляют коды языков с текстом, поэтому строки исходной модели для каждого языка переносятся в соотношении «один к одному».
- `Lexicon.add_ranges_file(ranges, href=...)` добавляет сопутствующий объект и автоматически записывает ссылки в заголовке `<range href>`, благодаря чему значения `Noun` и `1.6.1.2` данной записи сопоставляются с заданными вами диапазонами.
- `URLRef` — это атрибут href в сочетании с необязательным многострочным текстом подписи или метки, который используется как для `<media>` (аудио), так и для `<illustration>` (фотографии). Произношение здесь соответствует принятой в «The Combine» конвенции, согласно которой форма `en` читается как `Speaker: <name>`.
- Данные, специфичные для приложения, не содержащие данных о поездках домой по системе LIFT, в формате `<field>` (или `<trait>`): FieldWorks интерпретирует их как пользовательские поля, а The Combine сохраняет их.
- Присваивайте каждой записи уникальный и стабильный `guid` (например, с помощью `uuid.uuid4()`, который используется повторно при всех экспортах); при последующем повторном импорте запись обновляется на месте, а не дублируется. Команда `sil-lift validate --require-ids` обеспечивает соблюдение этого требования.

### Временные метки {#timestamps}

Значения `dateCreated`/`dateModified` в приведённом выше выводе отсутствуют в скрипте. Функция `save()` проставила на них отметку о времени своего выполнения, поскольку запись, созданная впервые, не имеет собственной даты.

- `when=` указывает этот момент вместо считывания времени с часов, что и обеспечивает байтовую воспроизводимость сгенерированного экспорта для сравнения в рамках задания CI.
- `stamp=False` — даты не записываются вообще.

Остальную часть контракта см. в разделе [Сгенерированные временные метки](../fidelity.md#generated-timestamps).

### Проверка {#validation}

Функция `lex.iter_problems()` проверяет документ, хранящийся в памяти, до того, как какие-либо данные попадут на диск; в данном случае он исправен. Поскольку для лексикона пока нет папки, проверки наличия медиафайлов и ссылки companion-href пропускаются. Запустите команду [`sil-lift validate`](cli.md) на сохраненном выводе (или с параметром `--no-check-media`), как только аудио- и фотофайлы будут готовы.

## Упаковка {#packaging}

Команда `lex.save("export/birds.lift")` записывает папку в формате (файлы `.lift` и `.lift-ranges`, расположенные рядом). Чтобы создать один ZIP-архив, который программы FieldWorks и The Combine смогут импортировать напрямую, вместо этого используйте `lex.save_zip("birds.zip")`. См. [Создание LIFT, соответствующего стандарту](lift-export-interop.md).
