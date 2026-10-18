# Copyright (C) Natuworkguy
# See the LICENSE file for GPLv3

"""
Shared type aliases for ABS Engine.
"""

import pygame

from typing import Union, Protocol

from .image import EntityImage
from .animation import EntityAnim

RGBType = Union[
    tuple[int, int, int], pygame.Color  # Add pygame.Color for type checkers
]
EntityMediaType = Union[EntityImage, EntityAnim]
Vertex = tuple[float, float, float]
Face = tuple[int, ...]


class EntityScript(Protocol):
    """Protocol for entity script objects."""

    def init(self) -> None: ...  # noqa: E704

    def update(self, dt: float) -> None: ...  # noqa: E704

    def event(self, event: pygame.event.Event) -> None: ...  # noqa: E704


EntityScriptType = type[EntityScript]
