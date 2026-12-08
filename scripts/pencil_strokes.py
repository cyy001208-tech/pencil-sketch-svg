#!/usr/bin/env python3
"""Add editable pencil passes to selected SVG centerlines. Requires NumPy and fontTools >= 4.50.

Use ordinary SVG paths with fill="none", solid strokes, presentation attributes
or inline styles. Put shared transforms, clipping, masks, filters or opacity on
a parent group. Width is in the path's local units. Outputs are never overwritten.
"""
import argparse
import bisect
import math
import os
import colorsys
import re
import sys
import tempfile
from pathlib import Path
from xml.dom import Node, minidom
from xml.parsers.expat import ExpatError

try:
    import numpy as np
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path
except ImportError:
    sys.exit("This helper requires NumPy and fontTools. Use a Python environment with both installed.")

SVG = "http://www.w3.org/2000/svg"
# Normal offset in envelope widths, line weight in drawing units, original hue.
PASSES = (
    (-.47, .80, "#578BA3"), (-.31, 1.05, "#447B94"), (-.15, .85, "#4A8198"),
    (.02, 1.15, "#366E89"), (.19, 1.00, "#54859B"), (.36, .72, "#42748D"),
    (.49, .80, "#6D96A6"),
)
MAIN_COLOR = "#4A8198"


def strand_profile(count):
    """Sample the original seven pencil weights and colors across the same envelope."""
    if count == len(PASSES):
        return PASSES
    if count == 1:
        _, weight, color = PASSES[len(PASSES) // 2]
        return [(0.0, weight, color)]

    weight_scale = min(1.0, math.sqrt(len(PASSES) / count))
    profile = []
    for index in range(count):
        position = index * (len(PASSES) - 1) / (count - 1)
        left = int(position)
        right = min(left + 1, len(PASSES) - 1)
        blend = position - left
        offset0, weight0, color0 = PASSES[left]
        offset1, weight1, color1 = PASSES[right]
        offset = offset0 + blend * (offset1 - offset0)
        weight = (weight0 + blend * (weight1 - weight0)) * weight_scale
        rgb = []
        for channel in (1, 3, 5):
            first = int(color0[channel:channel + 2], 16)
            last = int(color1[channel:channel + 2], 16)
            rgb.append(round(first + blend * (last - first)))
        profile.append((offset, weight, "#{:02X}{:02X}{:02X}".format(*rgb)))
    return profile


def inline_style(element):
    declarations = {}
    for item in element.getAttribute("style").split(";"):
        key, sep, value = item.partition(":")
        if sep:
            declarations[key.strip()] = value.strip()
    return declarations


def prop(element, key, default="", inherited=True):
    while element.nodeType == Node.ELEMENT_NODE:
        value = inline_style(element).get(key, element.getAttribute(key)).strip()
        if value and value != "inherit":
            return value
        if not inherited and value != "inherit":
            break
        element = element.parentNode
    return default


def styles(element, **updates):
    old = inline_style(element)
    for key, value in updates.items():
        element.setAttribute(key, value)
    if old.keys() & updates.keys():
        old.update({key: value for key, value in updates.items() if key in old})
        element.setAttribute("style", ";".join(f"{k}:{v}" for k, v in old.items()))


def svg_element(parent, tag, attrs):
    document = parent.ownerDocument
    name = f"{parent.prefix}:{tag}" if parent.prefix else tag
    item = document.createElementNS(SVG, name)
    for key, value in attrs.items():
        item.setAttribute(key, str(value))
    return item


def flattened_contours(d, flatten_unit):
    pen = RecordingPen()
    parse_path(d, pen)
    points = []
    for cmd, coords in pen.value:
        if cmd == 'moveTo':
            points = [complex(*coords[0])]
        elif cmd in ('endPath', 'closePath'):
            if len(points) >= 2:
                yield points, cmd == 'closePath'
            points = []
        else:
            controls = [points[-1]] + [complex(*p) for p in coords]
            if cmd == 'lineTo':
                points.append(controls[-1])
                continue
            if cmd not in ('qCurveTo', 'curveTo'):
                raise ValueError(f"Unsupported geometry: {cmd}")
            length = sum(abs(b-a) for a, b in zip(controls, controls[1:]))
            steps = max(1, int(length / (1.4*flatten_unit)))
            for j in range(1, steps + 1):
                t = j / steps
                work = controls
                while len(work) > 1:
                    work = [a + (b-a)*t for a,b in zip(work, work[1:])]
                points.append(work[0])


def sample_geometry(d, unit, flatten_unit):
    # Touching subpaths can share the texture through the join. Independent
    # contours always restart sampling and cannot acquire a connecting stroke.
    contours = []
    endpoint_degree = {}
    for points, closed in flattened_contours(d, flatten_unit):
        if closed and points[0] != points[-1]:
            points.append(points[0])
        for endpoint in (points[0], points[-1]):
            endpoint_degree[endpoint] = endpoint_degree.get(endpoint, 0) + 1
        if contours and contours[-1][0][-1]==points[0]:
            chain, loops = contours[-1]
            begin = len(chain)-1
            chain.extend(points[1:])
        else:
            chain, loops = list(points), []
            begin = 0
            contours.append((chain,loops))
        if points[0]==points[-1]:
            loops.append((begin,len(chain)-1))
    for points, loops in contours:
        a = np.asarray(points, dtype=complex)
        ds = np.r_[0.,np.cumsum(np.abs(np.diff(a)))]
        # A connected spur and a loop share their junction. Record the two
        # arc-length visits before resampling the full chain.
        embedded = [(ds[a],ds[b]) for a,b in loops if a or b!=len(points)-1]
        keep = np.r_[True,np.diff(ds)>.00005*unit]
        ds, a = ds[keep], a[keep]
        if len(a)<2:
            continue
        loc = np.linspace(0,ds[-1],max(3,int(ds[-1]/(2.6*unit))))
        samples = np.interp(loc,ds,a)
        tangent = np.gradient(samples)
        closed = points[0] == points[-1]
        if closed:
            seam = samples[1] - samples[-2]
            if abs(seam) > 1e-8*unit:
                tangent[0] = tangent[-1] = seam
        normals = 1j*tangent/np.maximum(abs(tangent),.001*unit)
        terminals = (endpoint_degree[points[0]] == 1, endpoint_degree[points[-1]] == 1)
        yield samples, normals, loc, terminals, closed, embedded


def number(value, places):
    return f"{value:.{places}f}".rstrip("0").rstrip(".")


def coordinate(p, places):
    return f"{number(p.real, places)},{number(p.imag, places)}"


def tapered_run(points, line_width, sharpness, places, taper_start=True, taper_end=True):
    """Outline a single open pass, tapering both ends along arc length."""
    centers, lengths = [points[0]], [0.]
    for p in points[1:]:
        delta = abs(p-centers[-1])
        if delta:
            centers.append(p)
            lengths.append(lengths[-1]+delta)
    total = lengths[-1]
    if total == 0:
        return ""
    taper = min(.45*total, (.5+6*sharpness)*line_width)
    # Add explicit taper positions, even on a straight two-point stroke.
    stops = sorted(set(lengths + [taper/2, taper, total-taper, total-taper/2]))
    edges, radii = [], []
    for dist in stops:
        j = min(len(centers)-2,bisect.bisect_right(lengths,dist)-1)
        t = (dist-lengths[j])/(lengths[j+1]-lengths[j])
        edges.append(centers[j]+(centers[j+1]-centers[j])*t)
        depth = min(1., dist/taper if taper_start else 1., (total-dist)/taper if taper_end else 1.)
        radii.append(.5*line_width*(1.-sharpness*(1.-depth)))
    left, right, directions = [], [], []
    for i, center in enumerate(edges):
        incoming = center-edges[max(0,i-1)]
        outgoing = edges[min(i+1,len(edges)-1)]-center
        direction = (incoming/abs(incoming) if incoming else 0j) + (outgoing/abs(outgoing) if outgoing else 0j)
        direction = direction if abs(direction)>1e-8 else outgoing or incoming
        direction = direction/abs(direction)
        normal = 1j*direction
        # The offset is bounded by the nib radius at acute bends.
        left.append(center+normal*radii[i])
        right.append(center-normal*radii[i])
        directions.append(direction)
    def coords(seq):
        return " ".join(coordinate(p,places) for p in seq)
    def cap(a,b,control):
        if not control:
            return ""
        return " C"+coords([a+control,b+control,b])
    return ("M"+coords(left) + cap(left[-1],right[-1],directions[-1]*radii[-1]*4/3)
            + " L"+coords(right[::-1]) + cap(right[0],left[0],-directions[0]*radii[0]*4/3) + " Z")


def terminal_turn(anchor, normal, start, near, opposite, extent):
    """First half of a U-turn, from the fiber to its meeting point on the cap."""
    outward = (1j if start else -1j) * normal
    mid = (near + opposite) / 2.
    side = (near - opposite) / 2.
    axis = anchor + mid*normal
    # Exact cubic approximation of one quarter ellipse. The paired fiber
    # arrives at the same point from the opposite side, with matching tangent.
    kappa = 0.5522847498307936
    p = axis + side*normal
    q = axis + extent*outward
    return (p, p+kappa*extent*outward, q+kappa*side*normal, q)


def cubic_points(curve):
    p, a, b, q = curve
    return [(1-t)**3*p + 3*(1-t)**2*t*a + 3*(1-t)*t*t*b + t**3*q
            for t in np.linspace(0,1,9)]


def whole_ribbon(points, width, places):
    """A closed fine stroke as opposite-winding native contours."""
    centers = np.asarray(points[:-1])
    tangent = np.roll(centers,-1)-np.roll(centers,1)
    normal = 1j*tangent/np.maximum(np.abs(tangent),1e-12)
    sides = (centers + width/2*normal, (centers - width/2*normal)[::-1])
    return " ".join("M"+" ".join(coordinate(p,places) for p in side)+" Z" for side in sides)


def bend_field(samples, distances, width, closed, embedded, strength):
    """Signed inside-of-bend response measured on the clean centerline, once per contour."""
    if strength == 0:
        return None
    span = distances[-1]
    # Chords over a brush-sized distance distinguish a tight corner from a long
    # gentle arc of the same total angle. Wrap closed contours across their seam.
    reach = min(1.6*width, span*.24)
    left, right = distances-reach, distances+reach
    if closed:
        left, right = left % span, right % span
    incoming = samples - np.interp(left, distances, samples)
    outgoing = np.interp(right, distances, samples) - samples
    turn = np.conj(incoming)*outgoing
    angle = np.arctan2(turn.imag, turn.real)
    # A perfectly retraced hairpin has no unique inside. Collinear numerical
    # noise must not pick a side; ordinary U-shaped arcs still have a clear turn.
    angle[np.abs(turn.imag) <= 1e-9*np.abs(turn)] = 0.
    # Below six degrees the bend is indistinguishable from a straight run at
    # brush scale. Ease in smoothly; even the strongest adjustment is small.
    t = np.clip((np.abs(angle)-math.radians(6))/math.radians(74),0.,1.)
    response = np.sign(angle)*t*t*(3.-2.*t)
    if not closed:
        clearance = np.minimum(distances,span-distances)
        for enter, leave in embedded:
            clearance = np.minimum(clearance,np.minimum(abs(distances-enter),abs(distances-leave)))
        fade = np.clip(clearance/reach,0.,1.)
        response *= fade*fade*(3.-2.*fade)
    return strength*response if np.any(response) else None


def pencil_pass(samples, normals, distances, profile, index, terminals, closed, embedded, bend, width, unit, args, rng):
    offset, weight, _ = profile[index]
    span = distances[-1]
    anchors = np.linspace(0,span,max(2,int(span/(18*unit))))
    slow = np.interp(distances,anchors,rng.normal(0,.32*unit,len(anchors)))
    fine = rng.normal(0,.16*unit,len(samples))
    spread = 1.8-1.6*args.convergence
    jitter = slow + fine
    offsets = np.full(len(samples),offset*width*.93)
    fade_length = min(span/2, max(width, 2.6*unit))
    curves = [None, None]
    extensions = [None, None]
    peer = len(profile)-1-index
    for end, active in enumerate(terminals):
        if not active and not closed:
            continue
        distance = distances if end==0 else span-distances
        fraction = np.minimum(1.,distance/fade_length)
        blend = fraction*fraction*(3.-2.*fraction)
        jitter *= blend
        if not active:
            continue
        # Order the fibers across the cap and pair opposite sides. A small
        # margin keeps the outer fiber's nib centered on the rounded base edge.
        max_offset = max(abs(profile[0][0]),abs(profile[-1][0]),1e-12)
        extent = max(0., .45*width - .5*unit*min(weight,profile[peer][1]))
        near = extent*offset/max_offset
        opposite = extent*profile[peer][0]/max_offset
        offsets += (near-offset*width*.93)*(1.-blend)
        if len(profile)==1:
            i = 0 if end==0 else -1
            outward = (1j if end==0 else -1j)*normals[i]
            extensions[end] = samples[i]+outward*extent
        elif peer != index:
            tip = max(abs(near-opposite)/2,abs(near-opposite)*spread/2)
            i = 0 if end==0 else -1
            curves[end] = terminal_turn(samples[i],normals[i],end==0,
                                        near*spread,opposite*spread,tip)
    vertices = samples + normals*(offsets+jitter)*spread
    if bend is not None:
        # Outer fibers move farther than inner fibers. Both lean into the turn,
        # drawing the bundle in without changing the original editable path.
        lateral = (offsets+jitter)*spread
        side = np.clip(np.sign(bend)*lateral/(.5*width),-1.,1.)
        vertices += normals*(width*bend*(.08-.065*side))
    if curves[0]:
        vertices[0] = curves[0][0]
    if curves[1]:
        vertices[-1] = curves[1][0]
    if closed:
        vertices[-1] = vertices[0]
    protect = []
    for entry, exit_dist in embedded:
        # Close this strand on itself where the loop attaches to the spur.
        # Shift only the final few units before rejoining; keep the earlier
        # visit to the junction and the rest of this strand in place.
        old = np.interp(exit_dist,distances,vertices)
        anchor = np.interp(entry,distances,vertices)
        blend = np.maximum(0., 1.-np.abs(distances-exit_dist)/fade_length)
        vertices += (anchor-old)*blend**2*(3.-2.*blend)
        if abs(exit_dist-distances[-1])<=1e-8*unit:
            vertices[-1] = anchor
        for pos in (entry,exit_dist):
            k = max(0,min(len(vertices)-2,int(np.searchsorted(distances,pos))-1))
            protect.append((k,k+2))
    places = max(2,3-math.floor(math.log10(unit)))
    ranges = []
    start = 0
    while start<len(vertices)-1:
        end = min(start+int(rng.integers(12,44)),len(vertices))
        ranges.append((start,end))
        start = end+int(rng.integers(0,3))
    # The last random lift can otherwise leave several units of naked base.
    if closed or terminals[1] or embedded:
        ranges[-1] = (ranges[-1][0],len(vertices))
    for a,b in protect:
        # Fill a pen-lift that happens to land right across the junction.
        j = max(0,bisect.bisect_right([x for x,_ in ranges],a)-1)
        lo,hi = ranges[j]
        ranges[j] = (min(lo,a),max(hi,b))
    runs = [vertices[a:b] for a,b in ranges]
    if extensions[0] is not None:
        runs[0] = np.r_[extensions[0],runs[0]]
    if extensions[1] is not None:
        runs[-1] = np.r_[runs[-1],extensions[1]]
    if closed and len(runs)>1:
        runs[0] = np.r_[runs[-1][:-1],runs[0]]
        runs.pop()
    elif closed:
        if args.sharpness:
            return whole_ribbon(runs[0], weight*unit, places)
        return "M"+" ".join(coordinate(v,places) for v in runs[0][:-1])+" Z"

    pieces = []
    for i, points in enumerate(runs):
        first = curves[0] if i==0 else None
        last = curves[1] if i==len(runs)-1 else None
        if args.sharpness:
            draw = list(points)
            if first:
                draw = cubic_points(first)[::-1][:-1] + draw
            if last:
                draw.extend(cubic_points(last)[1:])
            pieces.append(tapered_run(draw,weight*unit,args.sharpness,places,
                                      not (first or (i==0 and extensions[0] is not None)),
                                      not (last or (i==len(runs)-1 and extensions[1] is not None))))
        else:
            if first:
                tip, b, a, join = first[::-1]
                d = "M"+coordinate(tip,places)+" C"+" ".join(coordinate(v,places) for v in (b,a,join))
                d += " L"+" ".join(coordinate(v,places) for v in points[1:])
            else:
                d = "M"+" ".join(coordinate(v,places) for v in points)
            if last:
                d += " C"+" ".join(coordinate(v,places) for v in last[1:])
            pieces.append(d)
    return " ".join(pieces)


def ink(color, reference):
    # Keep the seven original swatches verbatim for the original main color.
    if color.upper()==MAIN_COLOR:
        return reference
    def hls(value):
        return colorsys.rgb_to_hls(*(int(value[i:i+2],16)/255 for i in (1,3,5)))
    bh, bl, bs = hls(MAIN_COLOR)
    rh, rl, rs = hls(reference)
    h, l, s = hls(color)
    light = l*rl/bl if rl<bl else l+(1-l)*(rl-bl)/(1-bl)
    rgb = colorsys.hls_to_rgb((h+rh-bh)%1,light,min(1.,s*rs/bs))
    return "#"+"".join(f"{round(v*255):02X}" for v in rgb)


def solid_centerline(path):
    stroke = prop(path,"stroke","none").lower()
    return (prop(path,"fill","black")=="none" and stroke not in ("none","transparent","context-stroke","context-fill")
            and "url(" not in stroke and "var(" not in stroke)


def decorate(path, args, color, rng, profile):
    name = path.getAttribute("id")
    parent = path.parentNode
    while parent.nodeType == Node.ELEMENT_NODE:
        if parent.namespaceURI != SVG or parent.localName not in ("g", "svg", "a"):
            raise ValueError(f"{name}: select a visible centerline in the drawing, outside reusable definitions.")
        parent = parent.parentNode
    if not solid_centerline(path):
        raise ValueError(f"{name}: select an unfilled path with a visible solid stroke.")
    if prop(path, "stroke-dasharray", "none") != "none" or prop(path, "vector-effect", "none") != "none":
        raise ValueError(f"{name}: expand non-scaling or dashed strokes to ordinary centerlines first.")
    if any(prop(path,k,"none",False) != "none" for k in ("filter", "clip-path", "mask")):
        raise ValueError(f"{name}: move local clipping, masks or filters to a shared parent group first.")
    if prop(path, "opacity", "1", False) not in ("1", "1.0", "100%"):
        raise ValueError(f"{name}: move local opacity to a shared parent group first.")
    if "transform" in inline_style(path):
        raise ValueError(f"{name}: convert the CSS transform to an SVG transform attribute.")
    if any(child.nodeType == Node.ELEMENT_NODE and child.localName.startswith("animate")
           for child in path.childNodes):
        raise ValueError(f"{name}: convert animated geometry to a static centerline first.")
    width = args.width
    if width is None:
        raw = prop(path, "stroke-width", "1").removesuffix("px")
        try:
            width = float(raw)
        except ValueError:
            raise ValueError(f"{name}: supply --width in local SVG units.") from None
    if not math.isfinite(width) or width <= 0:
        raise ValueError(f"{name}: width must be positive and finite.")
    unit = args.unit if args.unit is not None else width/7
    # The master illustrations flattened their curves in the source coordinate
    # system. Automatic mode scales that tolerance with the individual brush.
    flatten_unit = 1. if args.unit is not None else unit
    alpha = prop(path,"stroke-opacity","1")
    opacity = float(alpha[:-1])/100 if alpha.endswith("%") else float(alpha)
    if not (0 < opacity <= 1):
        raise ValueError(f"{name}: specify a visible numeric stroke-opacity.")
    parent = path.parentNode
    attrs = {"id": name + "-pencil", "data-pencil-for": name, "aria-hidden": "true",
             "fill": "none", "stroke-linejoin": "round", "stroke-linecap": "round",
             "marker-start": "none", "marker-mid": "none", "marker-end": "none",
             "opacity": f"{opacity:.5g}", "stroke-opacity": "1", "pointer-events":"none"}
    for key in ("transform","visibility","display"):
        val = prop(path,key,"",False)
        if val:
            attrs[key] = val
    texture = svg_element(parent,"g",attrs)
    parent.insertBefore(texture,path.nextSibling)
    styles(path,stroke=ink(color,"#76A2B2"),**{"stroke-width":f"{.9*width:.6g}",
           "stroke-opacity":f"{.67*opacity:.5g}","stroke-linecap":"round","stroke-linejoin":"round"})
    strands = [[] for _ in profile]
    for samples, normals, distances, terminals, closed, embedded in sample_geometry(path.getAttribute("d"),unit,flatten_unit):
        bend = bend_field(samples,distances,width,closed,embedded,args.bend_pull)
        for index, strand in enumerate(strands):
            strand.append(pencil_pass(samples,normals,distances,profile,index,terminals,closed,embedded,bend,width,unit,args,rng))
    if not strands[0]:
        raise ValueError(f"{name}: no nonzero-length contours.")
    for strand, (_, weight, swatch) in zip(strands, profile):
        strand_color = ink(color,swatch)
        if args.sharpness:
            paint = {"fill":strand_color,"fill-opacity":".82","stroke":"none"}
        else:
            paint = {"stroke":strand_color,"stroke-width":f"{weight*unit:.7g}","stroke-opacity":".82"}
        texture.appendChild(svg_element(texture,"path",{"d":" ".join(strand), **paint}))


def render_svg(source, args):
    """Return the original SVG with editable strokes, accepting a filename or XML stream."""
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", args.color):
        raise ValueError("--color must be a six-digit hex color, such as #4A8198.")
    if not math.isfinite(args.sharpness) or not 0 <= args.sharpness <= 1:
        raise ValueError("--sharpness must be a finite number between 0 and 1.")
    if not math.isfinite(args.convergence) or not 0 <= args.convergence <= 1:
        raise ValueError("--convergence must be a finite number between 0 and 1.")
    if not math.isfinite(args.bend_pull) or not 0 <= args.bend_pull <= 1:
        raise ValueError("--bend-pull must be a finite number between 0 and 1.")
    if args.unit is not None and (not math.isfinite(args.unit) or args.unit<=0):
        raise ValueError("--unit must be a positive finite number.")
    if args.seed<0:
        raise ValueError("--seed must be a nonnegative integer.")
    if not 1 <= args.strands <= 21:
        raise ValueError("--strands must be an integer from 1 to 21.")
    profile = strand_profile(args.strands)
    rng = np.random.default_rng(args.seed)
    local_colors = {}
    for spec in args.path_color:
        name, sep, value = spec.rpartition("=")
        if not sep or name not in args.id or not re.fullmatch(r"#[0-9a-fA-F]{6}",value):
            raise ValueError(f"{spec}: expected --path-color SELECTED_ID=#RRGGBB.")
        local_colors[name] = value
    doc = minidom.parse(source)
    root = doc.documentElement
    if root.namespaceURI != SVG or root.localName != "svg":
        raise ValueError("Expected a namespaced SVG document.")
    if doc.getElementsByTagNameNS(SVG,"style") or any(
            n.nodeType == Node.PROCESSING_INSTRUCTION_NODE and n.target == "xml-stylesheet"
            for n in doc.childNodes):
        raise ValueError("Use inline styles or SVG presentation attributes before applying pencil strokes.")
    found = {}
    for el in doc.getElementsByTagName("*"):
        if el.hasAttribute("id"):
            found.setdefault(el.getAttribute("id"),[]).append(el)
    references = {el.getAttribute("href") or el.getAttributeNS("http://www.w3.org/1999/xlink","href")
                  for el in doc.getElementsByTagNameNS(SVG,"use")}
    selected = {}
    for name in dict.fromkeys(args.id):
        match = found.get(name,[])
        if len(match)!=1 or match[0].namespaceURI!=SVG or match[0].localName not in ("path","g"):
            raise ValueError(f"{name}: expected one matching SVG path or group.")
        selected[match[0]] = name
    touched = set()
    counters = {}
    for el in list(doc.getElementsByTagNameNS(SVG,"path")):
        ancestor = el
        owners = []
        while ancestor.nodeType==Node.ELEMENT_NODE:
            if ancestor in selected:
                owners.append(selected[ancestor])
            ancestor = ancestor.parentNode
        if not owners or (el not in selected and not solid_centerline(el)):
            continue
        owner = owners[0]
        original_id = el.getAttribute("id")
        if not original_id:
            sequence = counters.get(owner,0)+1
            while f"{owner}-line-{sequence}" in found:
                sequence += 1
            counters[owner] = sequence
            original_id = f"{owner}-line-{sequence}"
            el.setAttribute("id",original_id)
            found[original_id] = [el]
        if "#"+original_id in references:
            raise ValueError(f"{original_id}: expand use-instances of this path before texturing.")
        if original_id+"-pencil" in found:
            raise ValueError(f"{original_id}: texture ID already exists. Start from the clean SVG.")
        color = next((local_colors[k] for k in owners if k in local_colors),args.color)
        decorate(el,args,color,rng,profile)
        touched.update(owners)
    missing = set(selected.values())-touched
    if missing:
        raise ValueError("No eligible centerlines in "+", ".join(sorted(missing)))
    return doc.toxml(encoding="utf-8")


def convert(args):
    if args.output.exists() or args.input.resolve() == args.output.resolve():
        raise ValueError("Choose a new output filename. Existing files are preserved.")
    result = render_svg(str(args.input), args)
    # Link a complete temporary file into place exclusively, including during parallel runs.
    with tempfile.NamedTemporaryFile(dir=args.output.parent, prefix=".pencil-", delete=False) as tmp:
        filename = tmp.name
    try:
        Path(filename).write_bytes(result)
        os.link(filename,args.output)
    finally:
        os.unlink(filename)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--id", required=True, action="append", help="Centerline path or group ID. Repeat to select multiple. Filled paths in selected groups are left intact.")
    cli.add_argument("--width", type=float, help="Pencil envelope width in the path's own units (default: original stroke width).")
    cli.add_argument("--strands", type=int, default=len(PASSES), metavar="1..21",
                     help="Number of editable pencil strands per centerline, in addition to the base stroke (default: 7).")
    cli.add_argument("--color", default=MAIN_COLOR, help="Main pencil hue (default: original blue-gray #4A8198).")
    cli.add_argument("--path-color", action="append", default=[], metavar="ID=#RRGGBB",
                     help="Override the color of a selected path or group. The nearest override wins.")
    cli.add_argument("--unit",type=float,help="Local SVG units per pencil drawing unit (default: each path width / 7). To reproduce a scaled source drawing use 1/s for its uniform scale s.")
    cli.add_argument("--convergence", type=float, default=.5, metavar="0..1",
                     help="Strand spread: 0 loose (1.8x offset), .5 original (1x), 1 concentrated (0.2x).")
    cli.add_argument("--bend-pull", type=float, default=.25, metavar="0..1",
                     help="Local inward tuck on tight turns (default: .25). Zero restores the untucked texture.")
    cli.add_argument("--sharpness", type=float, default=0., metavar="0..1",
                     help="0 keeps native round strokes. Higher values make finer, longer tapered tips.")
    cli.add_argument("--seed", type=int, default=17)
    args = cli.parse_args()
    try:
        convert(args)
    except (OSError, ValueError, KeyError, IndexError, ExpatError) as error:
        cli.exit(2, f"pencil_strokes: {error}\n")


if __name__ == "__main__":
    main()
