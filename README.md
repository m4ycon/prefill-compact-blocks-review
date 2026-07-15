# PR 35558 prefill - analysis

Analysis of Bitcoin Core [PR 35558](https://github.com/bitcoin/bitcoin/pull/35558)
compact-block prefill, from bitcoind `debug.log` files.

**Current dataset is from commit #9c3a0a5.**

## Nodes setup

Both nodes are running on the same machine and with this PR binaries. Node-A is the sender and node-B is the receiver. Node-A is the "public" one and node-B is **only** connected to node-A, that way we make sure that node-B is only receiving prefilled txns from node-A and not from any other peer.

![Nodes setup](assets/nodes.png)

## Pipeline

```
logs/*.log  ->  debug_to_csv.py  ->  csv/*.csv  ->  notebooks
```

## Notebooks

- **[rq_analysis.ipynb](rq_analysis.ipynb)** - research questions (RQs) on the prefilled receiver.
  - RQ1 - how effective was the prefill?
  - RQ2 - how often is the prefill zero or full waste?
  - RQ3 - where were the redundant txns already held?
  - RQ4 - how often did the sender choose not to prefill?
  - RQ5 - is the redundant waste worth it?
- **[receiver_comparison.ipynb](receiver_comparison.ipynb)** - compares the prefilled receiver (node-B) against a normal, coinbase-only receiver (node-A stands in for the usual Core build most mainnet nodes run).
  - RQ1 - Reconstruction time - prefilled vs normal
  - RQ2 - Blocks reconstructed with no roundtrip

## Log parser

`debug_to_csv.py` turns a raw `debug.log` into two CSVs (per-block stats +
send events). Full column-by-column reference:

- **[debug_to_csv.md](debug_to_csv.md)** - parser docs, CSV schema, edge cases.
