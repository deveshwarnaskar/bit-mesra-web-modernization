"""Constants and registries for deterministic URL classification (CRAWL-014).

Defines the template junk quarantine candidate filenames (MASTER_SPEC 11.9)
and known route families (MASTER_SPEC 11.10).
"""

from __future__ import annotations

TEMPLATE_JUNK_FILENAMES: frozenset[str] = frozenset(
    {
        "teachers.html",
        "teachers-single.html",
        "shop.html",
        "shop-details.html",
        "cart.html",
        "blog.html",
        "blog-details.html",
        "gallery.html",
        "gallery2.html",
        "gallery3.html",
        "courses.html",
        "courses2.html",
        "courses-details.html",
        "events.html",
        "events-details.html",
        "index2.html",
        "index3.html",
        "index4.html",
        "error-404.html",
    }
)

KNOWN_ROUTE_FAMILIES: frozenset[str] = frozenset(
    {
        "edudepartment",
        "show",
        "Other-Department-Pages",
        "content",
        "course",
        "view",
        "achievement",
        "Show_profile",
        "Visit-Other-Department",
        "campus",
        "admission",
        "publication",
        "tender",
        "Show_Events",
        "Show",
        "Show_edu_news",
        "search",
        "edudept",
        "updates",
        "downloads",
        "events",
        "Show_Brochure_Details",
        "display",
        "Content",
        "Other_Department_Pages",
    }
)

__all__ = [
    "KNOWN_ROUTE_FAMILIES",
    "TEMPLATE_JUNK_FILENAMES",
]
