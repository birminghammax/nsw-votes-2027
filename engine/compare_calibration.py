"""Offline component comparison for the second calibration report."""
from collections import Counter

import numpy as np

from model.swing_calibration import (
    YEARS, METHODS, MAJORS, Calibration, SwingCalibration, breakthrough_counts,
    evaluate, official, prepare, residuals, save, simulate_fold, snapshot,
)


def main():
    prior, counts, result = {}, {}, {}
    for year in YEARS:
        data = snapshot(year)
        original = simulate_fold(data, METHODS[0])
        runs = {}
        if prior:
            new, profiles = prepare(year, data)
            for label, inputs, method in [
                    ('first', data, Calibration(year, prior)),
                    ('names_only', new, Calibration(year, prior)),
                    ('second', new, SwingCalibration(year, prior, counts, profiles))]:
                runs[label] = simulate_fold(inputs, METHODS[0], calibrator=method)
        actual = official(year)
        result[year]={}
        for label, run in runs.items():
            calls=Counter()
            for d,s in run.seats.items():
                pred=int(np.argmax(s['win']))
                truth=s['ids'].index(next(r['candidate'] for r in actual[d] if r['elected']))
                b=s['blocs'][pred]
                if b not in MAJORS:
                    calls[b+' calls']+=1
                    if pred==truth: calls[b+' hits']+=1
            r=evaluate(run,actual)
            print(year,label,round(r['accuracy']*93),round(r['brier'],5),dict(calls),flush=True)
            result[year][label]=dict(scores=r,calls=calls)
        prior[year]=residuals(original,actual)
        counts[year]=breakthrough_counts(original,actual)
    save('calibration-v2-attribution.json',result)


if __name__ == "__main__":
    main()
