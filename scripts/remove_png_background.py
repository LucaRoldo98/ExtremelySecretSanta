"""Remove a connected near-white background from an RGBA PNG and crop it."""

from __future__ import annotations

import argparse
from collections import deque
import struct
import zlib


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_png(path: str) -> tuple[int, int, bytearray]:
    data = open(path, "rb").read()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Not a PNG file")

    width = height = bit_depth = color_type = None
    compressed = bytearray()
    offset = len(PNG_SIGNATURE)
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
            if (bit_depth, color_type, compression, filtering, interlace) != (8, 6, 0, 0, 0):
                raise ValueError("Only non-interlaced 8-bit RGBA PNGs are supported")
        elif kind == b"IDAT":
            compressed.extend(payload)

    if width is None or height is None:
        raise ValueError("PNG has no IHDR chunk")

    raw = zlib.decompress(compressed)
    stride = width * 4
    pixels = bytearray(height * stride)
    previous = bytearray(stride)
    cursor = 0
    for y in range(height):
        filter_type = raw[cursor]
        cursor += 1
        encoded = raw[cursor : cursor + stride]
        cursor += stride
        row = bytearray(stride)
        for index, value in enumerate(encoded):
            left = row[index - 4] if index >= 4 else 0
            up = previous[index]
            upper_left = previous[index - 4] if index >= 4 else 0
            if filter_type == 0:
                correction = 0
            elif filter_type == 1:
                correction = left
            elif filter_type == 2:
                correction = up
            elif filter_type == 3:
                correction = (left + up) // 2
            elif filter_type == 4:
                prediction = left + up - upper_left
                distances = (abs(prediction - left), abs(prediction - up), abs(prediction - upper_left))
                correction = (left, up, upper_left)[distances.index(min(distances))]
            else:
                raise ValueError(f"Unsupported PNG filter: {filter_type}")
            row[index] = (value + correction) & 255
        pixels[y * stride : (y + 1) * stride] = row
        previous = row
    return width, height, pixels


def write_png(path: str, width: int, height: int, pixels: bytes) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    stride = width * 4
    raw = b"".join(b"\0" + pixels[y * stride : (y + 1) * stride] for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    output = PNG_SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(output)


def remove_background(width: int, height: int, pixels: bytearray) -> tuple[int, int, bytearray]:
    stride = width * 4

    def is_near_white(x: int, y: int) -> bool:
        offset = y * stride + x * 4
        red, green, blue, alpha = pixels[offset : offset + 4]
        return alpha > 0 and red >= 245 and green >= 245 and blue >= 245

    background = bytearray(width * height)
    queue: deque[tuple[int, int]] = deque()
    for x in range(width):
        for y in (0, height - 1):
            if is_near_white(x, y):
                queue.append((x, y))
    for y in range(height):
        for x in (0, width - 1):
            if is_near_white(x, y):
                queue.append((x, y))

    while queue:
        x, y = queue.popleft()
        index = y * width + x
        if background[index] or not is_near_white(x, y):
            continue
        background[index] = 1
        for next_x, next_y in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= next_x < width and 0 <= next_y < height:
                queue.append((next_x, next_y))

    for index, marked in enumerate(background):
        if marked:
            pixels[index * 4 + 3] = 0

    # The source contains a long black horizon line behind the hands. Remove
    # unusually long dark runs while preserving the Grinch's outlines.
    for y in range(height):
        run_start = None
        for x in range(width + 1):
            dark = False
            if x < width:
                offset = (y * width + x) * 4
                red, green, blue, alpha = pixels[offset : offset + 4]
                dark = alpha > 0 and max(red, green, blue) < 80
            if dark and run_start is None:
                run_start = x
            elif not dark and run_start is not None:
                if x - run_start >= 150:
                    for line_x in range(run_start, x):
                        pixels[(y * width + line_x) * 4 + 3] = 0
                run_start = None

    visible = [index for index in range(width * height) if pixels[index * 4 + 3] > 0]
    if not visible:
        raise ValueError("Background removal removed the entire image")
    left = min(index % width for index in visible)
    right = max(index % width for index in visible)
    top = min(index // width for index in visible)
    bottom = max(index // width for index in visible)
    padding = 8
    left, top = max(0, left - padding), max(0, top - padding)
    right, bottom = min(width - 1, right + padding), min(height - 1, bottom + padding)
    cropped_width, cropped_height = right - left + 1, bottom - top + 1
    cropped = bytearray(cropped_width * cropped_height * 4)
    for y in range(cropped_height):
        source_start = ((top + y) * width + left) * 4
        target_start = y * cropped_width * 4
        cropped[target_start : target_start + cropped_width * 4] = pixels[source_start : source_start + cropped_width * 4]
    return cropped_width, cropped_height, cropped


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("output")
    arguments = parser.parse_args()
    width, height, pixels = read_png(arguments.input)
    width, height, pixels = remove_background(width, height, pixels)
    write_png(arguments.output, width, height, pixels)


if __name__ == "__main__":
    main()
