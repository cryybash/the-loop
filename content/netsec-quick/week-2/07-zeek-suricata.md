---
day: 7
title: Two sensors, one flow
minutes: 75
type: build
objective: Run Zeek and Suricata over one capture, then join their records to the same flow.
done_when:
  - "`sensors/zeek/conn.log` and two protocol logs exist, and `sensors/07-join.md` has a top-five talkers table built from `zeek-cut`"
  - "`sensors/local.rules` holds one rule that fires exactly once on the capture and passes `suricata -T`"
  - the same flow is identified in both tools by 5-tuple and time, and the file names one question each tool answers better, with the field that answers it
sources:
  - title: Zeek documentation
    url: https://docs.zeek.org/en/current/
    kind: primary
  - title: Suricata documentation
    url: https://docs.suricata.io/en/latest/
    kind: primary
  - title: Suricata EVE JSON output reference
    url: https://docs.suricata.io/en/latest/output/eve/eve-json-output.html
    kind: practice
---

## Why this matters

Most SOCs run both a protocol-log engine and a signature engine, and then argue
about whose numbers are right. They are counting different things. Knowing which
tool produced which record, and how to line the two up on one flow, turns "the
IDS says twelve, Zeek says nine" from a dispute into a five-minute explanation.

## The idea

Zeek is a network security monitor. It reassembles traffic, parses protocols, and
writes tab-separated logs — `conn.log`, `dns.log`, `http.log`, `ssl.log` — one row
per connection or transaction, keyed by a `uid` that links them. It is descriptive:
it tells you what happened, not whether it was bad.

Suricata is a signature engine with a protocol parser bolted on. It writes
`eve.json`, one JSON object per event: `alert`, `flow`, `dns`, `http`, `tls`. Its
join key is `flow_id`, derived from the 5-tuple and start time.

```bash
zeek -r lab/capture.pcap
zeek-cut id.orig_h id.resp_h id.resp_p orig_bytes resp_bytes < conn.log \
  | sort -k4 -nr | head -5
suricata -r lab/capture.pcap -S local.rules -l out -k none
jq -c 'select(.event_type=="alert") | {sig:.alert.signature, flow_id}' out/eve.json
```

`-k none` disables checksum validation, which matters for replayed captures where
the NIC computed checksums and the file did not.

## Build

1. Copy one capture into `sensors/lab/` and hash it. Run Zeek in an empty
   directory so its logs land somewhere you can name: `mkdir sensors/zeek && cd
   sensors/zeek && zeek -r ../lab/capture.pcap`.
2. List what Zeek produced, then build the talker table with `zeek-cut` and record
   the top five by bytes in each direction.
3. Read one `conn.log` row field by field and write down what `conn_state` and
   `history` say about how the connection ended: `S0` and `REJ` differ.
4. Write `sensors/local.rules` with one rule for something visible in the capture:
   a host, a port, a user agent, a DNS name. Keep it narrow enough to fire once.
5. Test and run it: `suricata -T -c /etc/suricata/suricata.yaml -S
   sensors/local.rules`, then the `-r` run above. Count alerts with `jq`.
6. Open the same flow in both outputs. Match on 5-tuple plus start time, and write
   down the Zeek `uid` and the Suricata `flow_id` side by side.
7. Explain the count difference you will almost certainly see: Zeek logs
   connections, Suricata logs alerts and flows, Wireshark logs frames. State which
   number you would put in a report and why.
8. Write `sensors/07-join.md` with the table, the two ids, and one question each
   tool answers better — for example "how many bytes left this host" versus "which
   rule matched and what was its signature id".

## Stretch

Write a second rule that fires on the same flow in the server-to-client
direction and compare the two `eve.json` entries. Explain why `flow:to_server`
matters for a rule that will run inline, and what changes if you omit it.

## Traps

> [!WARNING]
> Rule ids collide. Local rules belong in a range your distribution does not
> ship — pick an sid and a `rev`, and keep the number stable across edits, or your
> alert history will silently merge two different detections.

> [!WARNING]
> Comparing totals across tools is a category error. A single connection can
> produce one Zeek row, several Suricata events, and two hundred frames. Always
> name the unit before you compare the number.
