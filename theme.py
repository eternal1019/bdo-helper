"""主題：黑色版（預設，深色底 + 金色強調）與亮色暖金版可切換。"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

LIGHT = {
    "bg": "#FFF7E8", "ink": "#3B2F1E", "accent": "#F59E0B",
    "dark_accent": "#92400E", "field": "#FFFFFF", "border": "#FCD34D",
    "summary_bg": "#FFE9A8", "summary_ink": "#7C2D12",
    "compare_bg": "#E0F2FE", "compare_ink": "#0C4A6E",
    "heading_bg": "#FDE68A", "selected": "#FDBA74", "tab_bg": "#FDE68A",
    "tab_selected": "#FFFFFF",
}
DARK = {
    "bg": "#1E2126", "ink": "#E8E6E1", "accent": "#D9A441",
    "dark_accent": "#E3C078", "field": "#262B33", "border": "#3A414D",
    "summary_bg": "#2E2B1E", "summary_ink": "#EBD9A8",
    "compare_bg": "#1F2E38", "compare_ink": "#B9D6E4",
    "heading_bg": "#2B3038", "selected": "#4A3F22", "tab_bg": "#262B33",
    "tab_selected": "#1E2126",
}


def apply_theme(root: tk.Tk, dark: bool = True) -> None:
    c = DARK if dark else LIGHT
    root.configure(bg=c["bg"])
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    font = "Microsoft JhengHei UI"
    style.configure(".", font=(font, 11), background=c["bg"], foreground=c["ink"])
    style.configure("TFrame", background=c["bg"])
    style.configure("TLabel", background=c["bg"], foreground=c["ink"])
    style.configure("TCheckbutton", background=c["bg"], foreground=c["ink"])
    style.map("TCheckbutton", background=[("active", c["bg"])])
    style.configure("TButton", background=c["field"], foreground=c["ink"],
                    bordercolor=c["border"])
    style.map("TButton", background=[("active", c["heading_bg"])])
    style.configure("Header.TLabel", font=(font, 18, "bold"),
                    background=c["bg"], foreground=c["dark_accent"])
    style.configure("TLabelframe", background=c["bg"], bordercolor=c["accent"],
                    relief="solid", borderwidth=1)
    style.configure("TLabelframe.Label", background=c["bg"],
                    foreground=c["dark_accent"], font=(font, 11, "bold"))
    style.configure("TEntry", fieldbackground=c["field"], foreground=c["ink"],
                    bordercolor=c["border"], insertcolor=c["ink"])
    style.configure("TCombobox", fieldbackground=c["field"], foreground=c["ink"],
                    background=c["field"], bordercolor=c["border"])
    style.map("TCombobox", fieldbackground=[("readonly", c["field"])],
              foreground=[("readonly", c["ink"])])
    style.configure(
        "Accent.TButton", font=(font, 13, "bold"), background=c["accent"],
        foreground="#1C1005" if dark else "#FFFFFF",
        bordercolor="#D97706", padding=(22, 8),
    )
    style.map("Accent.TButton", background=[("active", "#D97706"), ("pressed", "#B45309")])
    style.configure("Summary.TLabel", background=c["summary_bg"],
                    foreground=c["summary_ink"], font=(font, 12, "bold"), padding=10)
    style.configure("Compare.TLabel", background=c["compare_bg"],
                    foreground=c["compare_ink"], padding=10)
    style.configure(
        "Treeview", rowheight=30, background=c["field"],
        fieldbackground=c["field"], foreground=c["ink"], bordercolor=c["border"],
    )
    style.configure("Treeview.Heading", background=c["heading_bg"],
                    foreground=c["dark_accent"], font=(font, 11, "bold"))
    style.map("Treeview", background=[("selected", c["selected"])])
    style.configure("TNotebook", background=c["bg"], bordercolor=c["border"])
    style.configure("TNotebook.Tab", background=c["tab_bg"],
                    foreground=c["dark_accent"], font=(font, 12, "bold"),
                    padding=(20, 10))
    style.map("TNotebook.Tab", background=[("selected", c["tab_selected"])])
    style.configure("TProgressbar", background=c["accent"],
                    troughcolor=c["field"], bordercolor=c["border"])
