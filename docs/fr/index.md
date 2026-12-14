# sil-lift {#sil-lift}

Une bibliothèque Python pour [LIFT](https://github.com/sillsdev/lift-standard) (Lexicon Interchange FormaT) 0.13 : lecture/écriture sans perte du dossier LIFT (`.lift` + `.lift-ranges` + références multimédias), validation du schéma et de la sémantique, tri canonique, ainsi que des API de streaming pour les grands lexiques.

**Statut : alpha.** L'API est susceptible d'évoluer dans les versions mineures de la série 0.x.

## Installer {#install}

Extrait de [PyPI](https://pypi.org/project/sil-lift/) :

```
pip install sil-lift   # bibliothèque + la commande sil-lift
```

Nécessite Python 3.11 ou une version ultérieure. La seule dépendance d'exécution est lxml.

## La visite en 30 secondes {#the-30-second-tour}

Chargez un lexique, recherchez les entrées hawaïennes sans traduction en anglais, modifiez une définition, puis enregistrez :

```python
import sil_lift

lex = sil_lift.load("thesaurus.lift")     # suit également les entrées associées aux fichiers .lift-ranges

for entry in lex.entries:
    if "en" not in entry.gloss_langs():
        print(entry.id, str(entry.lexical_unit.get("haw") or ""))

entry = lex.find(guid="0f5a9c3e-...")     # ou lex.find(id="poʻo_a1b2")
entry.senses[0].definition["en"] = "tête (anatomie)"

lex.save()   # l'entrée modifiée est resérialisée et réhorodatée ; le reste est identique au niveau des octets
```
