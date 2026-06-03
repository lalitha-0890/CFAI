"""
WasteWise Hyderabad - Simple Waste Classifier
============================================
Run with: python wastewise_simple.py

Requirements:
  pip install Pillow

No API keys. No internet. Just Python + Pillow.
Classifies waste by: filename keywords + dominant color detection
"""

import tkinter as tk
from tkinter import filedialog, ttk
import os

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ---------------------------------------------------------------------------
# Waste rules database
# ---------------------------------------------------------------------------
WASTE_RULES = {
    "recyclable": {
        "keywords": ["bottle", "plastic", "can", "tin", "metal", "glass", "paper",
                     "cardboard", "box", "carton", "bag", "wrapper", "foil", "jar",
                     "cup", "container", "newspaper", "magazine", "aluminium"],
        "emoji": "♻️",
        "bin_color": "BLUE BIN",
        "tip": "Rinse before recycling. Remove caps and lids.",
        "hyderabad": "GHMC Blue Bin or Green Hyderabad, Kukatpally\nPhone: 040-23001234",
        "color": "#1565C0",
        "bg": "#e3f2fd",
    },
    "biodegradable": {
        "keywords": ["food", "fruit", "vegetable", "banana", "peel", "leaf", "leaves",
                     "grass", "garden", "kitchen", "organic", "compost", "rice", "bread",
                     "onion", "mango", "coconut", "flower", "plant", "egg"],
        "emoji": "🌿",
        "bin_color": "GREEN BIN",
        "tip": "Compost at home or hand to GHMC green vehicle.",
        "hyderabad": "GHMC Green Bin or Bio-compost Plant, LB Nagar\nPhone: 040-24020789",
        "color": "#2E7D32",
        "bg": "#e8f5e9",
    },
    "hazardous": {
        "keywords": ["battery", "batteries", "chemical", "paint", "medicine", "drug",
                     "pesticide", "bleach", "acid", "oil", "motor", "spray", "aerosol",
                     "poison", "toxic", "bulb", "tube", "cfl", "thermometer"],
        "emoji": "☢️",
        "bin_color": "RED BIN",
        "tip": "Never mix with regular waste. Handle with gloves.",
        "hyderabad": "TSPCB Hazardous Facility, Patancheru\nPhone: 040-23227007",
        "color": "#C62828",
        "bg": "#ffebee",
    },
    "e-waste": {
        "keywords": ["phone", "mobile", "laptop", "computer", "keyboard", "mouse",
                     "charger", "cable", "wire", "tv", "monitor", "tablet", "electronic",
                     "circuit", "board", "device", "gadget", "remote", "camera",
                     "headphone", "earphone", "printer", "router", "modem"],
        "emoji": "📱",
        "bin_color": "ORANGE BIN",
        "tip": "Contains toxic metals. Never burn or crush.",
        "hyderabad": "E-Parisaraa, Secunderabad (040-27803090)\nor Ramky Enviro, Uppal (040-27200100)",
        "color": "#E65100",
        "bg": "#fff3e0",
    },
}

RECYCLING_CENTERS = [
    ("GHMC Recycling – Jubilee Hills",  "Recyclable, E-waste",         "040-23225678"),
    ("E-Parisaraa – Secunderabad",      "E-waste, Hazardous",          "040-27803090"),
    ("Green Hyderabad – Kukatpally",    "Recyclable, Biodegradable",   "040-23001234"),
    ("Ramky Enviro – Uppal",            "Hazardous, E-waste",          "040-27200100"),
    ("GHMC Dry Waste – Ameerpet",       "Recyclable",                  "040-23225000"),
    ("Saahas Zero Waste – Madhapur",    "Recyclable, Biodegradable",   "040-40171234"),
    ("TSPCB – Patancheru",              "Hazardous, E-waste",          "040-23227007"),
    ("Bio-compost Plant – LB Nagar",    "Biodegradable",               "040-24020789"),
]

# ---------------------------------------------------------------------------
# Classification logic (no ML, no API)
# ---------------------------------------------------------------------------

def get_dominant_color(image_path):
    """Detect dominant color family using average RGB of the image."""
    if not PIL_AVAILABLE:
        return "unknown"
    try:
        img = Image.open(image_path).convert("RGB")
        img = img.resize((40, 40))          # shrink for speed
        pixels = list(img.getdata())
        r = sum(p[0] for p in pixels) / len(pixels)
        g = sum(p[1] for p in pixels) / len(pixels)
        b = sum(p[2] for p in pixels) / len(pixels)

        if r > 160 and g < 100 and b < 100:   return "red"
        if g > 130 and r < 140 and b < 120:   return "green"
        if b > 130 and r < 120 and g < 130:   return "blue"
        if r > 160 and g > 130 and b < 80:    return "yellow"
        if r > 160 and g > 90 and b < 90:     return "orange"
        return "mixed"
    except Exception:
        return "unknown"


def classify_by_filename(filepath):
    """Score each category by how many keywords appear in the filename."""
    name = os.path.basename(filepath).lower()
    name = os.path.splitext(name)[0].replace("_", " ").replace("-", " ")
    scores = {cat: 0 for cat in WASTE_RULES}
    for cat, rules in WASTE_RULES.items():
        for kw in rules["keywords"]:
            if kw in name:
                scores[cat] += 1
    best = max(scores, key=scores.get)
    return best, scores[best]


def classify_waste(filepath):
    """
    Final classification combining filename keywords + color.
    Returns (category, confidence_label, dominant_color)
    """
    cat, score = classify_by_filename(filepath)
    dom_color = get_dominant_color(filepath)

    color_to_cat = {
        "green":  "biodegradable",
        "red":    "hazardous",
        "orange": "e-waste",
        "blue":   "recyclable",
    }

    if score >= 2:
        confidence = "High"
    elif score == 1:
        confidence = "Medium"
    elif dom_color in color_to_cat:
        cat = color_to_cat[dom_color]
        confidence = "Low (colour-based guess)"
    else:
        confidence = "Low (default)"

    return cat, confidence, dom_color


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

class WasteWiseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("♻️ WasteWise Hyderabad")
        self.root.geometry("860x640")
        self.root.configure(bg="#f0faf5")

        self.score = 0
        self.scans = 0
        self.current_path = None

        self._header()
        self._score_bar()
        self._tabs()

    # ── Layout pieces ────────────────────────────────────────────────────────

    def _header(self):
        f = tk.Frame(self.root, bg="#1a7a4a", pady=10)
        f.pack(fill="x")
        tk.Label(f, text="♻️  WasteWise Hyderabad", font=("Arial", 18, "bold"),
                 bg="#1a7a4a", fg="white").pack()
        tk.Label(f, text="Smart Waste Classifier  —  No API Key Required",
                 font=("Arial", 10), bg="#1a7a4a", fg="#a8e6c8").pack()

    def _score_bar(self):
        self.score_bar = tk.Frame(self.root, bg="#c8f0dc", pady=5)
        self.score_bar.pack(fill="x")
        self.score_lbl = tk.Label(
            self.score_bar,
            text="Score: 0 pts  |  Scans: 0  |  Level: Beginner 🌱",
            font=("Arial", 10, "bold"), bg="#c8f0dc", fg="#085041"
        )
        self.score_lbl.pack()

    def _tabs(self):
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=10, pady=8)

        t1 = tk.Frame(nb, bg="#f0faf5"); nb.add(t1, text="📸  Classify Waste")
        t2 = tk.Frame(nb, bg="#f0faf5"); nb.add(t2, text="🗺️  Recycling Centres")
        t3 = tk.Frame(nb, bg="#f0faf5"); nb.add(t3, text="📋  Waste Guide")

        self._classify_tab(t1)
        self._centres_tab(t2)
        self._guide_tab(t3)

    # ── Tab 1: Classify ──────────────────────────────────────────────────────

    def _classify_tab(self, parent):
        left = tk.Frame(parent, bg="#f0faf5", width=300)
        left.pack(side="left", fill="y", padx=14, pady=14)
        left.pack_propagate(False)

        right = tk.Frame(parent, bg="white", relief="groove", bd=1)
        right.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=14)

        # Preview box
        self.preview_box = tk.Label(
            left, text="📁\n\nNo image selected",
            bg="#ddeedd", font=("Arial", 11), fg="#555",
            width=32, height=10, relief="solid", bd=1
        )
        self.preview_box.pack(fill="x")

        tk.Button(
            left, text="📂  Browse Image", font=("Arial", 11, "bold"),
            bg="#1a7a4a", fg="white", relief="flat", pady=7, cursor="hand2",
            command=self.browse
        ).pack(fill="x", pady=(10, 4))

        self.classify_btn = tk.Button(
            left, text="🔍  Classify Waste", font=("Arial", 11, "bold"),
            bg="#2196F3", fg="white", relief="flat", pady=7, cursor="hand2",
            state="disabled", command=self.classify
        )
        self.classify_btn.pack(fill="x", pady=4)

        self.fname_lbl = tk.Label(left, text="No file chosen", font=("Arial", 9),
                                  bg="#f0faf5", fg="#888", wraplength=270)
        self.fname_lbl.pack(pady=4)

        tk.Label(
            left,
            text="💡 Tip: Name your image file with the\nitem name for best results.\n\nExamples:\n  banana_peel.jpg  →  biodegradable\n  old_phone.png    →  e-waste\n  plastic_bottle   →  recyclable",
            font=("Arial", 9), bg="#fffbea", fg="#7a5200",
            relief="solid", bd=1, padx=10, pady=10,
            wraplength=265, justify="left"
        ).pack(fill="x", pady=(12, 0))

        # Result panel
        tk.Label(right, text="Classification Result",
                 font=("Arial", 13, "bold"), bg="white", fg="#222").pack(pady=(16, 4))

        self.res_cat = tk.Label(right, text="—", font=("Arial", 24, "bold"),
                                bg="white", fg="#1a7a4a")
        self.res_cat.pack()

        self.res_bin = tk.Label(right, text="", font=("Arial", 11, "bold"),
                                bg="white", fg="#444")
        self.res_bin.pack(pady=2)

        self.res_conf = tk.Label(right, text="", font=("Arial", 10),
                                 bg="white", fg="#666")
        self.res_conf.pack()

        self.res_color = tk.Label(right, text="", font=("Arial", 10),
                                  bg="white", fg="#999")
        self.res_color.pack()

        tk.Frame(right, bg="#e0e0e0", height=1).pack(fill="x", padx=18, pady=10)

        tk.Label(right, text="Disposal Tip", font=("Arial", 10, "bold"),
                 bg="white", fg="#333").pack(anchor="w", padx=18)
        self.res_tip = tk.Label(right, text="", font=("Arial", 10),
                                bg="#fffbea", fg="#7a5200", wraplength=340,
                                justify="left", padx=10, pady=8, relief="solid", bd=1)
        self.res_tip.pack(fill="x", padx=18, pady=4)

        tk.Label(right, text="Nearest Centre — Hyderabad",
                 font=("Arial", 10, "bold"), bg="white", fg="#333").pack(anchor="w", padx=18, pady=(6, 0))
        self.res_centre = tk.Label(right, text="", font=("Arial", 10),
                                   bg="#e8f5e9", fg="#1b5e20", wraplength=340,
                                   justify="left", padx=10, pady=8, relief="solid", bd=1)
        self.res_centre.pack(fill="x", padx=18, pady=4)

    def browse(self):
        path = filedialog.askopenfilename(
            title="Select a waste image",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"), ("All", "*.*")]
        )
        if not path:
            return
        self.current_path = path
        self.fname_lbl.config(text=os.path.basename(path))
        self.classify_btn.config(state="normal")
        self._preview(path)

    def _preview(self, path):
        if PIL_AVAILABLE:
            try:
                img = Image.open(path)
                img.thumbnail((280, 190))
                photo = ImageTk.PhotoImage(img)
                self.preview_box.config(image=photo, text="")
                self.preview_box.image = photo
                return
            except Exception:
                pass
        self.preview_box.config(text=f"📁\n{os.path.basename(path)}", image="")

    def classify(self):
        if not self.current_path:
            return

        cat, conf, dom_color = classify_waste(self.current_path)
        rules = WASTE_RULES[cat]

        pts = {"High": 10, "Medium": 7}.get(conf, 4)
        self.score += pts
        self.scans += 1

        self.res_cat.config(text=f"{rules['emoji']}  {cat.upper()}", fg=rules["color"])
        self.res_bin.config(text=f"→ Put in {rules['bin_color']}   (+{pts} pts)")
        self.res_conf.config(text=f"Confidence: {conf}")
        self.res_color.config(text=f"Dominant colour in image: {dom_color}")
        self.res_tip.config(text=rules["tip"])
        self.res_centre.config(text=rules["hyderabad"])

        level = ("Beginner 🌱"   if self.score < 50  else
                 "Eco Warrior 🌿" if self.score < 100 else
                 "Green Hero ♻️"  if self.score < 200 else
                 "Waste Master 🌍")
        self.score_lbl.config(
            text=f"Score: {self.score} pts  |  Scans: {self.scans}  |  Level: {level}"
        )

    # ── Tab 2: Centres ───────────────────────────────────────────────────────

    def _centres_tab(self, parent):
        tk.Label(parent, text="Recycling Centres — Hyderabad",
                 font=("Arial", 13, "bold"), bg="#f0faf5", fg="#1a7a4a").pack(pady=(12, 6))

        frame = tk.Frame(parent, bg="#f0faf5")
        frame.pack(fill="both", expand=True, padx=14, pady=4)

        cols = ("Centre Name", "Accepts", "Phone")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)
        tree.heading("Centre Name", text="Centre Name")
        tree.heading("Accepts",     text="Accepts")
        tree.heading("Phone",       text="Phone")
        tree.column("Centre Name", width=290)
        tree.column("Accepts",     width=220)
        tree.column("Phone",       width=140)

        for i, row in enumerate(RECYCLING_CENTERS):
            tree.insert("", "end", values=row, tags=("even" if i % 2 == 0 else "odd",))
        tree.tag_configure("even", background="#f0faf5")
        tree.tag_configure("odd",  background="#e1f5ee")

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        tk.Label(parent, text="📞 Call ahead to confirm timings before visiting.",
                 font=("Arial", 9), bg="#f0faf5", fg="#888").pack(pady=6)

    # ── Tab 3: Guide ─────────────────────────────────────────────────────────

    def _guide_tab(self, parent):
        tk.Label(parent, text="Waste Category Guide",
                 font=("Arial", 13, "bold"), bg="#f0faf5", fg="#1a7a4a").pack(pady=(12, 4))

        canvas = tk.Canvas(parent, bg="#f0faf5", highlightthickness=0)
        vsb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        sf = tk.Frame(canvas, bg="#f0faf5")
        sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=sf, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True, padx=14)
        vsb.pack(side="right", fill="y")

        for cat, rules in WASTE_RULES.items():
            card = tk.Frame(sf, bg=rules["bg"], relief="solid", bd=1)
            card.pack(fill="x", pady=6, padx=6)

            tk.Label(
                card,
                text=f"{rules['emoji']}  {cat.upper()}  —  {rules['bin_color']}",
                font=("Arial", 12, "bold"), bg=rules["bg"], fg=rules["color"]
            ).pack(anchor="w", padx=12, pady=(8, 2))

            examples = ", ".join(rules["keywords"][:9])
            tk.Label(
                card, text=f"Examples: {examples}…",
                font=("Arial", 9), bg=rules["bg"], fg="#333",
                wraplength=580, justify="left"
            ).pack(anchor="w", padx=12)

            tk.Label(
                card, text=f"💡  {rules['tip']}",
                font=("Arial", 9), bg=rules["bg"], fg="#555",
                wraplength=580, justify="left"
            ).pack(anchor="w", padx=12, pady=(2, 8))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = WasteWiseApp(root)
    root.mainloop()
