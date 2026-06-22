from __future__ import annotations

from collections.abc import Iterator


def iter_video_frames(source: int | str = 0) -> Iterator:
    import cv2

    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video source: {source}")

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            yield frame
    finally:
        capture.release()

