from __future__ import annotations


def export_pptx_deck(*_args, **_kwargs):
    raise RuntimeError(
        "PPTX export requires python-pptx. Install optional export dependencies, then enable this module."
    )

