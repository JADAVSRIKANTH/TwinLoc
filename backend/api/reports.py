
import csv
from io import BytesIO, StringIO
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


def get_value(data, *keys, default="--"):
    """Safely retrieve a nested value from dictionaries."""
    current = data

    for key in keys:
        if not isinstance(current, dict):
            return default

        current = current.get(key)

        if current is None:
            return default

    return current


def algorithm_name(value):
    names = {
        "mfo": "MFO",
        "ga": "GA",
        "hybrid_mfo_ga": "Hybrid MFO-GA",
    }

    return names.get(value, str(value or "--"))


def build_report_data(payload):
    network = payload.get("network") or {}
    simulation = payload.get("simulationResult") or {}
    analytics = simulation.get("analytics") or {}
    localization = simulation.get("localization_result") or {}
    comparisons = payload.get("comparisonResults") or []

    return network, simulation, analytics, localization, comparisons


@router.post("/pdf")
async def generate_pdf(payload: dict):
    try:
        network, simulation, analytics, localization, comparisons = (
            build_report_data(payload)
        )

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "TwinLocTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1e3a8a"),
            fontSize=20,
            spaceAfter=8,
        )

        subtitle_style = ParagraphStyle(
            "TwinLocSubtitle",
            parent=styles["Normal"],
            alignment=TA_CENTER,
            fontSize=10,
            textColor=colors.grey,
            spaceAfter=12,
        )

        section_style = styles["Heading2"]

        story = []

        story.append(
            Paragraph("TwinLoc Simulation Report", title_style)
        )

        story.append(
            Paragraph(
                "Digital Twin Based Wireless Sensor Network Localization",
                subtitle_style,
            )
        )

        story.append(
            Paragraph(
                f"Generated On: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}",
                subtitle_style,
            )
        )

        story.append(Spacer(1, 12))

        def add_table(title, rows):
            story.append(Paragraph(title, section_style))
            story.append(Spacer(1, 6))

            table = Table(
                [["Parameter", "Value"]] + rows,
                colWidths=[75 * mm, 95 * mm],
                repeatRows=1,
            )

            table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ("PADDING", (0, 0), (-1, -1), 7),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                        colors.white,
                        colors.HexColor("#f3f4f6"),
                    ]),
                ])
            )

            story.append(table)
            story.append(Spacer(1, 14))

        sensor_nodes = network.get("sensor_nodes") or []
        anchor_nodes = network.get("anchor_nodes") or []
        total_nodes = len(sensor_nodes) + len(anchor_nodes)

        # 1. Network Configuration
        add_table(
            "1. Network Configuration",
            [
                ["Network Width", f"{network.get('network_width', '--')} m"],
                ["Network Height", f"{network.get('network_height', '--')} m"],
                ["Communication Range", f"{network.get('communication_range', '--')} m"],
                ["Deployment", network.get("deployment", "--")],
                ["Algorithm", algorithm_name(network.get("algorithm"))],
                ["Sensor Nodes", str(len(sensor_nodes))],
                ["Anchor Nodes", str(len(anchor_nodes))],
                ["Total Nodes", str(total_nodes)],
                ["Random Seed", str(network.get("seed", "--"))],
            ],
        )

        # 2. Simulation Summary
        add_table(
            "2. Simulation Summary",
            [
                [
                    "Simulation Status",
                    "Completed" if simulation else "Not available",
                ],
                [
                    "Algorithm",
                    algorithm_name(network.get("algorithm")),
                ],
                [
                    "Execution Time",
                    f"{get_value(localization, 'execution_time')} sec",
                ],
            ],
        )

        # 3. Performance Metrics
        add_table(
            "3. Performance Metrics",
            [
                ["RMSE", str(analytics.get("rmse", "--"))],
                [
                    "Mean Localization Error",
                    str(analytics.get("mean_localization_error", "--")),
                ],
                [
                    "Normalized Localization Error",
                    str(analytics.get("normalized_localization_error", "--")),
                ],
                [
                    "Localization Success Rate",
                    str(analytics.get("localization_success_rate", "--")),
                ],
                [
                    "Localization Coverage Rate",
                    str(analytics.get("localization_coverage_rate", "--")),
                ],
            ],
        )

        # 4. Algorithm Comparison
        if comparisons:
            comparison_data = [[
                "Algorithm",
                "RMSE",
                "MLE",
                "NLE",
                "Success %",
                "Time (sec)",
            ]]

            for item in comparisons:
                comparison_data.append([
                    algorithm_name(item.get("algorithm")),
                    str(item.get("rmse", "--")),
                    str(item.get("mean_localization_error", "--")),
                    str(item.get("normalized_localization_error", "--")),
                    str(item.get("success_rate", "--")),
                    str(item.get("execution_time", "--")),
                ])

            comparison_table = Table(
                comparison_data,
                repeatRows=1,
                colWidths=[
                    35 * mm,
                    25 * mm,
                    25 * mm,
                    25 * mm,
                    25 * mm,
                    25 * mm,
                ],
            )

            comparison_table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ])
            )

            # Keep the heading and complete comparison table together.
            story.append(
                KeepTogether([
                    Paragraph("4. Algorithm Comparison", section_style),
                    Spacer(1, 6),
                    comparison_table,
                ])
            )

        else:
            story.append(
                Paragraph("4. Algorithm Comparison", section_style)
            )
            story.append(
                Paragraph(
                    "No algorithm comparison results are available.",
                    styles["Normal"],
                )
            )

        story.append(Spacer(1, 20))

        story.append(
            Paragraph(
                "Generated automatically using the TwinLoc Analytics "
                "and Reporting Module.",
                subtitle_style,
            )
        )

        document.build(story)

        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'attachment; filename="TwinLoc_Report.pdf"'
            },
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {str(exc)}",
        )


@router.post("/csv")
async def generate_csv(payload: dict):
    try:
        network, simulation, analytics, localization, comparisons = (
            build_report_data(payload)
        )

        sensor_nodes = network.get("sensor_nodes") or []
        anchor_nodes = network.get("anchor_nodes") or []
        total_nodes = len(sensor_nodes) + len(anchor_nodes)

        output = StringIO()
        writer = csv.writer(output)

        writer.writerow(["TwinLoc Simulation Report"])
        writer.writerow([
            "Generated On",
            datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        ])
        writer.writerow([])

        # Network Configuration
        writer.writerow(["NETWORK CONFIGURATION"])
        writer.writerow(["Parameter", "Value"])
        writer.writerow(["Network Width", network.get("network_width", "--")])
        writer.writerow(["Network Height", network.get("network_height", "--")])
        writer.writerow([
            "Communication Range",
            network.get("communication_range", "--"),
        ])
        writer.writerow(["Deployment", network.get("deployment", "--")])
        writer.writerow([
            "Algorithm",
            algorithm_name(network.get("algorithm")),
        ])
        writer.writerow(["Sensor Nodes", len(sensor_nodes)])
        writer.writerow(["Anchor Nodes", len(anchor_nodes)])
        writer.writerow(["Total Nodes", total_nodes])
        writer.writerow(["Random Seed", network.get("seed", "--")])
        writer.writerow([])

        # Simulation Metrics
        writer.writerow(["SIMULATION METRICS"])
        writer.writerow(["Metric", "Value"])
        writer.writerow(["RMSE", analytics.get("rmse", "--")])
        writer.writerow([
            "Mean Localization Error",
            analytics.get("mean_localization_error", "--"),
        ])
        writer.writerow([
            "Normalized Localization Error",
            analytics.get("normalized_localization_error", "--"),
        ])
        writer.writerow([
            "Localization Success Rate",
            analytics.get("localization_success_rate", "--"),
        ])
        writer.writerow([
            "Localization Coverage Rate",
            analytics.get("localization_coverage_rate", "--"),
        ])
        writer.writerow([
            "Execution Time",
            localization.get("execution_time", "--"),
        ])
        writer.writerow([])

        # Algorithm Comparison
        writer.writerow(["ALGORITHM COMPARISON"])
        writer.writerow([
            "Algorithm",
            "RMSE",
            "MLE",
            "NLE",
            "Success Rate",
            "Execution Time",
        ])

        for item in comparisons:
            writer.writerow([
                algorithm_name(item.get("algorithm")),
                item.get("rmse", "--"),
                item.get("mean_localization_error", "--"),
                item.get("normalized_localization_error", "--"),
                item.get("success_rate", "--"),
                item.get("execution_time", "--"),
            ])

        csv_bytes = output.getvalue().encode("utf-8-sig")

        return StreamingResponse(
            BytesIO(csv_bytes),
            media_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="TwinLoc_Report.csv"'
            },
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"CSV generation failed: {str(exc)}",
        )
