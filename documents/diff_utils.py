import difflib


def calculate_similarity(text_a, text_b):
    if not text_a and not text_b:
        return 1.0
    if not text_a or not text_b:
        return 0.0
    return difflib.SequenceMatcher(None, text_a, text_b).ratio()


def compare_versions(content_v1, content_v2):
    lines_v1 = content_v1.splitlines(keepends=True)
    lines_v2 = content_v2.splitlines(keepends=True)

    added = []
    removed = []
    modified = []
    unchanged = []

    differ = difflib.Differ()
    diff_result = list(differ.compare(lines_v1, lines_v2))
    pending_removals = []

    for line in diff_result:
        code = line[:2]
        text = line[2:].rstrip('\n')

        if code == '  ':
            if pending_removals:
                removed.extend(pending_removals)
                pending_removals = []
            unchanged.append(text)
        elif code == '- ':
            pending_removals.append(text)
        elif code == '+ ':
            if pending_removals:
                removed_line = pending_removals.pop(0)
                similarity = difflib.SequenceMatcher(None, removed_line, text).ratio()
                if similarity > 0.3:
                    modified.append({"from": removed_line, "to": text, "similarity": round(similarity, 2)})
                else:
                    removed.append(removed_line)
                    added.append(text)
            else:
                added.append(text)

    if pending_removals:
        removed.extend(pending_removals)

    unified = list(difflib.unified_diff(
        lines_v1, lines_v2,
        fromfile='version_old',
        tofile='version_new',
        lineterm='',
    ))

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
        "unified_diff": unified,
        "summary": {
            "added_count": len(added),
            "removed_count": len(removed),
            "modified_count": len(modified),
            "unchanged_count": len(unchanged),
            "similarity_percent": round(calculate_similarity(content_v1, content_v2) * 100, 2),
        }
    }