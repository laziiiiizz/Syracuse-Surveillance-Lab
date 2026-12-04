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


# Every data block starts with the category (1 octet) and its total length LEN (2 octets).
BLOCK_HEADER_OCTETS = 3


def data_block(category: int, records: bytes) -> bytes:
    """A data block: category, 2-octet LEN counting the header, then the records."""
    return bytes([category]) + (BLOCK_HEADER_OCTETS + len(records)).to_bytes(2, "big") + records


def check_block_header(block: bytes, category: int) -> int:
    """Position of the first record, after checking the category and LEN of `block`."""
    if len(block) < BLOCK_HEADER_OCTETS or block[0] != category:
        raise ValueError(f"not a CAT{category:03d} data block")
    if int.from_bytes(block[1:BLOCK_HEADER_OCTETS], "big") != len(block):
        raise ValueError("data block length does not match LEN")
    return BLOCK_HEADER_OCTETS
