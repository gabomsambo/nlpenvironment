"""Columns G..J — the same requirement text at 4 increasing levels of granularity.

This is a deliberately simple, explicit rule. The gold sheet's
G..J are partly hand-made (J is sometimes truncated / includes the intro), so exact
match here is NOT expected — the diff harness quantifies the gap for stakeholder review.

Rule:
  G (Metric 1) = the WHOLE band block: lead-in + every clause in the group, nested.
  H (Metric 2) = the top-level branch containing this leaf (its top ancestor + all
                 descendants), prefixed with the lead-in.
  I (Metric 3) = the path from the top ancestor down to this leaf, each clause's own
                 text only (no sibling branches), prefixed with the lead-in.
  J (Metric 4) = this leaf's own clause text only.
"""
from __future__ import annotations

from .tree_build import Node, Group, top_ancestor, path_to


def _self(node: Node) -> str:
    return f"{node.marker} {node.text}".strip()


def _full(node: Node) -> str:
    parts = [_self(node)]
    for c in node.children:
        parts.append(_full(c))
    return "\n".join(parts)


def _with_intro(group: Group, body: str) -> str:
    intro = group.intro_text
    return f"{intro}\n{body}" if intro else body


def metrics_g_to_j(leaf: Node) -> tuple[str, str, str, str]:
    group = leaf.group
    # G — whole block
    g_body = "\n".join(_full(t) for t in group.tops) if group else _full(leaf)
    g = _with_intro(group, g_body) if group else g_body
    # H — top-level branch (full)
    top = top_ancestor(leaf)
    h = _with_intro(group, _full(top)) if group else _full(top)
    # I — path top..leaf, self only
    chain = "\n".join(_self(n) for n in path_to(leaf))
    i = _with_intro(group, chain) if group else chain
    # J — atomic leaf
    j = _self(leaf)
    return g, h, i, j
