# Comment Slasher

A small Python script that strips comments out of Java source files - handy for cleaning up code you've inherited from someone else, or for stripping the verbose/redundant comments that AI-generated code tends to come with.

## What it does

- Walks `src/main/java` (relative to wherever the script lives) and finds every `.java` file.
- Removes `//` line comments and `/* ... */` block comments (including comments that span multiple lines).
- Understands Java string and char literals (`"..."` and `'...'`), so it won't accidentally treat a `//` or `/*` inside a string as a real comment.
- If removing a comment leaves a line completely blank, that blank line is dropped instead of leaving empty gaps.
- Trims trailing whitespace left behind on lines where an inline comment used to be.
- Prints a log of exactly what it removed from each file (line number, whether it was a whole-line or inline comment, and a preview of the comment text).
- Backs up the original file before modifying it, and can restore everything back to the original with a single command.

## Requirements

- Python 3 (no external dependencies - it only uses `os`, `sys`, and `shutil`)

## Setup

Place the script inside your project so that `src/main/java` sits one directory above it. For example:

```
your-project/
├── src/
│   └── main/
│       └── java/
│           └── ...   <- your .java files
└── scripts/
    └── comment-slasher.py   <- put the script here
```

The script figures out your project root as "the parent of the folder this script is in," then looks for `src/main/java` under that. If your layout is different, either move the script to the right spot or edit the `dirs_to_process` list near the top of the file.

## Usage

### Remove comments

From the folder containing the script:

```bash
python comment-slasher.py
```

This will:

1. Recursively scan `src/main/java` for `.java` files.
2. For each file that contains comments, back up the original into a `comment_backups/` folder (created next to the script), mirroring the file's original path.
3. Overwrite the file with the comment-free version.
4. Print a report of what was removed, e.g.:

```
[Modified] /path/to/project/src/main/java/com/example/Foo.java  (backup -> /path/to/scripts/comment_backups/path/to/project/src/main/java/com/example/Foo.java.bak)
  line     3  [whole-line]  // TODO: refactor this later
  line    12  [inline  ]  /* default value */
```

If a file has no comments, or nothing changes, it's left untouched and not backed up.

### Revert (restore original files)

```bash
python comment-slasher.py revert
```

This walks the same directory, and for every `.java` file with a matching backup in `comment_backups/`, copies the backup back over the current file and deletes the backup. Files without a backup are reported as skipped (`No backup found for: ...`), since it means they were never modified.

## Notes & caveats

- **Backups are only made once per file.** If you run the "remove" mode twice in a row, the second run won't overwrite the existing backup — it'll just leave it alone (since there won't be any comments left to strip). This means the backup always reflects the *true original* file, not an intermediate state.
- **It only processes `.java` files** under `src/main/java`. Other file types or directories are ignored.
- **It does not touch Javadoc semantics** — Javadoc comments (`/** ... */`) are treated like any other block comment and will be removed. If you want to keep Javadoc/API documentation, review the output before committing, or adjust the script to special-case `/**`.
- Comments inside string/char literals (e.g. `String s = "// not a comment";`) are correctly left alone.
- Run this on code that's under version control (git, etc.) so you have an extra safety net beyond the script's own backup system.

# readme made by ai 
