import argparse
import csv
import os
import re
import sys

EXEC_DIR = os.path.dirname(os.path.abspath(__file__))

TS = r"^(\S+)"
HASH = r"([0-9a-f]{64})"

# bitcoind logs its build on every startup, e.g.
#   Bitcoin Core version v31.99.0-9c3a0a566670 (release build)
RE_VERSION = re.compile(r"Bitcoin Core version v\S*?-([0-9a-f]{7,40})\b")

RE_SAW = re.compile(TS + r".*Saw new (cmpctblock )?header hash=" + HASH)

RE_CMPCT = re.compile(
    r"Initializ(?:ing|ed) PartiallyDownloadedBlock for block "
    + HASH
    + r" using a cmpctblock of (\d+) bytes"
)

RE_RECON = re.compile(
    TS
    + r".*Successfully reconstructed block "
    + HASH
    + r" with (\d+) txn prefilled \((\d+) bytes\), "
    + r"(\d+) txn from mempool \((\d+) bytes\), "
    + r"(\d+) txn from extrapool \((\d+) bytes\), "
    + r"and (\d+) txn requested \((\d+) bytes\)"
)

RE_REDUNDANT = re.compile(
    r"(\d+) txn \((\d+) bytes\) of the prefill were redundant, "
    + r"(\d+) txn \((\d+) bytes\) were present in the mempool, "
    + r"(\d+) txn \((\d+) bytes\) were present in the extrapool"
)

RE_PREFILL_CB = re.compile(
    r"Prefilled CB \((\d+) bytes\) would use (\d+) additional TCP windows,\s+"
    + r"non-prefilled CB \((\d+) bytes\) would use (\d+) additional TCP windows\."
)

RE_SENDING = re.compile(
    TS
    + r".*Sending (not-prefilled|prefilled) cmpctblock "
    + HASH
    + r" \((\d+) bytes\) peer=(\d+)"
)

# Per-block reconstruction stats.
BLOCK_FIELDS = [
    "block_hash",
    "saw_new_ts",
    "high_bandwidth",
    "reconstructed_ts",
    "cmpctblock_bytes",
    "prefilled_count",
    "prefilled_bytes",
    "mempool_count",
    "mempool_bytes",
    "extrapool_count",
    "extrapool_bytes",
    "requested_count",
    "requested_bytes",
    "redundant_count",
    "redundant_bytes",
    "present_mempool_count",
    "present_mempool_bytes",
    "present_extrapool_count",
    "present_extrapool_bytes",
    "commit",
]

# Per-send-event stats.
SEND_FIELDS = [
    "block_hash",
    "sending_ts",
    "sending_prefilled",
    "sending_bytes",
    "sending_peer",
    "prefilled_cb_bytes",
    "prefilled_cb_tcp_windows",
    "nonprefilled_cb_bytes",
    "nonprefilled_cb_tcp_windows",
    "commit",
]


def parse(src_path):
    """Return (block_rows, send_rows), each a list of dicts in file order."""
    records = {}       # hash -> block dict
    order = []         # block appearance order
    send_rows = []     # one dict per send event
    last_recon = None  # hash of most recent "Successfully reconstructed"
    pending_cb = None  # "Prefilled CB" stats awaiting the next Sending line
    commit = ""        # build currently running; "" until the first version line

    def rec(h):
        if h not in records:
            records[h] = {f: "" for f in BLOCK_FIELDS}
            records[h]["block_hash"] = h
            records[h]["commit"] = commit
            order.append(h)
        return records[h]

    with open(src_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_SAW.search(line)
            if m:
                ts, cmpct, h = m.groups()
                r = rec(h)
                if not r["saw_new_ts"]:  # keep earliest announcement
                    r["saw_new_ts"] = ts
                # "cmpctblock header" => high-bandwidth relay. Latch true if
                # any announcement for this block was high-bandwidth.
                if cmpct:
                    r["high_bandwidth"] = "true"
                elif not r["high_bandwidth"]:
                    r["high_bandwidth"] = "false"
                continue

            m = RE_CMPCT.search(line)
            if m:
                h, nbytes = m.groups()
                r = rec(h)
                if not r["cmpctblock_bytes"]:  # keep first seen
                    r["cmpctblock_bytes"] = nbytes
                continue

            m = RE_RECON.search(line)
            if m:
                (ts, h, pf_c, pf_b, mp_c, mp_b,
                 ep_c, ep_b, rq_c, rq_b) = m.groups()
                r = rec(h)
                r["reconstructed_ts"] = ts
                r["prefilled_count"] = pf_c
                r["prefilled_bytes"] = pf_b
                r["mempool_count"] = mp_c
                r["mempool_bytes"] = mp_b
                r["extrapool_count"] = ep_c
                r["extrapool_bytes"] = ep_b
                r["requested_count"] = rq_c
                r["requested_bytes"] = rq_b
                last_recon = h
                continue

            m = RE_REDUNDANT.search(line)
            if m and last_recon is not None:
                (rd_c, rd_b, pm_c, pm_b, pe_c, pe_b) = m.groups()
                r = records[last_recon]
                r["redundant_count"] = rd_c
                r["redundant_bytes"] = rd_b
                r["present_mempool_count"] = pm_c
                r["present_mempool_bytes"] = pm_b
                r["present_extrapool_count"] = pe_c
                r["present_extrapool_bytes"] = pe_b
                continue

            m = RE_PREFILL_CB.search(line)
            if m:
                # No hash here; hold until the next Sending line names the block.
                pending_cb = m.groups()
                continue

            m = RE_SENDING.search(line)
            if m:
                ts, kind, h, snd_b, peer_id = m.groups()
                cb = pending_cb
                pending_cb = None  # each send consumes its preceding CB line
                row = {f: "" for f in SEND_FIELDS}
                row["block_hash"] = h
                row["sending_ts"] = ts
                row["sending_prefilled"] = "true" if kind == "prefilled" else "false"
                row["sending_bytes"] = snd_b
                row["sending_peer"] = peer_id
                row["commit"] = commit
                if cb is not None:
                    (pf_b, pf_w, npf_b, npf_w) = cb
                    row["prefilled_cb_bytes"] = pf_b
                    row["prefilled_cb_tcp_windows"] = pf_w
                    row["nonprefilled_cb_bytes"] = npf_b
                    row["nonprefilled_cb_tcp_windows"] = npf_w
                send_rows.append(row)
                continue

            m = RE_VERSION.search(line)
            if m:
                commit = m.group(1)
                continue

    return [records[h] for h in order], send_rows


def write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(
        description="Build block + sending CSVs from a bitcoind debug.log."
    )
    ap.add_argument("logpath", help="Path to the debug.log file")
    ap.add_argument(
        "-o", "--output",
        help="Block CSV filename (written to exec folder). "
        "Default: <logname>.csv. The sending CSV is <stem>.sending.csv.",
    )
    args = ap.parse_args()

    src = os.path.abspath(args.logpath)
    if not os.path.isfile(src):
        sys.exit(f"error: not a file: {src}")

    block_rows, send_rows = parse(src)

    out_name = args.output or os.path.basename(src) + ".csv"
    stem = os.path.splitext(os.path.basename(out_name))[0]
    block_path = os.path.join(EXEC_DIR, os.path.basename(out_name))
    send_path = os.path.join(EXEC_DIR, stem + ".sending.csv")

    for label, path, fields, rows in (
        ("block", block_path, BLOCK_FIELDS, block_rows),
        ("send", send_path, SEND_FIELDS, send_rows),
    ):
        if rows:
            write_csv(path, fields, rows)
            print(f"wrote {len(rows)} {label} rows -> {path}")
        else:
            print(f"no {label} rows -> no file written ({path})")


if __name__ == "__main__":
    main()
