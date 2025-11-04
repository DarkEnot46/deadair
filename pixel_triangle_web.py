"""Web entry point for the pixel_triangle experience.

This module wraps the desktop implementation so it can be packed with
pygbag (or another pygame-for-web tool) without modifying the original
game file. It disables features that rely on native-only dependencies
such as MoviePy video playback.
"""

from __future__ import annotations

import asyncio
import os
import sys

# Suppress pygame's hello message and disable audio backends that are
# not available inside the browser runtime.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# On the web build we only keep the writable /tmp style path.
os.environ.setdefault("PIXEL_TRIANGLE_WEB", "1")

import pixel_triangle  # noqa: E402  (needs env vars in place first)


class _StubVideoScenePlayer:
    """No-op replacement for MoviePy-driven playback in the web build.

    The browser version omits heavyweight video decoding because MoviePy
    (and its native libraries) are not available under WebAssembly.  The
    rest of the UI still works; scene buttons report that videos are not
    supported.
    """

    def __init__(self, path: str, target_size: tuple[int, int]):
        self.path = path
        self.target_size = target_size
        self.error = "video playback is disabled in the web build"
        self.clip = None

    def reset(self) -> None:  # keep signature used by the desktop code
        pass

    def update(self, _dt: float) -> None:
        pass

    def current_frame(self):
        return None

    @property
    def finished(self) -> bool:
        return False

    def close(self) -> None:
        pass


# Swap out heavyweight desktop-only features for web-friendly stubs.
pixel_triangle.VideoScenePlayer = _StubVideoScenePlayer  # type: ignore[attr-defined]
pixel_triangle.VIDEO_SCENE_DEFINITIONS = []


async def web_main() -> None:
    """Launch the desktop game loop from within the browser runtime."""
    await asyncio.sleep(0)
    pixel_triangle.main()


def run() -> None:
    """Entry point for both pygbag and local testing."""
    try:
        asyncio.run(web_main())
    except RuntimeError:
        # Fall back to a regular call if asyncio is already running.
        pixel_triangle.main()


if __name__ == "__main__":
    run()
