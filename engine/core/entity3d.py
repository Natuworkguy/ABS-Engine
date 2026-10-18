# Copyright (C) Natuworkguy
# See the LICENSE file for GPLv3

"""
3D entity that renders a rotating, shaded mesh inside its rect.
"""

import math
import pygame

from typing import Optional

from . import Entity
from .. import logger
from .utils import clamp
from .types import RGBType, Vertex, Face


def load_obj(path: str) -> tuple[list[Vertex], list[Face]]:
    """
    Read the vertices and faces of a Wavefront .obj model.

    Only ``v`` (vertex) and ``f`` (face) lines are read. Texture coordinates,
    normals, materials and groups are ignored.

    Args:
        path (str): Path to the .obj file.

    Returns:
        tuple[list[Vertex], list[Face]]: The model's vertices and faces.
    """

    vertices: list[Vertex] = []
    faces: list[Face] = []

    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            parts: list[str] = line.split()

            if not parts:
                continue

            if parts[0] == "v":
                vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))

            elif parts[0] == "f":
                indices: list[int] = []

                for token in parts[1:]:
                    index: int = int(token.split("/")[0])

                    indices.append(index - 1 if index > 0 else len(vertices) + index)

                if len(indices) >= 3:
                    faces.append(tuple(indices))

    faces = [face for face in faces if all(0 <= i < len(vertices) for i in face)]

    return vertices, faces


def normalize_vertices(vertices: list[Vertex]) -> list[Vertex]:
    """
    Center vertices on the origin and scale them to fit inside a sphere of
    radius 1.

    A mesh that fits inside that sphere stays inside it at any rotation,
    which is what keeps an :class:`Entity3D` inside its rect.

    Args:
        vertices (list[Vertex]): Vertices to normalize.

    Returns:
        list[Vertex]: The normalized vertices.
    """

    if not vertices:
        return []

    xs, ys, zs = zip(*vertices)

    mid_x: float = (min(xs) + max(xs)) / 2
    mid_y: float = (min(ys) + max(ys)) / 2
    mid_z: float = (min(zs) + max(zs)) / 2

    centered: list[Vertex] = [(x - mid_x, y - mid_y, z - mid_z) for x, y, z in vertices]

    radius: float = max(math.sqrt(x * x + y * y + z * z) for x, y, z in centered)

    if radius == 0:
        return centered

    return [(x / radius, y / radius, z / radius) for x, y, z in centered]


def _signed_area(points: list[tuple[float, float]]) -> float:
    """
    Get the signed area of a 2D polygon using the shoelace formula.

    Args:
        points (list[tuple[float, float]]): The polygon's corners in order.

    Returns:
        float: The area, negative when the corners appear counter-clockwise on
            screen and positive when they appear clockwise.
    """

    area: float = 0.0

    for i, (x1, y1) in enumerate(points):
        x2, y2 = points[(i + 1) % len(points)]
        area += x1 * y2 - x2 * y1

    return area / 2


class Entity3D(Entity):
    """
    An entity that renders a 3D mesh instead of a rectangle or image.
    """

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        width: float = 50.0,
        height: float = 50.0,
        color: RGBType = (255, 255, 255),
        scriptfile: Optional[str] = None,
        model: Optional[str] = None,
        rotation_x: float = 0.0,
        rotation_y: float = 0.0,
        rotation_z: float = 0.0,
        distance: float = 3.0,
        ambient_light: float = 0.3,
        light_direction: Vertex = (-0.4, 0.6, 0.7),
    ) -> None:
        """
        Initialize a 3D entity.

        3D entities behave like any other entity, but they draw a shaded 3D
        mesh scaled to fit inside their rect. The mesh never leaves the rect,
        whatever its rotation, so collisions keep using the rect.

        Args:
            x (float): X position. Defaults to 0.
            y (float): Y position. Defaults to 0.
            width (float): Width of the area the mesh is drawn in. Defaults to 50.
            height (float): Height of the area the mesh is drawn in. Defaults to 50.
            color (RGBType): RGB color of the mesh before shading. Defaults to (255, 255, 255).
            scriptfile (Optional[str]): Path to optional script file. Defaults to None.
            model (Optional[str]): Path to an optional .obj model. Defaults to None (a cube).
            rotation_x (float): Rotation around the X axis in degrees. Defaults to 0.
            rotation_y (float): Rotation around the Y axis in degrees. Defaults to 0.
            rotation_z (float): Rotation around the Z axis in degrees. Defaults to 0.
            distance (float): How far the camera is from the mesh, measured in mesh
                radii. Must be greater than 1. Smaller values exaggerate perspective,
                larger values flatten it. Defaults to 3.
            ambient_light (float): How much of ``color`` a face keeps when it faces
                away from the light, from 0 (black) to 1 (no shading). Defaults to 0.3.
            light_direction (Vertex): The (x, y, z) direction light arrives from. +x is
                right, +y is up and +z is towards the viewer. Any length other than 0
                works. Defaults to (-0.4, 0.6, 0.7), up, left and in front.
        """

        super().__init__(x, y, width, height, color, scriptfile=scriptfile)

        self.rotation_x: float = rotation_x
        self.rotation_y: float = rotation_y
        self.rotation_z: float = rotation_z

        self.distance = distance

        self.ambient_light: float = clamp(ambient_light, 0, 1)

        self.light_direction: Vertex = light_direction

        self.vertices: list[Vertex] = []
        self.faces: list[Face] = []
        self.load_model(model)

    @property
    def distance(self) -> float:
        """
        How far the camera is from the mesh, measured in mesh radii.

        Returns:
            float: The camera distance.
        """

        return self._distance

    @distance.setter
    def distance(self, value: float) -> None:
        """
        Set the camera distance.

        Args:
            value (float): The new camera distance.

        Raises:
            ValueError: If the distance is 1 or less.
        """

        if value <= 1:
            raise ValueError("Entity3D distance must be greater than 1")

        self._distance: float = value

    def load_model(self, model: Optional[str]) -> None:
        """
        Replace the entity's mesh with a model, or with a cube if ``model`` is
        None or cannot be loaded.

        Args:
            model (Optional[str]): Path to a .obj model, or None for a cube.
        """

        vertices: list[Vertex] = [
            (-1.0, -1.0, -1.0),
            (1.0, -1.0, -1.0),
            (1.0, 1.0, -1.0),
            (-1.0, 1.0, -1.0),
            (-1.0, -1.0, 1.0),
            (1.0, -1.0, 1.0),
            (1.0, 1.0, 1.0),
            (-1.0, 1.0, 1.0),
        ]
        faces: list[Face] = [
            (4, 5, 6, 7),
            (1, 0, 3, 2),
            (5, 1, 2, 6),
            (0, 4, 7, 3),
            (7, 6, 2, 3),
            (0, 1, 5, 4),
        ]

        if model is not None:
            try:
                loaded_vertices, loaded_faces = load_obj(model)

                if loaded_faces:
                    vertices, faces = loaded_vertices, loaded_faces
                else:
                    logger.warning(f"Model '{model}' has no faces, using a cube instead")
            except (OSError, ValueError, IndexError) as e:
                logger.warning(f"Failed to load model '{model}': {str(e)}")

        self.vertices = normalize_vertices(vertices)
        self.faces = list(faces)

    def _rotated_vertices(self) -> list[Vertex]:
        """
        Get the mesh's vertices after applying its X, Y and Z rotations.

        Returns:
            list[Vertex]: The rotated vertices, in the same order as ``vertices``.
        """

        angle_x: float = math.radians(self.rotation_x)
        angle_y: float = math.radians(self.rotation_y)
        angle_z: float = math.radians(self.rotation_z)

        sin_x, cos_x = math.sin(angle_x), math.cos(angle_x)
        sin_y, cos_y = math.sin(angle_y), math.cos(angle_y)
        sin_z, cos_z = math.sin(angle_z), math.cos(angle_z)

        rotated: list[Vertex] = []

        for x, y, z in self.vertices:
            y, z = y * cos_x - z * sin_x, y * sin_x + z * cos_x

            x, z = x * cos_y + z * sin_y, z * cos_y - x * sin_y

            x, y = x * cos_z - y * sin_z, x * sin_z + y * cos_z

            rotated.append((x, y, z))

        return rotated

    def _shade(self, a: Vertex, b: Vertex, c: Vertex, light: Vertex) -> tuple[int, int, int]:
        """
        Get the color of a face, darkened by how much it faces away from the
        light.

        Args:
            a (Vertex): The face's first corner.
            b (Vertex): The face's second corner.
            c (Vertex): The face's third corner.
            light (Vertex): ``light_direction`` scaled to length 1, or (0, 0, 0)
                for ambient light only.

        Returns:
            tuple[int, int, int]: The shaded RGB color.
        """

        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]

        nx: float = uy * vz - uz * vy
        ny: float = uz * vx - ux * vz
        nz: float = ux * vy - uy * vx

        length: float = math.sqrt(nx * nx + ny * ny + nz * nz)

        brightness: float = self.ambient_light

        if length > 0:
            facing: float = (nx * light[0] + ny * light[1] + nz * light[2]) / length

            brightness += (1 - self.ambient_light) * max(0.0, facing)

        return (
            int(self.color[0] * brightness),
            int(self.color[1] * brightness),
            int(self.color[2] * brightness),
        )

    def draw(self, surface: pygame.Surface) -> None:
        """
        Draw the mesh, fitted to the entity's rect, onto the given surface.

        Args:
            surface (pygame.Surface): The surface to draw the mesh on.
        """

        if not self.visible:
            return

        rotated: list[Vertex] = self._rotated_vertices()

        light_x, light_y, light_z = self.light_direction
        light_length: float = math.sqrt(light_x**2 + light_y**2 + light_z**2)
        light: Vertex = (0.0, 0.0, 0.0)

        if light_length > 0:
            light = (light_x / light_length, light_y / light_length, light_z / light_length)

        fit: float = math.sqrt(self.distance**2 - 1)

        half_width: float = self.rect.width / 2
        half_height: float = self.rect.height / 2
        center_x, center_y = self.rect.center

        projected: list[tuple[float, float]] = []

        for x, y, z in rotated:
            scale: float = fit / (self.distance - z)

            projected.append(
                (center_x + x * scale * half_width, center_y - y * scale * half_height)
            )

        polygons: list[tuple[float, tuple[int, int, int], list[tuple[float, float]]]] = []

        for face in self.faces:
            points: list[tuple[float, float]] = [projected[i] for i in face]

            if _signed_area(points) >= 0:
                continue

            depth: float = sum(rotated[i][2] for i in face) / len(face)

            color: tuple[int, int, int] = self._shade(
                rotated[face[0]], rotated[face[1]], rotated[face[2]], light
            )

            polygons.append((depth, color, points))

        polygons.sort(key=lambda polygon: polygon[0])

        for _, color, points in polygons:
            pygame.draw.polygon(surface, color, points)
