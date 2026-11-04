# PR 35558 prefill - analysis

Analysis of Bitcoin Core [PR 35558](https://github.com/bitcoin/bitcoin/pull/35558) compact-block prefill, from bitcoind `debug.log` files.

For people **who don't want to get too deep** on it, I would recommend to take a look at RQ1.5 and RQ2.2.

**Current dataset:**
- Full timeframe: 2026-08-06T01:58:54.993316Z - 2026-09-10T22:03:04.035696Z

| Commit | From | To | Blocks (node-A / node-B / node-C) |
| --- | --- | --- | --- |
| **#8648950** | 2026-08-06T01:58:54.993316Z | 2026-09-10T22:03:04.035696Z | 5161 / 5180 / 5178 |

**Disclaimer**: yes, AI was used on the making of this repository, but all the research questions (RQs) elaborations came from my head -- I tried to get suggestions from AI, but they weren't interesting enough. I have re-written most of the texts (maybe all). About code, I reviewed it and it seems to be ok to the RQs, I'm not much of a python guy. Anyway, the logs (and parsed CSVs) are in the repo if you want to do some extra analysis.

## Nodes setup

Node-A and node-B are running on the same machine, node-C is on another machine, all with this PR binaries. Node-A is the sender, node-B and node-C are the receivers. Node-A connects out to the Bitcoin network, so it keeps a realistic mempool and peer set, while node-B and node-C are **only** connected to node-A, that way we make sure that receivers are only receiving prefilled txns from node-A and not from any other peer.

![Nodes setup](assets/nodes.png)

## Pipeline

```
logs/*.log  ->  debug_to_csv.py  ->  csv/*.csv  ->  notebooks
```

## Notebooks

- **[rq_analysis.ipynb](rq_analysis.ipynb)** - research questions (RQs) on the prefilled receivers.
  - RQ1.1 - how effective was the prefill?
  - RQ1.2 - how much prefill is useful vs redundant?
  - RQ1.3 - where were the redundant txns already held?
  - RQ1.4 - how often did the sender choose not to prefill?
  - RQ1.5 - is the redundant waste worth it?
- **[receiver_comparison.ipynb](receiver_comparison.ipynb)** - compares the prefilled receivers against a normal, coinbase-only receiver (node-A stands in for the usual Core build most mainnet nodes run).
  - RQ2.1 - Reconstruction time - prefilled vs normal
  - RQ2.2 - Blocks reconstructed with no roundtrip

## Log parser

`debug_to_csv.py` turns a raw `debug.log` into two CSVs (per-block stats + send events). Full column-by-column reference:

- **[debug_to_csv.md](debug_to_csv.md)** - parser docs, CSV schema, edge cases.
