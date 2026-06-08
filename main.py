import os
import sys

from answer_filler import apply_answers, build_answer_lookup
from config import (
    ANSWERS_DIR,
    CORRECT_ANSWER_SUFFIX,
    EXAM_TEMPLATE_SUFFIX,
    MAIN_DIR,
    MAPPING_DIR,
    OUTPUT_DIR,
    TAGS_SUFFIX,
)
from loader import load_answers, load_main, load_mapping
from merger import apply_lookup, build_lookup
from writer import write_output

def get_stems(directory: str, own_suffix: str) -> dict:
    """
    Return {base_name: filename} for xlsx files in directory.
    - Ignores ~$ Excel lock files (created when a file is open in Excel).
    - Strips only this folder's own suffix to get the base name.
      e.g. in exam template/: 'NCM112GEP_exam_template.xlsx' → 'NCM112GEP'
           in tags/:           'NCM112GEP_tags.xlsx'          → 'NCM112GEP'
           no suffix present:  'NCM112GEP.xlsx'               → 'NCM112GEP'
    """
    result = {}
    for f in sorted(os.listdir(directory)):
        if f.startswith("~$"):
            continue
        if not f.endswith(".xlsx"):
            continue
        stem = os.path.splitext(f)[0]
        base = stem[: -len(own_suffix)] if stem.endswith(own_suffix) else stem
        if base not in result:
            result[base] = f
    return result


def scan_folders() -> tuple:
    exam_files   = get_stems(MAIN_DIR,    EXAM_TEMPLATE_SUFFIX)
    tag_files    = get_stems(MAPPING_DIR, TAGS_SUFFIX)
    answer_files = get_stems(ANSWERS_DIR, CORRECT_ANSWER_SUFFIX)

    print(f"  📂 exam template/   → {len(exam_files)} file(s)")
    for base, f in sorted(exam_files.items()):
        print(f"       • {f}  (base: '{base}')")

    print(f"  📂 tags/            → {len(tag_files)} file(s)")
    for base, f in sorted(tag_files.items()):
        print(f"       • {f}  (base: '{base}')")

    print(f"  📂 correct answer/  → {len(answer_files)} file(s)")
    for base, f in sorted(answer_files.items()):
        print(f"       • {f}  (base: '{base}')")

    return exam_files, tag_files, answer_files


def resolve_file_sets(exam_files, tag_files, answer_files) -> list:
    if not exam_files:
        print(f"\n❌  No xlsx files found in '{MAIN_DIR}/'")
        sys.exit(1)

    sets = []
    for base, main_filename in sorted(exam_files.items()):
        tags_filename    = tag_files.get(base)
        answers_filename = answer_files.get(base)

        if tags_filename is None:
            print(f"\n  ⚠️  '{base}': no matching tags file → metadata columns will be left blank.")

        if answers_filename is None:
            print(f"  ℹ️  '{base}': no matching correct answer file → iscorrect columns will be left as-is.")

        sets.append({
            "base":    base,
            "main":    main_filename,
            "tags":    tags_filename,
            "answers": answers_filename,
        })

    return sets


def process_set(file_set: dict) -> None:
    base        = file_set["base"]
    main_path   = os.path.join(MAIN_DIR,   file_set["main"])
    output_path = os.path.join(OUTPUT_DIR, f"{base}_completed.xlsx")

    template_df, main_df, sheet_names = load_main(main_path)
    print(f"\n📄 {file_set['main']}  ({len(main_df)} rows)")
    print(f"   Columns found: {list(main_df.columns)}")

    if file_set["answers"]:
        answers_path = os.path.join(ANSWERS_DIR, file_set["answers"])
        answers_df, answer_col = load_answers(answers_path)
        answer_lookup = build_answer_lookup(answers_df, answer_col)
        main_df = apply_answers(main_df, answer_lookup)
    else:
        print(f"   ⏭️  Skipping answer fill (no correct answer file)")

    if file_set["tags"]:
        tags_path   = os.path.join(MAPPING_DIR, file_set["tags"])
        tags_df     = load_mapping(tags_path)
        meta_lookup = build_lookup(tags_df)
        main_df, unmatched = apply_lookup(main_df, meta_lookup)
        if unmatched:
            print(f"   ⚠️  No TOPIC match for Question No.: {sorted(unmatched)}")
        else:
            print(f"   ✅ All metadata rows matched and filled!")
    else:
        print(f"   ⏭️  Skipping metadata fill (no tags file)")

    write_output(template_df, main_df, sheet_names, output_path)
    print(f"   💾 Saved → {output_path}")


def main() -> None:
    print("\n🚀 Quiz Filler Starting...\n")
    print("  Scanning folders...\n")

    try:
        exam_files, tag_files, answer_files = scan_folders()
        file_sets = resolve_file_sets(exam_files, tag_files, answer_files)

        print(f"\n📂 Matched {len(file_sets)} set(s):\n")
        for s in file_sets:
            print(f"   • {s['base']}")
            print(f"       exam template  : {s['main']}")
            print(f"       tags           : {s['tags'] or '(none — metadata will be blank)'}")
            print(f"       correct answer : {s['answers'] or '(none — iscorrect untouched)'}")

        for file_set in file_sets:
            process_set(file_set)

        print(f"\n✅ Done — {len(file_sets)} file(s) processed.\n")

    except ValueError as exc:
        print(f"\n❌ Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError as exc:
        print(f"\n❌ File not found: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
