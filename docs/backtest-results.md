# NSW Assembly candidate-level OPV backtest

**326 of 372 winners correct (87.6%).** Uniform swing and equal weighting each called 323 correctly. Each method used 50,000 draws per election. The model was overconfident. Its 95% intervals contained only 15 of 22 observed bloc totals. In 2023 the model understated independent wins by 8.85 seats and overstated Coalition wins by 7.63 seats.

| Year | Correct | MAE (pp) | RMSE (pp) | Brier | Labor seat error | Coalition seat error |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 83/93 | 4.57 | 7.07 | 0.168 | -2.09 | +3.21 |
| 2015 | 82/93 | 3.87 | 5.77 | 0.219 | +0.63 | +3.29 |
| 2019 | 84/93 | 3.43 | 5.76 | 0.146 | +2.35 | +2.16 |
| 2023 | 77/93 | 4.57 | 7.29 | 0.303 | +1.04 | +7.63 |

[Evidence, assumptions and replay](opv-review.md) explain the retrospective reconstruction. Ballot identities come from restricted columns of later NSWEC records. Outcomes, vote counts and target transfers are excluded from prediction. Original contemporaneous snapshots are unavailable. Poll weighting uses dated reports and the final-pair composition can change in each draw. The [earlier fixed-pair benchmark](fixed-pair-results.md) measured bloc winners and statewide primary errors, so its scores have different denominators.

MAE and RMSE are candidate primary errors in percentage points. Seat errors are expected minus actual seats. Accuracy counts individual candidate wins. Brier is the mean over seats of summed squared candidate probability errors. Coverage is the proportion of bloc totals inside the indicated central intervals. Calibration rows contain decile starting at zero, candidate count, mean predicted chance and observed frequency.

## 2011

Evidence through 2011-03-25 Sydney time. Reconstructed Assembly ballot with 498 candidates across 93 districts.

### ELECTION_DAY

```json
{
  "accuracy": 0.892473,
  "brier": 0.167698,
  "calibration": [
    [0, 389, 0.001544, 0.007712],
    [1, 3, 0.150927, 0.333333],
    [2, 5, 0.221316, 0.8],
    [3, 5, 0.360928, 0.2],
    [4, 5, 0.464204, 0.4],
    [5, 2, 0.52872, 0.5],
    [6, 4, 0.648085, 0.75],
    [7, 4, 0.77324, 0.25],
    [8, 3, 0.848533, 0.666667],
    [9, 78, 0.992643, 0.961538]
  ],
  "coverage80": 0.8,
  "coverage95": 0.8,
  "mae": 4.571695,
  "rmse": 7.073462,
  "seats": {"Coalition": 3.21428, "Greens": 0.0891, "Independents": -2.10132, "Labor": -2.09168, "Others": 0.88962}
}
```

### UNIFORM_SWING

```json
{
  "accuracy": 0.88172,
  "brier": 0.214052,
  "calibration": [
    [0, 399, 0.001139, 0.022556],
    [1, 2, 0.18677, 0.5],
    [2, 1, 0.29494, 0.0],
    [3, 1, 0.31046, 0.0],
    [4, 2, 0.4552, 0.5],
    [5, 2, 0.5448, 0.5],
    [6, 1, 0.68954, 1.0],
    [7, 1, 0.70506, 1.0],
    [8, 2, 0.81323, 0.5],
    [9, 87, 0.994775, 0.896552]
  ],
  "coverage80": 0.6,
  "coverage95": 0.6,
  "mae": 4.648923,
  "rmse": 7.164309,
  "seats": {"Coalition": 4.25588, "Greens": 0.04434, "Independents": -2.07614, "Labor": -3.22402, "Others": 0.99994}
}
```

### SIMPLE_AVERAGE

```json
{
  "accuracy": 0.88172,
  "brier": 0.214052,
  "calibration": [
    [0, 399, 0.001139, 0.022556],
    [1, 2, 0.18677, 0.5],
    [2, 1, 0.29494, 0.0],
    [3, 1, 0.31046, 0.0],
    [4, 2, 0.4552, 0.5],
    [5, 2, 0.5448, 0.5],
    [6, 1, 0.68954, 1.0],
    [7, 1, 0.70506, 1.0],
    [8, 2, 0.81323, 0.5],
    [9, 87, 0.994775, 0.896552]
  ],
  "coverage80": 0.6,
  "coverage95": 0.6,
  "mae": 4.648923,
  "rmse": 7.164309,
  "seats": {"Coalition": 4.25588, "Greens": 0.04434, "Independents": -2.07614, "Labor": -3.22402, "Others": 0.99994}
}
```

## 2015

Evidence through 2015-03-27 Sydney time. Reconstructed Assembly ballot with 540 candidates across 93 districts.

### ELECTION_DAY

```json
{
  "accuracy": 0.88172,
  "brier": 0.219441,
  "calibration": [
    [0, 436, 0.000921, 0.020642],
    [1, 2, 0.12541, 0.0],
    [2, 2, 0.24909, 0.5],
    [3, 6, 0.3514, 0.0],
    [4, 1, 0.47468, 1.0],
    [5, 1, 0.52532, 0.0],
    [6, 6, 0.648597, 0.833333],
    [7, 2, 0.75091, 0.5],
    [8, 2, 0.87459, 1.0],
    [9, 82, 0.995104, 0.902439]
  ],
  "coverage80": 0.6,
  "coverage95": 0.6,
  "mae": 3.872632,
  "rmse": 5.765044,
  "seats": {"Coalition": 3.28806, "Greens": -1.92134, "Independents": -2.0, "Labor": 0.63326, "Others": 2e-05}
}
```

### UNIFORM_SWING

```json
{
  "accuracy": 0.88172,
  "brier": 0.22012,
  "calibration": [
    [0, 440, 0.000447, 0.022727],
    [1, 3, 0.16644, 0.0],
    [2, 2, 0.23885, 0.0],
    [3, 1, 0.30652, 0.0],
    [4, 1, 0.48722, 1.0],
    [5, 1, 0.51278, 0.0],
    [6, 1, 0.69348, 1.0],
    [7, 2, 0.76115, 1.0],
    [8, 3, 0.83356, 0.666667],
    [9, 86, 0.997713, 0.895349]
  ],
  "coverage80": 0.6,
  "coverage95": 0.6,
  "mae": 3.901415,
  "rmse": 5.805125,
  "seats": {"Coalition": 3.34424, "Greens": -1.7785, "Independents": -2.0, "Labor": 0.43426, "Others": 0.0}
}
```

### SIMPLE_AVERAGE

```json
{
  "accuracy": 0.88172,
  "brier": 0.220022,
  "calibration": [
    [0, 440, 0.000448, 0.022727],
    [1, 3, 0.166167, 0.0],
    [2, 2, 0.23601, 0.0],
    [3, 1, 0.30336, 0.0],
    [4, 1, 0.4909, 1.0],
    [5, 1, 0.5091, 0.0],
    [6, 1, 0.69664, 1.0],
    [7, 2, 0.76399, 1.0],
    [8, 3, 0.833833, 0.666667],
    [9, 86, 0.997707, 0.895349]
  ],
  "coverage80": 0.6,
  "coverage95": 0.6,
  "mae": 3.901132,
  "rmse": 5.806581,
  "seats": {"Coalition": 3.3599, "Greens": -1.77204, "Independents": -2.0, "Labor": 0.41214, "Others": 0.0}
}
```

## 2019

Evidence through 2019-03-22 Sydney time. Reconstructed Assembly ballot with 568 candidates across 93 districts.

### ELECTION_DAY

```json
{
  "accuracy": 0.903226,
  "brier": 0.146366,
  "calibration": [
    [0, 461, 0.000574, 0.010846],
    [1, 8, 0.12742, 0.0],
    [3, 2, 0.34534, 1.0],
    [4, 5, 0.457132, 0.6],
    [5, 4, 0.530565, 0.25],
    [6, 1, 0.61984, 0.0],
    [8, 6, 0.877023, 1.0],
    [9, 81, 0.996734, 0.938272]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 3.434498,
  "rmse": 5.763947,
  "seats": {"Coalition": 2.15984, "Greens": -0.50502, "Independents": -1.00008, "Labor": 2.3452, "One Nation": 0.0, "Others": -2.99994}
}
```

### UNIFORM_SWING

```json
{
  "accuracy": 0.892473,
  "brier": 0.153507,
  "calibration": [
    [0, 469, 0.000532, 0.010661],
    [2, 1, 0.252, 1.0],
    [3, 1, 0.31126, 1.0],
    [4, 4, 0.442805, 0.75],
    [5, 4, 0.551145, 0.25],
    [6, 1, 0.60166, 0.0],
    [7, 1, 0.748, 0.0],
    [9, 87, 0.99841, 0.942529]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 3.450478,
  "rmse": 5.806157,
  "seats": {"Coalition": 2.2515, "Greens": -0.39876, "Independents": -1.0, "Labor": 2.14726, "One Nation": 0.0, "Others": -3.0}
}
```

### SIMPLE_AVERAGE

```json
{
  "accuracy": 0.892473,
  "brier": 0.155194,
  "calibration": [
    [0, 469, 0.000614, 0.010661],
    [2, 1, 0.21288, 1.0],
    [3, 2, 0.36593, 1.0],
    [4, 3, 0.450353, 0.666667],
    [5, 4, 0.546, 0.25],
    [6, 1, 0.61802, 0.0],
    [7, 1, 0.78712, 0.0],
    [9, 87, 0.998011, 0.942529]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 3.485899,
  "rmse": 5.827839,
  "seats": {"Coalition": 1.97076, "Greens": -0.39582, "Independents": -1.0, "Labor": 2.42506, "One Nation": 0.0, "Others": -3.0}
}
```

## 2023

Evidence through 2023-03-24 Sydney time. Reconstructed Assembly ballot with 562 candidates across 93 districts.

### ELECTION_DAY

```json
{
  "accuracy": 0.827957,
  "brier": 0.302535,
  "calibration": [
    [0, 456, 0.001189, 0.026316],
    [1, 7, 0.150803, 0.428571],
    [2, 1, 0.20726, 0.0],
    [3, 4, 0.342055, 0.25],
    [4, 3, 0.4545, 0.333333],
    [6, 3, 0.645927, 0.333333],
    [7, 1, 0.79274, 1.0],
    [8, 5, 0.844088, 0.2],
    [9, 82, 0.994051, 0.890244]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 4.567363,
  "rmse": 7.287069,
  "seats": {"Coalition": 7.63112, "Greens": 0.03212, "Independents": -8.85422, "Labor": 1.03546, "One Nation": 0.0, "Others": 0.15552}
}
```

### UNIFORM_SWING

```json
{
  "accuracy": 0.817204,
  "brier": 0.343557,
  "calibration": [
    [0, 464, 0.000526, 0.032328],
    [1, 2, 0.12038, 1.0],
    [2, 1, 0.27344, 0.0],
    [3, 2, 0.36473, 0.0],
    [5, 1, 0.50422, 0.0],
    [6, 1, 0.66258, 0.0],
    [7, 1, 0.72656, 1.0],
    [8, 1, 0.86298, 0.0],
    [9, 89, 0.997258, 0.842697]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 4.576714,
  "rmse": 7.300243,
  "seats": {"Coalition": 8.35828, "Greens": 0.00012, "Independents": -8.89626, "Labor": 0.53786, "One Nation": 0.0, "Others": 0.0}
}
```

### SIMPLE_AVERAGE

```json
{
  "accuracy": 0.817204,
  "brier": 0.342116,
  "calibration": [
    [0, 464, 0.000346, 0.032328],
    [1, 3, 0.164873, 0.666667],
    [4, 3, 0.44252, 0.0],
    [5, 1, 0.56856, 0.0],
    [8, 2, 0.80463, 0.5],
    [9, 89, 0.998196, 0.842697]
  ],
  "coverage80": 0.666667,
  "coverage95": 0.666667,
  "mae": 4.57787,
  "rmse": 7.310264,
  "seats": {"Coalition": 8.76134, "Greens": 6e-05, "Independents": -8.89612, "Labor": 0.13472, "One Nation": 0.0, "Others": 0.0}
}
```
