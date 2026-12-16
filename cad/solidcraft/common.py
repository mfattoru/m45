"""Shared SolidCraft CAD builder, OpenSCAD transform math, and M45 primitives."""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SOLIDCRAFT_CLI = os.environ.get(
    "SOLIDCRAFT_CLI",
    "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli",
)

EPS = 1e-9

PALETTE: dict[str, dict[str, Any]] = {
    "extrusion_silver": {"color": "#c8cdd2", "pbr": {"metallic": 0.85, "roughness": 0.30, "dielectric_ior": 1.5}},
    "printed_black": {"color": "#1f2124", "pbr": {"metallic": 0.0, "roughness": 0.55, "dielectric_ior": 1.5}},
    "printed_green": {"color": "#22b14c", "pbr": {"metallic": 0.0, "roughness": 0.45, "dielectric_ior": 1.5}},
    "printed_purple": {"color": "#7c3aed", "pbr": {"metallic": 0.0, "roughness": 0.45, "dielectric_ior": 1.5}},
    "steel_rail": {"color": "#b8bec4", "pbr": {"metallic": 0.90, "roughness": 0.22, "dielectric_ior": 1.5}},
    "steel_bright": {"color": "#d4d8dc", "pbr": {"metallic": 0.92, "roughness": 0.18, "dielectric_ior": 1.5}},
    "aluminum_brushed": {"color": "#cfd4d9", "pbr": {"metallic": 0.88, "roughness": 0.26, "dielectric_ior": 1.5}},
    "bed_aluminum": {"color": "#b8bdc2", "pbr": {"metallic": 0.80, "roughness": 0.32, "dielectric_ior": 1.5}},
    "brass": {"color": "#c9a24b", "pbr": {"metallic": 0.90, "roughness": 0.25, "dielectric_ior": 1.5}},
    "copper": {"color": "#b86b35", "pbr": {"metallic": 0.88, "roughness": 0.28, "dielectric_ior": 1.5}},
    "gunmetal": {"color": "#2b2e33", "pbr": {"metallic": 0.55, "roughness": 0.40, "dielectric_ior": 1.5}},
    "motor_black": {"color": "#222428", "pbr": {"metallic": 0.35, "roughness": 0.50, "dielectric_ior": 1.5}},
    "carbon_fiber": {"color": "#1e2024", "pbr": {"metallic": 0.15, "roughness": 0.38, "dielectric_ior": 1.5}},
    "rubber_black": {"color": "#18191b", "pbr": {"metallic": 0.0, "roughness": 0.85, "dielectric_ior": 1.5}},
    "silicone_black": {"color": "#1b1d20", "pbr": {"metallic": 0.0, "roughness": 0.78, "dielectric_ior": 1.5}},
    "silicone_orange": {"color": "#f05a28", "pbr": {"metallic": 0.0, "roughness": 0.78, "dielectric_ior": 1.5}},
}


def _mat_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    out = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            out[i][j] = sum(a[i][k] * b[k][j] for k in range(4))
    return out


def _mat_vec3(m: list[list[float]], v: tuple[float, float, float], w: float = 1.0) -> tuple[float, float, float]:
    x, y, z = v
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3] * w,
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3] * w,
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3] * w,
    )


class Mat4:
    """4x4 homogeneous transform matching OpenSCAD translate/rotate/mirror order."""

    def __init__(self, rows: list[list[float]] | None = None) -> None:
        if rows is None:
            self.m = [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]
        else:
            self.m = [list(r) for r in rows]

    def __matmul__(self, other: Mat4) -> Mat4:
        return Mat4(_mat_mul(self.m, other.m))

    @classmethod
    def translate(cls, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> Mat4:
        return cls([
            [1.0, 0.0, 0.0, float(x)],
            [0.0, 1.0, 0.0, float(y)],
            [0.0, 0.0, 1.0, float(z)],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @classmethod
    def rotate_x(cls, deg: float) -> Mat4:
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return cls([
            [1.0, 0.0, 0.0, 0.0],
            [0.0, c, -s, 0.0],
            [0.0, s, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @classmethod
    def rotate_y(cls, deg: float) -> Mat4:
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return cls([
            [c, 0.0, s, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [-s, 0.0, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @classmethod
    def rotate_z(cls, deg: float) -> Mat4:
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return cls([
            [c, -s, 0.0, 0.0],
            [s, c, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    @classmethod
    def rotate(cls, angles: float | tuple[float, float, float] | list[float]) -> Mat4:
        """OpenSCAD rotate([rx, ry, rz]) applies Rx then Ry then Rz: Rz * Ry * Rx."""
        if isinstance(angles, (int, float)):
            return cls.rotate_z(float(angles))
        rx, ry, rz = angles
        return cls.rotate_z(rz) @ cls.rotate_y(ry) @ cls.rotate_x(rx)

    @classmethod
    def mirror(cls, vec: tuple[float, float, float] | list[float]) -> Mat4:
        vx, vy, vz = (float(vec[0]), float(vec[1]), float(vec[2]))
        n = math.sqrt(vx * vx + vy * vy + vz * vz)
        if n < EPS:
            return cls()
        nx, ny, nz = vx / n, vy / n, vz / n
        return cls([
            [1.0 - 2 * nx * nx, -2 * nx * ny, -2 * nx * nz, 0.0],
            [-2 * ny * nx, 1.0 - 2 * ny * ny, -2 * ny * nz, 0.0],
            [-2 * nz * nx, -2 * nz * ny, 1.0 - 2 * nz * nz, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ])

    def point(self, v: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> list[float]:
        x, y, z = _mat_vec3(self.m, v, 1.0)
        return [round(x, 9), round(y, 9), round(z, 9)]

    def vec(self, v: tuple[float, float, float]) -> list[float]:
        x, y, z = _mat_vec3(self.m, v, 0.0)
        return [round(x, 9), round(y, 9), round(z, 9)]

    def det3(self) -> float:
        m = self.m
        return (
            m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
        )

    def flat16(self) -> list[float]:
        return [round(v, 12) for row in self.m for v in row]

    def sketch_plane(self) -> tuple[dict[str, Any], bool]:
        """Return (plane_dict, flipped_normal) for sketch.create.

        If det3 < 0 (odd mirror), y_dir is negated so x_dir x y_dir stays aligned
        with the transformed +Z normal if we mirror 2D y, OR caller mirrors y.
        Better: keep x_dir = T(1,0,0), y_dir = T(0,1,0); if det3 < 0, SolidCraft's
        sketch normal is x_dir x y_dir = -T(0,0,1), so flipped_normal=True.
        """
        origin = self.point((0.0, 0.0, 0.0))
        x_dir = self.vec((1.0, 0.0, 0.0))
        y_dir = self.vec((0.0, 1.0, 0.0))
        flipped = self.det3() < 0.0
        return {"origin": origin, "x_dir": x_dir, "y_dir": y_dir}, flipped


def ngon_points(n: int, w: float, rot_deg: float = 0.0) -> list[list[float]]:
    """Exact OpenSCAD ngon(n, w): w/sqrt(3) * [cos(360*i/n), sin(360*i/n)]."""
    r = w / math.sqrt(3.0)
    rot = math.radians(rot_deg)
    pts = []
    for i in range(1, n + 1):
        a = math.radians(360.0 * i / n) + rot
        pts.append([round(r * math.cos(a), 7), round(r * math.sin(a), 7)])
    return pts


def hexagon_points(w: float, rot_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> list[list[float]]:
    return [[p[0] + cx, p[1] + cy] for p in ngon_points(6, w, rot_deg)]


def tdcircle_geometry(d: float, a: float = 0.0, f: float = 1.0) -> dict[str, Any]:
    """Compute exact teardrop profile (circle tangent to 90-deg tip at angle a).

    OpenSCAD tdcircle(d, a, f):
      hull() {
        circle(d=d);
        rotate(a) translate([0, d/2/sqrt(2)/f]) rotate(45) square(d/2, center=true);
      }
    Note: square(d/2) rotated 45 has diagonal d/sqrt(2), so tip is at y_local =
    d/2/sqrt(2)/f + d/2/sqrt(2) = (d/sqrt(8)) * (1 + 1/f), and when f=1 the
    rotated square's sides lie tangent to circle(d) at ±45° from +Y!
    When f > 1, the peak is closer to center: tip_y = d/2/sqrt(2)/f + d/2/sqrt(2).
    """
    r = d / 2.0
    s_half = (d / 2.0) / math.sqrt(2.0)  # half-diagonal of square(d/2)
    cy_sq = s_half / f
    # Tangent / corner points in local frame (peak toward +Y):
    # Tip is at (0, cy_sq + s_half)
    # Side corners of rotated square are at (±s_half, cy_sq)
    # Tangent points on circle for lines from tip (0, tip_y) to circle radius r:
    tip_y = cy_sq + s_half
    if tip_y > r + 1e-6:
        sin_alpha = r / tip_y
        cos_alpha = math.sqrt(max(0.0, 1.0 - sin_alpha * sin_alpha))
        # tangent points on circle: (±r * cos_alpha, r * sin_alpha)
        tx = r * cos_alpha
        ty = r * sin_alpha
        # Check if square corners (±s_half, cy_sq) stick outside tangent lines?
        # Wait: at f=1, tip_y = r * sqrt(2), so sin_alpha = 1/sqrt(2), tx = r/sqrt(2) = s_half, ty = r/sqrt(2) = cy_sq.
        # For f > 1, tip_y < r*sqrt(2), so tangent points are outside/above square corners -> tangent lines from tip to circle IS the exact convex hull!
        # For f < 1, square corners stick out beyond circle tangents, so hull uses square corners.
        # In M45, f is always >= 1 (1, 1.25, 1.3, 1.5).
        ang_rad = math.radians(a)
        ca, sa = math.cos(ang_rad), math.sin(ang_rad)

        def rot(px: float, py: float) -> list[float]:
            return [round(px * ca - py * sa, 7), round(px * sa + py * ca, 7)]

        return {
            "kind": "teardrop",
            "tip": rot(0.0, tip_y),
            "right": rot(tx, ty),
            "left": rot(-tx, ty),
            "bottom": rot(0.0, -r),
            "center": [0.0, 0.0],
            "r": r,
        }
    return {"kind": "circle", "r": r}


def rounded_rect_points(
    w: float, h: float, r: float, cx: float = 0.0, cy: float = 0.0
) -> list[tuple[str, Any]]:
    """Return ordered perimeter segments (lines + corner arcs) for a rounded rectangle."""
    hw, hh = w / 2.0, h / 2.0
    r = min(r, hw - 1e-4, hh - 1e-4)
    return [
        ("line", [cx - hw + r, cy - hh], [cx + hw - r, cy - hh]),
        ("arc", [cx + hw - r, cy - hh + r], [cx + hw - r, cy - hh], [cx + hw, cy - hh + r]),
        ("line", [cx + hw, cy - hh + r], [cx + hw, cy + hh - r]),
        ("arc", [cx + hw - r, cy + hh - r], [cx + hw, cy + hh - r], [cx + hw - r, cy + hh]),
        ("line", [cx + hw - r, cy + hh], [cx - hw + r, cy + hh]),
        ("arc", [cx - hw + r, cy + hh - r], [cx - hw + r, cy + hh], [cx - hw, cy + hh - r]),
        ("line", [cx - hw, cy + hh - r], [cx - hw, cy - hh + r]),
        ("arc", [cx - hw + r, cy - hh + r], [cx - hw, cy - hh + r], [cx - hw + r, cy - hh]),
    ]


class SolidCraftBuilder:
    """Builds a JSON command script for solidcraft-cli."""

    def __init__(self) -> None:
        self.steps: list[dict[str, Any]] = []
        self._sketch_idx = 0
        self._body_idx = 0

    def cmd(self, command: str, **params: Any) -> dict[str, Any]:
        clean = {k: v for k, v in params.items() if v is not None}
        step = {"command": command, "params": clean}
        self.steps.append(step)
        return step

    def add_param(self, name: str, expression: str | float, unit: str | None = None, comment: str | None = None) -> None:
        self.cmd("parameters.add", name=name, expression=str(expression), unit=unit, comment=comment)

    def create_sketch(
        self,
        plane: str | dict[str, Any] = "XY",
        name: str | None = None,
        offset: float | str | None = None,
        flip: bool | str | None = None,
    ) -> str:
        self._sketch_idx += 1
        sname = name or f"sk_{self._sketch_idx}"
        self.cmd("sketch.create", plane=plane, name=sname, offset=offset, flip=flip)
        return sname

    def create_sketch_t(self, t: Mat4, name: str | None = None) -> tuple[str, bool]:
        plane, flipped = t.sketch_plane()
        sname = self.create_sketch(plane=plane, name=name)
        return sname, flipped

    def finish_sketch(self) -> None:
        self.cmd("sketch.finish")

    def sketch_polygon(self, points: list[list[float | str]], closed: bool = True, construction: bool = False) -> None:
        self.cmd("sketch.line", points=points, closed=closed, construction=construction, infer=False)

    def sketch_circle(self, center: list[float | str], diameter: float | str | None = None, radius: float | str | None = None) -> None:
        if diameter is not None:
            self.cmd("sketch.circle.center", center=center, diameter=diameter)
        else:
            self.cmd("sketch.circle.center", center=center, radius=radius)

    def sketch_rect_center(self, cx: float, cy: float, w: float, h: float) -> None:
        self.cmd("sketch.rectangle.center", center=[cx, cy], corner=[cx + w / 2.0, cy + h / 2.0])

    def sketch_rect_two_point(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.cmd("sketch.rectangle.two_point", p0=[x0, y0], p1=[x1, y1])

    def sketch_rounded_rect(self, w: float, h: float, r: float, cx: float = 0.0, cy: float = 0.0) -> None:
        for seg in rounded_rect_points(w, h, r, cx, cy):
            if seg[0] == "line":
                self.cmd("sketch.line", points=[seg[1], seg[2]], closed=False, infer=False)
            else:
                self.cmd("sketch.arc.center_point", center=seg[1], start=seg[2], end=seg[3])

    def sketch_tdcircle(self, cx: float, cy: float, d: float, a: float = 0.0, f: float = 1.0) -> None:
        g = tdcircle_geometry(d, a, f)
        if g["kind"] == "circle":
            self.sketch_circle([cx, cy], diameter=d)
            return
        tx, ty = cx + g["tip"][0], cy + g["tip"][1]
        rx, ry = cx + g["right"][0], cy + g["right"][1]
        lx, ly = cx + g["left"][0], cy + g["left"][1]
        # Arc CCW from right to left goes via bottom (since tip is at +Y rotated by a)
        self.cmd("sketch.line", points=[[rx, ry], [tx, ty], [lx, ly]], closed=False, infer=False)
        self.cmd("sketch.arc.center_point", center=[cx, cy], start=[lx, ly], end=[rx, ry])

    def extrude(
        self,
        sketch: str,
        distance: float | str,
        operation: str = "new",
        direction: str = "positive",
        targets: list[str] | None = None,
        body_name: str | None = None,
        start_offset: float | str | None = None,
        taper: float | str | None = None,
        profiles: Any = None,
        touching: str | None = None,
    ) -> str | None:
        self.cmd(
            "solid.extrude",
            sketch=sketch,
            distance=distance,
            operation=operation,
            direction=direction,
            targets=targets,
            body_name=body_name,
            start_offset=start_offset,
            taper=taper,
            profiles=profiles,
            touching=touching,
        )
        return body_name

    def box(
        self,
        length: float | str,
        width: float | str,
        height: float | str,
        corner: list[float | str] | None = None,
        center: list[float | str] | None = None,
        operation: str = "new",
        targets: list[str] | None = None,
        body_name: str | None = None,
    ) -> None:
        self.cmd(
            "solid.box",
            length=length,
            width=width,
            height=height,
            corner=corner,
            center=center,
            operation=operation,
            targets=targets,
            body_name=body_name,
        )

    def cylinder(
        self,
        diameter: float | str | None = None,
        radius: float | str | None = None,
        height: float | str = 1.0,
        base: list[float | str] | None = None,
        axis: str | list[float] = "Z",
        operation: str = "new",
        targets: list[str] | None = None,
        body_name: str | None = None,
    ) -> None:
        self.cmd(
            "solid.cylinder",
            diameter=diameter,
            radius=radius,
            height=height,
            base=base,
            axis=axis,
            operation=operation,
            targets=targets,
            body_name=body_name,
        )

    def cone(
        self,
        diameter: float | str | None = None,
        top_diameter: float | str | None = None,
        radius: float | str | None = None,
        top_radius: float | str | None = None,
        height: float | str = 1.0,
        base: list[float | str] | None = None,
        axis: str | list[float] = "Z",
        operation: str = "new",
        targets: list[str] | None = None,
        body_name: str | None = None,
    ) -> None:
        self.cmd(
            "solid.cone",
            diameter=diameter,
            top_diameter=top_diameter,
            radius=radius,
            top_radius=top_radius,
            height=height,
            base=base,
            axis=axis,
            operation=operation,
            targets=targets,
            body_name=body_name,
        )

    def sphere(
        self,
        diameter: float | str | None = None,
        radius: float | str | None = None,
        center: list[float | str] | None = None,
        operation: str = "new",
        targets: list[str] | None = None,
        body_name: str | None = None,
    ) -> None:
        self.cmd(
            "solid.sphere",
            diameter=diameter,
            radius=radius,
            center=center,
            operation=operation,
            targets=targets,
            body_name=body_name,
        )

    def combine(
        self,
        target: str,
        tools: list[str],
        operation: str = "join",
        keep_tools: bool = False,
        touching: str | None = None,
    ) -> None:
        self.cmd(
            "solid.combine",
            target=target,
            tools=tools,
            operation=operation,
            keep_tools=keep_tools,
            touching=touching,
        )

    def move_matrix(
        self,
        bodies: list[str],
        mat: Mat4,
        copy: bool = False,
        body_names: list[str] | None = None,
    ) -> None:
        self.cmd(
            "solid.move",
            bodies=bodies,
            matrix=mat.flat16(),
            copy=copy,
            body_names=body_names,
        )

    def move_rotate(
        self,
        bodies: list[str],
        axis: list[float],
        angle: float | str,
        origin: list[float] | None = None,
        translate: list[float] | None = None,
        copy: bool = False,
        body_names: list[str] | None = None,
    ) -> None:
        self.cmd(
            "solid.move",
            bodies=bodies,
            axis=axis,
            angle=angle,
            origin=origin,
            translate=translate,
            copy=copy,
            body_names=body_names,
        )

    def move_t(
        self,
        bodies: list[str],
        t: Mat4,
    ) -> None:
        """Apply rigid transform (or mirror+rigid) to bodies."""
        if t.det3() < 0.0:
            # solid.mirror creates "<name> (2)" and keeps original; remove original and rename/move copy
            self.cmd("solid.mirror", bodies=bodies, plane="YZ")
            self.cmd("solid.remove", bodies=bodies)
            mirrored = [f"{name} (2)" for name in bodies]
            m_rigid = t @ Mat4.mirror((1, 0, 0))
            self.move_matrix(mirrored, m_rigid)
            for orig, mir in zip(bodies, mirrored):
                self.cmd("body.rename", body=mir, name=orig)
        else:
            self.move_matrix(bodies, t)

    def extrude_t(
        self,
        t: Mat4,
        draw_fn: Any,
        distance: float,
        operation: str = "new",
        targets: list[str] | None = None,
        body_name: str | None = None,
        center: bool = False,
        sketch_name: str | None = None,
        tmp_prefix: str = "tmp",
    ) -> str | None:
        """Create sketch in transformed frame t, draw 2D profile, extrude along local +Z (or centered).

        When t has negative determinant (odd mirror), sketch x_dir/y_dir still match T(e_x)/T(e_y)
        and the sketch normal is -T(e_z), so extruding with direction='negative' (or 'symmetric')
        builds exact geometry directly with zero temporary bodies.
        """
        sk, flipped = self.create_sketch_t(t, name=sketch_name)
        draw_fn(self)
        self.finish_sketch()
        direction = "symmetric" if center else ("negative" if flipped else "positive")
        self.extrude(
            sk,
            distance=distance,
            operation=operation,
            direction=direction,
            targets=targets,
            body_name=body_name,
        )
        return body_name

    def cut_tdcyl(
        self,
        t: Mat4,
        d: float,
        h: float,
        a: float = 0.0,
        f: float = 1.0,
        center: bool = False,
        target: str = "Body1",
        sketch_name: str | None = None,
    ) -> None:
        """Cut an OpenSCAD tdcyl(d, h, a, f, center) transformed by t."""
        self.extrude_t(
            t,
            lambda b: b.sketch_tdcircle(0.0, 0.0, d=d, a=a, f=f),
            distance=h,
            operation="cut",
            targets=[target],
            center=center,
            sketch_name=sketch_name,
        )

    def cut_screwhole(
        self,
        t: Mat4,
        d1: float,
        d2: float,
        l1: float,
        l2: float,
        a: float | None = None,
        target: str = "Body1",
    ) -> None:
        """Cut OpenSCAD carriage.scad screwhole(d1, d2, l1, l2, a) transformed by t."""
        f2 = math.sqrt(2.0) * (1.0 + 1.0 / 1.5) / 2.0
        # Two chamfer cones + shaft + counterbore + optional teardrop relief
        self._body_idx += 1
        tool = f"__sh_{self._body_idx}"
        # Build along local +Z, then move_t + combine(cut)
        # 1. entry chamfer at z=0: d1*(2*f2-1) -> d1, centered h=1 (z=-0.5..0.5)
        self.cone(
            diameter=d1 * (2.0 * f2 - 1.0),
            top_diameter=d1,
            height=1.0,
            base=[0.0, 0.0, -0.5],
            operation="new",
            body_name=tool,
        )
        # 2. exit chamfer of l1 at z=l1: d1 -> d1*(2*f2-1)
        self.cone(
            diameter=d1,
            top_diameter=d1 * (2.0 * f2 - 1.0),
            height=1.0,
            base=[0.0, 0.0, l1 - 0.5],
            operation="join",
            targets=[tool],
        )
        # 3. shaft cylinder d1, h=l1
        if l1 > 0:
            self.cylinder(diameter=d1, height=l1, base=[0.0, 0.0, 0.0], operation="join", targets=[tool])
        # 4. teardrop along d1 if a is not None
        if a is not None:
            sk = self.create_sketch("XY")
            self.sketch_tdcircle(0.0, 0.0, d=d1, a=a, f=1.5)
            self.finish_sketch()
            self.extrude(sk, distance=l1 + 1.0, start_offset=-0.5, operation="join", targets=[tool])
        # 5. counterbore l2
        if l2 > 0:
            self.cylinder(diameter=d2, height=l2, base=[0.0, 0.0, l1], operation="join", targets=[tool])
            if a is not None:
                sk2 = self.create_sketch("XY")
                self.sketch_tdcircle(0.0, 0.0, d=d2, a=a, f=1.5)
                self.finish_sketch()
                self.extrude(sk2, distance=l2 + 0.5, start_offset=l1, operation="join", targets=[tool])
        # 6. top chamfer at z=l1+l2: d2 -> d2*(2*f2-1)
        self.cone(
            diameter=d2,
            top_diameter=d2 * (2.0 * f2 - 1.0),
            height=1.0,
            base=[0.0, 0.0, l1 + l2 - 0.5],
            operation="join",
            targets=[tool],
        )
        self.move_t([tool], t)
        self.combine(target, [tool], operation="cut")

    def assign_appearance(self, bodies: list[str], preset: str) -> None:
        """Assign a PALETTE color and PBR material appearance to bodies."""
        spec = PALETTE[preset]
        self.cmd("appearance.assign", bodies=bodies, color=spec["color"], pbr=dict(spec["pbr"]))


def _cli_args(cmd: list[str]) -> list[str]:
    return [SOLIDCRAFT_CLI] + cmd


def run_solidcraft(
    steps: list[dict[str, Any]],
    save_sc: Path | str | None = None,
    export_step: Path | str | None = None,
    export_stl: Path | str | None = None,
    script_out: Path | str | None = None,
    params: dict[str, str] | None = None,
    validation: str = "each_feature",
    param_check: str = "strict",
) -> dict[str, Any]:
    """Run a SolidCraft script via solidcraft-cli run and return parsed results."""
    if script_out is not None:
        script_path = Path(script_out)
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(json.dumps(steps, indent=2))
        tmp_file = None
    else:
        tf = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(steps, tf)
        tf.close()
        script_path = Path(tf.name)
        tmp_file = script_path

    try:
        args = [
            "run",
            str(script_path),
            "--results",
            "--validation",
            validation,
            "--param-check",
            param_check,
        ]
        if save_sc is not None:
            Path(save_sc).parent.mkdir(parents=True, exist_ok=True)
            args.extend(["--save", str(save_sc)])
        if export_step is not None:
            Path(export_step).parent.mkdir(parents=True, exist_ok=True)
            args.extend(["--out", str(export_step)])
        if export_stl is not None:
            Path(export_stl).parent.mkdir(parents=True, exist_ok=True)
            args.extend(["--out", str(export_stl)])
        if params:
            for k, v in params.items():
                args.extend(["--param", f"{k}={v}"])

        proc = subprocess.run(_cli_args(args), capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(
                f"solidcraft-cli run failed (code {proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        return json.loads(proc.stdout)
    finally:
        if tmp_file is not None and tmp_file.exists():
            tmp_file.unlink()


def eval_solidcraft(input_path: Path | str) -> dict[str, Any]:
    """Evaluate a .sc or script.json with solidcraft-cli eval."""
    proc = subprocess.run(
        _cli_args(["eval", str(input_path), "--validation", "each_feature"]),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"solidcraft-cli eval failed (code {proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return json.loads(proc.stdout)


def snapshot_solidcraft(
    input_path: Path | str,
    out_png: Path | str,
    view: str = "iso",
    width: int = 1000,
    height: int = 800,
) -> None:
    """Render an orthographic/iso PNG snapshot via solidcraft-cli snapshot."""
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        _cli_args([
            "snapshot",
            str(input_path),
            "--out",
            str(out_png),
            "--view",
            view,
            "--width",
            str(width),
            "--height",
            str(height),
            "--quality",
            "fine",
        ]),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"solidcraft-cli snapshot failed (code {proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
