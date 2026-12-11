"""Inspect the two forks and resource directory of a Classic MacBinary."""
import binascii
import struct


def read_macbinary(path):
    blob = path.read_bytes()
    if len(blob) < 128 or blob[65:69] != b"APPL":
        raise ValueError("Missing MacBinary APPL header")
    if binascii.crc_hqx(blob[:124], 0) != struct.unpack_from(">H", blob, 124)[0]:
        raise ValueError("Invalid MacBinary CRC")
    data_len, resource_len = struct.unpack_from(">II", blob, 83)
    start = 128 + (data_len + 127) // 128 * 128
    data = blob[128:128 + data_len]
    fork = blob[start:start + resource_len]
    if len(fork) != resource_len or resource_len < 28:
        raise ValueError("Truncated resource fork")
    data_offset, map_offset, data_size, map_size = struct.unpack_from(">IIII", fork)
    if data_offset + data_size > len(fork) or map_offset + map_size > len(fork):
        raise ValueError("Resource fork extends past its bounds")
    type_list = map_offset + struct.unpack_from(">H", fork, map_offset + 24)[0]
    type_count = struct.unpack_from(">H", fork, type_list)[0] + 1
    resources = {}
    for entry in range(type_count):
        kind, count, references = struct.unpack_from(">4sHH", fork, type_list + 2 + entry * 8)
        for index in range(count + 1):
            ref = type_list + references + index * 12
            resource_id = struct.unpack_from(">h", fork, ref)[0]
            offset = data_offset + int.from_bytes(fork[ref + 5:ref + 8], "big")
            size = struct.unpack_from(">I", fork, offset)[0]
            if offset + 4 + size > data_offset + data_size:
                raise ValueError("Resource data extends past its bounds")
            resources[kind, resource_id] = fork[offset + 4:offset + 4 + size]
    return blob[69:73], data, fork, resources
