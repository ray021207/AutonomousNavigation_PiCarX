"""A guided topological map; names/regions may be arbitrary and overlap.

A node denotes a stationary viewpoint, not the location of an object's center.
An edge denotes a previously verified directed connection, not a guarantee of
current obstacle clearance. No metric floorplan or live SLAM is implied.
"""
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path, PurePosixPath, PureWindowsPath


def normalize(value):
    if not isinstance(value, str):
        raise TypeError("Expected text")
    result = " ".join(value.casefold().split())
    if not result:
        raise ValueError("Empty text")
    return result


def terms(values):
    if isinstance(values, str):
        raise TypeError("Expected an iterable, not a single string")
    return tuple(dict.fromkeys(normalize(value) for value in values))


def _positive(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


@dataclass(frozen=True)
class Viewpoint:
    id: str
    labels: tuple[str, ...] = ()
    images: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    cost: float


class SemanticMap:
    def __init__(self):
        self.nodes = {}
        self.edges = {}

    def add_viewpoint(self, node_id, labels=(), images=(), note=""):
        node_id = normalize(node_id)
        if node_id in self.nodes:
            raise ValueError(f"Duplicate viewpoint {node_id!r}")
        if isinstance(images, str):
            raise TypeError("Images must be a sequence of paths")
        paths = []
        for image in images:
            # JSON maps must travel between Windows and Linux/Pi.
            raw = str(image)
            win = PureWindowsPath(raw)
            posix = PurePosixPath(raw.replace(chr(92), "/"))
            if win.drive or win.root or posix.is_absolute() or ".." in posix.parts or not posix.parts:
                raise ValueError("Use relative image paths inside the map directory")
            paths.append(posix.as_posix())
        paths = tuple(paths)
        if not isinstance(note, str):
            raise TypeError("Expected textual note")
        self.nodes[node_id] = Viewpoint(node_id, terms(labels), paths, note)

    def connect(self, source, target, cost=1, *, confirmed=False):
        source, target = normalize(source), normalize(target)
        if confirmed is not True:
            raise ValueError("Only add an independently confirmed route")
        if source not in self.nodes or target not in self.nodes:
            raise KeyError("Both endpoints must exist")
        if source == target or not _positive(cost):
            raise ValueError("Require distinct endpoints and positive finite cost")
        if (source, target) in self.edges:
            raise ValueError("Duplicate edge")
        self.edges[source, target] = Edge(source, target, float(cost))

    def match(self, text):
        """Exact known labels or node IDs, not an AI confidence decision."""
        text = normalize(text)
        return tuple(node.id for node in self.nodes.values()
                     if node.id == text or text in node.labels)

    def neighbors(self, source):
        return tuple(edge for edge in self.edges.values() if edge.source == source)

    def to_dict(self):
        return {"version": 1,
                "viewpoints": [asdict(n) for n in self.nodes.values()],
                "confirmed_edges": [asdict(e) for e in self.edges.values()]}

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(self.to_dict(), indent=2, allow_nan=False),
                             encoding="utf-8")
        temporary.replace(path)

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("version") != 1:
            raise ValueError("Unsupported map version")
        result = cls()
        for node in data["viewpoints"]:
            result.add_viewpoint(node["id"], node["labels"], node["images"],
                                 node.get("note", ""))
        for edge in data["confirmed_edges"]:
            result.connect(edge["source"], edge["target"], edge["cost"],
                           confirmed=True)
        return result
