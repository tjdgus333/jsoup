import understand
import csv
import sys

# --------------------------------------------------
# Usage:
# upython extract_metrics.py project.und methods.csv results.csv
# --------------------------------------------------

db_path = sys.argv[1]
input_csv = sys.argv[2]
output_csv = sys.argv[3]

LINE_TOLERANCE = 5

db = understand.open(db_path)

# --------------------------------------------------
# 1. Load all methods/functions from Understand
# --------------------------------------------------

understand_methods = []

for ent in db.ents("function,method ~unknown ~unresolved"):

    ref = ent.ref("definein")

    if ref is None:
        continue

    file_path = ref.file().relname().replace("\\", "/")
    line = ref.line()

    understand_methods.append({
        "entity": ent,
        "file": file_path,
        "line": line,
        "name": ent.name()
    })


# --------------------------------------------------
# 2. Read input CSV
# --------------------------------------------------

with open(input_csv, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    targets = list(reader)


# --------------------------------------------------
# 3. Find matching method
#    same file
#    same method name
#    line difference <= 5
# --------------------------------------------------

results = []

for target in targets:

    target_file = target["file"].strip().replace("\\", "/")
    target_method = target["method"].strip()
    target_line = int(target["line"])

    candidates = []

    for method in understand_methods:

        # File match
        file_match = (
            method["file"].endswith(target_file)
            or target_file.endswith(method["file"])
        )

        # Method name match
        method_match = method["name"] == target_method

        # ±5 lines
        line_diff = abs(method["line"] - target_line)

        if (
            file_match
            and method_match
            and line_diff <= LINE_TOLERANCE
        ):
            candidates.append({
                **method,
                "line_diff": line_diff
            })

    # --------------------------------------------------
    # No match
    # --------------------------------------------------

    if not candidates:

        results.append({
            "input_file": target_file,
            "input_method": target_method,
            "input_line": target_line,

            "matched_file": "",
            "matched_method": "NOT FOUND",
            "matched_line": "",
            "line_difference": "",

            "Cyclomatic": "",
            "CyclomaticStrict": "",
            "MaxNesting": "",
            "CountLineComment": "",
            "CountLineCode": "",
            "RatioCommentToCode": "",
            "HalsteadVol": "",
            "HalsteadMaintainIdx": "",

            "status": "NOT FOUND"
        })

        print(
            f"[NOT FOUND] "
            f"{target_method} "
            f"{target_file}:{target_line}"
        )

        continue


    # --------------------------------------------------
    # If multiple matches -> choose closest line
    # --------------------------------------------------

    candidates.sort(key=lambda x: x["line_diff"])
    best = candidates[0]

    ent = best["entity"]

    metrics = ent.metric(
        [
            "Cyclomatic",
            "CyclomaticStrict",
            "MaxNesting",
            "CountLineComment",
            "CountLineCode",
            "RatioCommentToCode",
            "HalsteadVol",
            "HalsteadMaintainIdx"
        ],
        format="raw"
    )


    results.append({
        "input_file": target_file,
        "input_method": target_method,
        "input_line": target_line,

        "matched_file": best["file"],
        "matched_method": best["name"],
        "matched_line": best["line"],
        "line_difference": best["line_diff"],

        "Cyclomatic": metrics.get("Cyclomatic"),
        "CyclomaticStrict": metrics.get("CyclomaticStrict"),
        "MaxNesting": metrics.get("MaxNesting"),
        "CountLineComment": metrics.get("CountLineComment"),
        "CountLineCode": metrics.get("CountLineCode"),
        "RatioCommentToCode": metrics.get("RatioCommentToCode"),
        "HalsteadVol": metrics.get("HalsteadVol"),
        "HalsteadMaintainIdx": metrics.get("HalsteadMaintainIdx"),

        "status": "MATCHED"
    })

    print(
        f"[MATCHED] "
        f"{target_method} "
        f"{target_file}:{target_line} "
        f"-> {best['file']}:{best['line']} "
        f"(diff={best['line_diff']})"
    )


# --------------------------------------------------
# 4. Save result CSV
# --------------------------------------------------

fieldnames = [
    "input_file",
    "input_method",
    "input_line",

    "matched_file",
    "matched_method",
    "matched_line",
    "line_difference",

    "Cyclomatic",
    "CyclomaticStrict",
    "MaxNesting",
    "CountLineComment",
    "CountLineCode",
    "RatioCommentToCode",
    "HalsteadVol",
    "HalsteadMaintainIdx",

    "status"
]

with open(
    output_csv,
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


db.close()

print()
print("==============================")
print("Finished")
print("Output:", output_csv)
print("==============================")