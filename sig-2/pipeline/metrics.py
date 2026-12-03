"""LandCheck equations generalized to four categories; no invented references."""
import math
import random
import statistics


def classification(pairs, classes):
    matrix = [[0 for _ in classes] for _ in classes]
    for reference, predicted in pairs:
        if reference not in classes or predicted not in classes:
            raise ValueError('Unknown class')
        matrix[classes.index(reference)][classes.index(predicted)] += 1
    rows = list(map(sum, matrix))
    cols = [sum(row[j] for row in matrix) for j in range(len(classes))]
    n = sum(rows)
    oa = sum(matrix[i][i] for i in range(len(classes))) / n if n else None
    pe = sum(a*b for a, b in zip(rows, cols)) / n**2 if n else None
    return {'n': n, 'matrix': matrix, 'orientation': 'rows=reference; columns=OSM',
            'oa': oa, 'pe': pe, 'kappa': (oa-pe)/(1-pe) if n and pe < 1 else None,
            'pa': [matrix[i][i]/rows[i] if rows[i] else None for i in range(len(classes))],
            'ua': [matrix[i][i]/cols[i] if cols[i] else None for i in range(len(classes))]}


def position(residuals):
    if not residuals:
        return dict.fromkeys(['rmse_x', 'rmse_y', 'rmse_2d', 'ce90_estimate', 'p90_empirical', 'mean_dx', 'mean_dy', 'bias_m', 'sd_x', 'sd_y', 'mean_dx_ci95', 'mean_dy_ci95'], None) | {'n': 0}
    if any(not math.isfinite(v) for pair in residuals for v in pair):
        raise ValueError('Non-finite residual')
    n = len(residuals)
    x, y = zip(*residuals)
    rx = math.sqrt(sum(v*v for v in x)/n)
    ry = math.sqrt(sum(v*v for v in y)/n)
    radial = sorted(math.hypot(a, b) for a, b in residuals)
    mx, my = statistics.mean(x), statistics.mean(y)
    sx, sy = (statistics.stdev(x), statistics.stdev(y)) if n > 1 else (None, None)
    ci_x = ci_y = None
    if n > 1:
        from scipy.stats import t
        crit = float(t.ppf(.975, n-1))
        ci_x = [mx-crit*sx/math.sqrt(n), mx+crit*sx/math.sqrt(n)]
        ci_y = [my-crit*sy/math.sqrt(n), my+crit*sy/math.sqrt(n)]
    return {'n': n, 'rmse_x': rx, 'rmse_y': ry, 'rmse_2d': math.hypot(rx, ry),
            'ce90_estimate': 1.5175*math.hypot(rx, ry), 'p90_empirical': radial[math.ceil(.9*n)-1],
            'mean_dx': mx, 'mean_dy': my, 'bias_m': math.hypot(mx, my),
            'sd_x': sx, 'sd_y': sy, 'mean_dx_ci95': ci_x, 'mean_dy_ci95': ci_y}


def moran(coordinates, values, permutations=999, seed=42):
    """Global Moran's I, symmetric binary 4-nearest neighbours, two-sided permutation."""
    n = len(values)
    if n < 5:
        return {'i': None, 'p_value': None, 'reason': 'Minimal lima residual independen diperlukan.'}
    mean = statistics.mean(values)
    z = [v-mean for v in values]
    denominator = sum(v*v for v in z)
    if denominator == 0:
        return {'i': None, 'p_value': None, 'reason': 'Varians residual nol.'}
    edges = set()
    for i, point in enumerate(coordinates):
        nearest = sorted((math.dist(point, other), j) for j, other in enumerate(coordinates) if i != j)[:4]
        for _, j in nearest:
            edges.add((i, j))
            edges.add((j, i))
    def score(arr):
        return n/len(edges)*sum(arr[i]*arr[j] for i, j in edges)/denominator
    observed = score(z)
    expected = -1/(n-1)
    rng = random.Random(seed)
    exceed = 0
    for _ in range(permutations):
        shuffled = z[:]
        rng.shuffle(shuffled)
        exceed += abs(score(shuffled)-expected) >= abs(observed-expected)
    return {'i': observed, 'p_value': (exceed+1)/(permutations+1), 'expected': expected,
            'permutations': permutations, 'seed': seed, 'weights': 'symmetric binary 4-NN; no row standardization',
            'interpretation': 'Eksploratif pada sampel berstrata; bukan pembuktian sebab-akibat.'}


def stratified(records, target, seed=42):
    groups = {}
    for record in sorted(records, key=lambda x: x['id']):
        groups.setdefault(record['category'], []).append(record)
    rng = random.Random(seed)
    for group in groups.values():
        rng.shuffle(group)
    picked = []
    while len(picked) < target and any(groups.values()):
        for category in sorted(groups):
            if groups[category] and len(picked) < target:
                picked.append(groups[category].pop())
    counts = {c: sum(r['category'] == c for r in records) for c in groups}
    sampled = {c: sum(r['category'] == c for r in picked) for c in groups}
    return [r | {'stratum_N': counts[r['category']], 'stratum_n': sampled[r['category']],
                 'inclusion_probability': sampled[r['category']]/counts[r['category']]} for r in picked]
