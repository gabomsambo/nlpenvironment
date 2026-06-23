"""Assemble ParsedItems into a per-disclosure tree, compute E/D codes, expose row nodes."""
from __future__ import annotations
from dataclasses import dataclass, field

from .models import ParsedItem


@dataclass
class Node:
    disclosure: str
    band: str
    marker: str               # e.g. "a.", "i.", "2.2.1"
    text: str
    code: str                 # column E, e.g. "GRI-303-2-a.-i."
    ref_paragraph: str        # column D, e.g. "GRI-303-2"
    source_page: str
    parent: "Node | None" = None
    children: list = field(default_factory=list)
    group: "Group | None" = None


@dataclass
class Group:
    """All obligations of one (disclosure, band-cluster) sharing a lead-in sentence."""
    disclosure: str
    band: str
    intro: str                       # the "...report the following information:" line
    intro_marker: str | None = None  # e.g. "1.2" / "2.2" for recommendation lead-ins
    tops: list = field(default_factory=list)   # top-level Nodes

    @property
    def intro_text(self) -> str:
        return (f"{self.intro_marker} {self.intro}".strip()
                if self.intro_marker else self.intro)


def _is_numbered(marker: str) -> bool:
    return marker[0].isdigit()


def build_tree(items: list[ParsedItem]):
    """Return (groups, row_nodes) where row_nodes is the ordered list of obligation rows."""
    groups: list[Group] = []
    row_nodes: list[Node] = []

    cur_disc: str | None = None
    cur_group: Group | None = None
    letter_stack: list[Node] = []     # for lettered/roman nesting within a disclosure

    for it in items:
        if it.disclosure != cur_disc:
            cur_disc = it.disclosure
            letter_stack = []
            cur_group = None

        if it.is_intro:
            # Start/refresh the lead-in for the upcoming cluster of clauses.
            cur_group = Group(it.disclosure, it.band, it.text, intro_marker=it.marker)
            groups.append(cur_group)
            continue

        if cur_group is None:   # safety: clause with no preceding intro
            cur_group = Group(it.disclosure, it.band, "")
            groups.append(cur_group)

        ref = f"GRI-{it.disclosure}"
        if _is_numbered(it.marker):
            code = f"{ref}-{it.marker}"
            parent = None
        else:
            while letter_stack and letter_stack[-1].item_x >= it.marker_x:  # type: ignore[attr-defined]
                letter_stack.pop()
            parent = letter_stack[-1] if letter_stack else None
            base = parent.code if parent else ref
            code = f"{base}-{it.marker}"

        node = Node(it.disclosure, it.band, it.marker, it.text, code, ref,
                    it.source_page, parent=parent, group=cur_group)
        node.item_x = it.marker_x  # type: ignore[attr-defined]  # used only during build

        if parent is not None:
            parent.children.append(node)
        else:
            cur_group.tops.append(node)
        if not _is_numbered(it.marker):
            letter_stack.append(node)
        row_nodes.append(node)

    return groups, row_nodes


def top_ancestor(node: Node) -> Node:
    n = node
    while n.parent is not None:
        n = n.parent
    return n


def path_to(node: Node) -> list[Node]:
    """Root-most ancestor ... -> node (inclusive)."""
    chain = []
    n = node
    while n is not None:
        chain.append(n)
        n = n.parent
    return list(reversed(chain))
