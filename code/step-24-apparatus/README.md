# Step 24 — Variant readings and the critical apparatus 📑

A critical edition has two parts. The large type at the top is one editor's
reconstructed text. The dense band at the foot of the page is the **critical
apparatus**, and it is the more valuable half for this project — because it is
the only place that records what the manuscripts *actually said*, rather than
what one editor concluded they originally said.

One apparatus entry:

```
1.1c समवेता ] समुपेता B1 B2 Dn ; समवेताः K ; om. S
```

Where this edition prints समवेता, manuscripts B1, B2 and Dn read समुपेता, K reads
समवेताः, and S does not have the word at all. Four readings, eight
witness-level facts, one line of 6-point type.

Every `--smoke` run uses **only the Python standard library** — no numpy, no
network, no GPU.

```bash
python3 parse_apparatus.py --smoke
python3 collate.py --smoke
```

## What each file is

| File | What it does | The point |
|---|---|---|
| `parse_apparatus.py` | Apparatus lines → structured variants: lemma, readings, witnesses, hands, and the Latin markers (`om.`, `add.`, `illeg.`, `lac.`) | **The sigla table is the parser's dictionary.** You cannot tell where a reading ends and its witnesses begin without knowing the witness symbols. Unparseable lines are reported, never dropped |
| `collate.py` | Variants → a witness × locus matrix, pairwise agreement, grouping by average linkage, and an omission profile | **Silence is not agreement** unless the editor collated that witness. Produces groups, explicitly *not* a stemma |

## What it gets you

From seven invented witnesses and nine apparatus lines, `collate.py` recovers
the structure without anyone's opinion entering into it:

```
Groups at agreement >= 0.75 (stopped when the closest pair reached 0.67)
  B1, B2, Dn       Bengal, Deccan         1575-1690
  M1, M2           Malayalam              1655-1668
  K                Kashmir                1489-1489
  S                South                  1710-1710

Omission profile - the interpolation signal
  1.1c     absent from S                (South)
  3.7      absent from S, M1, M2        (Malayalam, South)
```

And a single locus traced across the tradition:

```
Trace of 2.4a
  सागरम्                   Dn,S,M1,M2       (Deccan, Malayalam, South)
  महासागरम्                B1,B2            (Bengal)
  अर्णवम्                  K                (Kashmir)
```

The ocean is "the ocean" in four witnesses and "the great ocean" in two. That is
a claim growing, measured. **What it is not** is evidence about which reading is
older, or about anything that happened outside the manuscripts.

## The three honest limits

`collate.py` refuses to do three things it would be easy to make it do:

- **No stemma.** A family tree requires deciding which readings are secondary.
  That is editorial judgement, not arithmetic. Agreement is evidence *for* a
  stemma, not one.
- **No dating of readings.** Nothing in a witness matrix says which reading came
  first. Agreement can mean shared ancestry, shared correction, or coincidence —
  and manuscripts copied from several exemplars break the tree model outright.
- **No history.** A passage missing from the southern witnesses fits three
  different stories: added in the north, lost in the south, or never collated.
  The matrix cannot choose, and neither can you from the matrix alone.

## The data

The apparatus and sigla in both `--smoke` runs are **invented** — shaped like a
real apparatus, belonging to no edition. Nothing about any actual text should be
concluded from them. Real apparatus data comes from a real edition, together
with its front matter, which is where the sigla table and the list of collated
witnesses live.

## Where people get stuck

- **Treating silence as agreement.** Most apparatus are *negative*: only
  deviations are listed. Silence means agreement only for witnesses collated
  for that passage, and the apparatus does not mark the difference. That comes
  from the front matter, which is why `collated` is a required argument.
- **Merging two editions' sigla.** `B1` in one edition is not `B1` in another.
  Every record here carries its `edition`, and `collate.py` stops if it is
  handed more than one.
- **Reading `illeg.` or `lac.` as omission.** Present-but-unreadable and a hole
  in the palm leaf are not "the witness lacks this passage". Conflating them
  manufactures interpolation evidence out of damage.
- **Letting OCR near it.** [Step 21](../step-21-vision/) handles running text.
  An apparatus is 6-point type, heavy abbreviation, sigla with subscripts, and a
  `]` that carries the whole grammar. Transcribe apparatus by hand, or check
  every line.
- **Forgetting the first hand.** `B1ac` and `B1pc` are two readings in one
  manuscript. `collate.py` takes the corrected text as the witness and keeps the
  first hand out of the matrix — a defensible default, not the only one.
