---
day: 6
title: Memory forensics
minutes: 90
type: build
objective: Recover the process tree, network connections, and injected code from a memory image and prove which process was hiding.
cold_open: 2
done_when:
  - The image is hashed before analysis and the hash is in the finding
  - The diff table names at least one process that only psscan sees
  - The malfind hit is dumped and partially explained by strings or imports
sources:
  - title: Volatility Foundation — memory forensics framework
    url: https://volatilityfoundation.org/
    kind: primary
  - title: CyberDefenders — memory image challenges
    url: https://cyberdefenders.org/
    kind: practice
  - title: TryHackMe — memory forensics rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

Disk forensics tells you what persisted. Memory tells you what was running when
the machine was taken — the process that never touched disk, the command line
that was typed, the C2 connection that was open, the encryption key still in the
heap. Fileless malware lives almost entirely in this gap, and so does everything
that a reboot would have destroyed.

It is also the most reusable forensics skill you can learn. The method — enumerate
a kernel structure, then scan raw memory for the same structure to find what the
list hid — is the same reasoning behind registry artefact triage, log analysis,
and rootkit detection. Learn it once and it keeps paying.

## The idea

A memory image is a physical address space: no files, no paths, just bytes. To
make sense of it you need the kernel's own data structures, which means you need
the exact symbol table for the exact kernel build. Volatility does this with
symbol files it downloads and caches on first use, then walks structures like
`EPROCESS` and `_TCP_ENDPOINT` for you.

The core lesson is the difference between two ways of finding processes:

- **`windows.pslist`** follows the kernel's linked list of active processes
  (`ActiveProcessLinks`). It shows what the kernel believes is running.
- **`windows.psscan`** ignores the list and scans physical memory for the pool
  tag that marks an `EPROCESS` allocation. It finds processes that were unlinked
  — by a rootkit, by a terminated process, or by malware hiding.

A process that appears in `psscan` but not `pslist` is a finding. Not proof of
malware — terminated processes do this all the time — but the single most
productive lead you will get.

The same logic applies to code. `windows.malfind` looks for virtual address
descriptors that are both writable and executable, or contain an MZ header in a
region that should not. That is where injected PE files and shellcode live. But
RWX memory is also what a JIT compiler, a packed installer, or .NET runtime
produces. `malfind` is a lead generator, never a verdict.

```bash
python3 vol.py -f mem.raw windows.info
python3 vol.py -f mem.raw windows.pslist    > out/pslist.txt
python3 vol.py -f mem.raw windows.psscan    > out/psscan.txt
python3 vol.py -f mem.raw windows.pstree
python3 vol.py -f mem.raw windows.cmdline
python3 vol.py -f mem.raw windows.netscan
python3 vol.py -f mem.raw windows.malfind --dump --pid 4120 -o out/dumps
comm -13 <(sort out/pslist.txt) <(sort out/psscan.txt)   # rough diff, by eye
```

Windows timestamps in memory are usually FILETIME: 100-nanosecond ticks since
1601-01-01 UTC. Convert before you put anything in a timeline, and remember the
image's capture time is not the event time — a process created "after" the
capture is an artefact of a wrong conversion.

## Build

Use a CyberDefenders memory challenge or a TryHackMe memory room. If you have
neither, a lab VM you own that you infected with a harmless test binary is
enough — the method is the point.

1. Make `case/`, copy the image in, and hash it before anything opens it:
   `sha256sum mem.raw | tee case/image.sha256`. Write down where the image came
   from and when it was captured. Work on a copy; never on the only one.
2. Run `windows.info` and record kernel build, architecture, and capture time.
   If symbol lookup fails, stop and fix that first — every later number depends
   on it. On a privacy-sensitive workstation, pre-seed the symbol cache rather
   than letting Volatility reach the network mid-case.
3. Produce `pslist`, `psscan`, and `pstree`. Build a small table: PID, PPID,
   image name, create time, and which command saw it. Sort by create time. Look
   for the classic tells — a "chrome.exe" whose parent is `explorer.exe` at
   03:00, a process with no parent, a name with a homoglyph.
4. Run `cmdline` for the suspicious PIDs. A long encoded command, a path under
   `\Users\Public\`, or a binary running from a temp directory is worth more than
   the process name. Then `dlllist` to see whether the modules load from expected
   paths.
5. Run `netscan`. Match foreign addresses to PIDs, and separate listening
   sockets from established connections. A process that has no business talking
   to the internet, with an established connection to a residential IP, is your
   lead.
6. Run `malfind` and dump the regions for the top two candidates. Inspect the
   dumps with `xxd | head`, `file`, and `strings -el` (UTF-16, because Windows).
   An MZ header, a PE stub, or readable API names in a region that should be data
   is the confirmation you are looking for.
7. Write `case/finding.md`: image hash, capture time, the pslist/psscan diff
   table, the suspicious PID with its VAD offset, the connection it owned, the
   strings that support the call, one ATT&CK technique ID, and a short "what I
   could not determine" paragraph. That last paragraph is what separates an
   analyst from a headline.

## Stretch

Render the plugins to JSON (`--renderer json`) and write a 30-line Python script
that builds the process tree from `pslist` and flags every process whose parent
is missing from the image. Then re-run it against a benign image — your own
workstation capture — and tune the rule until it stops screaming. A detection you
have not tested on clean data is a guess.

## Traps

> [!WARNING]
> `pslist` alone is not a process list. It is the kernel's opinion, and rootkits
> edit opinions. Always run `psscan` and diff. A process missing from `pslist`
> but present in `psscan` is the whole reason this session exists.

> [!WARNING]
> `malfind` flags anomalies, not malware. Browsers, JIT engines, packed
> installers, and .NET all produce RWX regions. Dump the region, look at the
> bytes, check the signer and the path, and only then call it injected.

> [!WARNING]
> A memory image is a credential store. It contains password hashes, tokens,
> session cookies, and often cleartext secrets. Do not upload it to a public
> sandbox or a multi-scanner, do not commit it, and store it `0600` in a `0700`
> directory. Hash it, analyse it locally, and delete the copy when the case
> closes.
