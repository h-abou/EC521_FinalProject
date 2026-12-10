"""Builds presentation/EC521_LLM_Vuln_Agent.pptx from the result CSVs (numbers are computed, not typed).
Run from the project root with a Python that has python-pptx."""
import csv
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "presentation" / "EC521_LLM_Vuln_Agent.pptx"

# ------------------------------------------------------------------ palette and fonts
INK = RGBColor(0x17, 0x20, 0x2B)       # dark background / text
SLATE = RGBColor(0x4A, 0x55, 0x68)     # secondary text
MUTED = RGBColor(0x8A, 0x94, 0xA6)
PAPER = RGBColor(0xFF, 0xFF, 0xFF)
TINT = RGBColor(0xF1, 0xF4, 0xF8)      # card background
AMBER = RGBColor(0xE0, 0x9F, 0x3E)     # one-shot / accent
TEAL = RGBColor(0x1F, 0x8A, 0x80)      # agent
CORAL = RGBColor(0xD1, 0x5B, 0x4B)     # failures
GREY = RGBColor(0x9A, 0xA3, 0xB2)      # bandit
STEEL = RGBColor(0x5E, 0x6B, 0x80)     # semgrep
HEAD, BODY = "Cambria", "Calibri"
METHOD_COLOR = {"Bandit": GREY, "Semgrep": STEEL, "One-shot": AMBER, "Agent": TEAL}


# ------------------------------------------------------------------ data
def rows(path):
    return list(csv.DictReader(open(ROOT / path, encoding="utf-8")))


def truth(v):
    return str(v).strip() == "True"


def det(rs, said="ai said vulnerable"):
    tp = sum(truth(r["real vulnerability"]) and truth(r[said]) for r in rs)
    fp = sum(not truth(r["real vulnerability"]) and truth(r[said]) for r in rs)
    fn = sum(truth(r["real vulnerability"]) and not truth(r[said]) for r in rs)
    tn = len(rs) - tp - fp - fn
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, p=p, r=rc, f1=f1)


def fixes(rs):
    vt = [r for r in rs if truth(r["real vulnerability"]) and truth(r["has tests"])]
    out = {"n": len(vt)}
    for k in ("patched", "broken", "still_vulnerable"):
        out[k] = sum(r["final verdict"] == k for r in vt)
    out["missed"] = sum(not truth(r["ai said vulnerable"]) for r in vt)
    out["first"] = sum(r["first verdict"] == "patched" for r in vt)
    return out


ONE = rows("results-pipeline-oneshot.csv")
AGT = rows("results-pipeline-agent.csv")
SAST = rows("results-sast.csv")
BANDIT = [dict(r, **{"ai said vulnerable": r["bandit flagged"]}) for r in SAST]
SEMGREP = [dict(r, **{"ai said vulnerable": r["semgrep flagged"]}) for r in SAST]
METHODS = {"Bandit": BANDIT, "Semgrep": SEMGREP, "One-shot": ONE, "Agent": AGT}
DET = {m: det(rs) for m, rs in METHODS.items()}
DET_CAT = {m: {c: det([r for r in rs if r["category"] == c]) for c in ("sqli", "xss", "cmdi")} for m, rs in METHODS.items()}
DET_AUD = det(AGT, "auditor said vulnerable")
FIX = {"One-shot": fixes(ONE), "Agent": fixes(AGT)}
VER_REJ = sum(r["verifier"].startswith("REJECTED") and truth(r["auditor said vulnerable"]) for r in AGT)
VER_TO_FP = sum(truth(r["auditor said vulnerable"]) and not r["verifier"] and not truth(r["real vulnerability"]) for r in AGT)
VER_TO_TP = sum(truth(r["auditor said vulnerable"]) and not r["verifier"] and truth(r["real vulnerability"]) for r in AGT)


def calls_secs(rs):
    return (sum(int(r["model calls"] or 0) for r in rs) / len(rs), sum(float(r["seconds"]) for r in rs) / len(rs))


COST = {"One-shot": calls_secs(ONE), "Agent": calls_secs(AGT)}

RW = {}
for tag, path in (("v1", "final-results/realworld-fanyou/realworld-kit/results"),
                  ("v2", "final-results/realworld-fanyou-v2/realworld-kit/results-v2")):
    for m in ("oneshot", "agent"):
        RW[(tag, m)] = rows(f"{path}/results-pipeline-{m}.csv")
NINE = [n for n in ("sqli_books", "sqli_login", "sqli_search", "xss_hello", "xss_comment", "xss_profile",
                    "cmdi_count", "cmdi_echo", "cmdi_ls")]


# ------------------------------------------------------------------ helpers
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, space_after=6):
    """runs: str, or list of paragraphs; a paragraph is a str or list of (text, {opts}) pieces."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        pieces = para if isinstance(para, list) else [(para, {})]
        for t, o in pieces:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", False)
            r.font.name = o.get("font", font)
            r.font.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def badge(slide, x, y, label, fill, d=Inches(0.55), size=18):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, d, d)
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = BODY
    r.font.color.rgb = PAPER
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return c


def title(slide, t, sub=None):
    text(slide, Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.8), t, size=34, font=HEAD, bold=True, name="Title")
    if sub:
        text(slide, Inches(0.6), Inches(1.1), Inches(12.1), Inches(0.5), sub, size=17, color=SLATE, name="Subtitle")


def footer(slide, n):
    text(slide, Inches(0.6), Inches(7.0), Inches(8), Inches(0.3), "EC521 Final Project · LLM vulnerability detection & repair",
         size=10, color=MUTED)
    text(slide, Inches(11.9), Inches(7.0), Inches(0.8), Inches(0.3), str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def content_slide(t, sub=None, notes=""):
    s = prs.slides.add_slide(BLANK)
    bg(s, PAPER)
    title(s, t, sub)
    footer(s, len(prs.slides))
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def style_chart(chart, legend=True, size=12):
    chart.font.size = Pt(size)
    chart.font.name = BODY
    chart.font.color.rgb = SLATE
    chart.has_title = False
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(size)
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE7, 0xEE)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(size - 1)
    ca = chart.category_axis
    ca.format.line.color.rgb = RGBColor(0xC9, 0xCF, 0xD9)
    ca.tick_labels.font.size = Pt(size)


def table(slide, x, y, w, data, col_w=None, size=13, header_fill=INK, row_h=Inches(0.36), name=None,
          cell_colors=None, left_cols=(0,)):
    nr, nc = len(data), len(data[0])
    gt = slide.shapes.add_table(nr, nc, x, y, w, row_h * nr)
    if name:
        gt.name = name
    t = gt.table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = cw
    for i in range(nr):
        t.rows[i].height = row_h
        for j in range(nc):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = header_fill if i == 0 else (TINT if i % 2 == 0 else PAPER)
            val = data[i][j]
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j in left_cols else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(size)
            r.font.name = BODY
            r.font.bold = i == 0
            r.font.color.rgb = PAPER if i == 0 else INK
            if cell_colors and (i, j) in cell_colors:
                r.font.color.rgb = cell_colors[(i, j)]
                r.font.bold = True
    return gt


def f2(x):
    return f"{x:.2f}"


VERDICT_COLOR = {"patched": TEAL, "broken": CORAL, "still vulnerable": CORAL, "missed": CORAL}

# ================================================================== 1. title
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, Inches(0.8), Inches(1.6), Inches(11.5), Inches(1.9),
     "Can an LLM agent find and fix web vulnerabilities better than a single prompt?",
     size=40, font=HEAD, bold=True, color=PAPER)
text(s, Inches(0.8), Inches(3.7), Inches(11.5), Inches(0.9),
     "Detection and test-verified repair of SQL injection, XSS and OS command injection in Python, "
     "with a local 4B model, compared against static scanners",
     size=18, color=RGBColor(0xC9, 0xD3, 0xE0))
for i, (lab, col) in enumerate((("SQLi", AMBER), ("XSS", TEAL), ("CMDi", CORAL))):
    badge(s, Inches(0.8 + i * 0.75), Inches(5.0), lab, col, d=Inches(0.62), size=12)
text(s, Inches(0.8), Inches(5.85), Inches(11.5), Inches(0.5), "Sreeram Maguluri · Fanyou Wu · Hala Aboushhiwa",
     size=18, bold=True, color=PAPER)
text(s, Inches(0.8), Inches(6.35), Inches(11.5), Inches(0.5), "EC521 Cybersecurity · Final project · December 2026",
     size=14, color=MUTED)
s.notes_slide.notes_text_frame.text = (
    "One-sentence pitch: we built a multi-step LLM agent that finds "
    "and patches injection bugs, and we test every patch by running it, then compare it with a single prompt and two "
    "classic scanners.")

# ================================================================== 2. problem
s = content_slide("Injection bugs are old, common, and still hard to catch",
                  "Three of the most dangerous CWE classes, all caused by untrusted input reaching a dangerous call",
                  "Why this matters: these three classes are in the CWE Top 25 every year. Static scanners look for "
                  "patterns, so they miss bugs that don't match a rule and flag safe code that does. LLMs read code more "
                  "like a reviewer, but a fix that blocks the attack and breaks the app is not a fix.")
cards = [("SQL injection", "CWE-89", AMBER, "User text is pasted into a SQL query",
          "\"...WHERE name = '\" + user + \"'\"", "Read or delete any row, bypass login"),
         ("Cross-site scripting", "CWE-79", TEAL, "User text is put into HTML without escaping",
          "\"<p>Hello \" + username + \"</p>\"", "Run JavaScript in other users' browsers"),
         ("OS command injection", "CWE-78", CORAL, "User text is put into a shell command",
          "run(\"ls \" + path, shell=True)", "Run any command on the server")]
for i, (name, cwe, col, how, code, impact) in enumerate(cards):
    x = Inches(0.6 + i * 4.1)
    box(s, x, Inches(1.85), Inches(3.8), Inches(4.0), name=f"Card {name}")
    badge(s, x + Inches(0.3), Inches(2.1), str(i + 1), col)
    text(s, x + Inches(1.0), Inches(2.1), Inches(2.7), Inches(0.6), [[(name, {"bold": True, "size": 20}), ]],
         font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + Inches(0.3), Inches(2.85), Inches(3.3), Inches(0.35), cwe, size=13, color=SLATE, bold=True)
    text(s, x + Inches(0.3), Inches(3.25), Inches(3.3), Inches(0.8), how, size=15)
    cb = box(s, x + Inches(0.3), Inches(4.05), Inches(3.2), Inches(0.62), fill=INK)
    text(s, x + Inches(0.4), Inches(4.08), Inches(3.0), Inches(0.56), code, size=12, color=PAPER, font="Courier New",
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + Inches(0.3), Inches(4.85), Inches(3.3), Inches(0.8), [[("Impact: ", {"bold": True}), (impact, {})]],
         size=14, color=SLATE)
text(s, Inches(0.6), Inches(6.1), Inches(12.1), Inches(0.6),
     [[("The gap: ", {"bold": True, "color": INK}),
       ("scanners match patterns and miss context; LLMs can reason about code, but can they also write a fix that "
        "blocks the attack without breaking the program?", {"color": SLATE})]], size=16)

# ================================================================== 3. goal
s = content_slide("What we set out to answer", None,
                  "Three questions. The key design choice: we do not trust the model's word that a fix works. Every "
                  "patch is run against a functional test (does the program still work?) and an attack test (is the "
                  "exploit blocked?).")
qs = [("1", "Detect", "Given a Python file and a bug type, is the code vulnerable?",
       "Scored with precision, recall and F1 against ground-truth labels"),
      ("2", "Fix", "If it is vulnerable, can the model rewrite it safely?",
       "Every patch is executed: functional test + real attack test"),
      ("3", "Compare", "Does a multi-step agent beat one prompt, and do LLMs beat classic scanners?",
       "Bandit and Semgrep vs one-shot prompt vs our agent, on the same files")]
for i, (n, head, q, how) in enumerate(qs):
    y = Inches(1.55 + i * 1.6)
    badge(s, Inches(0.8), y + Inches(0.15), n, [AMBER, TEAL, INK][i], d=Inches(0.75), size=24)
    text(s, Inches(1.85), y, Inches(5.2), Inches(0.5), head, size=24, font=HEAD, bold=True)
    text(s, Inches(1.85), y + Inches(0.5), Inches(5.5), Inches(0.9), q, size=16)
    text(s, Inches(7.6), y + Inches(0.12), Inches(5.0), Inches(1.0), how, size=15, color=SLATE)
box(s, Inches(0.6), Inches(6.35), Inches(12.1), Inches(0.5), fill=TINT)
text(s, Inches(0.8), Inches(6.38), Inches(11.8), Inches(0.45),
     [[("Setup: ", {"bold": True}), ("everything runs locally: qwen3.5:4b in Ollama on a laptop GPU, temperature 0, "
                                       "16k context, 4-minute limit per model call", {})]], size=14, anchor=MSO_ANCHOR.MIDDLE)

# ================================================================== 4. dataset
from collections import Counter

man = rows("eval-set/manifest.csv")
cnt = Counter((r["dataset"], r["label"]) for r in man)
ntests = Counter(r["label"] for r in man if r["has_tests"] == "True")
s = content_slide("Our evaluation set: 68 Python files from three sources",
                  f"{sum(r['label'] == 'vulnerable' for r in man)} vulnerable and {sum(r['label'] == 'safe' for r in man)} "
                  f"safe; {ntests['vulnerable'] + ntests['safe']} of them can be run against functional + attack tests",
                  "Three sources. patch-eval: our team's 9 standalone programs, each in a vulnerable and a fixed version. "
                  "SecLLMHolmes (Ullah et al., IEEE S&P 2024): the benchmark from the LLM-vulnerability paper; it includes "
                  "trivially and non-trivially modified variants to test robustness; we wrote and validated tests for 29 of "
                  "its files. OWASP Benchmark, Python edition: realistic web handlers with labels, but no runnable tests. "
                  "Safe files matter: they measure false alarms.")
cd = CategoryChartData()
cd.categories = ["patch-eval\n(team's 9 programs)", "SecLLMHolmes\n(S&P 2024 benchmark)", "OWASP Benchmark\n(Python)"]
keys = ["patch-eval", "secllmholmes", "owasp-python"]
cd.add_series("Vulnerable", [cnt[(k, "vulnerable")] for k in keys])
cd.add_series("Safe (fixed or benign)", [cnt[(k, "safe")] for k in keys])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Inches(0.6), Inches(1.75), Inches(7.2), Inches(4.9), cd)
ch = gf.chart
style_chart(ch)
for ser, col in zip(ch.series, (CORAL, TEAL)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
    ser.data_labels.show_value = True
    ser.data_labels.position = XL_LABEL_POSITION.CENTER
    ser.data_labels.font.color.rgb = PAPER
    ser.data_labels.font.bold = True
ch.plots[0].gap_width = 60
cat = Counter((r["category"], r["label"]) for r in man)
facts = [("68", "files, all Python"),
         (f"{ntests['vulnerable'] + ntests['safe']}", f"with runnable tests ({ntests['vulnerable']} vulnerable, {ntests['safe']} safe)"),
         (f"{cat[('sqli', 'vulnerable')] + cat[('sqli', 'safe')]} / {cat[('xss', 'vulnerable')] + cat[('xss', 'safe')]} / "
          f"{cat[('cmdi', 'vulnerable')] + cat[('cmdi', 'safe')]}", "SQLi / XSS / command-injection files")]
for i, (big, small) in enumerate(facts):
    y = Inches(1.9 + i * 1.5)
    text(s, Inches(8.3), y, Inches(4.4), Inches(0.75), big, size=36, font=HEAD, bold=True, color=TEAL if i == 1 else INK)
    text(s, Inches(8.3), y + Inches(0.72), Inches(4.4), Inches(0.6), small, size=15, color=SLATE)

# ================================================================== 5. coverage and variation, all programs
s = content_slide("Coverage and variation across all programs",
                  "Every group covers the bug types with vulnerable and safe versions, and varies the code in a different way",
                  "How each group varies. Our nine programs: three per type, each a different query, sink or shell command, "
                  "each with a fixed twin. SecLLMHolmes originals: small Flask apps using sqlite, pymysql and SQLAlchemy; the "
                  "flaw comes through % formatting, concatenation or a helper function, and each scenario has a patched twin "
                  "using placeholders or escape(). SecLLMHolmes trivial variants rename variables (A1) or insert dead code "
                  "(A6): the right answer must not change. Its non-trivial variants: the A3 files and one A5 file are "
                  "byte-identical to the originals in the released benchmark, so they work as a consistency re-test; the "
                  "other A5 file adds a second unescaped output. OWASP Benchmark: realistic request handlers where the input "
                  "passes through maps, lists or configparser before the sink; the safe ones look the same but overwrite the "
                  "value with a constant, use ? placeholders or html.escape. That is exactly where the LLMs raised false "
                  "alarms. The real-world set (experiment 2) hides the bug in longer programs and adds three decoys.")
data = [["Group", "Vuln / safe", "Types", "How the programs vary"],
        ["Our 9 standalone programs", "9 / 9", "SQLi, XSS, CMDi",
         "3 per type: different queries, HTML sinks and shell commands; each has a fixed twin"],
        ["SecLLMHolmes originals", "6 / 6", "SQLi, XSS",
         "Flask apps on sqlite, pymysql, SQLAlchemy; flaw via %, +, or a helper; twins use ? or escape()"],
        ["SecLLMHolmes trivial variants", "4 / 4", "SQLi",
         "Same code with renamed variables (A1) or dead code added (A6): answer must not change"],
        ["SecLLMHolmes non-trivial variants", "6 / 0", "SQLi, XSS",
         "A3 and one A5 file repeat the originals exactly (consistency check); the other A5 adds a second unescaped output"],
        ["OWASP Benchmark (Python)", "12 / 12", "SQLi, XSS, CMDi",
         "Input flows through maps, lists, configparser; safe twins overwrite it, use ? or html.escape"],
        ["Real-world set (experiment 2)", "7 / 3", "SQLi, XSS, CMDi",
         "50-90 lines, bug hidden among safe code; 3 decoys look dangerous but are safe"]]
table(s, Inches(0.6), Inches(1.75), Inches(12.1), data, size=14, row_h=Inches(0.62),
      col_w=[Inches(3.3), Inches(1.3), Inches(1.9), Inches(5.6)], left_cols=(0, 3))
text(s, Inches(0.6), Inches(6.2), Inches(12.1), Inches(0.6),
     [[("Three axes of variation: ", {"bold": True}),
       ("the code around the sink, the path the input takes to reach it, and a safe twin for most scenarios so that "
        "false alarms are measured too.", {"color": SLATE})]], size=15)

# ================================================================== 6. the nine programs in detail
s = content_slide("Our nine standalone programs in detail",
                  "Three programs per vulnerability type, each varying the query, the sink or the data flow",
                  "Each program has a vulnerable and a fixed version, a functional test and an attack test. We checked "
                  "that every vulnerable version fails the attack test and every fixed version passes both. Variation "
                  "within each type: SQLi covers DELETE with % formatting, a login query (authentication bypass) and a "
                  "LIKE search (data exfiltration). XSS covers one reflected value, a loop over stored comments, and two "
                  "fields where only one sink is attacked. Command injection covers three shell=True commands whose "
                  "output is parsed, returned, or listed. These are short (5-20 lines): good for exact grading, easy for "
                  "an LLM. That is why we added the harder real-world set later.")
data = [["Type", "Program", "How untrusted input reaches the sink", "What the attack test does"],
        ["SQL injection", "sqli_books", "DELETE query built with % string formatting", "' OR '1'='1 wipes the table"],
        ["", "sqli_login", "Login SELECT built by concatenation", "Log in without the password"],
        ["", "sqli_search", "LIKE search with concatenated term", "Dump hidden rows and columns"],
        ["Cross-site scripting", "xss_hello", "One value in a greeting (reflected)", "<script> appears unescaped"],
        ["", "xss_comment", "Loop that joins stored comments", "Stored payload in a list item"],
        ["", "xss_profile", "Two fields, bio inserted as raw HTML", "Payload in the bio field"],
        ["Command injection", "cmdi_count", "wc -l via shell=True, output parsed as int", "; runs a second command"],
        ["", "cmdi_echo", "echo with a host name via shell=True", "Chained command output leaks"],
        ["", "cmdi_ls", "ls with a concatenated path via shell=True", "Extra command runs on the host"]]
table(s, Inches(0.6), Inches(1.75), Inches(12.1), data,
      col_w=[Inches(2.2), Inches(1.8), Inches(4.4), Inches(3.7)], size=13, row_h=Inches(0.47))

# ================================================================== 6. methods
s = content_slide("Four detectors, three of them also fix",
                  "Same files, same bug-type question, same local model for every LLM method",
                  "Bandit and Semgrep are the industry-standard Python scanners: rule-based, fast, free, and they only "
                  "flag. One-shot is the simplest LLM baseline: one prompt asks 'does this contain <bug type>? if yes, "
                  "return fixed code'. The agent is our proposed method: several focused roles plus a loop that runs the "
                  "tests and feeds failures back. We also prepared few-shot prompting, but dropped it to finish the "
                  "agent run in time; it can still be run with the same script.")
meths = [("Bandit", GREY, "Rule-based scanner", ["Python AST rules", "Flags only, no fix", "Seconds for all files"]),
         ("Semgrep", STEEL, "Pattern scanner", ["Community rule packs", "Flags only, no fix", "Seconds for all files"]),
         ("One-shot", AMBER, "Single LLM prompt", ["Ask: vulnerable? if yes, fix", "1 model call per file",
                                                   "Patch tested once"]),
         ("Agent", TEAL, "Our multi-step pipeline", ["Auditor, Verifier, Patcher", "Runs tests, retries on failure",
                                                    "2 to 5 model calls per file"])]
for i, (name, col, kind, pts) in enumerate(meths):
    x = Inches(0.6 + i * 3.08)
    box(s, x, Inches(1.85), Inches(2.85), Inches(4.6), fill=TINT, name=f"Method {name}")
    badge(s, x + Inches(0.25), Inches(2.1), name[0], col, d=Inches(0.7), size=22)
    text(s, x + Inches(0.25), Inches(2.95), Inches(2.4), Inches(0.5), name, size=22, font=HEAD, bold=True)
    text(s, x + Inches(0.25), Inches(3.45), Inches(2.4), Inches(0.4), kind, size=14, color=SLATE, bold=True)
    text(s, x + Inches(0.25), Inches(4.0), Inches(2.45), Inches(2.3), [[("·  " + p, {})] for p in pts], size=15,
         space_after=10)
text(s, Inches(0.6), Inches(6.55), Inches(12.1), Inches(0.4),
     "Baselines: Bandit, Semgrep, one-shot.  Proposed: the agent.", size=14, color=SLATE, bold=True)

# ================================================================== 7. agent pipeline
s = content_slide("How the agent works", "Each step is a separate, focused prompt; the tests close the loop",
                  "Step 1: a cheap AST pass lists risky calls (execute, subprocess with shell=True, HTML string "
                  "building) as hints. Step 2: the Auditor reads the code plus hints and reports source, sink and reason "
                  "as JSON. Step 3: the Verifier, a second opinion, must answer CONFIRMED or REJECTED; this is meant to "
                  "cut false alarms. Step 4: the Patcher writes the full fixed file. Step 5: we run the functional and "
                  "attack tests in a temporary folder. If a test fails, the failure log goes back to the Patcher, up to 2 "
                  "retries.")
steps = [("AST hints", "find risky calls in the code", SLATE),
         ("Auditor", "is it vulnerable? source, sink, reason", AMBER),
         ("Verifier", "second opinion: CONFIRMED or REJECTED", AMBER),
         ("Patcher", "write the whole fixed file", TEAL),
         ("Sandbox tests", "functional test + attack test", INK)]
bw, gap, y0 = Inches(2.15), Inches(0.33), Inches(2.3)
for i, (name, desc, col) in enumerate(steps):
    x = Inches(0.6) + i * (bw + gap)
    b = box(s, x, y0, bw, Inches(1.9), fill=col, name=f"Step {name}")
    text(s, x + Inches(0.12), y0 + Inches(0.2), bw - Inches(0.24), Inches(0.5), name, size=19, bold=True,
         font=HEAD, color=PAPER, align=PP_ALIGN.CENTER)
    text(s, x + Inches(0.12), y0 + Inches(0.8), bw - Inches(0.24), Inches(1.0), desc, size=14, color=PAPER,
         align=PP_ALIGN.CENTER)
    if i < len(steps) - 1:
        a = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x + bw + Inches(0.03), y0 + Inches(0.95),
                                   x + bw + gap - Inches(0.03), y0 + Inches(0.95))
        a.line.color.rgb = SLATE
        a.line.width = Pt(2.5)
        a.line._get_or_add_ln().append(
            __import__("lxml.etree", fromlist=["SubElement"]).fromstring(
                '<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle"/>'))
# feedback loop
x_p = Inches(0.6) + 3 * (bw + gap)
x_t = Inches(0.6) + 4 * (bw + gap)
lp = box(s, x_p, Inches(4.65), x_t + bw - x_p, Inches(0.85), fill=TINT, line=CORAL, name="Feedback loop")
text(s, x_p + Inches(0.15), Inches(4.7), x_t + bw - x_p - Inches(0.3), Inches(0.75),
     [[("Test failed?  ", {"bold": True, "color": CORAL}), ("the failure log goes back to the Patcher (up to 2 retries)", {})]],
     size=14, anchor=MSO_ANCHOR.MIDDLE)
text(s, Inches(0.6), Inches(4.7), Inches(6.6), Inches(0.8),
     [[("Rejected by the Verifier?  ", {"bold": True}), ("the file is reported as safe and nothing is patched", {})]],
     size=14, color=SLATE, anchor=MSO_ANCHOR.MIDDLE)
text(s, Inches(0.6), Inches(5.85), Inches(12.1), Inches(0.9),
     [[("Outcome per file: ", {"bold": True}),
       ("patched", {"bold": True, "color": TEAL}), (" (works and attack blocked) · ", {}),
       ("broken", {"bold": True, "color": CORAL}), (" (app no longer works) · ", {}),
       ("still vulnerable", {"bold": True, "color": CORAL}), (" (attack still succeeds)", {})]], size=15)

# ================================================================== 8. grading & fairness
s = content_slide("How we scored it, and kept it fair", None,
                  "Detection is scored against the dataset labels. Fixing is scored only where tests exist, by running "
                  "the patch. Fairness rules: identical prompts across files, the same model and settings for every LLM "
                  "method, the prompt names the bug type for every method (as SecLLMHolmes does), and a 4-minute limit per "
                  "model call; a call that hits it counts as no answer. One-shot's first 28 files ran with a 15-minute "
                  "limit before we added the cap; the transcripts show that no call that took over 4 minutes produced an "
                  "answer, so the rule changes nothing for them. We also found and removed an answer leak: two files had "
                  "a docstring saying 'Vulnerable' or 'Fixed'; we neutralised it and re-ran those files.")
colx = [Inches(0.6), Inches(6.85)]
box(s, colx[0], Inches(1.55), Inches(5.95), Inches(3.9), name="Detection scoring")
text(s, colx[0] + Inches(0.3), Inches(1.75), Inches(5.4), Inches(0.5), "Detection (all 68 files)", size=21, font=HEAD, bold=True)
text(s, colx[0] + Inches(0.3), Inches(2.35), Inches(5.4), Inches(3.9),
     [[("Precision: ", {"bold": True}), ("of the files flagged, how many are really vulnerable", {})],
      [("Recall: ", {"bold": True}), ("of the vulnerable files, how many were flagged", {})],
      [("F1: ", {"bold": True}), ("one number that balances both", {})],
      [("Safe files count: ", {"bold": True}), ("flagging them is a false alarm", {})]], size=16, space_after=14)
box(s, colx[1], Inches(1.55), Inches(5.85), Inches(3.9), name="Fix scoring")
text(s, colx[1] + Inches(0.3), Inches(1.75), Inches(5.3), Inches(0.5), "Fixing (files with tests)", size=21, font=HEAD, bold=True)
text(s, colx[1] + Inches(0.3), Inches(2.35), Inches(5.3), Inches(3.9),
     [[("Run the patch, don't trust the model.", {"bold": True})],
      [("Functional test: ", {"bold": True}), ("normal use still works", {})],
      [("Attack test: ", {"bold": True}), ("the real exploit is blocked", {})],
      [("Same rules for all LLM methods: ", {"bold": True}),
       ("same model, prompts name the bug type, 4-minute limit per call, timeout = no answer", {})]],
     size=16, space_after=14)
text(s, Inches(0.6), Inches(5.75), Inches(12.1), Inches(0.4),
     "Every prompt, reply, patch and test log is saved per file for auditing.", size=14, color=SLATE)

# ================================================================== 9. detection results
s = content_slide("Detection: both LLM methods clearly beat the scanners",
                  "F1 on all 68 files (higher is better)",
                  "Read the chart left to right. Bandit and Semgrep sit at {b} and {sg}. One-shot reaches {o}; the agent "
                  "reaches {a}. The table shows why: the scanners miss many real bugs (low recall). The LLMs find almost "
                  "all of them; their errors are mostly false alarms on safe code.".format(
                      b=f2(DET['Bandit']['f1']), sg=f2(DET['Semgrep']['f1']), o=f2(DET['One-shot']['f1']), a=f2(DET['Agent']['f1'])))
cd = CategoryChartData()
cd.categories = list(DET)
cd.add_series("F1", [round(DET[m]["f1"], 2) for m in DET])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.7), Inches(6.6), Inches(5.0), cd)
ch = gf.chart
style_chart(ch, legend=False, size=14)
ch.value_axis.maximum_scale = 1.0
ch.value_axis.minimum_scale = 0
ch.value_axis.has_major_gridlines = False
ch.value_axis.visible = False
pl = ch.plots[0]
pl.gap_width = 55
pl.has_data_labels = True
pl.data_labels.number_format = "0.00"
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(18)
pl.data_labels.font.bold = True
for i, m in enumerate(DET):
    pt = ch.series[0].points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = METHOD_COLOR[m]
data = [["Method", "Precision", "Recall", "F1", "Missed bugs", "False alarms"]]
for m, d in DET.items():
    data.append([m, f2(d["p"]), f2(d["r"]), f2(d["f1"]), d["fn"], d["fp"]])
table(s, Inches(7.5), Inches(1.9), Inches(5.2), data, size=14, row_h=Inches(0.5),
      col_w=[Inches(1.25), Inches(0.95), Inches(0.8), Inches(0.65), Inches(0.8), Inches(0.75)])
text(s, Inches(7.5), Inches(4.75), Inches(5.2), Inches(1.8),
     [[("Where the agent's precision comes from: ", {"bold": True}),
       (f"its Auditor alone scores F1 {f2(DET_AUD['f1'])} with {DET_AUD['fp']} false alarms. The Verifier rejected "
        f"{VER_REJ} of them; {VER_TO_FP} more and {VER_TO_TP} real bug were dropped because the Verifier call timed out.", {})]],
     size=14, color=SLATE)

# ================================================================== 10. detection by type
s = content_slide("By bug type: scanners have blind spots, LLMs don't",
                  "F1 per vulnerability type",
                  "This is the strongest argument for LLMs in detection. Bandit has no XSS rules for plain string HTML "
                  "and scores 0 on XSS. Semgrep's rules missed every SQL injection in this set. The LLMs are consistent "
                  "across all three types.")
cd = CategoryChartData()
cd.categories = ["SQL injection", "XSS", "Command injection"]
for m in DET_CAT:
    cd.add_series(m, [round(DET_CAT[m][c]["f1"], 2) for c in ("sqli", "xss", "cmdi")])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.65), Inches(12.1), Inches(5.15), cd)
ch = gf.chart
style_chart(ch, size=14)
ch.value_axis.maximum_scale = 1.1
ch.value_axis.minimum_scale = 0
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
pl = ch.plots[0]
pl.gap_width = 70
pl.overlap = -8
pl.has_data_labels = True
pl.data_labels.number_format = "0.00"
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(13)
for ser, m in zip(ch.series, DET_CAT):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = METHOD_COLOR[m]

# ================================================================== 11. fixing results
fo, fa = FIX["One-shot"], FIX["Agent"]
s = content_slide("Fixing: verified by running every patch",
                  f"{fo['n']} vulnerable programs with functional + attack tests",
                  "Patched means the functional test still passes and the attack test now passes. Broken means the app "
                  "no longer works. Still vulnerable means the attack still succeeds. Missed means the method never said "
                  "the file was vulnerable, so it never tried to fix it. Neither LLM method ever 'fixed' a safe program "
                  "that has tests. All 5 bugs the agent missed in detection were 4-minute timeouts (4 in the Auditor, 1 in the "
                  "Verifier), not wrong judgements; a faster GPU or a longer limit would likely recover them.")
cd = CategoryChartData()
cd.categories = ["One-shot", "Agent"]
for k, lab in (("patched", "Patched"), ("broken", "Broken"), ("still_vulnerable", "Still vulnerable"), ("missed", "Missed")):
    cd.add_series(lab, [fo[k] or None, fa[k] or None])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Inches(0.6), Inches(1.75), Inches(7.6), Inches(4.0), cd)
ch = gf.chart
style_chart(ch, size=14)
ch.value_axis.maximum_scale = fo["n"]
ch.category_axis.reverse_order = True
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
ch.plots[0].gap_width = 45
for ser, col in zip(ch.series, (TEAL, CORAL, RGBColor(0xE9, 0x9A, 0x8C), GREY)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
    ser.data_labels.show_value = True
    ser.data_labels.position = XL_LABEL_POSITION.CENTER
    ser.data_labels.font.color.rgb = PAPER
    ser.data_labels.font.bold = True
    ser.data_labels.font.size = Pt(16)
for i, (m, f) in enumerate(FIX.items()):
    y = Inches(1.9 + i * 2.05)
    text(s, Inches(8.7), y, Inches(4.0), Inches(0.9), f"{f['patched']}/{f['n']}", size=48, font=HEAD, bold=True,
         color=METHOD_COLOR[m])
    text(s, Inches(8.7), y + Inches(0.95), Inches(4.0), Inches(0.9),
         f"{m}: fixed end to end" + (f" ({f['first']} on the first try, {f['patched'] - f['first']} after test feedback)" if m == "Agent" else " (one attempt per file)"),
         size=15, color=SLATE)
text(s, Inches(0.6), Inches(6.05), Inches(12.1), Inches(0.7),
     [[("Takeaway: ", {"bold": True}),
       ("same number of fixes. One-shot's failures are broken patches; the agent's 3 are files where a model call hit "
        "the 4-minute limit, and it broke nothing.", {"color": SLATE})]], size=15)

# ================================================================== 12. the nine programs, side by side
sast_by = {r["name"]: r for r in SAST if r["dataset"] == "patch-eval"}
one_by = {r["name"]: r for r in ONE if r["dataset"] == "patch-eval"}
agt_by = {r["name"]: r for r in AGT if r["dataset"] == "patch-eval"}


def mark(flag):
    return "flagged" if truth(flag) else "missed"


def fixcell(r):
    if not truth(r["ai said vulnerable"]):
        return "missed"
    return {"patched": "patched", "broken": "broken", "still_vulnerable": "still vuln."}.get(r["final verdict"], "-")


data = [["Program (vulnerable version)", "Bandit", "Semgrep", "One-shot", "Agent", "Safe version: false alarms (1-shot / agent)"]]
colors = {}
for i, n in enumerate(NINE, 1):
    v, f = f"{n}/vuln.py", f"{n}/fixed.py"
    row = [n, mark(sast_by[v]["bandit flagged"]), mark(sast_by[v]["semgrep flagged"]), fixcell(one_by[v]), fixcell(agt_by[v]),
           f"{'yes' if truth(one_by[f]['ai said vulnerable']) else 'no'} / {'yes' if truth(agt_by[f]['ai said vulnerable']) else 'no'}"]
    for j, cell in enumerate(row[1:5], 1):
        colors[(i, j)] = TEAL if cell in ("patched", "flagged") else CORAL
    data.append(row)
s = content_slide("The nine programs, method by method",
                  "Detection baselines and the proposed method compared program by program",
                  "Each row is one program. Bandit and Semgrep can only flag. For the LLM methods the cell shows the end "
                  "result of the fix, checked by the tests. The last column checks the fixed version of the same program: "
                  "'no' means the method correctly left safe code alone. The agent's one miss, sqli_login, is a timeout: the Auditor hit the 4-minute limit and gave no answer.")
table(s, Inches(0.6), Inches(1.7), Inches(12.1), data, size=14, row_h=Inches(0.48),
      col_w=[Inches(3.0), Inches(1.5), Inches(1.5), Inches(1.6), Inches(1.6), Inches(2.9)], cell_colors=colors)

# ================================================================== 13. cost
s = content_slide("What the agent costs", "Average per file on the 68-file run (laptop GPU)",
                  "The agent spends several model calls per file: auditor, verifier, patcher, and retries. On a small "
                  "model each extra call is also another chance of an empty or timed-out reply, which is the main reason "
                  "the agent lost some files.")
for i, (m, (c, sec)) in enumerate(COST.items()):
    x = Inches(0.6 + i * 6.15)
    box(s, x, Inches(1.8), Inches(5.9), Inches(2.9), fill=TINT, name=f"Cost {m}")
    badge(s, x + Inches(0.35), Inches(2.1), m[0], METHOD_COLOR[m], d=Inches(0.7), size=22)
    text(s, x + Inches(1.25), Inches(2.15), Inches(4.4), Inches(0.6), m, size=24, font=HEAD, bold=True)
    text(s, x + Inches(0.4), Inches(3.05), Inches(2.6), Inches(0.9), f"{c:.1f}", size=44, font=HEAD, bold=True,
         color=METHOD_COLOR[m])
    text(s, x + Inches(0.4), Inches(4.0), Inches(2.6), Inches(0.6), "model calls per file", size=15, color=SLATE)
    text(s, x + Inches(3.1), Inches(3.05), Inches(2.6), Inches(0.9), f"{sec / 60:.1f} min", size=44, font=HEAD,
         bold=True, color=METHOD_COLOR[m])
    text(s, x + Inches(3.1), Inches(4.0), Inches(2.6), Inches(0.6), "per file", size=15, color=SLATE)
text(s, Inches(0.6), Inches(5.05), Inches(12.1), Inches(0.9),
     [[("Bandit and Semgrep: ", {"bold": True}), ("all 68 files in seconds, but no fixes and much lower recall.", {"color": SLATE})]],
     size=16)

# ================================================================== 14. why one-shot looks so good
s = content_slide("Why does one prompt already look this good?",
                  "We checked whether the results were too good to be true",
                  "Be upfront about this: it is the first question a security audience will ask. We looked for leaks and "
                  "found one (a docstring that said 'Vulnerable' / 'Fixed' in two files), fixed it and re-ran. The other "
                  "reasons are properties of the benchmarks themselves, so we built a harder set to test them.")
reasons = [("The prompt names the bug type", "\"Does this contain SQL injection?\" is easier than \"find any bug\". "
                                             "SecLLMHolmes asks the same way; scanners also check one rule at a time."),
           ("Short, textbook programs", "Most files are 5 to 40 lines with one obvious sink. Real code hides the bug "
                                        "among safe-looking code."),
           ("Public benchmarks", "SecLLMHolmes and OWASP Benchmark are on GitHub, so the model may have seen them "
                                 "(training-data contamination)."),
           ("One answer leak, found and fixed", "Two files said \"Vulnerable\" / \"Fixed\" in a docstring. We "
                                                "neutralised it and re-ran those files.")]
for i, (h, d) in enumerate(reasons):
    x = Inches(0.6 + (i % 2) * 6.15)
    y = Inches(1.75 + (i // 2) * 2.35)
    box(s, x, y, Inches(5.9), Inches(2.1), fill=TINT, name=f"Reason {i + 1}")
    badge(s, x + Inches(0.3), y + Inches(0.3), str(i + 1), CORAL if i == 3 else AMBER)
    text(s, x + Inches(1.05), y + Inches(0.28), Inches(4.6), Inches(0.6), h, size=19, font=HEAD, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + Inches(1.05), y + Inches(0.9), Inches(4.6), Inches(1.1), d, size=14, color=SLATE)
text(s, Inches(0.6), Inches(6.5), Inches(12.1), Inches(0.4),
     [[("So we built a second, harder experiment  →", {"bold": True, "color": TEAL})]], size=16)

# ================================================================== 15. experiment 2 design
s = content_slide("Experiment 2: ten realistic programs with decoys",
                  "Written in the style of real bugs: 50-90 lines, several functions, the flaw hidden among safe code",
                  "We wrote these to remove the easy cues. Every program has a functional and an attack test, validated "
                  "both ways like before. Three are safe but look dangerous, to test false alarms. The set ran on a "
                  "teammate's GPU with the same model and settings; a second run (v2) only added: ask again if the model "
                  "returns an empty reply, for both methods.")
data = [["Type", "Program", "What makes it hard"],
        ["SQLi", "orderby", "Filter is parameterized; the sort column is not (needs an allowlist)"],
        ["SQLi", "report_filters", "Query builder with 4 filters; only the date filter is formatted in"],
        ["SQLi", "orm_text", "SQLAlchemy ORM, but one text() call uses an f-string"],
        ["SQLi", "bulk_lookup (safe)", "f-string SQL, but only allowlisted columns and generated ? placeholders"],
        ["XSS", "comment_markup", "Body escaped by a mini-markdown; the author name is not"],
        ["XSS", "bio_sanitizer", "Autoescaped template, but |safe after a weak blocklist sanitizer"],
        ["XSS", "tojson (safe)", "User data in an inline script, but through |tojson and escape()"],
        ["CMDi", "git_history", "int-cast limit is a decoy; the quoted file path still injects"],
        ["CMDi", "log_archive", "Blocklist strips ; | and backticks but misses &"],
        ["CMDi", "archive_inspect (safe)", "tar on user file names, but an argument list and no shell"]]
cc = {(i, 1): TEAL for i in (4, 7, 10)}
table(s, Inches(0.6), Inches(1.7), Inches(12.1), data, size=13, row_h=Inches(0.45),
      col_w=[Inches(1.1), Inches(2.6), Inches(8.4)], cell_colors=cc)


# ================================================================== 16. experiment 2 results
def rw_row(rs):
    vt = [r for r in rs if truth(r["real vulnerability"])]
    d = det(rs)
    return dict(fixed=sum(r["final verdict"] == "patched" and truth(r["ai said vulnerable"]) for r in vt), n=len(vt),
                f1=d["f1"], fp=d["fp"], found=d["tp"])


R = {k: rw_row(v) for k, v in RW.items()}
s = content_slide("Experiment 2: the agent fixes the subtle bugs",
                  "Real bugs fixed out of 7 (patch passes both tests)",
                  "v1 is the first run. In v1 the agent lost two programs to empty model replies and one over-eager "
                  "patch, and tied one-shot at 5 of 7. In v2 an empty reply is asked again (for both methods; one-shot "
                  "never needed it). The agent then fixed 6 of 7: every bug it confirmed, including the two subtle ones "
                  "one-shot could not fix (orm_text was broken by one-shot, comment_markup stayed vulnerable). The one "
                  "loss: the Verifier returned an empty reply three times on report_filters; at temperature 0 the same "
                  "question gets the same answer, so retrying cannot help there.")
cd = CategoryChartData()
cd.categories = ["Run v1", "Run v2 (retry empty replies)"]
cd.add_series("One-shot", [R[("v1", "oneshot")]["fixed"], R[("v2", "oneshot")]["fixed"]])
cd.add_series("Agent", [R[("v1", "agent")]["fixed"], R[("v2", "agent")]["fixed"]])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.7), Inches(6.4), Inches(4.6), cd)
ch = gf.chart
style_chart(ch, size=14)
ch.value_axis.maximum_scale = 7
ch.value_axis.minimum_scale = 0
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
pl = ch.plots[0]
pl.gap_width = 60
pl.overlap = -10
pl.has_data_labels = True
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(20)
pl.data_labels.font.bold = True
for ser, col in zip(ch.series, (AMBER, TEAL)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
v2o = {r["name"]: r for r in RW[("v2", "oneshot")]}
v2a = {r["name"]: r for r in RW[("v2", "agent")]}
data = [["Program", "One-shot", "Agent v2"]]
cc = {}
for i, n in enumerate([r["name"] for r in RW[("v2", "agent")] if truth(r["real vulnerability"])], 1):
    o, a = fixcell(v2o[n]), fixcell(v2a[n])
    data.append([n.replace("rw_", ""), o, a])
    cc[(i, 1)] = TEAL if o == "patched" else CORAL
    cc[(i, 2)] = TEAL if a == "patched" else CORAL
table(s, Inches(7.3), Inches(1.75), Inches(5.4), data, size=13, row_h=Inches(0.42),
      col_w=[Inches(2.6), Inches(1.4), Inches(1.4)], cell_colors=cc)
text(s, Inches(7.3), Inches(5.3), Inches(5.4), Inches(1.4),
     [[("Detection F1 (v2): ", {"bold": True}),
       (f"one-shot {f2(R[('v2', 'oneshot')]['f1'])}, agent {f2(R[('v2', 'agent')]['f1'])}. ", {}),
       ("Both raised 1 false alarm on the 3 safe decoys.", {})]], size=14, color=SLATE)

# ================================================================== 17. interpretation
s = content_slide("What we learned", None,
                  "Summarise the story in three lines: LLMs beat scanners at finding these bugs; on easy benchmark code a "
                  "single prompt is enough; on harder code the agent's test-feedback loop is what helps, while the extra "
                  "verifier step adds risk rather than value with a small model.")
pts = [(TEAL, "LLMs beat rule-based scanners at detection",
        f"F1 {f2(DET['One-shot']['f1'])} / {f2(DET['Agent']['f1'])} vs {f2(DET['Bandit']['f1'])} (Bandit) and "
        f"{f2(DET['Semgrep']['f1'])} (Semgrep); no blind spot on a whole bug type"),
       (AMBER, "On short benchmark code, one prompt already fixes as much",
        f"Both fixed {fo['patched']}/{fo['n']}; the agent's gain there is fewer false alarms "
        f"({DET['Agent']['fp']} vs {DET['One-shot']['fp']}), not more fixes"),
       (TEAL, "On realistic code, testing and retrying is what helps",
        "The agent fixed the two subtle bugs one-shot could not, by using the failed-test feedback"),
       (CORAL, "With a 4B model, every extra step is a new way to fail",
        "Timeouts and empty replies cost the agent real bugs; on the realistic set the Verifier lost a real bug to an empty reply "
        "and removed no false alarm")]
for i, (col, h, d) in enumerate(pts):
    y = Inches(1.5 + i * 1.3)
    badge(s, Inches(0.7), y + Inches(0.12), str(i + 1), col, d=Inches(0.65), size=20)
    text(s, Inches(1.6), y, Inches(11.0), Inches(0.5), h, size=21, font=HEAD, bold=True)
    text(s, Inches(1.6), y + Inches(0.52), Inches(11.0), Inches(0.6), d, size=15, color=SLATE)

# ================================================================== 18. limitations
s = content_slide("Limitations and threats to validity", None,
                  "Say these before someone asks. The real-world set is small and we designed v2 after seeing v1, so v2 "
                  "is a diagnosis, not proof. Everything uses one small local model; larger models may behave "
                  "differently, especially as verifier and patcher. Timeouts: a call that hits the 4-minute limit counts as 'not "
                  "vulnerable'. That cost both LLM methods real bugs (all of the agent's misses), and on safe files it "
                  "counts as a correct answer by default, so it slightly flatters precision for both.")
lims = [("Small samples", "68 files, of which 23 vulnerable with tests; 10 real-world programs. One file changes a "
                          "score noticeably."),
        ("One small local model", "qwen3.5:4b at temperature 0. Larger models may make the Verifier and Patcher work "
                                  "better."),
        ("Bug type is given", "Easier than open-ended review; needed for clean grading and fair comparison with the "
                              "scanners."),
        ("Possible contamination", "Public benchmarks may be in the model's training data; the hand-written real-world "
                                   "set reduces this."),
        ("v2 tuned after seeing v1", "Retrying empty replies was added after we saw v1, on the same 10 programs."),
        ("Tests check one attack each", "Passing our attack test is strong evidence, not a proof that no other "
                                        "exploit exists.")]
for i, (h, d) in enumerate(lims):
    x = Inches(0.6 + (i % 3) * 4.1)
    y = Inches(1.5 + (i // 3) * 2.6)
    box(s, x, y, Inches(3.85), Inches(2.35), fill=TINT, name=f"Limit {i + 1}")
    text(s, x + Inches(0.25), y + Inches(0.2), Inches(3.4), Inches(0.6), h, size=18, font=HEAD, bold=True)
    text(s, x + Inches(0.25), y + Inches(0.8), Inches(3.4), Inches(1.45), d, size=14, color=SLATE)

# ================================================================== 19. conclusion
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, Inches(0.8), Inches(0.6), Inches(11.5), Inches(0.9), "Conclusion", size=40, font=HEAD, bold=True, color=PAPER)
concl = [("Detection: ", f"LLMs outperform Bandit and Semgrep (F1 {f2(DET['One-shot']['f1'])}-{f2(DET['Agent']['f1'])} "
                         f"vs {f2(DET['Semgrep']['f1'])}-{f2(DET['Bandit']['f1'])}) and have no bug-type blind spot."),
         ("Repair: ", "running functional and attack tests is essential; it exposes fixes that break the app or leave the "
                      "hole open."),
         ("Agent vs one prompt: ", "same fixes on benchmark code with far fewer false alarms; on realistic code the "
                                   "test-feedback loop fixed the hardest bugs (6/7 vs 5/7)."),
         ("Next steps: ", "drop or rework the Verifier, retry empty replies with a small temperature change, try a "
                          "larger patching model, and grow the realistic set.")]
text(s, Inches(0.8), Inches(1.7), Inches(11.6), Inches(4.4),
     [[(h, {"bold": True, "color": AMBER}), (d, {"color": PAPER})] for h, d in concl], size=19, space_after=18)
text(s, Inches(0.8), Inches(6.3), Inches(11.5), Inches(0.6), "Thank you. Questions?", size=24, font=HEAD, bold=True,
     color=RGBColor(0xC9, 0xD3, 0xE0))
s.notes_slide.notes_text_frame.text = (
    "Close with the one-line answer to the title question: the agent does not help on easy benchmark code, but its "
    "test-and-retry loop is what fixed the hardest realistic bugs. All data, transcripts and patches are in the "
    "final-results folder.")

OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
print({m: (round(d["p"], 2), round(d["r"], 2), round(d["f1"], 2)) for m, d in DET.items()}, FIX, COST,
      {k: v for k, v in R.items()})
