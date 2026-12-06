"""Heuristic row reconstruction from PaddleOCR bounding boxes."""
from statistics import median


def reconstruct_rows(lines, lang='fr'):
    fragments = []
    for item in lines:
        text = str(item.get('text', '')).strip()
        box = item.get('position')
        if not text:
            continue
        if not isinstance(box, (list, tuple)) or len(box) != 4:
            return '\n'.join(str(x.get('text', '')) for x in lines)
        x1, y1, x2, y2 = map(float, box)
        if x2 <= x1 or y2 <= y1:
            return '\n'.join(str(x.get('text', '')) for x in lines)
        fragments.append((x1, y1, x2, y2, text))
    rows = []
    for f in sorted(fragments, key=lambda f: (f[1]+f[3])/2):
        center = (f[1]+f[3])/2
        compatible = []
        for row in rows:
            rc = median((x[1]+x[3])/2 for x in row)
            rh = median(x[3]-x[1] for x in row)
            distance = abs(center-rc)
            if distance <= .45 * min(rh, f[3]-f[1]):
                compatible.append((distance, row))
        if compatible:
            min(compatible, key=lambda x:x[0])[1].append(f)
        else:
            rows.append([f])
    rows.sort(key=lambda row: median((x[1]+x[3])/2 for x in row))
    return '\n'.join(' '.join(f[4] for f in sorted(row, key=lambda f:f[0], reverse=lang=='ar')) for row in rows)
