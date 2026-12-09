| model | combined BA | phase4 BA (67) | round2 BA (27) | recall +1 / 0 / -1 (combined) |
|---|---|---|---|---|
| shiu | 0.554 | 0.6444 | 0.3074 | 0.7778 / 0.551 / 0.3333 |
| fit5 | 0.593 | 0.6111 | 0.3926 | 0.7222 / 0.6122 / 0.4444 |
| fit5_low | 0.5905 | 0.6185 | 0.3741 | 0.6944 / 0.6327 / 0.4444 |
| v1 | 0.5935 | 0.637 | 0.3926 | 0.8056 / 0.5306 / 0.4444 |
| v2 | 0.5935 | 0.637 | 0.3926 | 0.8056 / 0.5306 / 0.4444 |

| comparison (combined) | difference | 95% interval | calls differ | only model right | only shiu right | sign p | rule met |
|---|---|---|---|---|---|---|---|
| v2 - shiu (primary) | 0.0395 | -0.0131 to 0.1219 | 5 | 2 | 1 | 1.0 | False |
| v1 - shiu | 0.0395 | -0.0234 to 0.1259 | 9 | 4 | 3 | 1.0 | False |
| fit5 - shiu | 0.0389 | -0.0281 to 0.1306 | 11 | 5 | 3 | 0.7266 | False |
| fit5_low - shiu | 0.0365 | -0.0335 to 0.1299 | 13 | 6 | 4 | 0.7539 | False |
