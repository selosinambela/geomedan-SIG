"""Design-based estimates for stratified SRS; no inference from incomplete response."""
import math
import random
import statistics
from .metrics import classification

OUTSIDE = 'Di luar ruang lingkup'

def matrix_statistics(matrix):
    n = sum(map(sum, matrix))
    if not n:
        return {'oa': None, 'kappa': None, 'pa': [None]*len(matrix), 'ua': [None]*len(matrix)}
    rows = list(map(sum, matrix))
    cols = [sum(row[j] for row in matrix) for j in range(len(matrix))]
    oa = sum(matrix[i][i] for i in range(len(matrix))) / n
    pe = sum(a*b for a,b in zip(rows,cols)) / n**2
    return {'oa': oa, 'kappa': (oa-pe)/(1-pe) if pe < 1 else None,
            'pa': [matrix[i][i]/rows[i] if rows[i] else None for i in range(len(matrix))],
            'ua': [matrix[i][i]/cols[i] if cols[i] else None for i in range(len(matrix))]}

def percentile_ci(values):
    import numpy as np
    valid = [v for v in values if v is not None and math.isfinite(v)]
    return [float(x) for x in np.quantile(valid,[.025,.975])] if valid else None

def design_estimates(sample, labels, kind, repetitions=999, seed=42):
    """Require every selected sample to have a reviewed response; do not impute nonresponse.

    N_h/n_h weights estimate object counts, never area. Percentile bootstrap is
    stratified with replacement (no finite-population correction); intervals
    are approximate. OA also has the SRSWOR analytic variance with FPC.
    """
    key = 'reference_class' if kind == 'classification' else 'dx_m'
    complete = bool(sample) and all(key in r for r in sample)
    base = {'status': 'Tersedia' if complete else 'Belum cukup referensi',
            'selected': len(sample), 'validated': sum(key in r for r in sample),
            'population': sum({r['category']: r['stratum_N'] for r in sample}.values()),
            'method': 'N_h/n_h; acak berstrata tanpa penggantian; populasi objek OSM sesuai jenis geometri',
            'estimate': None, 'ci95': None,
            'uncertainty_method': f'Bootstrap persentil berstrata dengan penggantian; strata sensus tetap, strata lainnya tanpa FPC; {repetitions} replikasi, seed {seed}. Interval aproksimasi, dapat degenerat pada strata homogen.'}
    if not complete:
        base['reason'] = 'Estimasi populasi ditahan sampai seluruh sampel terpilih memiliki referensi; nonrespons tidak diasumsikan acak.'
        return base
    groups = {}
    for r in sample:
        groups.setdefault(r['category'], []).append(r)
    for group in groups.values():
        if len(group) != group[0]['stratum_n']:
            raise ValueError('Incomplete stratum')
    total = base['population']
    def estimate(groups):
        if kind == 'classification':
            matrix = [[0.0 for _ in labels] for _ in labels]
            for group in groups.values():
                weight = group[0]['stratum_N']/len(group)
                for r in group:
                    matrix[labels.index(r['reference_class'])][labels.index(r['category'])] += weight
            return dict(matrix=matrix, **matrix_statistics(matrix))
        mx=my=xx=yy=0.0
        for group in groups.values():
            weight = group[0]['stratum_N']/len(group)/total
            for r in group:
                x,y=r['dx_m'],r['dy_m']
                mx+=weight*x; my+=weight*y; xx+=weight*x*x; yy+=weight*y*y
        return {'mean_dx': mx, 'mean_dy': my, 'rmse_x': math.sqrt(xx), 'rmse_y': math.sqrt(yy),
                'rmse_2d': math.sqrt(xx+yy), 'ce90_estimate': 1.5175*math.sqrt(xx+yy), 'bias_m': math.hypot(mx,my)}
    point = estimate(groups)
    rng=random.Random(seed)
    draws=[estimate({h: g if len(g)==g[0]['stratum_N'] else rng.choices(g,k=len(g)) for h,g in groups.items()}) for _ in range(repetitions)]
    keys=['oa','kappa'] if kind=='classification' else list(point)
    intervals={k:percentile_ci([d[k] for d in draws]) for k in keys}
    if kind=='classification':
        for key in ['pa','ua']:
            intervals[key]=[percentile_ci([d[key][i] for d in draws]) for i in range(len(labels))]
        variance=0.0
        estimable=True
        for g in groups.values():
            N,n=g[0]['stratum_N'],len(g)
            if n==N: continue
            if n<2:
                estimable=False
                break
            correct=[int(r['reference_class']==r['category']) for r in g]
            variance+=(N/total)**2*(1-n/N)*statistics.variance(correct)/n
        base['oa_standard_error_fpc']=math.sqrt(variance) if estimable else None
        base['oa_ci95_normal_fpc']=[max(0,point['oa']-1.96*math.sqrt(variance)),min(1,point['oa']+1.96*math.sqrt(variance))] if estimable else None
    base.update(estimate=point,ci95=intervals,replicates=repetitions,seed=seed)
    return base

def residual_diagnostics(residuals):
    """Screen CE90 assumptions; a non-significant test never proves normality."""
    if len(residuals)<8:
        return {'status':'Belum cukup data untuk diagnosis distribusi','normality_p_x':None,'normality_p_y':None,'variance_ratio':None}
    from scipy.stats import shapiro
    x,y=zip(*residuals)
    vx,vy=statistics.variance(x),statistics.variance(y)
    return {'status':'Diagnostik eksploratif; keputusan CE90 memerlukan tinjauan',
            'normality_p_x':float(shapiro(x).pvalue) if vx>0 else None,
            'normality_p_y':float(shapiro(y).pvalue) if vy>0 else None,
            'variance_ratio':max(vx,vy)/min(vx,vy) if min(vx,vy)>0 else None,
            'note':'Shapiro-Wilk per sumbu; ukuran sampel dan korelasi spasial memengaruhi interpretasi. CE90 1,5175×RMSE tetap estimasi bersyarat.'}
