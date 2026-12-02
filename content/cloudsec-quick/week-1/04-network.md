---
day: 4
title: Network exposure
minutes: 75
type: build
objective: Flag internet-reachable management ports in a security-group export and ignore private ranges.
done_when:
  - "`net_expose.py sg.json` reports one HIGH finding and exits 1 for a group with `0.0.0.0/0` on port 22"
  - "the same script reports zero HIGH findings and exits 0 for a group with `10.0.0.0/8` on port 22"
  - "`0.0.0.0/0` on port 443 is reported as MEDIUM, not HIGH, and an all-protocol rule is reported as HIGH"
sources:
  - title: AWS — Security groups for your VPC
    url: https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html
    kind: primary
  - title: Google Cloud — VPC firewall rules
    url: https://cloud.google.com/vpc/docs/firewalls
    kind: primary
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
---

## Why this matters

A database port open to the internet is one of the few cloud findings that is
unambiguously bad, and it is common because it is invisible from the application.
The instance is healthy, the app works, and the only evidence is a CIDR that no
one reads until a scanner shouts.

## The idea

Exposure is a property of the rule, not the instance: a group with `0.0.0.0/0` on
22 is reachable whether or not an instance is attached, and the next launch
inherits it. The question is which rules admit a public range to a sensitive port.

```text
HIGH    public range -> 22, 3389, 3306, 5432, 6379, 9200, or all protocols
MEDIUM  public range -> 443, 80, 8080
LOW     private range -> any sensitive port (worth knowing, not the finding)
```

Security groups are stateful: return traffic for an allowed inbound connection is
allowed without a matching egress rule, so the outbound rule is not what to check
first. IPv6 matters too: `::/0` is the same decision as `0.0.0.0/0`.

A group that names another group as its source is the pattern you want: it does
not depend on an IP range that changes when a subnet is rebuilt.

## Build

Reuse the `cloudlab` container. Create three groups so the classifier can separate.

```bash
export AWS_ENDPOINT_URL=http://localhost:4566
SG=$(aws --endpoint-url "$AWS_ENDPOINT_URL" ec2 create-security-group \
  --group-name lab-ssh --description "ssh lab" --query GroupId --output text)
aws --endpoint-url "$AWS_ENDPOINT_URL" ec2 authorize-security-group-ingress \
  --group-id "$SG" --ip-permissions '[{"IpProtocol":"tcp","FromPort":22,"ToPort":22,"IpRanges":[{"CidrIp":"0.0.0.0/0"}]}]'
```

1. Create `lab-ssh` (`0.0.0.0/0` on 22), `lab-web` (`0.0.0.0/0` on 443), and
   `lab-internal` (`10.0.0.0/8` on 22), then export all three to `sg.json`.
2. Write `net_expose.py`. For every `IpPermissions` entry, read `IpRanges`,
   `Ipv6Ranges`, and `PrefixListIds`; treat `IpProtocol: "-1"` as all ports.
   Parse each CIDR with `ipaddress.ip_network`, not string comparison.
3. Assign HIGH, MEDIUM, or LOW from the table, print one line per finding with
   group, port, source, and severity, and exit 1 only when a HIGH exists.
4. Run it on `sg.json`. Expect one HIGH for `lab-ssh`, one MEDIUM for `lab-web`,
   and no HIGH for `lab-internal`.
5. Do not delete the rule to make the test pass. Revoke it, re-export, and show
   the HIGH is gone: `aws ec2 revoke-security-group-ingress --group-id ...`.

A scanner that goes quiet because the export is empty is not a passing check.

## Stretch

Add a group that allows `::/0` on 22 and confirm it is a HIGH. Then add a rule
whose source is a security-group ID and explain why it is not internet exposure.

## Traps

> [!WARNING]
> `0.0.0.0/0` on a high port is not automatically harmless. A rule for
> `0-65535` reaches every service on the host, including the management port you
> thought a separate rule had closed.

> [!WARNING]
> IPv6 is not an edge case. `::/0` on 22 is the same exposure as `0.0.0.0/0`,
> and a checker that only reads `IpRanges` will miss it entirely.
