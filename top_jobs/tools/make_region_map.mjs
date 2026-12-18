// Builds top_jobs/region_map.json: SVG paths for the 8 LA Works regions (parishes merged), used by the map picker.
// Run once when regions change:  npm i --no-save us-atlas@3.0.1 topojson-client@3.1.0 d3-geo@3.1.1
//                                node top_jobs/tools/make_region_map.mjs
// Parish shapes: us-atlas (U.S. Census Bureau cartographic boundaries, 1:10m).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(path.join(process.cwd(), "package.json"));
const topo = require("us-atlas/counties-10m.json");
const { feature, merge, mesh } = require("topojson-client");
const { geoMercator, geoPath } = require("d3-geo");

const here = path.dirname(new URL(import.meta.url).pathname);
const content = JSON.parse(fs.readFileSync(path.join(here, "..", "content.json"), "utf8"));
const norm = (s) => s.toLowerCase().replace(/[^a-z]/g, "");
const regionOf = {};
content.regions.forEach((r) => r.parishes.forEach((p) => { regionOf[norm(p)] = r.id; }));

const geoms = topo.objects.counties.geometries.filter((g) => String(g.id).startsWith("22"));
const missing = geoms.filter((g) => !regionOf[norm(g.properties.name)]).map((g) => g.properties.name);
if (missing.length || geoms.length !== Object.keys(regionOf).length) throw new Error("Unmatched parishes: " + missing.join(", "));

const W = 600;
const fc = { type: "FeatureCollection", features: geoms.map((g) => feature(topo, g)) };
const proj = geoMercator().fitWidth(W, fc);
const pathGen = geoPath(proj).digits(1);
const [[, y0], [, y1]] = pathGen.bounds(fc);
const H = Math.ceil(y1 - y0 + 2);
proj.fitSize([W, H], fc);

const regions = content.regions.map((r) => {
  const shape = merge(topo, geoms.filter((g) => regionOf[norm(g.properties.name)] === r.id));
  const [cx, cy] = pathGen.centroid(shape);
  return { id: r.id, name: r.name, d: pathGen(shape), cx: Math.round(cx), cy: Math.round(cy) };
});
const inner = pathGen(mesh(topo, { type: "GeometryCollection", geometries: geoms }, (a, b) => a !== b));
const out = { viewBox: `0 0 ${W} ${H}`, regions, parish_lines: inner,
  source: "U.S. Census Bureau cartographic boundaries via us-atlas 3.0.1" };
fs.writeFileSync(path.join(here, "..", "region_map.json"), JSON.stringify(out));
console.log("wrote region_map.json", out.viewBox, Math.round(JSON.stringify(out).length / 1024) + " KB");
