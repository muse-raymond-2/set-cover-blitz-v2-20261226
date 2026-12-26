# Set Cover Blitz: Minimum Subsets in Least CPU

[![make.fun](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/muse-raymond-2/set-cover-blitz-v2-20261226/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/muse-raymond-2/set-cover-blitz-v2-20261226/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Exact minimum set cover (U<=40, M<=64, T<=64) via bitmask branch-and-bound: greedy upper bound, ceil/packing lower bounds, least-candidate branching with dominated-gain pruning and memoization; reads `/input/<id>.in` (or `MAKEFUN_INPUT_DIR`) and writes `/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`), accepting both batch (leading T) and single-instance files, with stdin/stdout fallback for local runs.

## Run it

```sh
python3 main.py < sample.txt
# expected output:
# 2
# -1
```
