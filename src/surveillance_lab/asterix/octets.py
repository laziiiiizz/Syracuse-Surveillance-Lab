"""Octet helpers shared by the ASTERIX categories: the FSPEC and two's complement fields."""


def signed(value: int, bits: int) -> int:
    """`value` read as a two's complement number of `bits` bits."""
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def fspec(frns: list[int]) -> bytes:
    """Field specification with a bit set for each FRN; bit 1 of each octet but the last is FX."""
    octets = [0] * ((max(frns) + 6) // 7)
    for frn in frns:
        octets[(frn - 1) // 7] |= 1 << (7 - (frn - 1) % 7)
    for i in range(len(octets) - 1):
        octets[i] |= 1
    return bytes(octets)


def read_fspec(block: bytes, at: int) -> tuple[list[int], int]:
    """(FRNs set, position after the FSPEC) for the FSPEC starting at `at`."""
    frns, octet_index = [], 0
    while True:
        if at >= len(block):
            raise ValueError("FSPEC runs past the end of the data block")
        octet = block[at]
        at += 1
        frns += [octet_index * 7 + bit + 1 for bit in range(7) if octet & (1 << (7 - bit))]
        octet_index += 1
        if not octet & 1:
            return frns, at
