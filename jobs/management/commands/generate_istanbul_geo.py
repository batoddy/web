"""One-time build-time tool: turns raw OSM/GeoJSON district & neighborhood
data into (a) a static SVG map of Istanbul's 39 districts and (b) a clean
Python dict of real neighborhood names per district.

Usage:
    manage.py generate_istanbul_geo --districts <path> --mahalle <path>

The source GeoJSON files are large (15MB+) and not part of the repo — this
command is run once against locally downloaded copies, and its *output*
(static/svg/istanbul_districts.svg, jobs/istanbul_geo.py) is what gets
committed.
"""
import json
import math
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

VIEWBOX_W = 900
VIEWBOX_H = 700
MARGIN = 20
SIMPLIFY_EPSILON_PX = 1.2


def rdp_simplify(points, epsilon):
    """Ramer-Douglas-Peucker polyline simplification."""
    if len(points) < 3:
        return points

    start, end = points[0], points[-1]
    dmax, index = 0.0, 0
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-9

    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm
        if d > dmax:
            dmax, index = d, i

    if dmax > epsilon:
        left = rdp_simplify(points[: index + 1], epsilon)
        right = rdp_simplify(points[index:], epsilon)
        return left[:-1] + right
    return [start, end]


def simplify_closed_ring(points, epsilon):
    """RDP on a closed ring: naive first/last-point baseline degenerates
    because a ring's start and end are adjacent, not far apart. Split at
    the midpoint into two roughly-opposite open chains, simplify each,
    then rejoin."""
    pts = points[:-1] if points[0] == points[-1] else points
    n = len(pts)
    if n < 4:
        return pts
    mid = n // 2
    half1 = pts[: mid + 1]
    half2 = pts[mid:] + [pts[0]]
    simplified = rdp_simplify(half1, epsilon)[:-1] + rdp_simplify(half2, epsilon)
    return simplified


def point_in_ring(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y):
            x_intersect = (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi
            if x < x_intersect:
                inside = not inside
        j = i
    return inside


def point_in_multipolygon(x, y, multipolygon):
    for polygon in multipolygon:
        # polygon[0] is the exterior ring; ignore holes (none expected here)
        if point_in_ring(x, y, polygon[0]):
            return True
    return False


def load_geojson_repairing_commas(path):
    raw = Path(path).read_text(encoding="utf-8")
    fixed = re.sub(r'\}(\s*)\{(\s*)"type": "Feature"', r'},\1{\2"type": "Feature"', raw)
    return json.loads(fixed)


class Command(BaseCommand):
    help = "Generate the Istanbul district SVG map and neighborhood lookup from raw GeoJSON."

    def add_arguments(self, parser):
        parser.add_argument("--districts", required=True, help="Path to districts GeoJSON")
        parser.add_argument("--mahalle", required=True, help="Path to neighborhoods GeoJSON")

    def handle(self, *args, **options):
        districts_raw = json.loads(Path(options["districts"]).read_text(encoding="utf-8"))
        mahalle_raw = load_geojson_repairing_commas(options["mahalle"])

        districts = []
        all_lons, all_lats = [], []
        for feature in districts_raw["features"]:
            name = feature["properties"]["name"]
            multipolygon = feature["geometry"]["coordinates"]
            if feature["geometry"]["type"] == "Polygon":
                multipolygon = [multipolygon]
            districts.append({"name": name, "multipolygon": multipolygon})
            for polygon in multipolygon:
                for lon, lat in polygon[0]:
                    all_lons.append(lon)
                    all_lats.append(lat)

        lat_mid_rad = math.radians(sum(all_lats) / len(all_lats))
        cos_lat = math.cos(lat_mid_rad)

        def project(lon, lat):
            return lon * cos_lat, lat

        proj_x = [project(lo, la)[0] for lo, la in zip(all_lons, all_lats)]
        proj_y = [project(lo, la)[1] for lo, la in zip(all_lons, all_lats)]
        x_min, x_max = min(proj_x), max(proj_x)
        y_min, y_max = min(proj_y), max(proj_y)

        scale = min(
            (VIEWBOX_W - 2 * MARGIN) / (x_max - x_min),
            (VIEWBOX_H - 2 * MARGIN) / (y_max - y_min),
        )

        def to_svg(lon, lat):
            x, y = project(lon, lat)
            sx = MARGIN + (x - x_min) * scale
            sy = MARGIN + (y_max - y) * scale  # flip: lat grows north, svg y grows down
            return sx, sy

        # Build district SVG paths (also keep raw lon/lat rings for point-in-polygon)
        svg_paths = []
        district_lonlat_polys = {}
        for d in districts:
            district_lonlat_polys[d["name"]] = d["multipolygon"]
            subpaths = []
            for polygon in d["multipolygon"]:
                ring = polygon[0]
                svg_ring = [to_svg(lo, la) for lo, la in ring]
                svg_ring = simplify_closed_ring(svg_ring, SIMPLIFY_EPSILON_PX)
                if len(svg_ring) < 3:
                    continue
                d_str = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in svg_ring) + " Z"
                subpaths.append(d_str)
            svg_paths.append((d["name"], " ".join(subpaths)))

        svg_paths.sort(key=lambda p: -len(p[1]))  # draw larger/complex shapes first

        svg_body = "\n".join(
            f'  <path d="{d}" data-district="{name}" class="ilce-path"><title>{name}</title></path>'
            for name, d in svg_paths
        )
        svg = (
            f'<svg viewBox="0 0 {VIEWBOX_W} {VIEWBOX_H}" xmlns="http://www.w3.org/2000/svg" '
            f'class="istanbul-map">\n{svg_body}\n</svg>\n'
        )

        static_dir = Path(settings.BASE_DIR) / "static" / "svg"
        static_dir.mkdir(parents=True, exist_ok=True)
        (static_dir / "istanbul_districts.svg").write_text(svg, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Wrote {len(svg_paths)} district paths to static/svg/istanbul_districts.svg"))

        # Assign each neighborhood to a district via point-in-polygon on its centroid
        district_neighborhoods = {d["name"]: set() for d in districts}
        unmatched = 0
        for feature in mahalle_raw["features"]:
            geom = feature["geometry"]
            gtype = geom["type"]
            multipolygon = geom["coordinates"] if gtype == "MultiPolygon" else [geom["coordinates"]]

            pts = []
            for polygon in multipolygon:
                pts.extend(polygon[0])
            if not pts:
                continue
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)

            address = feature["properties"].get("address", {})
            raw_name = (
                address.get("suburb")
                or address.get("city")
                or feature["properties"].get("display_name", "").split(",")[0]
            )
            name = re.sub(r"\s*Mahallesi$", "", raw_name).strip()
            if not name:
                continue

            matched = False
            for d_name, polys in district_lonlat_polys.items():
                if point_in_multipolygon(cx, cy, polys):
                    district_neighborhoods[d_name].add(name)
                    matched = True
                    break
            if not matched:
                unmatched += 1

        result = {
            name: sorted(neighborhoods)
            for name, neighborhoods in sorted(district_neighborhoods.items())
            if neighborhoods
        }

        out_path = Path(settings.BASE_DIR) / "jobs" / "istanbul_geo.py"
        with out_path.open("w", encoding="utf-8") as f:
            f.write('"""Generated by `manage.py generate_istanbul_geo` — do not hand-edit.\n\n')
            f.write("Real Istanbul district → neighborhood names, derived from OSM data.\n")
            f.write('"""\n\n')
            f.write("DISTRICTS = [\n")
            for d in sorted(district_lonlat_polys.keys()):
                f.write(f"    {d!r},\n")
            f.write("]\n\n")
            f.write("DISTRICT_NEIGHBORHOODS = {\n")
            for d_name, neighborhoods in result.items():
                f.write(f"    {d_name!r}: {neighborhoods!r},\n")
            f.write("}\n")

        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {sum(len(v) for v in result.values())} neighborhoods across "
                f"{len(result)} districts to jobs/istanbul_geo.py ({unmatched} unmatched)"
            )
        )
