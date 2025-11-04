import math
import os
import random
from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

import pygame
import numpy as np


# Basic window setup
WIDTH, HEIGHT = 960, 640
BACKGROUND = (0, 0, 0)
LINE_COLOR = (0, 255, 120)
PIXEL_SIZE = 4
FOV = 500
Z_OFFSET = 4
WORD_BANK = ("dead", "listen", "careful", "hush", "follow")
WORD_TRIGGER_DISTANCE = 48
WORD_SPAWN_INTERVAL = 0.25
WORD_LIFETIME = 1.0
WORD_EDGE_OFFSET = 52.0
WORD_COLLISION_MARGIN = 8
WORD_SPAWN_ATTEMPTS = 12
FONT_SIZE = 10
UI_FONT_SIZE = FONT_SIZE
INPUT_FONT_SIZE = FONT_SIZE
ASSET_FONT_PATH = "assets/ocr-a-std.ttf"
TEXT_PIXEL_SCALE = 2
UI_TEXT_PIXEL_SCALE = TEXT_PIXEL_SCALE
INPUT_TEXT_PIXEL_SCALE = TEXT_PIXEL_SCALE
BUTTON_PADDING = 6
UI_OUTLINE_THICKNESS = max(1, PIXEL_SIZE // 2)
MAX_NAME_LENGTH = 16
ALIVE_MESSAGE_DURATION = 6.0
FOLLOW_COLOR = (255, 64, 64)
FOLLOW_WORD_LIFETIME = 4.0
TARGET_PASSWORD = "08.08.2046"
VALID_PASSWORDS = {TARGET_PASSWORD, "08082046"}
VOID_DISPLAY_DURATION = 7.0
VOID_GLITCH_DURATION = 2.2
IMAGE_FOLDER = os.path.join("assets", "images")
IMAGE_ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
IMAGE_MAX_DIMENSION = 128
IMAGE_SPAWN_DISTANCE = 80
IMAGE_OFFSET_RADIUS = 120
IMAGE_MAX_ACTIVE = 12
IMAGE_PLACEMENT_ATTEMPTS = 20
IMAGE_SPAWN_WINDOW = 20.0
IMAGE_PIXEL_BLOCK = 3
IMAGE_TTL = 10.0
CRT_ROW_HEIGHT = 2
CRT_DISTORT_AMPLITUDE = 3
CRT_DISTORT_FREQUENCY = 180.0
CRT_DISTORT_SPEED = 2.1
CRT_NOISE_ALPHA = 28
CRT_NOISE_SAMPLES = 80
CRT_SCANLINE_DARKNESS = 0.35
CRT_VIGNETTE_STRENGTH = 0.75

AUDIO_LIST_LEFT = 36
AUDIO_LIST_TOP = 96
AUDIO_ITEM_SPACING = 12
AUDIO_LIST_WIDTH = 200
AUDIO_WAVEFORM_TOP = 96
AUDIO_WAVEFORM_HEIGHT = 140
AUDIO_WAVEFORM_RIGHT_MARGIN = 24
AUDIO_WAVEFORM_MAX_WIDTH = 360
AUDIO_TIMELINE_HEIGHT = 10
AUDIO_TIMELINE_MARGIN = 20
AUDIO_CONTROL_SPACING = 16
AUDIO_BAR_WIDTH = 4
AUDIO_BAR_GAP = 2
AUDIO_WAVEFORM_MIN_HEIGHT = 6
AUDIO_WAVEFORM_MAX_HEIGHT = 96
AUDIO_WAVEFORM_NOISE = 16
AUDIO_ALLOWED_EXTENSIONS = {".wav", ".ogg", ".mp3"}
CURSOR_TOUCH_DISTANCE = 18
GLITCH_DURATION = 0.45
GLITCH_JITTER_PIXELS = 18
GLITCH_SPARKS = 28
GLITCH_SPARK_SIZE = 12
GLITCH_SOUND_PATHS = ("assets/glitch 1.wav",)

VIDEO_FOLDER = os.path.join("assets", "videos")
VIDEO_SCENE_DEFINITIONS = [
    ("scene 1", "0001-0075.mp4"),
    ("scene 2", "0001-0128.mp4"),
    ("scene 3", "0083-0166.mp4"),
    ("scene 4", "model 20037-0137.mp4"),
]
VIDEO_WINDOW_SIZE = (640, 360)
VIDEO_OUTLINE_THICKNESS = max(1, PIXEL_SIZE // 2)
VIDEO_TRANSITION_DURATION = 2.0
SCENE_BUTTON_SPACING = 24
SCENE_BUTTON_BOTTOM_MARGIN = 36
VIDEO_MAX_FPS = 10.0
VIDEO_PIXEL_BLOCK = max(IMAGE_PIXEL_BLOCK * 2, 5)

# 3D vertices for an upright triangle (isosceles)
TRIANGLE_VERTICES = (
    pygame.Vector3(0.0, 1.0, 0.0),
    pygame.Vector3(-1.0, -1.0, 0.0),
    pygame.Vector3(1.0, -1.0, 0.0),
)


def rotate_point(point: pygame.Vector3, angle_x: float, angle_y: float) -> pygame.Vector3:
    """Rotate a 3D point around the X and Y axes."""
    # Rotate around X axis
    cos_x, sin_x = math.cos(angle_x), math.sin(angle_x)
    y = point.y * cos_x - point.z * sin_x
    z = point.y * sin_x + point.z * cos_x

    # Rotate around Y axis
    cos_y, sin_y = math.cos(angle_y), math.sin(angle_y)
    x = point.x * cos_y + z * sin_y
    z = -point.x * sin_y + z * cos_y

    return pygame.Vector3(x, y, z)


def project_point(point: pygame.Vector3) -> Tuple[int, int]:
    """Apply a simple perspective projection to map 3D coordinates into 2D screen space."""
    z = point.z + Z_OFFSET
    if z == 0:
        z = 1e-6  # Prevent division by zero
    factor = FOV / z
    screen_x = int(WIDTH / 2 + point.x * factor)
    screen_y = int(HEIGHT / 2 - point.y * factor)
    return screen_x, screen_y


def edge_pixels(start: Tuple[int, int], end: Tuple[int, int]) -> Iterable[Tuple[int, int]]:
    """Yield pixel positions along the edge between two 2D points."""
    sx, sy = start
    ex, ey = end
    dx = ex - sx
    dy = ey - sy
    dist = math.hypot(dx, dy)
    if dist == 0:
        yield sx, sy
        return
    steps = max(int(dist / PIXEL_SIZE), 1)
    for step in range(steps + 1):
        t = step / steps
        yield int(sx + dx * t), int(sy + dy * t)


def draw_pixelated_triangle(surface: pygame.Surface, points_2d: Tuple[Tuple[int, int], ...]) -> None:
    """Draw the triangle edges using chunky 'pixel' squares."""
    for index, start in enumerate(points_2d):
        end = points_2d[(index + 1) % len(points_2d)]
        for px, py in edge_pixels(start, end):
            surface.fill(
                LINE_COLOR,
                (px - PIXEL_SIZE // 2, py - PIXEL_SIZE // 2, PIXEL_SIZE, PIXEL_SIZE),
            )


def point_to_segment_distance(point: Tuple[float, float], start: Tuple[int, int], end: Tuple[int, int]) -> float:
    """Return the shortest distance from a point to a line segment in 2D."""
    px, py = point
    sx, sy = start
    ex, ey = end
    dx = ex - sx
    dy = ey - sy
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return math.hypot(px - sx, py - sy)
    t = ((px - sx) * dx + (py - sy) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    proj_x = sx + dx * t
    proj_y = sy + dy * t
    return math.hypot(px - proj_x, py - proj_y)


@dataclass
class FloatingWord:
    text: str
    color: Tuple[int, int, int]
    surface: pygame.Surface
    rect: pygame.Rect
    ttl: float


@dataclass
class CursorImage:
    name: str
    surface: pygame.Surface
    rect: pygame.Rect
    spawn_time: float


@dataclass
class AudioTrack:
    name: str
    path: str
    length: float
    surface: pygame.Surface


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def load_image_assets(path: str) -> List[Tuple[str, pygame.Surface]]:
    assets: List[Tuple[str, pygame.Surface]] = []
    if not os.path.isdir(path):
        return assets
    for filename in sorted(os.listdir(path)):
        ext = os.path.splitext(filename)[1].lower()
        if ext not in IMAGE_ALLOWED_EXTENSIONS:
            continue
        full_path = os.path.join(path, filename)
        try:
            image = pygame.image.load(full_path)
        except pygame.error:
            continue
        image = image.convert_alpha()
        width, height = image.get_size()
        max_dim = max(width, height)
        if max_dim > 0:
            scale = min(1.0, IMAGE_MAX_DIMENSION / max_dim)
        else:
            scale = 1.0
        if scale < 1.0:
            new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
            image = pygame.transform.smoothscale(image, new_size).convert_alpha()

        assets.append((filename, apply_pixel_filter(image)))
    return assets


def apply_pixel_filter(source: pygame.Surface, block_size: Optional[int] = None) -> pygame.Surface:
    surface = source.convert_alpha()
    tint_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    tint_surface.blit(surface, (0, 0))

    pixel_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    block = IMAGE_PIXEL_BLOCK if block_size is None else block_size
    block = max(1, block)
    width, height = surface.get_size()
    for y in range(0, height, block):
        for x in range(0, width, block):
            sample_x = min(x, width - 1)
            sample_y = min(y, height - 1)
            r, g, b, a = tint_surface.get_at((sample_x, sample_y))
            if a == 0:
                color = (0, 0, 0, 0)
            else:
                brightness = int(0.299 * r + 0.587 * g + 0.114 * b)
                intensity = clamp(int(brightness * 1.3), 0, 255)
                color = (0, intensity, 0, a)
            pixel_surface.fill(color, (x, y, block, block))
    return pixel_surface


class VideoScenePlayer:
    def __init__(self, path: str, target_size: Tuple[int, int]):
        self.path = path
        self.target_size = target_size
        self.clip = None
        self.fps = VIDEO_MAX_FPS
        self.elapsed = 0.0
        self.duration = 0.0
        self.error: Optional[str] = None
        self._frame_interval = 1.0
        self._frame_index = -1
        self._frame_surface: Optional[pygame.Surface] = None
        self._load_clip()

    def _load_clip(self) -> None:
        try:
            from moviepy import VideoFileClip  # type: ignore
            video_file_clip = VideoFileClip
        except Exception:
            try:
                from moviepy.editor import VideoFileClip  # type: ignore  # pragma: no cover
                video_file_clip = VideoFileClip
            except Exception as exc:  # pragma: no cover - optional dependency
                self.error = f"Missing moviepy dependency: {exc}"
                return

        try:
            self.clip = video_file_clip(self.path, audio=False)
        except Exception as exc:  # pragma: no cover - decode error
            self.error = f"Unable to open video: {exc}"
            self.clip = None
            return

        raw_fps = float(getattr(self.clip, "fps", VIDEO_MAX_FPS) or VIDEO_MAX_FPS)
        self.fps = max(1.0, min(raw_fps, VIDEO_MAX_FPS))
        self._frame_interval = 1.0 / self.fps
        duration = float(getattr(self.clip, "duration", 0.0) or 0.0)
        self.duration = max(duration, self._frame_interval)

    def reset(self) -> None:
        self.elapsed = 0.0
        self._frame_index = -1
        self._frame_surface = None

    def update(self, dt: float) -> None:
        if not self.clip or self.error:
            return
        if self.duration <= 0:
            self.elapsed = 0.0
        else:
            self.elapsed = (self.elapsed + dt) % self.duration

    def current_frame(self) -> Optional[pygame.Surface]:
        if not self.clip or self.error:
            return None
        if self.duration <= 0:
            timestamp = 0.0
        else:
            timestamp = self.elapsed % self.duration

        frame_index = int(timestamp / self._frame_interval) if self._frame_interval > 0 else 0

        if frame_index != self._frame_index or self._frame_surface is None:
            sample_time = frame_index * self._frame_interval
            if self.duration > 0:
                sample_time = min(sample_time, max(self.duration - self._frame_interval, 0.0))
            try:
                frame_array = self.clip.get_frame(sample_time)
            except Exception:
                return self._frame_surface
            np_frame = np.asarray(frame_array)
            if np_frame.dtype != np.uint8:
                np_frame = np.clip(np_frame * 255.0, 0, 255).astype(np.uint8)
            np_frame = np.ascontiguousarray(np_frame[:, :, :3])
            height, width = np_frame.shape[0], np_frame.shape[1]
            frame_surface = pygame.image.frombuffer(np_frame.tobytes(), (width, height), "RGB")
            frame_surface = frame_surface.convert()
            if frame_surface.get_size() != self.target_size:
                frame_surface = pygame.transform.smoothscale(frame_surface, self.target_size).convert()
            filtered = apply_pixel_filter(frame_surface, block_size=VIDEO_PIXEL_BLOCK)
            self._frame_surface = filtered.convert_alpha()
            self._frame_index = frame_index

        return self._frame_surface

    @property
    def finished(self) -> bool:
        return False

    def close(self) -> None:
        if self.clip is not None:
            try:
                self.clip.close()
            except Exception:
                pass
            self.clip = None


def load_audio_tracks(path: str, font: pygame.font.Font) -> List[AudioTrack]:
    tracks: List[AudioTrack] = []
    if pygame.mixer.get_init() is None:
        return tracks
    if not os.path.isdir(path):
        return tracks
    for filename in sorted(os.listdir(path)):
        ext = os.path.splitext(filename)[1].lower()
        if ext not in AUDIO_ALLOWED_EXTENSIONS:
            continue
        full_path = os.path.join(path, filename)
        try:
            temp_sound = pygame.mixer.Sound(full_path)
            length = temp_sound.get_length()
            del temp_sound
        except pygame.error:
            continue
        name = os.path.splitext(filename)[0]
        surface = render_pixel_text(name, font, UI_TEXT_PIXEL_SCALE)
        tracks.append(AudioTrack(name=name, path=full_path, length=length, surface=surface))
    return tracks


def polygon_orientation(points_2d: Tuple[Tuple[int, int], ...]) -> float:
    """Return the signed area to determine polygon winding (positive for CCW)."""
    area = 0.0
    for index, (x1, y1) in enumerate(points_2d):
        x2, y2 = points_2d[(index + 1) % len(points_2d)]
        area += x1 * y2 - x2 * y1
    return area / 2.0


def outward_normal(
    start: Tuple[int, int],
    end: Tuple[int, int],
    winding: float,
) -> Tuple[float, float]:
    """Return a normalized outward-pointing normal for a polygon edge."""
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return 0.0, -1.0
    if winding >= 0:
        nx = dy / length
        ny = -dx / length
    else:
        nx = -dy / length
        ny = dx / length
    return nx, ny


def pixelate_text_surface(
    source: pygame.Surface,
    *,
    color: Tuple[int, int, int] = LINE_COLOR,
    scale: int = TEXT_PIXEL_SCALE,
) -> pygame.Surface:
    """Convert a rendered text surface into a chunky, pixelated version."""
    width, height = source.get_size()
    pixel_surface = pygame.Surface((width * scale, height * scale), pygame.SRCALPHA)
    source = source.convert_alpha()
    for y in range(height):
        for x in range(width):
            if source.get_at((x, y)).a > 0:
                rect = pygame.Rect(
                    x * scale,
                    y * scale,
                    scale,
                    scale,
                )
                pixel_surface.fill(color, rect)
    return pixel_surface


def render_pixel_text(
    text: str,
    font: pygame.font.Font,
    scale: int,
    color: Tuple[int, int, int] = LINE_COLOR,
) -> pygame.Surface:
    """Render text with the OCR font and convert it to a chunky pixel surface."""
    raw = font.render(text, False, color)
    return pixelate_text_surface(raw, color=color, scale=scale)


def draw_pixel_rect_outline(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: Tuple[int, int, int] = LINE_COLOR,
    thickness: int = PIXEL_SIZE,
) -> None:
    """Draw a thin pixelated rectangle outline."""
    thickness = max(1, thickness)
    step = thickness
    for x in range(rect.left, rect.right, step):
        width = min(step, rect.right - x)
        surface.fill(color, (x, rect.top, width, thickness))
        surface.fill(color, (x, rect.bottom - thickness, width, thickness))
    for y in range(rect.top, rect.bottom, step):
        height = min(step, rect.bottom - y)
        surface.fill(color, (rect.left, y, thickness, height))
        surface.fill(color, (rect.right - thickness, y, thickness, height))


def spawn_word(
    points_2d: Tuple[Tuple[int, int], ...],
    font: pygame.font.Font,
    existing_rects: Iterable[pygame.Rect],
) -> Optional[FloatingWord]:
    """Create a new floating word placed along a random triangle edge."""
    winding = polygon_orientation(points_2d)
    existing_rects = tuple(existing_rects)

    for _ in range(WORD_SPAWN_ATTEMPTS):
        edge_index = random.randrange(len(points_2d))
        start = points_2d[edge_index]
        end = points_2d[(edge_index + 1) % len(points_2d)]
        t = random.random()
        base_x = start[0] + (end[0] - start[0]) * t
        base_y = start[1] + (end[1] - start[1]) * t
        text = random.choice(WORD_BANK)
        color = FOLLOW_COLOR if text == "follow" else LINE_COLOR
        rendered = font.render(text, False, color)
        pixel_surface = pixelate_text_surface(rendered, color=color)
        normal_x, normal_y = outward_normal(start, end, winding)

        support = (abs(normal_x) * pixel_surface.get_width() + abs(normal_y) * pixel_surface.get_height()) / 2.0
        offset = WORD_EDGE_OFFSET + support
        center_x = base_x + normal_x * offset
        center_y = base_y + normal_y * offset

        rect = pixel_surface.get_rect()
        rect.centerx = max(rect.width // 2, min(WIDTH - rect.width // 2, int(center_x)))
        rect.centery = max(rect.height // 2, min(HEIGHT - rect.height // 2, int(center_y)))

        padded_rect = rect.inflate(WORD_COLLISION_MARGIN, WORD_COLLISION_MARGIN)
        if any(padded_rect.colliderect(existing) for existing in existing_rects):
            continue

        ttl = FOLLOW_WORD_LIFETIME if text == "follow" else WORD_LIFETIME
        return FloatingWord(text=text, color=color, surface=pixel_surface, rect=rect, ttl=ttl)

    return None


def draw_glitch_overlay(surface: pygame.Surface, sparks: Optional[int] = None) -> None:
    """Scatter extra pixel blocks across the screen for a glitch flash."""
    width, height = surface.get_size()
    count = GLITCH_SPARKS if sparks is None else sparks
    for _ in range(count):
        spark_w = random.randint(GLITCH_SPARK_SIZE // 2, GLITCH_SPARK_SIZE)
        spark_h = random.randint(PIXEL_SIZE, GLITCH_SPARK_SIZE)
        x = random.randint(0, width - spark_w)
        y = random.randint(0, height - spark_h)
        surface.fill(LINE_COLOR, (x, y, spark_w, spark_h))


def build_crt_surfaces() -> Tuple[pygame.Surface, pygame.Surface]:
    scanlines = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    scanlines.fill((255, 255, 255, 255))
    dark_value = int(255 * (1.0 - CRT_SCANLINE_DARKNESS))
    for y in range(0, HEIGHT, 2):
        scanlines.fill((dark_value, dark_value, dark_value, 255), (0, y, WIDTH, 1))

    vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    center_x = WIDTH / 2.0
    center_y = HEIGHT / 2.0
    max_dist = math.hypot(center_x, center_y)
    for y in range(HEIGHT):
        dy = y - center_y
        for x in range(WIDTH):
            dx = x - center_x
            dist = math.hypot(dx, dy)
            fade = clamp(1.0 - (dist / max_dist) * CRT_VIGNETTE_STRENGTH, 0.0, 1.0)
            value = int(fade * 255)
            vignette.set_at((x, y), (value, value, value, 255))

    return scanlines.convert_alpha(), vignette.convert_alpha()


def apply_crt_effect(
    source: pygame.Surface,
    target: pygame.Surface,
    scanlines: pygame.Surface,
    vignette: pygame.Surface,
    noise_surface: pygame.Surface,
    elapsed: float,
) -> None:
    target.fill((0, 0, 0))
    row_height = CRT_ROW_HEIGHT
    for y in range(0, HEIGHT, row_height):
        offset = int(math.sin((y / CRT_DISTORT_FREQUENCY) + elapsed * CRT_DISTORT_SPEED) * CRT_DISTORT_AMPLITUDE)
        if offset > 0:
            src_rect = pygame.Rect(0, y, WIDTH - offset, row_height)
            if src_rect.width > 0:
                target.blit(source, (offset, y), src_rect)
        elif offset < 0:
            src_rect = pygame.Rect(-offset, y, WIDTH + offset, row_height)
            if src_rect.width > 0:
                target.blit(source, (0, y), src_rect)
        else:
            target.blit(source, (0, y), pygame.Rect(0, y, WIDTH, row_height))

    target.blit(scanlines, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    target.blit(vignette, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    if CRT_NOISE_ALPHA > 0 and CRT_NOISE_SAMPLES > 0:
        noise_surface.fill((0, 0, 0, 0))
        for _ in range(CRT_NOISE_SAMPLES):
            x = random.randint(0, WIDTH - 1)
            y = random.randint(0, HEIGHT - 1)
            strength = random.randint(0, 255)
            noise_surface.fill((0, strength, 0, CRT_NOISE_ALPHA), (x, y, 1, 1))
        target.blit(noise_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

def main() -> None:
    pygame.init()
    pygame.display.set_caption("Mouse Reactive Triangle")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    word_font = pygame.font.Font(ASSET_FONT_PATH, FONT_SIZE)
    ui_font = pygame.font.Font(ASSET_FONT_PATH, UI_FONT_SIZE)
    input_font = pygame.font.Font(ASSET_FONT_PATH, INPUT_FONT_SIZE)
    canvas = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA).convert_alpha()
    crt_scanlines, crt_vignette = build_crt_surfaces()
    crt_noise_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA).convert_alpha()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
    glitch_sounds: list[pygame.mixer.Sound] = []
    glitch_channel: Optional[pygame.mixer.Channel] = None
    rights_sound: Optional[pygame.mixer.Sound] = None
    rights_channel: Optional[pygame.mixer.Channel] = None
    despair_sound: Optional[pygame.mixer.Sound] = None
    despair_channel: Optional[pygame.mixer.Channel] = None
    if pygame.mixer.get_init() is not None:
        try:
            glitch_sounds = [pygame.mixer.Sound(path) for path in GLITCH_SOUND_PATHS]
            glitch_channel = pygame.mixer.Channel(0)
        except pygame.error:
            glitch_sounds = []
            glitch_channel = None
        try:
            rights_sound = pygame.mixer.Sound("assets/rights.wav")
            rights_channel = pygame.mixer.Channel(1)
        except pygame.error:
            rights_sound = None
            rights_channel = None
        try:
            despair_sound = pygame.mixer.Sound("assets/despair.wav")
            despair_channel = pygame.mixer.Channel(2)
        except pygame.error:
            despair_sound = None
            despair_channel = None

    image_assets = load_image_assets(IMAGE_FOLDER)
    image_sequence: List[Tuple[str, pygame.Surface]] = []
    image_index = 0
    previous_image_name: Optional[str] = None

    def refill_image_sequence() -> None:
        nonlocal image_sequence, image_index
        if not image_assets:
            image_sequence = []
            image_index = 0
            return
        image_sequence = image_assets[:]
        random.shuffle(image_sequence)
        if previous_image_name and len(image_sequence) > 1 and image_sequence[0][0] == previous_image_name:
            image_sequence.append(image_sequence.pop(0))
        image_index = 0

    def next_image_asset() -> Optional[Tuple[str, pygame.Surface]]:
        nonlocal image_index, previous_image_name
        if not image_assets:
            return None
        attempts = 0
        while True:
            if not image_sequence or image_index >= len(image_sequence):
                refill_image_sequence()
                if not image_sequence:
                    return None
            name, surface = image_sequence[image_index]
            image_index += 1
            attempts += 1
            if len(image_assets) == 1 or name != previous_image_name or attempts > len(image_assets) * 2:
                previous_image_name = name
                return name, surface

    active_images: List[CursorImage] = []
    cursor_last_pos = (WIDTH / 2.0, HEIGHT / 2.0)
    cursor_move_accum = 0.0

    def spawn_cursor_image(center_pos: Tuple[float, float], current_time: float) -> None:
        asset = next_image_asset()
        if asset is None:
            return
        name, surface = asset
        rect = surface.get_rect()
        for _ in range(IMAGE_PLACEMENT_ATTEMPTS):
            offset_x = random.randint(-IMAGE_OFFSET_RADIUS, IMAGE_OFFSET_RADIUS)
            offset_y = random.randint(-IMAGE_OFFSET_RADIUS, IMAGE_OFFSET_RADIUS)
            cx = clamp(center_pos[0] + offset_x, rect.width / 2, WIDTH - rect.width / 2)
            cy = clamp(center_pos[1] + offset_y, rect.height / 2, HEIGHT - rect.height / 2)
            rect.center = (int(cx), int(cy))
            if all(not rect.colliderect(existing.rect) for existing in active_images):
                active_images.append(CursorImage(name=name, surface=surface, rect=rect.copy(), spawn_time=current_time))
                if len(active_images) > IMAGE_MAX_ACTIVE:
                    active_images.pop(0)
                return
        rect.center = (
            int(clamp(center_pos[0], rect.width / 2, WIDTH - rect.width / 2)),
            int(clamp(center_pos[1], rect.height / 2, HEIGHT - rect.height / 2)),
        )
        if all(not rect.colliderect(existing.rect) for existing in active_images):
            active_images.append(CursorImage(name=name, surface=surface, rect=rect.copy(), spawn_time=current_time))
            if len(active_images) > IMAGE_MAX_ACTIVE:
                active_images.pop(0)

    def compute_track_rects() -> List[pygame.Rect]:
        rects: List[pygame.Rect] = []
        y = AUDIO_LIST_TOP
        for track in audio_tracks:
            rect = track.surface.get_rect()
            rect.topleft = (AUDIO_LIST_LEFT, y)
            rects.append(rect)
            y += rect.height + AUDIO_ITEM_SPACING
        return rects

    def start_track(index: int, start_pos: float = 0.0) -> None:
        nonlocal current_track_index, music_state, music_start_offset, music_start_time, music_elapsed
        if pygame.mixer.get_init() is None or not audio_tracks:
            return
        if index < 0 or index >= len(audio_tracks):
            return
        track = audio_tracks[index]
        start_pos = clamp(start_pos, 0.0, max(track.length - 0.05, 0.0))
        try:
            pygame.mixer.music.load(track.path)
            pygame.mixer.music.play(loops=0)
            if start_pos > 0:
                try:
                    pygame.mixer.music.set_pos(start_pos)
                except pygame.error:
                    pass
            pygame.mixer.music.set_volume(1.0)
        except pygame.error:
            music_state = "stopped"
            return
        if despair_channel is not None:
            despair_channel.stop()
        current_track_index = index
        music_state = "playing"
        music_start_offset = start_pos
        music_start_time = total_time
        music_elapsed = start_pos

    def pause_current_track() -> None:
        nonlocal music_state, music_start_offset, music_elapsed
        if music_state == "playing" and pygame.mixer.get_init():
            music_elapsed = music_start_offset + (total_time - music_start_time)
            music_start_offset = music_elapsed
            music_state = "paused"
            try:
                pygame.mixer.music.pause()
            except pygame.error:
                music_state = "stopped"

    def resume_current_track() -> None:
        nonlocal music_state, music_start_time, music_start_offset
        if music_state == "paused" and pygame.mixer.get_init():
            music_start_offset = music_elapsed
            try:
                pygame.mixer.music.unpause()
            except pygame.error:
                music_state = "stopped"
                return
            music_start_time = total_time
            music_state = "playing"

    def release_video_player() -> None:
        nonlocal active_video_player
        if active_video_player is not None:
            active_video_player.close()
            active_video_player = None
    question_surface = render_pixel_text("who are you?", ui_font, UI_TEXT_PIXEL_SCALE)
    question_rect = question_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))

    dead_label_surface = render_pixel_text("I am dead", ui_font, UI_TEXT_PIXEL_SCALE)
    dead_button_rect = pygame.Rect(
        0,
        0,
        dead_label_surface.get_width() + BUTTON_PADDING * 2,
        dead_label_surface.get_height() + BUTTON_PADDING * 2,
    )

    alive_label_surface = render_pixel_text("I am still alive", ui_font, UI_TEXT_PIXEL_SCALE)
    alive_button_rect = pygame.Rect(
        0,
        0,
        alive_label_surface.get_width() + BUTTON_PADDING * 2,
        alive_label_surface.get_height() + BUTTON_PADDING * 2,
    )

    button_y = question_rect.bottom + 48
    horizontal_gap = max(dead_button_rect.width, alive_button_rect.width) // 2 + 60
    dead_button_rect.center = (WIDTH // 2 - horizontal_gap, button_y)
    alive_button_rect.center = (WIDTH // 2 + horizontal_gap, button_y)

    dead_label_rect = dead_label_surface.get_rect(center=dead_button_rect.center)
    alive_label_rect = alive_label_surface.get_rect(center=alive_button_rect.center)

    domain_surface = render_pixel_text("deadair.com", ui_font, UI_TEXT_PIXEL_SCALE)
    timestamp_surface = render_pixel_text("08.08.2046", ui_font, UI_TEXT_PIXEL_SCALE)
    password_label_surface = render_pixel_text("enter password", ui_font, UI_TEXT_PIXEL_SCALE)
    password_button_surface = render_pixel_text("enter the void", ui_font, UI_TEXT_PIXEL_SCALE)
    password_error_surface = render_pixel_text("try again", ui_font, UI_TEXT_PIXEL_SCALE, color=FOLLOW_COLOR)
    void_surface = render_pixel_text("welcome to the frequency of dispair", ui_font, UI_TEXT_PIXEL_SCALE)
    play_button_surface = render_pixel_text("play", ui_font, UI_TEXT_PIXEL_SCALE)
    pause_button_surface = render_pixel_text("pause", ui_font, UI_TEXT_PIXEL_SCALE)
    video_back_button_surface = render_pixel_text("back", ui_font, UI_TEXT_PIXEL_SCALE)
    scene_button_surfaces = [
        render_pixel_text(label, ui_font, UI_TEXT_PIXEL_SCALE) for label, _ in VIDEO_SCENE_DEFINITIONS
    ]
    back_button_surface = render_pixel_text("back", ui_font, UI_TEXT_PIXEL_SCALE)

    input_box_width = max(
        dead_button_rect.width,
        alive_button_rect.width,
        domain_surface.get_width() + BUTTON_PADDING * 2,
    )
    input_text_height = input_font.get_height() * INPUT_TEXT_PIXEL_SCALE
    input_box_height = domain_surface.get_height() + input_text_height + BUTTON_PADDING * 3
    input_rect = pygame.Rect(0, 0, input_box_width, input_box_height)
    input_rect.center = (WIDTH // 2, question_rect.top - input_box_height // 2 - 40)
    domain_rect = domain_surface.get_rect(center=(input_rect.centerx, input_rect.top + domain_surface.get_height() // 2 + BUTTON_PADDING))
    timestamp_rect = timestamp_surface.get_rect(midbottom=(WIDTH // 2, HEIGHT - BUTTON_PADDING))
    password_label_rect = password_label_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60))
    password_input_width = max(password_label_surface.get_width(), password_button_surface.get_width()) + BUTTON_PADDING * 6
    password_input_height = input_font.get_height() * INPUT_TEXT_PIXEL_SCALE + BUTTON_PADDING * 2
    password_input_rect = pygame.Rect(0, 0, password_input_width, password_input_height)
    password_input_rect.center = (WIDTH // 2, password_label_rect.bottom + password_input_height // 2 + 24)
    password_button_rect = pygame.Rect(
        0,
        0,
        password_button_surface.get_width() + BUTTON_PADDING * 2,
        password_button_surface.get_height() + BUTTON_PADDING * 2,
    )
    password_button_rect.center = (WIDTH // 2, password_input_rect.bottom + password_button_rect.height // 2 + 20)
    password_button_label_rect = password_button_surface.get_rect(center=password_button_rect.center)
    password_error_rect = password_error_surface.get_rect(center=(WIDTH // 2, password_button_rect.bottom + password_error_surface.get_height() // 2 + 16))
    void_rect = void_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    back_button_rect = pygame.Rect(
        0,
        0,
        back_button_surface.get_width() + BUTTON_PADDING * 2,
        back_button_surface.get_height() + BUTTON_PADDING * 2,
    )
    back_button_rect.bottomleft = (BUTTON_PADDING * 2, HEIGHT - BUTTON_PADDING * 2)
    back_button_label_rect = back_button_surface.get_rect(center=back_button_rect.center)
    scene_button_rects: List[pygame.Rect] = []
    scene_button_label_rects: List[pygame.Rect] = []
    scene_button_video_paths: List[str] = []
    if scene_button_surfaces:
        button_heights = [
            surface.get_height() + BUTTON_PADDING * 2 for surface in scene_button_surfaces
        ]
        button_widths = [
            surface.get_width() + BUTTON_PADDING * 2 for surface in scene_button_surfaces
        ]
        total_width = sum(button_widths) + SCENE_BUTTON_SPACING * (len(button_widths) - 1)
        start_x = (WIDTH - total_width) / 2
        button_bottom = HEIGHT - SCENE_BUTTON_BOTTOM_MARGIN
        for (_, filename), surface, button_width, button_height in zip(
            VIDEO_SCENE_DEFINITIONS, scene_button_surfaces, button_widths, button_heights
        ):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.left = int(round(start_x))
            rect.bottom = button_bottom
            label_rect = surface.get_rect(center=rect.center)
            scene_button_rects.append(rect)
            scene_button_label_rects.append(label_rect)
            scene_button_video_paths.append(os.path.join(VIDEO_FOLDER, filename))
            start_x += button_width + SCENE_BUTTON_SPACING

    video_window_rect = pygame.Rect(0, 0, VIDEO_WINDOW_SIZE[0], VIDEO_WINDOW_SIZE[1])
    video_window_rect.center = (WIDTH // 2, HEIGHT // 2 - 20)
    video_back_button_rect = pygame.Rect(
        0,
        0,
        video_back_button_surface.get_width() + BUTTON_PADDING * 2,
        video_back_button_surface.get_height() + BUTTON_PADDING * 2,
    )
    video_back_button_rect.midtop = (video_window_rect.centerx, video_window_rect.bottom + 28)
    video_back_button_label_rect = video_back_button_surface.get_rect(center=video_back_button_rect.center)

    audio_tracks = load_audio_tracks(os.path.join("assets", "player"), ui_font)

    alive_message_surface = render_pixel_text("You have no rights here.", ui_font, UI_TEXT_PIXEL_SCALE)

    active_words: list[FloatingWord] = []
    spawn_cooldown = 0.0
    glitch_timer = 0.0
    was_touching = False
    state = "menu"
    name_value = ""
    input_active = True
    alive_timer = 0.0
    password_value = ""
    password_input_active = False
    password_error_visible = False
    void_timer = 0.0
    void_glitch_timer = 0.0
    void_glitching = False
    total_time = 0.0
    audio_track_rects: List[pygame.Rect] = []
    hover_track_index: Optional[int] = None
    current_track_index: Optional[int] = 0 if audio_tracks else None
    music_state = "stopped"
    music_elapsed = 0.0
    music_start_offset = 0.0
    music_start_time = 0.0
    timeline_hitbox = pygame.Rect(0, 0, 0, 0)
    play_button_hitbox = pygame.Rect(0, 0, 0, 0)
    pause_button_hitbox = pygame.Rect(0, 0, 0, 0)
    scene_button_hover_index: Optional[int] = None
    scene_transition_timer = 0.0
    pending_scene_video: Optional[str] = None
    active_video_player: Optional[VideoScenePlayer] = None
    active_scene_name: Optional[str] = None
    active_scene_surface: Optional[pygame.Surface] = None
    video_status_surface: Optional[pygame.Surface] = None

    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        audio_track_rects = compute_track_rects()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif state == "menu":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if input_rect.collidepoint(event.pos):
                        input_active = True
                    else:
                        input_active = False

                    if dead_button_rect.collidepoint(event.pos):
                        state = "triangle"
                        input_active = False
                        password_input_active = False
                        password_error_visible = False
                        active_words.clear()
                        active_images.clear()
                        spawn_cooldown = 0.0
                        glitch_timer = 0.0
                        was_touching = False
                        cursor_move_accum = 0.0
                        cursor_last_pos = (float(event.pos[0]), float(event.pos[1]))
                        if glitch_channel is not None:
                            glitch_channel.stop()
                        if rights_channel is not None:
                            rights_channel.stop()
                        if despair_channel is not None:
                            despair_channel.stop()
                    elif alive_button_rect.collidepoint(event.pos):
                        state = "alive_message"
                        alive_timer = 0.0
                        input_active = False
                        password_input_active = False
                        password_error_visible = False
                        active_images.clear()
                        cursor_move_accum = 0.0
                        if glitch_channel is not None:
                            glitch_channel.stop()
                        if rights_channel is not None:
                            rights_channel.stop()
                        if despair_channel is not None:
                            despair_channel.stop()
                        if rights_sound is not None:
                            if rights_channel is not None:
                                rights_channel.play(rights_sound)
                            else:
                                rights_sound.play()
                elif event.type == pygame.KEYDOWN and input_active:
                    if event.key == pygame.K_BACKSPACE:
                        name_value = name_value[:-1]
                    elif event.key == pygame.K_RETURN:
                        pass
                    elif event.unicode and event.unicode.isprintable():
                        if len(name_value) < MAX_NAME_LENGTH:
                            name_value += event.unicode
            elif state == "triangle":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        state = "menu"
                        alive_timer = 0.0
                        input_active = True
                        password_input_active = False
                        password_error_visible = False
                        active_words.clear()
                        active_images.clear()
                        spawn_cooldown = 0.0
                        glitch_timer = 0.0
                        was_touching = False
                        cursor_move_accum = 0.0
                        if glitch_channel is not None:
                            glitch_channel.stop()
                        if rights_channel is not None:
                            rights_channel.stop()
                        if despair_channel is not None:
                            despair_channel.stop()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for word in active_words:
                        if word.rect.collidepoint(event.pos):
                            if word.text == "follow":
                                state = "password"
                                password_value = ""
                                password_input_active = True
                                password_error_visible = False
                                active_words.clear()
                                active_images.clear()
                                spawn_cooldown = 0.0
                                glitch_timer = 0.0
                                was_touching = False
                                cursor_move_accum = 0.0
                                if glitch_channel is not None:
                                    glitch_channel.stop()
                                if rights_channel is not None:
                                    rights_channel.stop()
                                if despair_channel is not None:
                                    despair_channel.stop()
                                break
            elif state == "password":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if password_input_rect.collidepoint(event.pos):
                        password_input_active = True
                    else:
                        password_input_active = False
                    if back_button_rect.collidepoint(event.pos):
                        state = "menu"
                        input_active = True
                        password_input_active = False
                        password_error_visible = False
                        password_value = ""
                        hover_track_index = None
                        active_images.clear()
                        active_words.clear()
                        cursor_move_accum = 0.0
                    elif password_button_rect.collidepoint(event.pos):
                        if password_value in VALID_PASSWORDS:
                            state = "void"
                            password_input_active = False
                            password_error_visible = False
                            active_images.clear()
                            cursor_move_accum = 0.0
                            void_timer = 0.0
                            void_glitch_timer = 0.0
                            void_glitching = False
                            if glitch_channel is not None:
                                glitch_channel.stop()
                            if rights_channel is not None:
                                rights_channel.stop()
                            if despair_sound is not None:
                                if despair_channel is not None:
                                    despair_channel.play(despair_sound, loops=-1)
                                else:
                                    despair_sound.play(loops=-1)
                        else:
                            password_error_visible = True
                elif event.type == pygame.KEYDOWN and password_input_active:
                    if event.key == pygame.K_BACKSPACE:
                        password_value = password_value[:-1]
                        password_error_visible = False
                    elif event.key == pygame.K_RETURN:
                        if password_value in VALID_PASSWORDS:
                            state = "void"
                            password_input_active = False
                            password_error_visible = False
                            active_images.clear()
                            cursor_move_accum = 0.0
                            void_timer = 0.0
                            void_glitch_timer = 0.0
                            void_glitching = False
                            if glitch_channel is not None:
                                glitch_channel.stop()
                            if rights_channel is not None:
                                rights_channel.stop()
                            if despair_sound is not None:
                                if despair_channel is not None:
                                    despair_channel.play(despair_sound, loops=-1)
                                else:
                                    despair_sound.play(loops=-1)
                        else:
                            password_error_visible = True
                    elif event.unicode and event.unicode.isprintable():
                        if len(password_value) < 32:
                            password_value += event.unicode
                            password_error_visible = False
            elif state == "void_blank":
                if event.type == pygame.MOUSEMOTION:
                    hover_track_index = None
                    for idx, rect in enumerate(audio_track_rects):
                        if rect.collidepoint(event.pos):
                            hover_track_index = idx
                            break
                    scene_button_hover_index = None
                    for idx, rect in enumerate(scene_button_rects):
                        if rect.collidepoint(event.pos):
                            scene_button_hover_index = idx
                            break
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    handled_click = False
                    for idx, rect in enumerate(audio_track_rects):
                        if rect.collidepoint(event.pos):
                            start_track(idx, 0.0)
                            handled_click = True
                            break
                    if handled_click:
                        continue
                    if timeline_hitbox.width > 0 and timeline_hitbox.collidepoint(event.pos) and current_track_index is not None:
                        track = audio_tracks[current_track_index]
                        ratio = clamp((event.pos[0] - timeline_hitbox.left) / timeline_hitbox.width, 0.0, 1.0)
                        new_pos = ratio * track.length
                        start_track(current_track_index, new_pos)
                        continue
                    if play_button_hitbox.width > 0 and play_button_hitbox.collidepoint(event.pos):
                        if audio_tracks:
                            if current_track_index is None:
                                current_track_index = 0
                                music_elapsed = 0.0
                                music_start_offset = 0.0
                                start_track(current_track_index, 0.0)
                            elif music_state == "paused":
                                resume_current_track()
                            elif music_state == "stopped":
                                restart_pos = 0.0 if music_elapsed >= audio_tracks[current_track_index].length else music_elapsed
                                start_track(current_track_index, restart_pos)
                            else:
                                start_track(current_track_index, 0.0)
                        continue
                    if pause_button_hitbox.width > 0 and pause_button_hitbox.collidepoint(event.pos):
                        pause_current_track()
                        continue
                    for idx, rect in enumerate(scene_button_rects):
                        if rect.collidepoint(event.pos):
                            release_video_player()
                            pending_scene_video = scene_button_video_paths[idx]
                            active_scene_name = VIDEO_SCENE_DEFINITIONS[idx][0]
                            active_scene_surface = render_pixel_text(active_scene_name, ui_font, UI_TEXT_PIXEL_SCALE)
                            scene_transition_timer = VIDEO_TRANSITION_DURATION
                            state = "scene_transition"
                            video_status_surface = None
                            scene_button_hover_index = idx
                            hover_track_index = None
                            active_images.clear()
                            if pygame.mixer.get_init():
                                try:
                                    pygame.mixer.music.stop()
                                except pygame.error:
                                    pass
                            music_state = "stopped"
                            music_elapsed = 0.0
                            music_start_offset = 0.0
                            break
                    if state == "scene_transition":
                        continue
            elif state == "scene_transition":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    state = "void_blank"
                    scene_transition_timer = 0.0
                    pending_scene_video = None
                    active_scene_name = None
                    active_scene_surface = None
                    release_video_player()
                    video_status_surface = None
                    hover_track_index = None
                    scene_button_hover_index = None
            elif state == "video_player":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if video_back_button_rect.collidepoint(event.pos):
                        state = "void_blank"
                        release_video_player()
                        pending_scene_video = None
                        active_scene_name = None
                        active_scene_surface = None
                        video_status_surface = None
                        scene_transition_timer = 0.0
                        hover_track_index = None
                        scene_button_hover_index = None
                        continue
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    state = "void_blank"
                    release_video_player()
                    pending_scene_video = None
                    active_scene_name = None
                    active_scene_surface = None
                    video_status_surface = None
                    scene_transition_timer = 0.0
                    hover_track_index = None
                    scene_button_hover_index = None

        mouse_x, mouse_y = pygame.mouse.get_pos()
        total_time += dt
        canvas.fill(BACKGROUND)
        active_images = [img for img in active_images if total_time - img.spawn_time <= IMAGE_TTL]
        if state != "void_blank":
            hover_track_index = None
            scene_button_hover_index = None
            timeline_hitbox.update(0, 0, 0, 0)
            play_button_hitbox.update(0, 0, 0, 0)
            pause_button_hitbox.update(0, 0, 0, 0)

        if state == "scene_transition":
            scene_transition_timer = max(0.0, scene_transition_timer - dt)
            if scene_transition_timer <= 0.0:
                scene_transition_timer = 0.0
                if pending_scene_video:
                    player = VideoScenePlayer(pending_scene_video, VIDEO_WINDOW_SIZE)
                    if player.error:
                        message = f"{active_scene_name or 'scene'}: {player.error}"
                        video_status_surface = render_pixel_text(message, ui_font, UI_TEXT_PIXEL_SCALE)
                        player.close()
                        active_video_player = None
                    else:
                        active_video_player = player
                        active_video_player.reset()
                        video_status_surface = None
                else:
                    video_status_surface = render_pixel_text("no scene selected", ui_font, UI_TEXT_PIXEL_SCALE)
                    release_video_player()
                pending_scene_video = None
                state = "video_player"
        elif state == "video_player":
            if active_video_player is not None:
                active_video_player.update(dt)

        if state == "triangle":
            offset_x = (mouse_x - WIDTH / 2) / WIDTH
            offset_y = (mouse_y - HEIGHT / 2) / HEIGHT

            angle_y = offset_x * math.pi
            angle_x = offset_y * math.pi

            rotated_points = tuple(
                rotate_point(vertex, angle_x, angle_y)
                for vertex in TRIANGLE_VERTICES
            )

            projected_points = tuple(project_point(point) for point in rotated_points)

            if projected_points:
                mouse_point = (mouse_x, mouse_y)
                distances = [
                    point_to_segment_distance(mouse_point, start, projected_points[(index + 1) % len(projected_points)])
                    for index, start in enumerate(projected_points)
                ]
                min_distance = min(distances)
            else:
                min_distance = float("inf")

            touching = min_distance <= CURSOR_TOUCH_DISTANCE
            if touching and not was_touching:
                glitch_timer = GLITCH_DURATION
                if glitch_sounds and glitch_channel is not None:
                    glitch_channel.play(random.choice(glitch_sounds))
            was_touching = touching

            glitch_timer = max(0.0, glitch_timer - dt)

            spawn_cooldown = max(0.0, spawn_cooldown - dt)
            if min_distance <= WORD_TRIGGER_DISTANCE and spawn_cooldown <= 0.0:
                new_word = spawn_word(projected_points, word_font, (word.rect for word in active_words))
                if new_word is not None:
                    active_words.append(new_word)
                    spawn_cooldown = WORD_SPAWN_INTERVAL

            for word in active_words:
                word.ttl -= dt
            active_words = [word for word in active_words if word.ttl > 0.0]

            if glitch_timer > 0.0:
                render_points = tuple(
                    (
                        int(x + random.randint(-GLITCH_JITTER_PIXELS, GLITCH_JITTER_PIXELS)),
                        int(y + random.randint(-GLITCH_JITTER_PIXELS, GLITCH_JITTER_PIXELS)),
                    )
                    for x, y in projected_points
                )
            else:
                render_points = projected_points

            for word in active_words:
                canvas.blit(word.surface, word.rect)

            draw_pixelated_triangle(canvas, render_points)

            if glitch_timer > 0.0:
                draw_glitch_overlay(canvas)
        elif state == "menu":
            canvas.blit(question_surface, question_rect)

            if input_active:
                focus_rect = input_rect.inflate(-UI_OUTLINE_THICKNESS * 2, -UI_OUTLINE_THICKNESS * 2)
                if focus_rect.width > 0 and focus_rect.height > 0:
                    draw_pixel_rect_outline(canvas, focus_rect, thickness=UI_OUTLINE_THICKNESS)
            canvas.blit(domain_surface, domain_rect)
            caret_visible = (pygame.time.get_ticks() // 400) % 2 == 0
            display_value = name_value or "_"
            if input_active and caret_visible:
                display_value = f"{name_value}_" if name_value else "_"
            text_surface = pixelate_text_surface(
                input_font.render(display_value, False, LINE_COLOR),
                scale=INPUT_TEXT_PIXEL_SCALE,
            )
            text_rect = text_surface.get_rect(
                bottomleft=(input_rect.left + BUTTON_PADDING, input_rect.bottom - BUTTON_PADDING)
            )
            if text_rect.right > input_rect.right - BUTTON_PADDING:
                text_rect.bottomright = (input_rect.right - BUTTON_PADDING, input_rect.bottom - BUTTON_PADDING)
            canvas.blit(text_surface, text_rect)

            for button_rect, label_rect, label_surface in (
                (dead_button_rect, dead_label_rect, dead_label_surface),
                (alive_button_rect, alive_label_rect, alive_label_surface),
            ):
                draw_pixel_rect_outline(canvas, button_rect, thickness=UI_OUTLINE_THICKNESS)
                if button_rect.collidepoint((mouse_x, mouse_y)):
                    hover_rect = button_rect.inflate(-UI_OUTLINE_THICKNESS * 6, -UI_OUTLINE_THICKNESS * 6)
                    if hover_rect.width > 0 and hover_rect.height > 0:
                        for _ in range(12):
                            hx = random.randint(hover_rect.left, max(hover_rect.left, hover_rect.right - UI_OUTLINE_THICKNESS))
                            hy = random.randint(hover_rect.top, max(hover_rect.top, hover_rect.bottom - UI_OUTLINE_THICKNESS))
                            canvas.fill(LINE_COLOR, (hx, hy, UI_OUTLINE_THICKNESS, UI_OUTLINE_THICKNESS))
                canvas.blit(label_surface, label_rect)
        elif state == "password":
            canvas.blit(password_label_surface, password_label_rect)
            draw_pixel_rect_outline(canvas, password_input_rect, thickness=UI_OUTLINE_THICKNESS)
            if password_input_active:
                inner_rect = password_input_rect.inflate(-UI_OUTLINE_THICKNESS * 2, -UI_OUTLINE_THICKNESS * 2)
                if inner_rect.width > 0 and inner_rect.height > 0:
                    draw_pixel_rect_outline(canvas, inner_rect, thickness=UI_OUTLINE_THICKNESS)
            caret_visible = (pygame.time.get_ticks() // 400) % 2 == 0
            display_password = password_value or "_"
            if password_input_active and caret_visible:
                display_password = f"{password_value}_" if password_value else "_"
            password_text_surface = pixelate_text_surface(
                input_font.render(display_password, False, LINE_COLOR),
                scale=INPUT_TEXT_PIXEL_SCALE,
            )
            password_text_rect = password_text_surface.get_rect(
                midleft=(password_input_rect.left + BUTTON_PADDING, password_input_rect.centery)
            )
            if password_text_rect.right > password_input_rect.right - BUTTON_PADDING:
                password_text_rect.midright = (password_input_rect.right - BUTTON_PADDING, password_input_rect.centery)
            canvas.blit(password_text_surface, password_text_rect)

            draw_pixel_rect_outline(canvas, password_button_rect, thickness=UI_OUTLINE_THICKNESS)
            if password_button_rect.collidepoint((mouse_x, mouse_y)):
                hover_rect = password_button_rect.inflate(-UI_OUTLINE_THICKNESS * 4, -UI_OUTLINE_THICKNESS * 4)
                if hover_rect.width > 0 and hover_rect.height > 0:
                    for _ in range(10):
                        hx = random.randint(hover_rect.left, max(hover_rect.left, hover_rect.right - UI_OUTLINE_THICKNESS))
                        hy = random.randint(hover_rect.top, max(hover_rect.top, hover_rect.bottom - UI_OUTLINE_THICKNESS))
                        canvas.fill(LINE_COLOR, (hx, hy, UI_OUTLINE_THICKNESS, UI_OUTLINE_THICKNESS))
            canvas.blit(password_button_surface, password_button_label_rect)
            draw_pixel_rect_outline(canvas, back_button_rect, thickness=UI_OUTLINE_THICKNESS)
            if back_button_rect.collidepoint((mouse_x, mouse_y)):
                hover_rect = back_button_rect.inflate(-UI_OUTLINE_THICKNESS * 3, -UI_OUTLINE_THICKNESS * 3)
                if hover_rect.width > 0 and hover_rect.height > 0:
                    for _ in range(6):
                        hx = random.randint(hover_rect.left, max(hover_rect.left, hover_rect.right - UI_OUTLINE_THICKNESS))
                        hy = random.randint(hover_rect.top, max(hover_rect.top, hover_rect.bottom - UI_OUTLINE_THICKNESS))
                        canvas.fill(LINE_COLOR, (hx, hy, UI_OUTLINE_THICKNESS, UI_OUTLINE_THICKNESS))
            canvas.blit(back_button_surface, back_button_label_rect)
            if password_error_visible:
                canvas.blit(password_error_surface, password_error_rect)
        elif state == "alive_message":
            alive_timer += dt
            progress = min(alive_timer / ALIVE_MESSAGE_DURATION, 1.0)
            jitter = int(2 + progress * 14)
            jitter_x = random.randint(-jitter, jitter)
            jitter_y = random.randint(-jitter, jitter)
            message_rect = alive_message_surface.get_rect(center=(WIDTH // 2 + jitter_x, HEIGHT // 2 + jitter_y))
            canvas.blit(alive_message_surface, message_rect)
            band_count = max(1, int(progress * 12))
            for _ in range(band_count):
                max_width = max(PIXEL_SIZE * 2, min(message_rect.width, WIDTH))
                band_width = random.randint(PIXEL_SIZE * 2, max_width)
                band_width = min(band_width, message_rect.width)
                left_bound = max(0, message_rect.left)
                right_bound = min(WIDTH - band_width, message_rect.right - band_width)
                if right_bound < left_bound:
                    band_x = left_bound
                else:
                    band_x = random.randint(left_bound, right_bound)
                top_bound = max(0, message_rect.top)
                bottom_bound = min(HEIGHT - PIXEL_SIZE, message_rect.bottom)
                if bottom_bound < top_bound:
                    band_y = top_bound
                else:
                    band_y = random.randint(top_bound, bottom_bound)
                canvas.fill(LINE_COLOR, (band_x, band_y, band_width, PIXEL_SIZE))
            sparks = max(1, int(GLITCH_SPARKS * (0.3 + progress * 5)))
            draw_glitch_overlay(canvas, sparks=sparks)

            if alive_timer >= ALIVE_MESSAGE_DURATION:
                if rights_channel is not None:
                    rights_channel.stop()
                if despair_channel is not None:
                    despair_channel.stop()
                state = "menu"
                alive_timer = 0.0
                input_active = True
                password_error_visible = False
                active_images.clear()
                cursor_move_accum = 0.0
        elif state == "scene_transition":
            draw_glitch_overlay(canvas, sparks=int(GLITCH_SPARKS * 4))
            if active_scene_surface is not None:
                title_rect = active_scene_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))
                canvas.blit(active_scene_surface, title_rect)
        elif state == "video_player":
            draw_pixel_rect_outline(canvas, video_window_rect.inflate(16, 16), thickness=VIDEO_OUTLINE_THICKNESS)
            canvas.fill((0, 0, 0), video_window_rect)
            if active_video_player is not None:
                frame = active_video_player.current_frame()
                if frame is not None:
                    frame_rect = frame.get_rect(center=video_window_rect.center)
                    canvas.blit(frame, frame_rect)
                elif active_scene_surface is not None:
                    fallback_rect = active_scene_surface.get_rect(center=video_window_rect.center)
                    canvas.blit(active_scene_surface, fallback_rect)
            elif video_status_surface is not None:
                status_rect = video_status_surface.get_rect(center=video_window_rect.center)
                canvas.blit(video_status_surface, status_rect)
            elif active_scene_surface is not None:
                fallback_rect = active_scene_surface.get_rect(center=video_window_rect.center)
                canvas.blit(active_scene_surface, fallback_rect)

            if active_scene_surface is not None:
                title_rect = active_scene_surface.get_rect(midbottom=(video_window_rect.centerx, video_window_rect.top - 16))
                canvas.blit(active_scene_surface, title_rect)

            draw_pixel_rect_outline(canvas, video_back_button_rect, thickness=UI_OUTLINE_THICKNESS)
            if video_back_button_rect.collidepoint((mouse_x, mouse_y)):
                hover_rect = video_back_button_rect.inflate(-UI_OUTLINE_THICKNESS * 3, -UI_OUTLINE_THICKNESS * 3)
                if hover_rect.width > 0 and hover_rect.height > 0:
                    for _ in range(6):
                        hx = random.randint(hover_rect.left, max(hover_rect.left, hover_rect.right - UI_OUTLINE_THICKNESS))
                        hy = random.randint(hover_rect.top, max(hover_rect.top, hover_rect.bottom - UI_OUTLINE_THICKNESS))
                        canvas.fill(LINE_COLOR, (hx, hy, UI_OUTLINE_THICKNESS, UI_OUTLINE_THICKNESS))
            canvas.blit(video_back_button_surface, video_back_button_label_rect)
        elif state == "void":
            void_timer += dt
            display_phase_end = VOID_DISPLAY_DURATION
            glitch_phase_end = VOID_DISPLAY_DURATION + VOID_GLITCH_DURATION
            spawn_phase_end = glitch_phase_end + IMAGE_SPAWN_WINDOW

            if void_timer < display_phase_end:
                canvas.blit(void_surface, void_rect)
            elif void_timer < glitch_phase_end:
                if not void_glitching:
                    void_glitching = True
                    void_glitch_timer = 0.0
                void_glitch_timer += dt
                jitter = random.randint(-10, 10)
                jitter_x = random.randint(-8, 8)
                glitch_rect = void_surface.get_rect(center=(WIDTH // 2 + jitter_x, HEIGHT // 2 + jitter))
                canvas.blit(void_surface, glitch_rect)
                draw_glitch_overlay(canvas, sparks=int(GLITCH_SPARKS * 3))
            else:
                if void_glitching:
                    void_glitching = False
                if IMAGE_SPAWN_WINDOW > 0 and void_timer < spawn_phase_end and image_assets:
                    current_pos = (float(mouse_x), float(mouse_y))
                    distance = math.hypot(current_pos[0] - cursor_last_pos[0], current_pos[1] - cursor_last_pos[1])
                    cursor_move_accum += distance
                    cursor_last_pos = current_pos
                    while cursor_move_accum >= IMAGE_SPAWN_DISTANCE:
                        spawn_cursor_image(current_pos, total_time)
                        cursor_move_accum -= IMAGE_SPAWN_DISTANCE
                        if not image_assets:
                            break
                if void_timer >= spawn_phase_end:
                    active_images.clear()
                    if despair_channel is not None:
                        despair_channel.stop()
                    if pygame.mixer.get_init():
                        pygame.mixer.music.stop()
                    music_state = "stopped"
                    music_elapsed = 0.0
                    music_start_offset = 0.0
                    state = "void_blank"

            for image in active_images:
                canvas.blit(image.surface, image.rect)
        elif state == "void_blank":
            for image in active_images:
                canvas.blit(image.surface, image.rect)

            if audio_tracks:
                if hover_track_index is None:
                    for idx, rect in enumerate(audio_track_rects):
                        if rect.collidepoint((mouse_x, mouse_y)):
                            hover_track_index = idx
                            break

                for idx, rect in enumerate(audio_track_rects):
                    track = audio_tracks[idx]
                    highlight_rect = rect.inflate(6, 6)
                    if idx == current_track_index:
                        draw_pixel_rect_outline(canvas, highlight_rect, thickness=UI_OUTLINE_THICKNESS)
                    dest = rect.copy()
                    if hover_track_index == idx:
                        dest = dest.move(random.randint(-1, 1), random.randint(-1, 1))
                        canvas.blit(track.surface, dest)
                        for _ in range(3):
                            glitch_y = clamp(dest.top + random.randint(0, max(dest.height - 1, 1)), dest.top, dest.bottom - 1)
                            canvas.fill(LINE_COLOR, (dest.left, int(glitch_y), track.surface.get_width(), 1))
                    else:
                        canvas.blit(track.surface, dest)

                min_left = AUDIO_LIST_LEFT + AUDIO_LIST_WIDTH + 24
                available_width = WIDTH - AUDIO_WAVEFORM_RIGHT_MARGIN - min_left
                waveform_width = max(
                    AUDIO_BAR_WIDTH,
                    min(AUDIO_WAVEFORM_MAX_WIDTH, max(AUDIO_BAR_WIDTH, available_width)),
                )
                waveform_left = WIDTH - AUDIO_WAVEFORM_RIGHT_MARGIN - waveform_width
                waveform_rect = pygame.Rect(waveform_left, AUDIO_WAVEFORM_TOP, waveform_width, AUDIO_WAVEFORM_HEIGHT)
                draw_pixel_rect_outline(canvas, waveform_rect, thickness=UI_OUTLINE_THICKNESS)

                bar_width = AUDIO_BAR_WIDTH
                spacing = AUDIO_BAR_GAP
                bars = max(1, (waveform_rect.width + spacing) // (bar_width + spacing))
                for i in range(bars):
                    bar_x = waveform_rect.left + i * (bar_width + spacing)
                    if music_state == "playing":
                        seed_value = (int(total_time * 40) << 16) | i  # combine time slice and bar index into an int seed
                        rng = random.Random(seed_value)
                        bar_height = rng.randint(AUDIO_WAVEFORM_MIN_HEIGHT, min(AUDIO_WAVEFORM_MAX_HEIGHT, waveform_rect.height))
                    elif music_state == "paused":
                        rng = random.Random(i * 7919)
                        bar_height = rng.randint(
                            AUDIO_WAVEFORM_MIN_HEIGHT,
                            min(AUDIO_WAVEFORM_MAX_HEIGHT // 2, max(1, waveform_rect.height // 2)),
                        )
                    else:
                        bar_height = max(AUDIO_WAVEFORM_MIN_HEIGHT // 2, 1)
                    bar_y = waveform_rect.bottom - bar_height
                    canvas.fill(LINE_COLOR, (bar_x, bar_y, bar_width, bar_height))
                    if music_state == "playing":
                        if rng.random() < 0.08:
                            glitch_height = rng.randint(1, min(4, bar_height))
                            canvas.fill(LINE_COLOR, (bar_x, bar_y - glitch_height, bar_width, glitch_height))

                timeline_rect = pygame.Rect(
                    waveform_rect.left,
                    waveform_rect.bottom + AUDIO_TIMELINE_MARGIN,
                    waveform_rect.width,
                    AUDIO_TIMELINE_HEIGHT,
                )
                timeline_hitbox = timeline_rect
                draw_pixel_rect_outline(canvas, timeline_rect.inflate(0, 4), thickness=UI_OUTLINE_THICKNESS)
                canvas.fill((0, 0, 0), timeline_rect)

                progress_ratio = 0.0
                if current_track_index is not None and audio_tracks[current_track_index].length > 0:
                    progress_ratio = clamp(music_elapsed / audio_tracks[current_track_index].length, 0.0, 1.0)
                progress_width = int(timeline_rect.width * progress_ratio)
                if progress_width > 0:
                    canvas.fill(LINE_COLOR, (timeline_rect.left, timeline_rect.top, progress_width, timeline_rect.height))
                handle_x = timeline_rect.left + progress_width
                canvas.fill(LINE_COLOR, (handle_x - 1, timeline_rect.top - 3, 3, timeline_rect.height + 6))

                controls_y = timeline_rect.bottom + AUDIO_CONTROL_SPACING
                play_button_hitbox = play_button_surface.get_rect()
                pause_button_hitbox = pause_button_surface.get_rect()
                total_controls_width = play_button_hitbox.width + AUDIO_CONTROL_SPACING + pause_button_hitbox.width
                controls_start_x = int(waveform_rect.centerx - total_controls_width / 2)
                play_button_hitbox.topleft = (controls_start_x, controls_y)
                pause_button_hitbox.topleft = (play_button_hitbox.right + AUDIO_CONTROL_SPACING, controls_y)
                draw_pixel_rect_outline(canvas, play_button_hitbox.inflate(8, 8), thickness=UI_OUTLINE_THICKNESS)
                draw_pixel_rect_outline(canvas, pause_button_hitbox.inflate(8, 8), thickness=UI_OUTLINE_THICKNESS)
                canvas.blit(play_button_surface, play_button_hitbox)
                canvas.blit(pause_button_surface, pause_button_hitbox)

                if current_track_index is not None:
                    track = audio_tracks[current_track_index]
                    name_surface = track.surface
                    name_rect = name_surface.get_rect(midbottom=(waveform_rect.centerx, waveform_rect.top - 14))
                    canvas.blit(name_surface, name_rect)
                    time_text = f"{music_elapsed:05.1f} / {track.length:05.1f}"
                    time_surface = render_pixel_text(time_text, ui_font, UI_TEXT_PIXEL_SCALE)
                    time_rect = time_surface.get_rect(midtop=(timeline_rect.centerx, pause_button_hitbox.bottom + AUDIO_CONTROL_SPACING // 2))
                    canvas.blit(time_surface, time_rect)
            else:
                no_tracks_surface = render_pixel_text("no tracks found", ui_font, UI_TEXT_PIXEL_SCALE)
                canvas.blit(no_tracks_surface, no_tracks_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

            for idx, rect in enumerate(scene_button_rects):
                draw_pixel_rect_outline(canvas, rect, thickness=UI_OUTLINE_THICKNESS)
                if scene_button_hover_index == idx:
                    hover_rect = rect.inflate(-UI_OUTLINE_THICKNESS * 4, -UI_OUTLINE_THICKNESS * 4)
                    if hover_rect.width > 0 and hover_rect.height > 0:
                        for _ in range(8):
                            hx = random.randint(hover_rect.left, max(hover_rect.left, hover_rect.right - UI_OUTLINE_THICKNESS))
                            hy = random.randint(hover_rect.top, max(hover_rect.top, hover_rect.bottom - UI_OUTLINE_THICKNESS))
                            canvas.fill(LINE_COLOR, (hx, hy, UI_OUTLINE_THICKNESS, UI_OUTLINE_THICKNESS))
                label_rect = scene_button_label_rects[idx]
                label_rect.center = rect.center
                canvas.blit(scene_button_surfaces[idx], label_rect)

        if current_track_index is not None and audio_tracks:
            track = audio_tracks[current_track_index]
            if music_state == "playing":
                music_elapsed = music_start_offset + (total_time - music_start_time)
                busy = False
                if pygame.mixer.get_init():
                    try:
                        busy = pygame.mixer.music.get_busy()
                    except pygame.error:
                        busy = False
                if music_elapsed >= track.length - 0.05 or not busy:
                    music_elapsed = track.length
                    music_state = "stopped"
                    if pygame.mixer.get_init():
                        try:
                            pygame.mixer.music.stop()
                        except pygame.error:
                            pass
            elif music_state == "paused":
                music_elapsed = min(music_elapsed, track.length)
            else:
                music_elapsed = min(music_elapsed, track.length)

        if state == "menu":
            canvas.blit(timestamp_surface, timestamp_rect)

        apply_crt_effect(canvas, screen, crt_scanlines, crt_vignette, crt_noise_surface, total_time)
        pygame.display.flip()

    release_video_player()
    pygame.quit()


if __name__ == "__main__":
    main()
