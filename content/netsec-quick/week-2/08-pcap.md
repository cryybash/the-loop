---
day: 8
title: Timeline, flows, and carved objects
minutes: 75
type: build
objective: Build a UTC timeline, a flow table, and a hashed object manifest from one capture.
done_when:
  - "`forensics/timeline.csv` has at least 20 rows with UTC time, frame, source, destination, protocol, and a one-line event description"
  - "`forensics/objects/manifest.txt` gives each carved file its source stream and sha256, and the file count matches the streams that carried objects"
  - "`forensics/flowtable.md` names the top five flows by bytes and one flow that never got a reply, with the evidence that it did not"
sources:
  - title: Wireshark User's Guide — statistics and export
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
  - title: editcap manual page — slicing and time adjustment
    url: https://www.wireshark.org/docs/man-pages/editcap.html
    kind: primary
  - title: malware-traffic-analysis.net — public exercise captures
    url: https://www.malware-traffic-analysis.net/
    kind: practice
---

## Why this matters

An incident report is read by people who were not there, days later, and their
first question is always "what happened, in what order". A timeline answers it. A
flow table answers "was this host talking to anyone it should not have". Carved
objects answer "what was delivered", and the hash makes the answer checkable. All
three come from one file, which is the point of keeping the capture.

## The idea

Forensics on a PCAP is three passes over the same bytes. First the **timeline**: a
normalised, ordered list of what happened, with the frame number so any row can be
reopened. Second the **flows**: conversations aggregated by 5-tuple, with byte
counts and connection state, which is how you spot the asymmetry of a beacon or
the silence of a blocked connection. Third the **objects**: reassembled payloads,
carved out and hashed, treated as evidence rather than as files to open.

```bash
tshark -r f.pcap -T fields -e frame.time_epoch -e frame.number \
  -e ip.src -e ip.dst -e _ws.col.protocol -e _ws.col.info > timeline.tsv
mkdir -p objects && tshark -r f.pcap -q --export-objects http,objects
sha256sum objects/* | tee objects/manifest.txt
```

`_ws.col.info` is a display convenience, not a field on the wire: say so in the
report, and keep the raw fields next to it.

## Build

1. Hash the capture and record `capinfos -M` output. Slice the window you care
   about with `editcap -A "2026-04-02 09:10:00" -B "2026-04-02 09:30:00"` so the
   timeline covers the incident, not the whole file.
2. Produce `forensics/timeline.csv` from the sliced file with the fields above,
   then add a short event description per row in your own words.
3. Read the timeline as a story: first contact, first failure, first successful
   transfer, last packet. Mark those four rows and keep them at the top of the
   file as a summary.
4. Build the flow table with `-z conv,tcp` and `-z conv,udp`, then sort by bytes.
   Record the top five with direction, duration, and state.
5. Find one flow with a request and no response. Prove it: the SYN with no SYN-ACK,
   or bytes out with zero in. Say what that pattern is consistent with.
6. Carve HTTP objects into `forensics/objects/`, hash each one, and write the
   manifest with source stream and frame range. Never execute a carved file.
7. Compare the file count to the number of streams that carried a body. A
   collision or a truncated transfer shows up here, before it shows up in a
   report.
8. Write three sentences of limitations: what the capture cannot prove, such as
   what happened after it ended, or what the host did with the file.

## Stretch

Rebuild the timeline twice, once with `-t ad` (absolute date) and once with
`-t ud` (delta from previous packet), and explain which one you would give an
incident commander and which one you would read yourself. Then find the longest
gap in the capture and say whether it is silence or a cut window.

## Traps

> [!WARNING]
> `--export-objects` names files after the object, so two streams carrying the
> same filename can end up as one file. Count files against streams and hash what
> you actually got, not what you expected.

> [!WARNING]
> A carved file is not proof of execution. Reassembly can also produce a file that
> was never fully transferred, whose hash matches nothing anywhere. Say
> "transferred" when that is what the bytes show.
