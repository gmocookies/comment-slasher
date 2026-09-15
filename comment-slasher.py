import os
import sys
import shutil

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

dirs_to_process = [
    os.path.join(PROJECT_ROOT, "src", "main", "java"),
]

BACKUP_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comment_backups")


def get_bak_path(original_fp):
    _, path_no_drive = os.path.splitdrive(original_fp)
    rel = path_no_drive.lstrip(os.sep).lstrip("/")
    return os.path.join(BACKUP_ROOT, rel + ".bak")


def process_java_source(lines):
    new_lines = []
    removed_log = []
    in_block_comment = False
    block_comment_start_line = None
    block_comment_first_text = ""
    block_comment_is_whole_line = True

    for lineno, line in enumerate(lines, start=1):
        i = 0
        n = len(line)
        out_chars = []
        in_string = False
        in_char = False
        escape = False
        line_had_comment = False

        while i < n:
            c = line[i]

            if in_block_comment:
                line_had_comment = True
                if c == "*" and i + 1 < n and line[i + 1] == "/":
                    in_block_comment = False
                    leading_ws = line[:i]
                    if not out_chars and leading_ws.strip() == "":
                        out_chars.append(leading_ws)
                    i += 2
                else:
                    if not block_comment_first_text and c not in "* \t\r\n/":
                        snippet = line[i:].rstrip("\r\n").strip().lstrip("* \t")
                        if snippet:
                            block_comment_first_text = snippet
                    i += 1
                continue

            if escape:
                out_chars.append(c)
                escape = False
                i += 1
                continue

            if in_string:
                out_chars.append(c)
                if c == "\\":
                    escape = True
                elif c == '"':
                    in_string = False
                i += 1
                continue

            if in_char:
                out_chars.append(c)
                if c == "\\":
                    escape = True
                elif c == "'":
                    in_char = False
                i += 1
                continue

            if c == '"':
                in_string = True
                out_chars.append(c)
                i += 1
                continue

            if c == "'":
                in_char = True
                out_chars.append(c)
                i += 1
                continue

            if c == "/" and i + 1 < n:
                next_c = line[i + 1]
                if next_c == "/":
                    line_had_comment = True
                    comment_text = line[i + 2:].rstrip("\r\n").strip()
                    prefix = "".join(out_chars)
                    whole_line = prefix.strip() == ""
                    removed_log.append((lineno, f"// {comment_text}", whole_line))
                    break
                elif next_c == "*":
                    line_had_comment = True
                    in_block_comment = True
                    block_comment_start_line = lineno
                    prefix = "".join(out_chars)
                    block_comment_is_whole_line = prefix.strip() == ""

                    raw_comment = line[i + 2:]
                    close_idx = raw_comment.find("*/")
                    if close_idx != -1:
                        comment_content = raw_comment[:close_idx].strip()
                        in_block_comment = False
                        block_comment_first_text = comment_content
                        i = i + 2 + close_idx + 2
                        continue
                    else:
                        block_comment_first_text = raw_comment.strip().lstrip("* \t")
                        i = n
                        continue

            out_chars.append(c)
            i += 1

        remaining = "".join(out_chars)
        is_whitespace_only = remaining.strip() == ""

        if line_had_comment:
            if block_comment_start_line is not None and not in_block_comment:
                whole = block_comment_is_whole_line and is_whitespace_only
                desc = f"/* {block_comment_first_text} */" if block_comment_first_text else "/* ... */"
                removed_log.append((block_comment_start_line, desc, whole))
                block_comment_start_line = None
                block_comment_first_text = ""
                block_comment_is_whole_line = True
            elif block_comment_start_line is not None and in_block_comment:
                if not is_whitespace_only:
                    block_comment_is_whole_line = False

            if not is_whitespace_only:
                newline = "\r\n" if line.endswith("\r\n") else "\n"
                new_lines.append(remaining.rstrip("\r\n").rstrip(" \t") + newline)
        else:
            new_lines.append(line)

    if block_comment_start_line is not None:
        desc = f"/* {block_comment_first_text} */" if block_comment_first_text else "/* ... */"
        removed_log.append((block_comment_start_line, desc, block_comment_is_whole_line))

    return new_lines, removed_log


mode = "remove"
if len(sys.argv) > 1 and sys.argv[1].lower() == "revert":
    mode = "revert"

for d in dirs_to_process:
    for root, dirs, files in os.walk(d):
        for file in files:
            if not file.endswith(".java"):
                continue

            fp = os.path.join(root, file)
            bak_fp = get_bak_path(fp)

            if mode == "revert":
                if os.path.exists(bak_fp):
                    shutil.copy2(bak_fp, fp)
                    os.remove(bak_fp)
                    print(f"Reverted: {fp}")
                else:
                    print(f"No backup found for: {fp}")

            else:
                with open(fp, "r", encoding="utf-8") as f:
                    lines = f.readlines()

                new_lines, removed_log = process_java_source(lines)

                if new_lines != lines:
                    os.makedirs(os.path.dirname(bak_fp), exist_ok=True)
                    if not os.path.exists(bak_fp):
                        shutil.copy2(fp, bak_fp)

                    with open(fp, "w", encoding="utf-8") as f:
                        f.writelines(new_lines)

                    print(f"\n[Modified] {fp}  (backup -> {bak_fp})")
                    for lineno, comment, whole_line in removed_log:
                        kind = "whole-line" if whole_line else "inline  "
                        display = comment if len(comment) <= 80 else comment[:77] + "..."
                        safe_display = display.encode('ascii', 'replace').decode('ascii')
                        print(f"  line {lineno:>5}  [{kind}]  {safe_display}")

if mode == "remove":
    print("\nDone removing comments. Run 'python comment-slasher.py revert' to restore them.")
else:
    print("\nDone reverting.")
