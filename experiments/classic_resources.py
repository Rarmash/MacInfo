"""Inspect the two forks and resource directory of a Classic MacBinary."""
import binascii
import struct


def read_macbinary(path, metadata=False, *, attribute_offsets=None):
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
    if not 16 <= data_offset <= data_offset + data_size <= map_offset <= map_offset + map_size <= len(fork) or map_size < 28:
        raise ValueError("Resource fork extends past its bounds")
    type_list = map_offset + struct.unpack_from(">H", fork, map_offset + 24)[0]
    map_end = map_offset + map_size
    name_list = map_offset + struct.unpack_from(">H", fork, map_offset + 26)[0]
    if not map_offset + 28 <= type_list <= type_list + 2 <= name_list <= map_end:
        raise ValueError("Invalid resource type or name list")
    type_count = struct.unpack_from(">H", fork, type_list)[0] + 1
    type_end = type_list + 2 + type_count * 8
    if type_end > name_list:
        raise ValueError("Truncated resource type list")
    resources = {}
    ranges = []
    payload_ranges = []
    for entry in range(type_count):
        kind, count, references = struct.unpack_from(">4sHH", fork, type_list + 2 + entry * 8)
        reference_start = type_list + references
        if not type_end <= reference_start <= reference_start + (count + 1) * 12 <= name_list:
            raise ValueError("Invalid resource reference list")
        ranges.append((reference_start, reference_start + (count + 1) * 12))
        for index in range(count + 1):
            ref = type_list + references + index * 12
            resource_id = struct.unpack_from(">h", fork, ref)[0]
            offset = data_offset + int.from_bytes(fork[ref + 5:ref + 8], "big")
            if offset + 4 > data_offset + data_size:
                raise ValueError("Resource length is outside the data area")
            size = struct.unpack_from(">I", fork, offset)[0]
            if offset + 4 + size > data_offset + data_size:
                raise ValueError("Resource data extends past its bounds")
            payload_ranges.append((offset, offset + 4 + size))
            key = kind, resource_id
            if key in resources:
                raise ValueError(f"Duplicate resource {key!r}")
            payload = fork[offset + 4:offset + 4 + size]
            name_offset = struct.unpack_from(">H", fork, ref + 2)[0]
            name = None
            if name_offset != 0xFFFF:
                start_name = name_list + name_offset
                if start_name >= map_end or start_name + 1 + fork[start_name] > map_end:
                    raise ValueError("Invalid resource name")
                name = fork[start_name + 1:start_name + 1 + fork[start_name]]
            if attribute_offsets is not None:
                attribute_offsets[key] = start + ref + 4
            resources[key] = (payload, fork[ref + 4], name) if metadata else payload
    ranges.sort()
    if any(left[1] > right[0] for left, right in zip(ranges, ranges[1:])):
        raise ValueError("Overlapping resource reference lists")
    payload_ranges.sort()
    if any(left[1] > right[0] for left, right in zip(payload_ranges, payload_ranges[1:])):
        raise ValueError("Overlapping resource payloads")
    return blob[69:73], data, fork, resources
