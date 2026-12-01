---
day: 5
title: Binary analysis
minutes: 90
type: build
objective: Find the authentication check in a stripped service binary and state the bug it contains.
cold_open: 2
done_when:
  - Architecture and endianness are confirmed from the ELF header
  - The auth function is identified through string cross-references
  - The hypothesis is a concrete HTTP request, not a hunch
sources:
  - title: ELF specification — headers, sections, symbols
    url: https://refspecs.linuxfoundation.org/elf/elf.pdf
    kind: primary
  - title: GDB documentation — confirm the check at runtime
    url: https://sourceware.org/gdb/current/onlinedocs/gdb/
    kind: primary
  - title: OWASP IoTGoat — service binaries to analyse
    url: https://github.com/OWASP/IoTGoat
    kind: practice
---

## Why this matters

Firmware is mostly a filesystem full of stripped binaries compiled for a CPU you
do not own. The web interface, the UPnP daemon, the "cloud" client — they are all
closed-source programs, and the vulnerabilities in them are the CVEs that keep
routers on botnets for a decade. Nobody gives you the source. You get a stripped
MIPS ELF and a string that says `Authorization`.

This is the session where "the device looks insecure" becomes "this function at
`0x00412a30` compares the token with a hardcoded string, and here is the request
that skips it". That sentence is what a vendor advisory is made of, and it is the
core skill of embedded assessment.

## The idea

Static analysis of a stripped binary is a search problem with three tools:
`readelf` for the facts, `strings` for the seams, and a decompiler for the story.

Start with the facts. `readelf -h` gives class (32/64-bit), data encoding (little
or big endian), machine (MIPS, ARM, AArch64), and type (`EXEC` is fixed-address,
`DYN` is PIE). Getting this wrong in Ghidra produces confident nonsense, so it is
the first thing you write down. Many routers are 32-bit MIPS big-endian, which is
a combination your laptop has never executed.

Then the seams. `strings -a -t x` gives you text with file offsets: URLs, format
strings, error messages, `/bin/sh`, `admin`, `password`, `%s%s`. These are anchors.
A string used in a login handler is usually within a few hundred bytes of the
comparison that uses it.

Then the decompiler. Import into Ghidra with the matching language, run
auto-analysis, open the defined strings, and follow the cross-references. Rename
as you go: `check_password`, `handle_login`, `do_command`. The decompiler's
pseudocode is a hypothesis about what the assembly means, not the source. When a
function matters, drop to the listing and confirm the comparison, the argument
registers, and the call target.

The patterns you are hunting are small and repetitive:

- `strcmp(input, "hardcoded")` — a backdoor or a default credential.
- `system(buf)` or `popen(buf)` where `buf` contains a request parameter — command
  injection, and the most common router CVE of the last twenty years.
- `sprintf(dst, "%s", input)` into a fixed stack buffer — overflow.
- A length check done with `strlen` on attacker data, or an `atoi` that accepts
  `-1`.

Architecture changes the register names, not the shape. MIPS o32 passes arguments
in `a0`–`a3`, ARM in `r0`–`r3`, x86-64 in `rdi`, `rsi`, `rdx`. The bug looks the
same in all three.

```bash
file usr/sbin/httpd
readelf -h usr/sbin/httpd | grep -E 'Class|Data|Machine|Type'
readelf -d usr/sbin/httpd | grep NEEDED      # empty often means static
strings -a -t x usr/sbin/httpd | grep -iE 'passwd|token|admin|/cgi|/bin/sh'
```

## Build

Use the rootfs you extracted in week 1 — IoTGoat, DVRF, or your own device's
firmware. Work on a read-only copy and keep the original hash.

1. Copy the extracted rootfs to `case/rootfs/` and hash the firmware image again.
   Identify the network-facing binaries: `find . -type f -perm -111` plus
   `file`, then pick the web server or CGI handler the device actually exposes.
2. Run `file` and `readelf -h`. Record class, endianness, machine, and type. Check
   `readelf -d` for `NEEDED` entries: a static binary has none, which changes how
   you find library calls later.
3. Pull strings with offsets and grep for authentication vocabulary, paths, and
   shell metacharacters. Save the output to `case/strings.txt` — you will grep it
   ten more times.
4. Import the binary into Ghidra with the language that matches `readelf`, accept
   the defaults for base address, and run auto-analysis. Open `Window > Defined
   Strings`, find the most promising auth string, and use `Ctrl+Shift+F` to list
   its cross-references.
5. Follow the reference into the handler. Decompile, then rename the function and
   its locals. Determine the actual check: a comparison, a length test, a missing
   check. Confirm in the listing that the decompiler did not invent the branch.
6. From the handler, follow calls to `system`, `popen`, `strcpy`, or `sprintf`.
   If a request parameter reaches one, you have a candidate. Trace which parameter
   and which byte of the request it comes from.
7. Write `case/analysis.md`: binary hash, architecture and endianness, the auth
   function address, a short pseudocode excerpt, the exact HTTP request that
   should bypass or break it, and the patch you would make. The request is the
   hypothesis; you will test it in the next session, under emulation.

## Stretch

Write a small Ghidra script that walks every function, finds calls to `system` and
`popen`, and prints the caller address, the function name, and whether an argument
is derived from a parameter. Run it over three binaries from the same firmware.
The output is a ranked list of command-injection candidates — which is exactly
what a real firmware audit produces before anyone writes an exploit.

## Traps

> [!WARNING]
> Wrong endianness at import gives you a decompiler that is confidently wrong.
> `Data: 2's complement, big endian` in `readelf -h` means you must pick a
> big-endian MIPS language in Ghidra. Check the header before you check the
> pseudocode.

> [!WARNING]
> Decompiler output is a guess about semantics. It drops sign extension, misreads
> varargs, and invents types. For any check you intend to report, read the
> assembly and confirm the branch, the comparison width, and the argument
> registers. "Ghidra says so" is not evidence.

> [!WARNING]
> Never execute a foreign-architecture firmware binary on your workstation. Use
> QEMU user-mode with the image's own sysroot (`qemu-mips -L ./rootfs ./httpd`) or
> full-system emulation, in a VM, with no route to your real network. The binary
> is untrusted code, and so is everything it loads.
