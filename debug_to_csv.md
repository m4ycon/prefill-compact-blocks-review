# debug_to_csv.py

Parses a bitcoind `debug.log` and produces two CSVs describing compact-block
activity:

- **`<log>.csv`** -- one row per block hash (reconstruction stats)
- **`<log>.sending.csv`** -- one row per compact-block *send event*

## How to run

```bash
python3 debug_to_csv.py /path/to/debug.log
```

Outputs are written next to the script (the "exec folder"):

- `debug.log.csv`
- `debug.log.sending.csv` (only if any send events were found)

Optional custom name for the block CSV (the sending CSV name is derived from
its stem):

```bash
python3 debug_to_csv.py /path/to/debug.log -o node1.csv
# -> node1.csv  and  node1.sending.csv
```

## Example batch

The lines below are one full lifecycle of a single block on a relay node. This
is exactly the kind of batch the script consumes (it also handles many such
batches interleaved across a real log).

The first line is the startup banner -- not part of the block lifecycle.

```
2026-07-09T20:03:55.540568Z Bitcoin Core version v31.99.0-9c3a0a566670 (release build)
[...]
2026-07-10T02:04:26.581851Z Saw new cmpctblock header hash=00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f height=957372 peer=18
2026-07-10T02:04:26.582148Z [cmpctblock] Initializing PartiallyDownloadedBlock for block 00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f using a cmpctblock of 24251 bytes
2026-07-10T02:04:26.603370Z [cmpctblock] Initialized PartiallyDownloadedBlock for block 00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f using a cmpctblock of 24251 bytes
2026-07-10T02:04:26.678725Z [cmpctblock] Successfully reconstructed block 00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f with 6 txn prefilled (1450 bytes), 3867 txn from mempool (1552921 bytes), 20 txn from extrapool (5124 bytes), and 69 txn requested (12817 bytes)
2026-07-10T02:04:26.696658Z [cmpctblock] 5 txn (1200 bytes) of the prefill were redundant, 2 txn (480 bytes) were present in the mempool, 3 txn (720 bytes) were present in the extrapool.
2026-07-10T02:04:26.729327Z [cmpctblock] Prefilled CB (41781 bytes) would use 2 additional TCP windows,  non-prefilled CB (24275 bytes) would use 1 additional TCP windows.
2026-07-10T02:04:26.734440Z [cmpctblock] Sending not-prefilled cmpctblock 00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f (24251 bytes) peer=3
2026-07-10T02:04:26.734814Z [cmpctblock] Prefilled CB (41778 bytes) would use 0 additional TCP windows,  non-prefilled CB (24272 bytes) would use 0 additional TCP windows.
2026-07-10T02:04:26.735957Z [cmpctblock] Sending prefilled cmpctblock 00000000000000000000a04be479d0ff908a4ee58a846fba74c571a4df79fc5f (41757 bytes) peer=40
```

## Block CSV output

The batch above produces **one** row in `<log>.csv`:

| column | value | comes from |
|---|---|---|
| `block_hash` | `00000…79fc5f` | hash on every line |
| `saw_new_ts` | `2026-07-10T02:04:26.581851Z` | timestamp of the `Saw new … header` line (earliest kept) |
| `high_bandwidth` | `true` | `Saw new **cmpctblock** header` ⇒ high-bandwidth relay; plain `Saw new header` ⇒ `false` |
| `reconstructed_ts` | `2026-07-10T02:04:26.678725Z` | timestamp of the `Successfully reconstructed block` line |
| `cmpctblock_bytes` | `24251` | `Initializing … using a cmpctblock of **24251** bytes` |
| `prefilled_count` | `6` | reconstructed: `**6** txn prefilled` |
| `prefilled_bytes` | `1450` | reconstructed: `6 txn prefilled (**1450** bytes)` |
| `mempool_count` | `3867` | reconstructed: `**3867** txn from mempool` |
| `mempool_bytes` | `1552921` | reconstructed: `3867 txn from mempool (**1552921** bytes)` |
| `extrapool_count` | `20` | reconstructed: `**20** txn from extrapool` |
| `extrapool_bytes` | `5124` | reconstructed: `20 txn from extrapool (**5124** bytes)` |
| `requested_count` | `69` | reconstructed: `**69** txn requested` |
| `requested_bytes` | `12817` | reconstructed: `69 txn requested (**12817** bytes)` |
| `redundant_count` | `5` | `**5** txn (1200 bytes) of the prefill were redundant` |
| `redundant_bytes` | `1200` | `5 txn (**1200** bytes) of the prefill were redundant` |
| `present_mempool_count` | `2` | `**2** txn (480 bytes) were present in the mempool` |
| `present_mempool_bytes` | `480` | `2 txn (**480** bytes) were present in the mempool` |
| `present_extrapool_count` | `3` | `**3** txn (720 bytes) were present in the extrapool` |
| `present_extrapool_bytes` | `720` | `3 txn (**720** bytes) were present in the extrapool` |
| `commit` | `9c3a0a566670` | `Bitcoin Core version v31.99.0-**9c3a0a566670**` -- the build running when the block was **first seen** |

## Sending CSV output

Each `Prefilled CB …` line has **no hash**; it always immediately precedes a
`Sending (not-)prefilled cmpctblock <hash>` line, so the pair is emitted as one
send-event row. The batch sends the block to two peers, so it produces **two**
rows in `<log>.sending.csv`:

| column | row 1 | row 2 | comes from |
|---|---|---|---|
| `block_hash` | `00000…79fc5f` | `00000…79fc5f` | hash on the `Sending …` line |
| `sending_ts` | `…26.734440Z` | `…26.735957Z` | timestamp of the `Sending …` line |
| `sending_prefilled` | `false` | `true` | `Sending **not-prefilled**` ⇒ `false`; `Sending **prefilled**` ⇒ `true` |
| `sending_bytes` | `24251` | `41757` | `Sending … cmpctblock <hash> (**N** bytes)` |
| `sending_peer` | `3` | `40` | `Sending … peer=**N**` |
| `prefilled_cb_bytes` | `41781` | `41778` | `Prefilled CB (**N** bytes)` |
| `prefilled_cb_tcp_windows` | `2` | `0` | `Prefilled CB (…) would use **N** additional TCP windows` |
| `nonprefilled_cb_bytes` | `24275` | `24272` | `non-prefilled CB (**N** bytes)` |
| `nonprefilled_cb_tcp_windows` | `1` | `0` | `non-prefilled CB (…) would use **N** additional TCP windows` |
| `commit` | `9c3a0a566670` | `9c3a0a566670` | build running at the `Sending …` line |

Note how the first `Prefilled CB (41781 …)` binds to the **not-prefilled** send
to peer 3, and the second `Prefilled CB (41778 …)` binds to the **prefilled**
send to peer 40 -- each send consumes the CB line right before it, so the two
never cross.

### Builds in the current dataset

| commit | first block | last block | blocks (A / B / C) |
|---|---|---|---|
| `864895088b1e` | 2026-08-06T01:59:08Z | 2026-09-10T22:03:03Z | 5161 / 5180 / 5178 |

## Notes on edge cases

- **Announcement variant** -- bitcoind logs either `Saw new header hash=` (a
  low-bandwidth / headers-first peer) or `Saw new cmpctblock header hash=` (a
  high-bandwidth peer). Both fill `saw_new_ts`; only the `cmpctblock` form sets
  `high_bandwidth=true`.
- **Redundant line has no hash** -- it is attached to the most recently
  reconstructed block.
- **Receive-only nodes** -- a node that never relays produces no `Prefilled CB`
  / `Sending` lines, so no sending CSV is written.
