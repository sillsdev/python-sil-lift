# Producing conformant LIFT {#producing-conformant-lift}

This guide is for anyone writing a LIFT *exporter*: code in any language that turns another application's data model into LIFT 0.13. `sil-lift` serves two roles for that work:

- a conformance gate that checks the output against both the schema and the semantics a schema can't express;
- a reference for the shapes and text rules the output must follow.

Writing LIFT is much easier than parsing it: an exporter only emits the subset of constructs its own model produces, and never faces the full spec's optionality. The hard part is the details (the `.lift-ranges` companion, per-writing-system text, stable ids, and XML escaping), and those are exactly what the checks below catch.

## Zipped packages {#zipped-packages}

LIFT is usually moved around as a single `.zip`; FieldWorks and The Combine both import and export that way. `sil-lift` reads and writes zipped packages directly, in either layout the ecosystem uses: the files at the archive root, or nested under one top-level folder.

### Reading a package {#reading-a-package}

`sil_lift.load("package.zip")` extracts to a temp directory, locates the single `.lift`, and loads it (companions and media resolve as usual).

- The `validate`, `stats`, `check-media`, and `export` CLI commands accept a `.zip` path too, so the gate below runs against a package as-is.
- `stats` and `export` read the `.lift` as a stream, and extract only the `.lift` rather than the whole package. They stay cheap on a media-heavy package, and the extraction limit applies to the `.lift` alone rather than to everything beside it.
- Extraction is capped at 10 GiB and 100,000 members. A package over either limit is refused with a `LiftParseError`, as is one whose member paths escape the extraction directory.

### Writing a package {#writing-a-package}

`Lexicon.save_zip("out.zip", wrap_folder="MyDict")` packages the `.lift`, its `.lift-ranges`, and every other file in the source folder (media, `WritingSystems/`, `consent/`, ...) into a zip.

- `wrap_folder` defaults to a top-level folder named after the zip (the FieldWorks/Combine import convention); pass `False` for a flat archive.
- Entries whose content changed since the load are stamped with a fresh `dateModified` on the way out, exactly as on `save()`.
    - A package is what an importing tool reconciles from, so a stale date there would make an updated lexicon look untouched.
    - It takes the same `stamp=` and `when=` options as `save()`; see [How the stamp is applied](../fidelity.md#how-the-stamp-is-applied).

The `.lift` and `.lift-ranges` keep their byte-fidelity inside the package; the zip container itself is not byte-reproducible.

## Validate the output as a conformance gate {#validate-the-output-as-a-conformance-gate}

Point `sil-lift validate` at a `.lift` file. It runs RELAX NG over both the `.lift` and its `.lift-ranges` companion, plus semantic checks the grammar can't express:

- dangling `relation`/`variant` references;
- duplicate GUIDs;
- range-element parent integrity;
- trait and grammatical-info values not defined in their range;
- header `range/@href` references that resolve to no companion.

For CI, fail on anything and emit machine-readable findings:

```
sil-lift validate export.lift --strict --no-check-media --format json
```

- `--strict` makes warnings (not just errors) fail the run.
- `--no-check-media` skips the filesystem media-presence check, whose `missing-media` findings are noise when the audio/photo files are not in the same folder as the `.lift` in CI.
- `--format json` prints a single JSON object (`{"problems": [...], "summary": {...}}`) instead of human text; its exit codes and schema are a supported, SemVer-covered interface (see [the command line guide](cli.md)).
- `--allow CODE[,CODE...]` (repeatable) keeps a tolerated code, such as FLEx's `uri-not-rfc`, from failing the run. Its findings are printed but not counted.
- `--require-ids` additionally reports an error for each entry without a `guid` and each sense without an `id`, which is useful when a later re-import must update rather than duplicate.

### Guarding against silent data loss {#guarding-against-silent-data-loss}

Silent data loss is the failure mode that makes flat CSV export lossy. Guard against it by asserting counts with `stats --format json` against your source model:

```
sil-lift stats export.lift --format json
```

It reports `entries`, `senses`, `examples`, `media_refs`, `languages`, and per-name `traits` counts.

### Running the gate without a Python toolchain {#running-the-gate-without-a-python-toolchain}

A TypeScript or C# project's CI can run the same check without installing Python, via the bundled GitHub Action:

```yaml
- uses: sillsdev/python-sil-lift@v0.1.0
  with:
    path: export.lift
    strict: "true"
    no-check-media: "true"
    allow: "uri-not-rfc"
    format: json
```

or the container image, built from the repo's `Dockerfile`:

```
docker build -t sil-lift .
docker run --rm -v "$PWD:/work" -w /work sil-lift validate export.lift --strict
```

## The `.lift-ranges` companion {#the-lift-ranges-companion}

Controlled vocabularies (parts of speech, semantic domains, and any other trait-keyed value set) live in a sibling `.lift-ranges` file, referenced from the `<header>`:

```xml
<header>
  <ranges>
    <range id="grammatical-info" href="mydict.lift-ranges"/>
    <range id="semantic-domain-ddp4" href="mydict.lift-ranges"/>
  </ranges>
</header>
```

The `.lift-ranges` file carries each range's full definition. Values are `<range-element>`s; `parent` builds a hierarchy; `label` / `abbrev` / `description` are multitexts:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<lift-ranges>
  <range id="grammatical-info">
    <range-element id="Noun">
      <label><form lang="en"><text>noun</text></form></label>
      <abbrev><form lang="en"><text>n</text></form></abbrev>
    </range-element>
  </range>
  <range id="semantic-domain-ddp4">
    <range-element id="1.6.1.2">
      <label><form lang="en"><text>Bird</text></form></label>
    </range-element>
  </range>
</lift-ranges>
```

An entry then refers to a value by id: a sense's part of speech is `<grammatical-info value="Noun"/>`, and a semantic domain is `<trait name="semantic-domain-ddp4" value="1.6.1.2"/>`. `sil-lift validate` checks those references, so emit the ranges your data actually uses:

- a value that isn't defined in its range is an `undefined-range-value` warning;
- a `parent` that isn't a sibling id is a `range-parent` error.

Those comparisons are NFC-normalized, so an id and the value or `parent` referring to it may differ in Unicode normalization. That difference is a `normalization-mismatch` warning rather than an error. Still, write one consistent normalization if you can: consumers that compare raw strings will not resolve those references. See also [Ranges and media](folder-media.md).

If you build the export in Python, `Lexicon.add_ranges_file()`, `RangesFile.add_range()`, and `Range.add_element()` construct the companion and add the header references for you; `open_writer(..., ranges=...)` does the same on the streaming path.

## Text and multitext {#text-and-multitext}

Every human-language string in LIFT is a *multitext*: one `<form>` per writing system, each wrapping a `<text>`:

```xml
<lexical-unit>
  <form lang="seh"><text>kanga</text></form>
  <form lang="pt"><text>galinha</text></form>
</lexical-unit>
```

A model that keys strings by language code (a `MultiString`, a `Record<code, string>`, a `dict[str, str]`) maps onto this one-to-one: one entry per key becomes one `<form lang="…">`. At most one form per language is allowed in a single multitext; `sil-lift` warns `duplicate-form-lang` otherwise.

XML escaping is the one genuinely correctness-sensitive part:

- in element text, `&`, `<`, and `>` must be escaped (`&amp;`, `&lt;`, `&gt;`);
- in attribute values, the quote character must be escaped too.

`sil-lift`'s writer applies exactly these rules and never alters whitespace inside `<text>`: it adds no indentation there, because that would corrupt the lexical data. To match its output, use an XML library to do the escaping and leave `<text>` content byte-for-byte as your source has it.
