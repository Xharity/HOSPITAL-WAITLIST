"""
Draw the two star schemas as entity relationship diagrams, read straight from
the DuckDB catalogue (table names, column names, data types, row counts and
foreign keys), so the diagram always matches the database.

Output: images/model_waiting_list.png, images/model_clinic.png
Needs Graphviz (dot) on the path.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(ROOT / "data" / "hospital.duckdb"), read_only=True)

INDIGO, LAV, INK, LINE, PAPER = "#3E2F6B", "#DCD6EC", "#1B1730", "#6A5A9C", "#FFFFFF"
FONT = "Public Sans"

MODELS = {
    "waiting_list": ("fact_waiting_list",
                     ["dim_month", "dim_specialty", "dim_case_type"],
                     ["dim_age_profile", "dim_time_band"]),
    "clinic": ("fact_visit",
               ["dim_date", "dim_hour"],
               ["dim_doctor_type", "dim_payer"]),
}


def columns(table: str):
    return con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = ? ORDER BY ordinal_position", [table]).fetchall()


def foreign_keys(table: str):
    """(fact column, dimension table, dimension column) from the declared REFERENCES."""
    rows = con.execute(
        "SELECT constraint_column_names, referenced_table, referenced_column_names "
        "FROM duckdb_constraints() WHERE table_name = ? AND constraint_type = 'FOREIGN KEY'", [table]).fetchall()
    return [(r[0][0], r[1], r[2][0]) for r in rows]


def primary_key(table: str):
    r = con.execute("SELECT constraint_column_names FROM duckdb_constraints() "
                    "WHERE table_name = ? AND constraint_type = 'PRIMARY KEY'", [table]).fetchone()
    return set(r[0]) if r else set()


def short_type(t: str) -> str:
    return (t.replace("INTEGER", "int").replace("SMALLINT", "smallint").replace("VARCHAR", "text")
             .replace("BOOLEAN", "bool").replace("DATE", "date").replace("DECIMAL", "decimal"))


def node(table: str, is_fact: bool, fk_cols: set[str]) -> str:
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    pk = primary_key(table)
    head_bg, head_fg = (INDIGO, "#FFFFFF") if is_fact else (LAV, INK)
    rows = [f'<TR><TD COLSPAN="3" BGCOLOR="{head_bg}" ALIGN="LEFT" CELLPADDING="7">'
            f'<FONT COLOR="{head_fg}" POINT-SIZE="13"><B>{table}</B></FONT>'
            f'<FONT COLOR="{head_fg}" POINT-SIZE="10">   {n:,} rows</FONT></TD></TR>']
    for name, dtype in columns(table):
        tag = "PK" if name in pk else ("FK" if name in fk_cols else "")
        tag_cell = f'<FONT COLOR="{INDIGO}" POINT-SIZE="9"><B>{tag}</B></FONT>' if tag else " "
        rows.append(f'<TR><TD PORT="{name}_w" ALIGN="LEFT" WIDTH="24">{tag_cell}</TD>'
                    f'<TD ALIGN="LEFT"><FONT POINT-SIZE="11">{name}</FONT></TD>'
                    f'<TD PORT="{name}_e" ALIGN="RIGHT"><FONT COLOR="#5A5470" POINT-SIZE="10">{short_type(dtype)}</FONT></TD></TR>')
    border = INDIGO if is_fact else "#B9B0D6"
    return (f'"{table}" [label=<<TABLE BORDER="1" COLOR="{border}" CELLBORDER="0" CELLSPACING="0" '
            f'CELLPADDING="4" BGCOLOR="{PAPER}">{"".join(rows)}</TABLE>>];')


def draw(name: str, fact: str, left: list[str], right: list[str]) -> None:
    fks = foreign_keys(fact)
    fk_cols = {f[0] for f in fks}
    lines = [
        "digraph G {",
        f'  graph [rankdir=LR, bgcolor="white", nodesep=0.35, ranksep=1.1, pad=0.25, fontname="{FONT}"];',
        f'  node [shape=plaintext, fontname="{FONT}", fontcolor="{INK}"];',
        f'  edge [color="{LINE}", penwidth=1.4, arrowhead=none, arrowtail=none, fontname="{FONT}", fontsize=11, fontcolor="{INDIGO}"];',
    ]
    lines += ["  " + node(t, False, set()) for t in left + right]
    lines.append("  " + node(fact, True, fk_cols))
    lines.append("  { rank=same; " + " ".join(f'"{t}"' for t in left) + " }")
    lines.append("  { rank=same; " + " ".join(f'"{t}"' for t in right) + " }")
    for col, dim, dim_col in fks:
        if dim in left:
            lines.append(f'  "{dim}":{dim_col}_e:e -> "{fact}":{col}_w:w [taillabel="1", headlabel="*", labeldistance=1.5];')
        else:
            lines.append(f'  "{fact}":{col}_e:e -> "{dim}":{dim_col}_w:w [taillabel="*", headlabel="1", labeldistance=1.5];')
    lines.append("}")
    dot = "\n".join(lines)
    out = ROOT / "images" / f"model_{name}.png"
    subprocess.run(["dot", "-Tpng", "-Gdpi=170", "-o", str(out)], input=dot.encode(), check=True)
    print("wrote", out)


for name, (fact, left, right) in MODELS.items():
    draw(name, fact, left, right)
