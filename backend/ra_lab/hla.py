import re

_ALLELE = re.compile(r"([A-Z][A-Z0-9]*)\*([0-9]+(?::[0-9]+)*)")


def _fields(digits):
    if ":" in digits:
        return digits.split(":")
    if len(digits) >= 4:
        return [digits[i:i + 2] for i in range(0, len(digits), 2)]
    return [digits]


def normalize_all(name, n_fields=2):
    if not isinstance(name, str):
        return []
    out = []
    for gene, digits in _ALLELE.findall(name.upper()):
        f = _fields(digits)
        if len(f) < 2:
            continue
        out.append(f"{gene}*{':'.join(f[:n_fields])}")
    return out


def normalize(name, n_fields=2):
    alleles = normalize_all(name, n_fields)
    return alleles[0] if alleles else None


def drb1(name, n_fields=2):
    for a in normalize_all(name, n_fields):
        if a.startswith("DRB1*"):
            return a
    return None
