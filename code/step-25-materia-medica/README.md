# Step 25 — Lexicons and materia medica 🌿

The gathering side of the plant-knowledge question: how to turn dictionaries,
nighantus and name-to-taxon claims into structured, sourced data — and how to
stop that data from quietly becoming an identification it is not.

Every `--smoke` run uses **only the Python standard library** — no numpy, no
network, no GPU.

```bash
python3 parse_lexicon.py --smoke
python3 plant_names.py   --smoke
```

## What each file is

| File | What it does | The point |
|---|---|---|
| `parse_lexicon.py` | Monier-Williams-style entries → headword, grammar, senses, **citations**; nighantu entries → synonym set + properties | **A plant name is a synonym-set member, not a name.** Finds synonyms shared between plants and reports the collision — it *derives* the ambiguity rather than asserting it |
| `plant_names.py` | Sanskrit name → ranked candidate taxa with evidence, weighted by what each method can actually see | **`identification` is always `null`.** There is no flag to make it decide. Six verdicts: `NO DATA`, `SINGLE CANDIDATE`, `AMBIGUOUS`, `CONTESTED`, `UNIDENTIFIED` |

## What it gets you

The citations are the half that usually gets thrown away, and they are the half
that lets a sense be dated and checked:

```
  ब्राह्मी brāhmī  [f.]  (< fr. brahman)
      the wife of Brahmā                           ŚBr.
      the Sarasvatī river                          MBh.
      a medicinal plant                            Suśr.
```

The collision falls out of the synonym sets without anyone claiming anything:

```
Synonym collisions - one name, more than one plant
  ब्राह्मी         claimed by ब्राह्मी, मण्डूकपर्णी   [BPN, RVN]
  मण्डूकपर्णी      claimed by ब्राह्मी, मण्डूकपर्णी   [BPN]
```

And six names come back in six different states of evidence — none of them an
identification:

```
name           verdict            candidates
ब्राह्मी       AMBIGUOUS          2
मण्डूकपर्णी    CONTESTED          2
वचा            SINGLE CANDIDATE   1
अश्वगन्धा      SINGLE CANDIDATE   1
सञ्जीवनी       UNIDENTIFIED       2
कुटकी          NO DATA            0
```

## ⚠️ What this is not

**This is corpus work, not medicine.** Nothing in this folder is a medical
statement, a dosage, a preparation, or a basis for using any plant for any
purpose. A name correspondence is not a claim that a plant does anything.

**A candidate is not an identification.** Identifying a plant requires a
specimen and a botanist. This code produces their input, not their replacement.

**`NO DATA` means your sources are silent**, not that a name has no referent.

The three-way split this book keeps throughout applies here more sharply than
anywhere: *which text names this plant* is answerable from text; *which modern
taxon the name denotes* needs botany and ethnobotany; *whether the preparation
does what the text says* needs clinical evidence and is not a textual question
at all.

## The data

All data in both `--smoke` runs is **illustrative** — hand-written in the shape
of real reference works, quoting no edition. The *patterns* are real: the
brahmi / mandukaparni overlap between *Bacopa monnieri* and *Centella asiatica*
is a genuine long-running ambiguity, and सञ्जीवनी genuinely has no agreed
botanical identification. For real work you need real sources, each with its
own row in the ledger.

## Where people get stuck

- **Merging synonym sets across nighantus.** Two sources listing different
  synonyms for one headword is data. Merge them and you have made a claim no
  source made. `disagreements()` exists to show you where.
- **Throwing away citations.** A sense attested in the Śatapatha Brāhmaṇa and
  one attested in a 16th-century lexicon are different kinds of fact. Strip the
  abbreviation and they look identical.
- **Treating a Latin binomial as a fact because it is in Latin.** Every
  correspondence is somebody's claim, with a date and a method. Botanical names
  also change: *Herpestis monniera* and *Bacopa monnieri* are one plant.
- **Weighting sources by age or authority instead of method.** A 1908 survey is
  not better evidence than 2015 fieldwork for what a name means in use.
  `SOURCE_WEIGHT` ranks by what each method can see.
- **Letting `SINGLE CANDIDATE` read as "solved".** It means one taxon has been
  proposed and nothing contradicts it yet.
