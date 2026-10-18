# 3D Entities

`Entity3D` is an [`Entity`](scripting.md#entity-properties) that renders a
shaded 3D mesh instead of a solid rectangle or image. The mesh is drawn
inside the entity's rect and can be rotated on all three axes.

`Entity3D` is available from `engine.core.entity3d`:

```python
from engine.core import Game
from engine.core.entity3d import Entity3D


game = Game(GP_BASE_PATH=".")

cube = Entity3D(x=100, y=100, width=200, height=200, color=(255, 120, 60))
game.add_to_current_scene(cube)

game.run()
```

## Constructor Arguments

| Argument | Description | Type | Default |
| --- | --- | --- | --- |
| `x` | X position in pixels | `float` | `0` |
| `y` | Y position in pixels | `float` | `0` |
| `width` | Width of the area the mesh is drawn in | `float` | `50` |
| `height` | Height of the area the mesh is drawn in | `float` | `50` |
| `color` | RGB color of the mesh before shading | `tuple[int, int, int]` | `(255, 255, 255)` |
| `scriptfile` | Path to the attached [script](scripting.md) | `Optional[str]` | `None` |
| `model` | Path to a Wavefront `.obj` model, or `None` for a cube | `Optional[str]` | `None` |
| `rotation_x` | Rotation around the X axis in degrees | `float` | `0` |
| `rotation_y` | Rotation around the Y axis in degrees | `float` | `0` |
| `rotation_z` | Rotation around the Z axis in degrees | `float` | `0` |
| `distance` | Camera distance in mesh radii. Must be greater than `1` | `float` | `3` |
| `ambient_light` | How much of `color` a face keeps when facing away from the light, from `0` (black) to `1` (no shading) | `float` | `0.3` |
| `light_direction` | The `(x, y, z)` direction light arrives from. Any length works. `(0, 0, 0)` turns the light off, leaving ambient light only | `tuple[float, float, float]` | `(-0.4, 0.6, 0.7)` |

## Rotating From a Script

Change the rotation properties in a script's `update()` to animate the mesh.
Multiply by `dt` so the speed doesn't depend on the frame rate:

```python
def update(entity, dt):
    entity.rotation_y += 90 * dt  # A quarter turn per second
```

Lighting can be changed the same way, for example to light the mesh from the
right with darker shadows:

```python
def init(entity):
    entity.light_direction = (1, 0, 0.5)
    entity.ambient_light = 0.1
```

## Models

Pass `model` to load a Wavefront `.obj` file. Only vertex (`v`) and face (`f`)
lines are used. Textures, normals and materials are ignored, and the whole
mesh is drawn in `color`.

Faces must list their corners counter-clockwise when seen from outside the
model, which is what most 3D tools export. Faces wound the other way are
treated as facing away from the camera and are not drawn.

If the model is missing, can't be read, or has no faces, a warning is logged
and the entity draws a cube instead. Call `load_model(path)` to swap the mesh
while the game is running.

## How It Works

When a model is loaded, it is centered and scaled to fit inside a sphere of
radius 1. Every frame, `draw()`:

1. Rotates every vertex around the X, Y, then Z axis.
2. Projects each vertex onto the screen with perspective, scaled so that the
   sphere exactly fits inside the entity's rect.
3. Skips faces pointing away from the camera (back-face culling).
4. Shades each face by how directly it faces `light_direction`, keeping at
   least `ambient_light` of its color.
5. Draws the faces from farthest to closest (the painter's algorithm).

Because the mesh fits the sphere, it never leaves the rect at any rotation,
so `rect` still works for [collisions](scripting.md#entity-properties).
A mesh that doesn't fill its sphere (a flat or long model, for example) will
look smaller than its rect.

Everything happens on the CPU with `pygame.draw.polygon()`, so cost grows
with the number of vertices and faces. Simple meshes with up to a few hundred
faces are fine. The painter's algorithm can draw overlapping faces in the
wrong order for some concave meshes.

## Properties

In addition to the standard [`Entity` properties](scripting.md#entity-properties),
`Entity3D` adds:

| Property | Description | Type |
| --- | --- | --- |
| `rotation_x` | Rotation around the X axis in degrees | `float` |
| `rotation_y` | Rotation around the Y axis in degrees | `float` |
| `rotation_z` | Rotation around the Z axis in degrees | `float` |
| `distance` | Camera distance in mesh radii. Setting it to `1` or less raises `ValueError` | `float` |
| `ambient_light` | Fraction of `color` kept by faces turned away from the light | `float` |
| `light_direction` | Direction light arrives from. +x is right, +y is up, +z is towards the viewer | `tuple[float, float, float]` |
| `vertices` | The normalized mesh vertices, as `(x, y, z)` tuples | `list[tuple[float, float, float]]` |
| `faces` | The mesh faces, as tuples of indices into `vertices` | `list[tuple[int, ...]]` |
| `load_model` | Replace the mesh with a `.obj` model, or a cube for `None` | `Callable[[Optional[str]], None]` |
