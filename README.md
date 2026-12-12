# premiere-downgrade

Open a Premiere Pro project in an **older** version of Premiere.

Premiere refuses to open projects saved by a newer version. This tool takes
the newer project and makes a copy that the older Premiere accepts. Your
original project is never changed.

## How it works

You give it two projects:

1. **The newer project**: the one that won't open.
2. **A reference project**: any project saved in the older Premiere. A blank
   one is fine (open the older Premiere, make a new project, save it).

A `.prproj` file is compressed XML, and every item in it (the project, clips,
media, video streams…) carries a version number. The tool reads the numbers
the older Premiere writes, in the reference project, and lowers any higher
number in the newer project to match. Nothing else in the file changes.

Because it learns the numbers from your reference project, it isn't tied to
particular Premiere versions. It needs no updating when a new Premiere comes out.

## Mac app (drag and drop)

Build it once:

```sh
./build_app.sh
```

This creates `dist/Premiere Downgrade.app`. Drop **both** projects onto it,
in any order, and the converted copy is saved next to the newer project as
`<name>_v<version>.prproj`. You can also drop just one project, or
double-click the app, and it will ask for the files.

Python 3 is required. It comes with Apple's Command Line Tools or Homebrew.

## Command line

```sh
python3 premiere_downgrade.py "My Edit.prproj" "Blank Old Version.prproj"
```

Use `-o` to choose the output path. It works on macOS, Windows and Linux, with
no extra packages.

## What to expect

- **Tested:** a Premiere 2027 project (project version 46) converted with a
  2026 reference (version 45) opened in Premiere 2026.
- The tool lists anything in the newer project that the reference project
  doesn't contain, such as a feature you never used in the reference. These are
  kept as they are, which is usually fine. If the converted project still won't
  open, those items are the first suspects.
- Effects or features that only exist in the newer Premiere may be missing or
  show errors in the older one. Check the converted project before relying on it.
- If a project still won't open, exporting **File → Export → Final Cut Pro XML**
  from the newer Premiere and importing that file is a more robust fallback,
  though it loses some effects.

## Tests

```sh
python3 -m unittest discover -s tests
```

## License

MIT
