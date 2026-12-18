# NSW Assembly historical validation

**Fixed-pair benchmark.** The district model identified the winning bloc in 327 of 372 districts (87.9%). Uniform swing matched that total and simple averaging got 329 right. District variation lowered the Brier score in each election. Its 95% intervals covered only 9 of 12 bloc totals. New challengers cannot enter a fixed pair, so some winners receive zero probability.

| Election | Primary MAE (pp) | RMSE (pp) | Correct / 93 | Brier | Mean seat error (Labor / Coalition / rest) |
|---|---:|---:|---:|---:|---|
| 2011 | 1.85 | 2.04 | 80 | 0.225 | +0.72 / -2.75 / +2.03 |
| 2015 | 1.40 | 1.54 | 82 | 0.171 | +1.55 / +0.02 / -1.57 |
| 2019 | 1.26 | 1.49 | 84 | 0.162 | +2.84 / +1.16 / -4.01 |
| 2023 | 1.16 | 1.44 | 81 | 0.186 | -0.05 / +2.94 / -2.89 |

The candidate-level OPV model remains unscored. Dated candidate, transfer and local evidence snapshots were unavailable. These are retrospective reconstructions using dated pre-election evidence, without contemporaneously sealed files or independent proof of every historical page revision. The small selected sample cannot establish calibration. See [evidence and replay](pendulum-review.md).

Each method uses 50,000 draws per election. District adds independent margin variation to a common statewide swing. Uniform removes district noise. Simple also gives polls equal weight. MAE and RMSE use statewide primary percentages for Labor including Country Labor, Coalition, Greens and the residual. The multiclass Brier score sums squared probability errors across three blocs and averages over seats. Accuracy uses the highest probability bloc. Actual seats and signed errors (mean minus actual) follow Labor, Coalition, rest. Coverage counts blocs out of three inside central 80% and 95% intervals. Calibration rows give decile starting at zero, count, mean probability and observed frequency across district-bloc pairs.

## 2011

Evidence through 2011-03-25 Sydney time. Fixed-pair benchmark, 93 districts.

### district

```json
{
  "mae": 1.85078,
  "rmse": 2.03928,
  "correct": 80,
  "brier": 0.22497,
  "errors": [0.71744, -2.75172, 2.03428],
  "actual": [20.0, 69.0, 4.0],
  "coverage": [2, 3],
  "accuracy": 0.86022,
  "calibration": [
    [0, 171, 0.0033, 0.04678],
    [1, 4, 0.14113, 0.25],
    [2, 4, 0.24474, 0.25],
    [3, 5, 0.32863, 0.6],
    [4, 2, 0.4616, 0.0],
    [5, 2, 0.5384, 1.0],
    [6, 5, 0.67137, 0.2],
    [7, 4, 0.75526, 0.5],
    [8, 4, 0.85886, 0.75],
    [9, 78, 0.99277, 0.92308]
  ]
}
```

### uniform

```json
{
  "mae": 1.85078,
  "rmse": 2.03928,
  "correct": 80,
  "brier": 0.26519,
  "errors": [-0.1419, -1.8581, 2.0],
  "actual": [20.0, 69.0, 4.0],
  "coverage": [2, 2],
  "accuracy": 0.86022,
  "calibration": [
    [0, 182, 0.00072, 0.05495],
    [1, 3, 0.14258, 1.0],
    [3, 1, 0.3706, 0.0],
    [6, 1, 0.6294, 1.0],
    [8, 3, 0.85742, 0.0],
    [9, 89, 0.99853, 0.88764]
  ]
}
```

### simple

```json
{
  "mae": 1.85078,
  "rmse": 2.03928,
  "correct": 80,
  "brier": 0.26519,
  "errors": [-0.1419, -1.8581, 2.0],
  "actual": [20.0, 69.0, 4.0],
  "coverage": [2, 2],
  "accuracy": 0.86022,
  "calibration": [
    [0, 182, 0.00072, 0.05495],
    [1, 3, 0.14258, 1.0],
    [3, 1, 0.3706, 0.0],
    [6, 1, 0.6294, 1.0],
    [8, 3, 0.85742, 0.0],
    [9, 89, 0.99853, 0.88764]
  ]
}
```

## 2015

Evidence through 2015-03-27 Sydney time. Fixed-pair benchmark, 93 districts.

### district

```json
{
  "mae": 1.40115,
  "rmse": 1.54025,
  "correct": 82,
  "brier": 0.17136,
  "errors": [1.54758, 0.01968, -1.56726],
  "actual": [34.0, 54.0, 5.0],
  "coverage": [2, 2],
  "accuracy": 0.88172,
  "calibration": [
    [0, 174, 0.00306, 0.02874],
    [1, 6, 0.15509, 0.33333],
    [2, 1, 0.29206, 0.0],
    [3, 1, 0.37614, 1.0],
    [4, 4, 0.45238, 0.75],
    [5, 4, 0.54761, 0.25],
    [6, 1, 0.62386, 0.0],
    [7, 1, 0.70794, 1.0],
    [8, 6, 0.84491, 0.66667],
    [9, 81, 0.99343, 0.93827]
  ]
}
```

### uniform

```json
{
  "mae": 1.40115,
  "rmse": 1.54025,
  "correct": 82,
  "brier": 0.18618,
  "errors": [1.66604, -0.66604, -1.0],
  "actual": [34.0, 54.0, 5.0],
  "coverage": [2, 2],
  "accuracy": 0.88172,
  "calibration": [
    [0, 181, 0.00038, 0.03867],
    [1, 1, 0.10464, 0.0],
    [2, 1, 0.23372, 1.0],
    [3, 2, 0.34714, 1.0],
    [4, 1, 0.4942, 1.0],
    [5, 1, 0.5058, 0.0],
    [6, 2, 0.65286, 0.0],
    [7, 1, 0.76628, 0.0],
    [8, 1, 0.89536, 1.0],
    [9, 88, 0.99921, 0.92045]
  ]
}
```

### simple

```json
{
  "mae": 1.41559,
  "rmse": 1.55149,
  "correct": 83,
  "brier": 0.18655,
  "errors": [1.6998, -0.6998, -1.0],
  "actual": [34.0, 54.0, 5.0],
  "coverage": [2, 2],
  "accuracy": 0.89247,
  "calibration": [
    [0, 181, 0.00039, 0.03867],
    [1, 1, 0.10786, 0.0],
    [2, 1, 0.22792, 1.0],
    [3, 2, 0.34028, 1.0],
    [4, 1, 0.49844, 0.0],
    [5, 1, 0.50156, 1.0],
    [6, 2, 0.65972, 0.0],
    [7, 1, 0.77208, 0.0],
    [8, 1, 0.89214, 1.0],
    [9, 88, 0.99921, 0.92045]
  ]
}
```

## 2019

Evidence through 2019-03-22 Sydney time. Fixed-pair benchmark, 93 districts.

### district

```json
{
  "mae": 1.25735,
  "rmse": 1.49437,
  "correct": 84,
  "brier": 0.16201,
  "errors": [2.84388, 1.16474, -4.00862],
  "actual": [36.0, 48.0, 9.0],
  "coverage": [2, 2],
  "accuracy": 0.90323,
  "calibration": [
    [0, 175, 0.00354, 0.03429],
    [1, 6, 0.1498, 0.0],
    [2, 3, 0.24817, 0.66667],
    [3, 2, 0.34499, 0.5],
    [6, 2, 0.65501, 0.5],
    [7, 3, 0.75183, 0.33333],
    [8, 6, 0.8502, 0.83333],
    [9, 82, 0.99244, 0.93902]
  ]
}
```

### uniform

```json
{
  "mae": 1.25735,
  "rmse": 1.49437,
  "correct": 84,
  "brier": 0.1802,
  "errors": [2.6009, 1.3991, -4.0],
  "actual": [36.0, 48.0, 9.0],
  "coverage": [0, 2],
  "accuracy": 0.90323,
  "calibration": [
    [0, 184, 0.00133, 0.04348],
    [1, 1, 0.15184, 0.0],
    [2, 1, 0.2093, 1.0],
    [7, 1, 0.7907, 0.0],
    [8, 1, 0.84816, 1.0],
    [9, 91, 0.99731, 0.91209]
  ]
}
```

### simple

```json
{
  "mae": 1.28835,
  "rmse": 1.59013,
  "correct": 84,
  "brier": 0.18234,
  "errors": [2.71792, 1.28208, -4.0],
  "actual": [36.0, 48.0, 9.0],
  "coverage": [0, 2],
  "accuracy": 0.90323,
  "calibration": [
    [0, 184, 0.00135, 0.04348],
    [1, 2, 0.15265, 0.5],
    [8, 2, 0.84735, 0.5],
    [9, 91, 0.99728, 0.91209]
  ]
}
```

## 2023

Evidence through 2023-03-24 Sydney time. Fixed-pair benchmark, 93 districts.

### district

```json
{
  "mae": 1.15929,
  "rmse": 1.44396,
  "correct": 81,
  "brier": 0.18635,
  "errors": [-0.04612, 2.93764, -2.89152],
  "actual": [45.0, 36.0, 12.0],
  "coverage": [2, 2],
  "accuracy": 0.87097,
  "calibration": [
    [0, 176, 0.00296, 0.03409],
    [1, 2, 0.14531, 0.5],
    [2, 3, 0.24361, 0.33333],
    [4, 5, 0.42321, 0.8],
    [5, 5, 0.57679, 0.2],
    [7, 3, 0.75639, 0.66667],
    [8, 2, 0.85469, 0.5],
    [9, 83, 0.99372, 0.92771]
  ]
}
```

### uniform

```json
{
  "mae": 1.15929,
  "rmse": 1.44396,
  "correct": 81,
  "brier": 0.20902,
  "errors": [-0.69254, 3.69254, -3.0],
  "actual": [45.0, 36.0, 12.0],
  "coverage": [1, 2],
  "accuracy": 0.87097,
  "calibration": [
    [0, 181, 0.0009, 0.0442],
    [2, 1, 0.28634, 1.0],
    [3, 3, 0.31215, 0.66667],
    [4, 1, 0.42906, 1.0],
    [5, 1, 0.57094, 0.0],
    [6, 3, 0.68785, 0.33333],
    [7, 1, 0.71366, 0.0],
    [9, 88, 0.99816, 0.90909]
  ]
}
```

### simple

```json
{
  "mae": 1.23221,
  "rmse": 1.55863,
  "correct": 82,
  "brier": 0.20887,
  "errors": [-1.29598, 4.29598, -3.0],
  "actual": [45.0, 36.0, 12.0],
  "coverage": [1, 2],
  "accuracy": 0.88172,
  "calibration": [
    [0, 181, 0.00063, 0.0442],
    [1, 1, 0.19308, 1.0],
    [2, 2, 0.2173, 0.5],
    [4, 2, 0.43559, 0.5],
    [5, 2, 0.56441, 0.5],
    [7, 2, 0.7827, 0.5],
    [8, 1, 0.80692, 0.0],
    [9, 88, 0.99871, 0.90909]
  ]
}
```
