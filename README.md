# PR 35558 prefill - analysis

Analysis of Bitcoin Core [PR 35558](https://github.com/bitcoin/bitcoin/pull/35558)
compact-block prefill, from bitcoind `debug.log` files.

## Nodes setup

Both nodes are running on the same machine and with this PR binaries. Node-A is the sender and node-B is the receiver. Node-A is the "public" one and node-B is **only** connected to node-A, that way we make sure that node-B is only receiving prefilled txns from node-A and not from any other peer.

![Nodes setup](assets/nodes.png)

## Pipeline

```
logs/*.log  ->  debug_to_csv.py  ->  csv/*.csv  ->  notebooks
```

## Notebooks

- **[rq_analysis.ipynb](rq_analysis.ipynb)** - research questions (RQs) on the prefilled receiver.

## Log parser

`debug_to_csv.py` turns a raw `debug.log` into two CSVs (per-block stats +
send events). Full column-by-column reference:

- **[debug_to_csv.md](debug_to_csv.md)** - parser docs, CSV schema, edge cases.
