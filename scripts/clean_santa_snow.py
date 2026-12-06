"""Remove the decorative snowflakes baked into the Santa PNG."""

from __future__ import annotations

import sys
from collections import deque

from remove_png_background import read_png, write_png


def clean_snow(width: int, height: int, pixels: bytearray) -> bytearray:
    stride = width * 4
    visited: set[tuple[int, int]] = set()

    def is_white(x: int, y: int) -> bool:
        offset = y * stride + x * 4
        red, green, blue, alpha = pixels[offset : offset + 4]
        # The source snowflakes are semi-transparent cream pixels. The
        # illustration's white fur is opaque, so alpha separates the two.
        return (
            0 < alpha < 220
            and red >= 220
            and green >= 210
            and blue >= 180
        )

    for start_y in range(400, height):
        for start_x in range(width):
            if (start_x, start_y) in visited or not is_white(start_x, start_y):
                continue

            queue = deque([(start_x, start_y)])
            visited.add((start_x, start_y))
            component: list[tuple[int, int]] = []

            while queue:
                x, y = queue.popleft()
                component.append((x, y))
                for next_x, next_y in (
                    (x - 1, y),
                    (x + 1, y),
                    (x, y - 1),
                    (x, y + 1),
                ):
                    if (
                        0 <= next_x < width
                        and 0 <= next_y < height
                        and next_y >= 400
                        and (next_x, next_y) not in visited
                        and is_white(next_x, next_y)
                    ):
                        visited.add((next_x, next_y))
                        queue.append((next_x, next_y))

            # The source's snowflakes are isolated white components. Keep
            # small white details that touch the illustration itself.
            if len(component) >= 20:
                for x, y in component:
                    pixels[(y * width + x) * 4 + 3] = 0

    return pixels


def main() -> None:
    source, destination = sys.argv[1:]
    width, height, pixels = read_png(source)
    write_png(destination, width, height, clean_snow(width, height, pixels))


if __name__ == "__main__":
    main()
