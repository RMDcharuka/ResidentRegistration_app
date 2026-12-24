# -*- coding: utf-8 -*-
"""UTF-8 HTML occupancy history report generation (standard library only)."""

import html
import webbrowser
from datetime import datetime
from pathlib import Path

from .config import APP_NAME_EN, APP_NAME_SI, VERSION, format_reason

REPORT_COLUMNS = [
    "පදිංචිකරුගේ නම",
    "තනතුර",
    "පදිංචි වූ දිනය",
    "පිටවූ දිනය",
    "හේතුව / විස්තර",
]


def _e(value):
    if value is None or value == "":
        return "—"
    return html.escape(str(value), quote=True)


def _status_text(is_in_use):
    return "පදිංචි වී ඇත / Occupied" if int(is_in_use) else "පුරප්පාඩුයි / Vacant"


def build_history_report_html(residence, history, generated_at=None):
    """Return a complete, print-ready HTML document as a Unicode string."""
    if generated_at is None:
        generated_at = datetime.now()
    stamp = generated_at.strftime("%Y-%m-%d %H:%M:%S")
    rows = []
    if history:
        for item in history:
            rows.append(
                "<tr>"
                "<td>{}</td><td>{}</td><td class=\"date\">{}</td>"
                "<td class=\"date\">{}</td><td>{}</td>"
                "</tr>".format(
                    _e(item.get("officer_name")),
                    _e(item.get("designation")),
                    _e(item.get("from_date")),
                    _e(item.get("to_date")),
                    _e(format_reason(item.get("reason"))),
                )
            )
    else:
        rows.append(
            '<tr><td colspan="5" class="empty">'
            "පසුගිය පදිංචිකරුවන් නොමැත / No past occupants recorded"
            "</td></tr>"
        )

    count = len(history or [])
    status = _status_text(residence.get("is_in_use"))
    status_class = "occupied" if int(residence.get("is_in_use")) else "vacant"
    return """<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>නිල නිවාස පදිංචි ඉතිහාසය / Occupancy History Report</title>
<style>
  @page {{ size: A4 portrait; margin: 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 24px; color: #1A202C; background: #F0F0F0;
    font-family: "Iskoola Pota", "Noto Sans Sinhala", "Nirmala UI", "Tahoma", sans-serif;
    font-size: 14px; line-height: 1.55;
  }}
  .page {{ max-width: 920px; margin: 0 auto; background: #FFFFFF; border: 1px solid #A0AEC0; }}
  .banner {{ background: #164A8A; color: #FFFFFF; padding: 22px 28px 18px; }}
  .banner .si {{ font-size: 25px; font-weight: 700; margin: 0 0 4px; }}
  .banner .en {{ font-size: 15px; font-weight: 600; margin: 0; color: #DCE9F7; }}
  .banner .sub {{ font-size: 12px; margin: 8px 0 0; color: #DCE9F7; }}
  .accent {{ height: 5px; background: #7AE582; }}
  .content {{ padding: 24px 28px 26px; }}
  .info-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 10px 22px;
    border: 1px solid #CBD5E0; border-left: 6px solid #2B6CB0;
    padding: 14px 16px; margin-bottom: 20px; background: #F8FAFC;
  }}
  .info-item .label {{ font-size: 11px; color: #4A5568; font-weight: 700; text-transform: none; }}
  .info-item .value {{ font-size: 15px; font-weight: 700; color: #1A202C; margin-top: 1px; }}
  .badge {{
    display: inline-block; padding: 3px 12px; color: #FFFFFF; font-size: 13px;
    font-weight: 700; border-radius: 2px;
  }}
  .badge.occupied {{ background: #C53030; }}
  .badge.vacant {{ background: #38A169; }}
  .section-title {{ font-size: 16px; font-weight: 700; color: #164A8A; margin: 0 0 8px; }}
  .count {{
    background: #EBF4FF; border: 1px solid #BEE3F8; color: #164A8A;
    padding: 7px 12px; font-weight: 700; margin-bottom: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 4px; }}
  thead th {{
    background: #164A8A; color: #FFFFFF; font-size: 12.5px; font-weight: 700;
    text-align: left; padding: 9px 8px; border: 1px solid #164A8A;
  }}
  tbody td {{ padding: 8px 8px; border: 1px solid #CBD5E0; vertical-align: top; }}
  tbody tr:nth-child(even) td {{ background: #F7FAFC; }}
  tbody td.date {{ white-space: nowrap; font-variant-numeric: tabular-nums; }}
  tbody td.empty {{ text-align: center; color: #4A5568; padding: 26px 10px; font-style: italic; }}
  .footer {{
    margin-top: 22px; padding-top: 10px; border-top: 1px solid #CBD5E0;
    font-size: 11px; color: #4A5568; display: flex; justify-content: space-between; gap: 16px;
  }}
  .print-bar {{ max-width: 920px; margin: 0 auto 12px; text-align: right; }}
  .print-btn {{
    background: #2B6CB0; color: #FFFFFF; border: 0; padding: 10px 20px;
    font: inherit; font-weight: 700; cursor: pointer; border-radius: 2px;
  }}
  .print-btn:hover {{ background: #22548A; }}
  @media print {{
    body {{ background: #FFFFFF; padding: 0; font-size: 12px; }}
    .page {{ max-width: none; border: 0; }}
    .no-print {{ display: none !important; }}
    .content {{ padding: 16px 0 0; }}
    .banner {{ padding: 16px 20px 12px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    thead th, .badge, .count, .info-grid, .accent, tbody tr:nth-child(even) td {{
      -webkit-print-color-adjust: exact; print-color-adjust: exact;
    }}
    tr {{ page-break-inside: avoid; }}
  }}
</style>
</head>
<body>
<div class="print-bar no-print">
  <button type="button" class="print-btn" onclick="window.print();">මුද්‍රණය කරන්න / Print Report</button>
</div>
<div class="page">
  <div class="banner">
    <p class="si">{app_si}</p>
    <p class="en">{app_en}</p>
    <p class="sub">නිල නිවාස පදිංචි ඉතිහාස වාර්තාව / Official Residence Occupancy History Report</p>
  </div>
  <div class="accent"></div>
  <div class="content">
    <div class="info-grid">
      <div class="info-item">
        <div class="label">නිල නිවාසය / Official Residence</div>
        <div class="value">{official_residence}</div>
      </div>
      <div class="info-item">
        <div class="label">රෝහල / Hospital</div>
        <div class="value">{hospital}</div>
      </div>
      <div class="info-item">
        <div class="label">අනු අංකය / Record ID</div>
        <div class="value">#{residence_id}</div>
      </div>
      <div class="info-item">
        <div class="label">වර්තමාන තත්ත්වය / Current Status</div>
        <div class="value"><span class="badge {status_class}">{status}</span></div>
      </div>
      <div class="info-item">
        <div class="label">සයිට් අංකය / Site No.</div>
        <div class="value">{site_no}</div>
      </div>
      <div class="info-item">
        <div class="label">සයිට් / Site</div>
        <div class="value">{site}</div>
      </div>
    </div>

    <h2 class="section-title">පසුගිය පදිංචිකරුවන් / Past Occupants History</h2>
    <div class="count">මුළු පසුගිය පදිංචිකරුවන්: {count} / Total past occupants: {count}</div>
    <table>
      <thead>
        <tr>{headings}</tr>
      </thead>
      <tbody>
        {rows}
      </tbody>
    </table>

    <div class="footer">
      <span>වාර්තාව සකසන ලදී / Generated: {stamp}</span>
      <span>{app_si} | Version {version}</span>
    </div>
  </div>
</div>
<script>
  // Open the print dialog once the page and Sinhala fonts have rendered.
  window.addEventListener("load", function () {{
    window.setTimeout(function () {{ window.print(); }}, 500);
  }});
</script>
</body>
</html>
""".format(
        app_si=html.escape(APP_NAME_SI),
        app_en=html.escape(APP_NAME_EN),
        official_residence=_e(residence.get("official_residence")),
        hospital=_e(residence.get("hospital")),
        residence_id=_e(residence.get("id")),
        status_class=status_class,
        status=html.escape(status),
        site_no=_e(residence.get("site_no")),
        site=_e(residence.get("site")),
        count=count,
        headings="".join("<th>{}</th>".format(html.escape(c)) for c in REPORT_COLUMNS),
        rows="\n        ".join(rows),
        stamp=html.escape(stamp),
        version=html.escape(VERSION),
    )


def write_history_report(report_dir, residence, history, generated_at=None):
    """Write a UTF-8 HTML report into ``report_dir`` and return its path."""
    now = generated_at or datetime.now()
    folder = Path(report_dir)
    folder.mkdir(parents=True, exist_ok=True)
    safe_id = "".join(ch for ch in str(residence.get("id", "record")) if ch.isalnum()) or "record"
    filename = "occupancy_history_{}_{}.html".format(safe_id, now.strftime("%Y%m%d_%H%M%S"))
    path = folder / filename
    document = build_history_report_html(residence, history, generated_at=now)
    with open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    return str(path)


# -- all-residences dashboard overview report --------------------------------
OVERVIEW_COLUMNS = (
    ("id", "අංකය / No."),
    ("official_residence", "නිල නිවාසය / Residence"),
    ("site_no", "සයිට් අංකය / Site No."),
    ("site", "ස්ථානය / Site"),
    ("officer_name", "පදිංචි නිලධාරියාගේ නම / Current Officer"),
    ("designation", "තනතුර / Designation"),
    ("status", "තත්ත්වය / Status"),
)


def _group_by_hospital(records):
    """Group residence records by hospital, sorted by hospital then residence."""
    groups = []
    index = {}
    for record in records or []:
        hospital = str(record.get("hospital") or "").strip() or "—"
        key = hospital.casefold()
        if key not in index:
            index[key] = len(groups)
            groups.append({"hospital": hospital, "records": []})
        groups[index[key]]["records"].append(record)
    for group in groups:
        group["records"].sort(
            key=lambda r: (
                str(r.get("official_residence") or "").casefold(),
                str(r.get("official_residence") or ""),
                int(r.get("id") or 0),
            )
        )
    groups.sort(key=lambda g: g["hospital"].casefold())
    return groups


def _occupancy_counts(records):
    records = records or []
    total = len(records)
    occupied = sum(1 for r in records if int(r.get("is_in_use") or 0) == 1)
    return {"total": total, "vacant": total - occupied, "occupied": occupied}


_OVERVIEW_STYLE = """
  @page { size: A4 portrait; margin: 12mm; }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 24px; color: #1A202C; background: #F0F0F0;
    font-family: "Iskoola Pota", "Noto Sans Sinhala", "Nirmala UI", "Tahoma", sans-serif;
    font-size: 13px; line-height: 1.5;
  }
  .page { max-width: 960px; margin: 0 auto; background: #FFFFFF; border: 1px solid #A0AEC0; }
  .banner { background: #164A8A; color: #FFFFFF; padding: 22px 28px 18px; }
  .banner .si { font-size: 25px; font-weight: 700; margin: 0 0 4px; }
  .banner .en { font-size: 15px; font-weight: 600; margin: 0; color: #DCE9F7; }
  .banner .sub { font-size: 12px; margin: 8px 0 0; color: #DCE9F7; }
  .accent { height: 5px; background: #7AE582; }
  .content { padding: 22px 28px 26px; }
  .summary-grid { display: flex; gap: 12px; margin-bottom: 20px; }
  .summary-box {
    flex: 1; border: 1px solid #CBD5E0; border-left: 6px solid #2B6CB0;
    background: #F8FAFC; padding: 10px 14px;
  }
  .summary-box.vacant { border-left-color: #38A169; }
  .summary-box.occupied { border-left-color: #C53030; }
  .summary-box .label { font-size: 11px; font-weight: 700; color: #4A5568; }
  .summary-box .value { font-size: 24px; font-weight: 700; color: #164A8A; }
  .summary-box.vacant .value { color: #276749; }
  .summary-box.occupied .value { color: #9B1C1C; }
  .section-title { font-size: 16px; font-weight: 700; color: #164A8A; margin: 0 0 8px; }
  .hospital-heading {
    display: flex; justify-content: space-between; align-items: baseline; gap: 12px;
    background: #EBF4FF; border: 1px solid #BEE3F8; border-left: 6px solid #2B6CB0;
    padding: 8px 12px; margin: 22px 0 8px; break-after: avoid; page-break-after: avoid;
  }
  .hospital-heading .name { font-size: 15px; font-weight: 700; color: #164A8A; }
  .hospital-heading .meta { font-size: 11.5px; font-weight: 700; color: #1A202C; white-space: nowrap; }
  .hospital-heading .meta .v { color: #276749; }
  .hospital-heading .meta .o { color: #9B1C1C; }
  table { width: 100%; border-collapse: collapse; margin-top: 2px; }
  thead th {
    background: #164A8A; color: #FFFFFF; font-size: 11.5px; font-weight: 700;
    text-align: left; padding: 8px 6px; border: 1px solid #164A8A;
  }
  tbody td { padding: 7px 6px; border: 1px solid #CBD5E0; vertical-align: top; }
  tbody tr:nth-child(even) td { background: #F7FAFC; }
  tbody td.num { text-align: center; white-space: nowrap; }
  tbody td.status { white-space: nowrap; text-align: center; font-weight: 700; }
  tbody tr.occupied td.status { color: #9B1C1C; }
  tbody tr.vacant td.status { color: #276749; }
  tbody tr.summary-row td { font-weight: 700; }
  tbody td.empty { text-align: center; color: #4A5568; padding: 20px 10px; font-style: italic; }
  .footer {
    margin-top: 24px; padding-top: 10px; border-top: 1px solid #CBD5E0;
    font-size: 11px; color: #4A5568; display: flex; justify-content: space-between; gap: 16px;
  }
  .print-bar { max-width: 960px; margin: 0 auto 12px; text-align: right; }
  .print-btn {
    background: #2B6CB0; color: #FFFFFF; border: 0; padding: 10px 20px;
    font: inherit; font-weight: 700; cursor: pointer; border-radius: 2px;
  }
  .print-btn:hover { background: #22548A; }
  @media print {
    body { background: #FFFFFF; padding: 0; font-size: 11.5px; }
    .page { max-width: none; border: 0; }
    .no-print { display: none !important; }
    .content { padding: 14px 0 0; }
    .banner { padding: 16px 20px 12px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    thead th, .accent, .summary-box, .summary-box .value, .hospital-heading {
      -webkit-print-color-adjust: exact; print-color-adjust: exact;
    }
    tr { page-break-inside: avoid; break-inside: avoid; }
  }
"""


def _overview_status_cell(is_in_use):
    if int(is_in_use or 0) == 1:
        return '<td class="status">පදිංචි වී ඇත / Occupied</td>', "occupied"
    return '<td class="status">පුරප්පාඩුයි / Vacant</td>', "vacant"


def build_overview_report_html(records, counts=None, generated_at=None):
    """Return one print-ready UTF-8 HTML document with every hospital table."""
    if generated_at is None:
        generated_at = datetime.now()
    stamp = generated_at.strftime("%Y-%m-%d %H:%M:%S")
    overall = _occupancy_counts(records)
    if counts:
        overall = {
            "total": int(counts.get("total", overall["total"])),
            "vacant": int(counts.get("vacant", overall["vacant"])),
            "occupied": int(counts.get("occupied", overall["occupied"])),
        }
    groups = _group_by_hospital(records)

    summary_rows = []
    if groups:
        for group in groups:
            group_counts = _occupancy_counts(group["records"])
            summary_rows.append(
                "<tr>"
                "<td>{}</td>"
                '<td class="num">{}</td>'
                '<td class="num">{}</td>'
                '<td class="num">{}</td>'
                "</tr>".format(
                    _e(group["hospital"]),
                    group_counts["total"],
                    group_counts["vacant"],
                    group_counts["occupied"],
                )
            )
        summary_rows.append(
            '<tr class="summary-row">'
            '<td>මුළු එකතුව / Total</td>'
            '<td class="num">{}</td><td class="num">{}</td><td class="num">{}</td>'
            "</tr>".format(overall["total"], overall["vacant"], overall["occupied"])
        )
    else:
        summary_rows.append(
            '<tr><td colspan="4" class="empty">'
            "නිල නිවාස කිසිවක් නොමැත / No residences recorded"
            "</td></tr>"
        )

    headings = "".join("<th>{}</th>".format(html.escape(label)) for _key, label in OVERVIEW_COLUMNS)
    sections = []
    for group in groups:
        group_counts = _occupancy_counts(group["records"])
        body_rows = []
        for record in group["records"]:
            status_cell, status_class = _overview_status_cell(record.get("is_in_use"))
            body_rows.append(
                '<tr class="{}">'
                '<td class="num">{}</td>'
                "<td>{}</td>"
                "<td>{}</td>"
                "<td>{}</td>"
                "<td>{}</td>"
                "<td>{}</td>"
                "{}</tr>".format(
                    status_class,
                    _e(record.get("id")),
                    _e(record.get("official_residence")),
                    _e(record.get("site_no")),
                    _e(record.get("site")),
                    _e(record.get("officer_name")),
                    _e(record.get("designation")),
                    status_cell,
                )
            )
        if not body_rows:
            body_rows.append(
                '<tr><td colspan="7" class="empty">'
                "නිල නිවාස නොමැත / No residences</td></tr>"
            )
        sections.append(
            """
    <div class="hospital-section">
      <div class="hospital-heading">
        <div class="name">{hospital}</div>
        <div class="meta">මුළු {total} &nbsp;|&nbsp; <span class="v">පුරප්පාඩු {vacant}</span> &nbsp;|&nbsp; <span class="o">පදිංචි {occupied}</span></div>
      </div>
      <table>
        <thead><tr>{headings}</tr></thead>
        <tbody>
          {rows}
        </tbody>
      </table>
    </div>""".format(
                hospital=_e(group["hospital"]),
                total=group_counts["total"],
                vacant=group_counts["vacant"],
                occupied=group_counts["occupied"],
                headings=headings,
                rows="\n          ".join(body_rows),
            )
        )

    sections_html = "\n".join(sections) if sections else (
        '\n    <p class="empty-note">දත්ත නොමැත / No data available.</p>'
    )
    return """<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>සියලු නිල නිවාස දෘශ්‍ය සාරාංශය / All Residences Overview Report</title>
<style>{style}</style>
</head>
<body>
<div class="print-bar no-print">
  <button type="button" class="print-btn" onclick="window.print();">සියල්ල මුද්‍රණය කරන්න / Print All</button>
</div>
<div class="page">
  <div class="banner">
    <p class="si">{app_si}</p>
    <p class="en">{app_en}</p>
    <p class="sub">සියලු නිල නිවාස දෘශ්‍ය සාරාංශය / All Residences Overview Report</p>
  </div>
  <div class="accent"></div>
  <div class="content">
    <div class="summary-grid">
      <div class="summary-box">
        <div class="label">මුළු නිවාස / Total Residences</div>
        <div class="value">{total}</div>
      </div>
      <div class="summary-box vacant">
        <div class="label">පුරප්පාඩුයි / Vacant</div>
        <div class="value">{vacant}</div>
      </div>
      <div class="summary-box occupied">
        <div class="label">පදිංචි වී ඇත / Occupied</div>
        <div class="value">{occupied}</div>
      </div>
    </div>

    <h2 class="section-title">රෝහල් සාරාංශය / Hospital Summary</h2>
    <table>
      <thead>
        <tr>
          <th>රෝහල / Hospital</th>
          <th>මුළු / Total</th>
          <th>පුරප්පාඩු / Vacant</th>
          <th>පදිංචි / Occupied</th>
        </tr>
      </thead>
      <tbody>
        {summary_rows}
      </tbody>
    </table>

    <h2 class="section-title" style="margin-top: 24px;">රෝහල අනුව නිල නිවාස / Residences by Hospital</h2>
    {sections}

    <div class="footer">
      <span>වාර්තාව සකසන ලදී / Generated: {stamp}</span>
      <span>{app_si} | Version {version}</span>
    </div>
  </div>
</div>
<script>
  // Open the print dialog once the page and Sinhala fonts have rendered.
  window.addEventListener("load", function () {{
    window.setTimeout(function () {{ window.print(); }}, 500);
  }});
</script>
</body>
</html>
""".format(
        style=_OVERVIEW_STYLE,
        app_si=html.escape(APP_NAME_SI),
        app_en=html.escape(APP_NAME_EN),
        total=overall["total"],
        vacant=overall["vacant"],
        occupied=overall["occupied"],
        summary_rows="\n        ".join(summary_rows),
        sections=sections_html,
        stamp=html.escape(stamp),
        version=html.escape(VERSION),
    )


def write_overview_report(report_dir, records, counts=None, generated_at=None):
    """Write the all-residences overview HTML into ``report_dir``."""
    now = generated_at or datetime.now()
    folder = Path(report_dir)
    folder.mkdir(parents=True, exist_ok=True)
    filename = "all_residences_overview_{}.html".format(now.strftime("%Y%m%d_%H%M%S"))
    path = folder / filename
    document = build_overview_report_html(records, counts=counts, generated_at=now)
    with open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    return str(path)


def open_report_in_browser(path):
    """Open a generated report with the system default browser."""
    target = Path(path).resolve()
    uri = target.as_uri()
    return bool(webbrowser.open(uri, new=2))
