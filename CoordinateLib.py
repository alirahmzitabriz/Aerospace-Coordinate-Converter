"""Numeric coordinate-frame transforms for eight aerospace frames.

Angles are in DEGREES. Vectors and matrices use plain Python lists.
No SymPy, symbolic algebra, NumPy, or third-party dependencies.

Frame tree:
    H -> I -> E -> G -> B -> W
                     |    -> A
                     -> V

The forward edge matrices match the original CoordinateLib.py relations.
Reverse transforms use the matrix transpose (rotation inverse).
"""

import math

FRAME_PARENTS = {
    "H": None,
    "I": "H",
    "E": "I",
    "G": "E",
    "B": "G",
    "W": "B",
    "A": "B",
    "V": "G",
}

EDGE_ANGLES = {
    "I": ("epsilon",),
    "E": ("xi",),
    "G": ("longitude", "latitude"),
    "B": ("yaw", "pitch", "roll"),
    "W": ("alpha", "beta"),
    "A": ("alpha_total", "aero_roll"),
    "V": ("heading", "flight_path"),
}

ANGLE_NAMES = (
    "epsilon", "xi", "longitude", "latitude", "yaw", "pitch", "roll",
    "alpha", "beta", "alpha_total", "aero_roll", "heading", "flight_path",
)


def _angle(params, name):
    return math.radians(float(params.get(name, 0.0)))


def identity_matrix():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def transpose(matrix):
    return [[matrix[j][i] for j in range(3)] for i in range(3)]


def multiply_matrices(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]


def apply_matrix(matrix, vector):
    if len(vector) != 3:
        raise ValueError("Input vector must contain exactly three components")
    return [sum(matrix[i][j] * float(vector[j]) for j in range(3))
            for i in range(3)]


def forward_matrix(child, params):
    """Matrix transforming components from parent frame into child frame."""
    if child == "I":
        e = _angle(params, "epsilon")
        ce, se = math.cos(e), math.sin(e)
        return [[1.0, 0.0, 0.0], [0.0, ce, -se], [0.0, se, ce]]

    if child == "E":
        x = _angle(params, "xi")
        cx, sx = math.cos(x), math.sin(x)
        return [[cx, -sx, 0.0], [sx, cx, 0.0], [0.0, 0.0, 1.0]]

    if child == "G":
        lon = _angle(params, "longitude")
        lat = _angle(params, "latitude")
        slon, clon = math.sin(lon), math.cos(lon)
        slat, clat = math.sin(lat), math.cos(lat)
        return [
            [-slat * clon, -slat * slon, clat],
            [-slon, clon, 0.0],
            [-clat * clon, -clat * slon, -slat],
        ]

    if child == "B":
        psi = _angle(params, "yaw")
        theta = _angle(params, "pitch")
        phi = _angle(params, "roll")
        cps, sps = math.cos(psi), math.sin(psi)
        cth, sth = math.cos(theta), math.sin(theta)
        cph, sph = math.cos(phi), math.sin(phi)
        return [
            [cth * cps, cth * sps, -sth],
            [sph * sth * cps - cph * sps,
             sph * sth * sps + cph * cps, sph * cth],
            [cph * sth * cps + sph * sps,
             cph * sth * sps - sph * cps, cph * cth],
        ]

    if child == "W":
        alpha = _angle(params, "alpha")
        beta = _angle(params, "beta")
        ca, sa = math.cos(alpha), math.sin(alpha)
        cb, sb = math.cos(beta), math.sin(beta)
        return [
            [ca * cb, sb, sa * cb],
            [-ca * sb, cb, -sa * sb],
            [-sa, 0.0, ca],
        ]

    if child == "A":
        alpha = _angle(params, "alpha_total")
        phi = _angle(params, "aero_roll")
        ca, sa = math.cos(alpha), math.sin(alpha)
        cp, sp = math.cos(phi), math.sin(phi)
        return [
            [ca, sa * sp, sa * cp],
            [0.0, cp, -sp],
            [-sa, ca * sp, ca * cp],
        ]

    if child == "V":
        chi = _angle(params, "heading")
        gamma = _angle(params, "flight_path")
        cc, sc = math.cos(chi), math.sin(chi)
        cg, sg = math.cos(gamma), math.sin(gamma)
        return [
            [cg * cc, cg * sc, -sg],
            [-sc, cc, 0.0],
            [sg * cc, sg * sc, cg],
        ]

    raise ValueError(f"Unknown child frame: {child!r}")


def transformation_route(source, target):
    """Return a unique path along the frame tree, including both endpoints."""
    if source not in FRAME_PARENTS or target not in FRAME_PARENTS:
        raise ValueError(f"Unknown coordinate frame: {source!r} -> {target!r}")

    source_chain = []
    current = source
    while current is not None:
        source_chain.append(current)
        current = FRAME_PARENTS[current]

    target_chain = []
    current = target
    while current is not None:
        target_chain.append(current)
        current = FRAME_PARENTS[current]

    common = next(frame for frame in source_chain if frame in target_chain)
    return (source_chain[:source_chain.index(common) + 1]
            + list(reversed(target_chain[:target_chain.index(common)])))


def required_angles(source, target):
    """Return the UI parameter names needed for this transformation path."""
    route = transformation_route(source, target)
    required = set()
    for start, end in zip(route, route[1:]):
        child = end if FRAME_PARENTS[end] == start else start
        required.update(EDGE_ANGLES[child])
    return required


def transformation_matrix(source, target, params):
    """Return the FINAL 3x3 NUMERICAL rotation matrix source -> target."""
    route = transformation_route(source, target)
    matrix = identity_matrix()
    for start, end in zip(route, route[1:]):
        if FRAME_PARENTS[end] == start:
            step = forward_matrix(end, params)
        else:
            step = transpose(forward_matrix(start, params))
        matrix = multiply_matrices(step, matrix)
    return matrix


def convert_with_matrix(vector, source, target, params):
    """Return (transformed_vector, 3x3_numeric_matrix) from ONE calculation."""
    matrix = transformation_matrix(source, target, params)
    return apply_matrix(matrix, vector), matrix


def convert(vector, source, target, params):
    """Vector-only API for callers that do not need the matrix."""
    return convert_with_matrix(vector, source, target, params)[0]


# Preserve the existing eight-class API without recursive navigation. Each
# class exposes .result and .matrix; previous is accepted for compatibility.
# The direct methods correspond to the original local forward/reverse edges.

class Heliocentric:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "H", target, params)

    def to_child(self, vector, epsilon):
        return apply_matrix(forward_matrix("I", {"epsilon": epsilon}), vector)


class Inertial:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "I", target, params)

    def to_parent(self, vector, epsilon):
        return apply_matrix(transpose(forward_matrix("I", {"epsilon": epsilon})), vector)

    def to_child(self, vector, xi):
        return apply_matrix(forward_matrix("E", {"xi": xi}), vector)


class Earth:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "E", target, params)

    def to_parent(self, vector, xi):
        return apply_matrix(transpose(forward_matrix("E", {"xi": xi})), vector)

    def to_child(self, vector, longitude, latitude):
        return apply_matrix(forward_matrix("G", {
            "longitude": longitude, "latitude": latitude}), vector)


class Geographic:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "G", target, params)

    def to_parent(self, vector, longitude, latitude):
        return apply_matrix(transpose(forward_matrix("G", {
            "longitude": longitude, "latitude": latitude})), vector)

    def to_child(self, vector, yaw, pitch, roll):
        return apply_matrix(forward_matrix("B", {
            "yaw": yaw, "pitch": pitch, "roll": roll}), vector)

    def to_flight_path(self, vector, heading, flight_path):
        return apply_matrix(forward_matrix("V", {
            "heading": heading, "flight_path": flight_path}), vector)


class Body:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "B", target, params)

    def to_parent(self, vector, yaw, pitch, roll):
        return apply_matrix(transpose(forward_matrix("B", {
            "yaw": yaw, "pitch": pitch, "roll": roll})), vector)

    def to_child(self, vector, alpha, beta):
        return apply_matrix(forward_matrix("W", {
            "alpha": alpha, "beta": beta}), vector)

    def to_missile(self, vector, alpha_total, aero_roll):
        return apply_matrix(forward_matrix("A", {
            "alpha_total": alpha_total, "aero_roll": aero_roll}), vector)


class WindAircraft:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "W", target, params)

    def to_parent(self, vector, alpha, beta):
        return apply_matrix(transpose(forward_matrix("W", {
            "alpha": alpha, "beta": beta})), vector)


class WindMissile:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "A", target, params)

    def to_parent(self, vector, alpha_total, aero_roll):
        return apply_matrix(transpose(forward_matrix("A", {
            "alpha_total": alpha_total, "aero_roll": aero_roll})), vector)


class FlightPath:
    def __init__(self, vector, target, params, previous=None):
        self.result, self.matrix = convert_with_matrix(vector, "V", target, params)

    def to_parent(self, vector, heading, flight_path):
        return apply_matrix(transpose(forward_matrix("V", {
            "heading": heading, "flight_path": flight_path})), vector)
