# pdf_report_generator.py - Professional ATS Report Generator
# Creates branded PDF reports for client delivery

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from io import BytesIO
import os
from datetime import datetime

# Brand colors
BRAND_PRIMARY = colors.HexColor("#e94560")
BRAND_SECONDARY = colors.HexColor("#1a1a2e")
BRAND_ACCENT = colors.HexColor("#0f3460")
BRAND_SUCCESS = colors.HexColor("#00d26a")
BRAND_WARNING = colors.HexColor("#ffc107")


class ATSReportGenerator:
    """Generate professional PDF reports for ATS resume analysis."""

    def __init__(self, business_name="Resume Optimization Pro", contact_email=""):
        self.business_name = business_name
        self.contact_email = contact_email
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Set up custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=BRAND_SECONDARY,
            spaceAfter=20,
            alignment=1  # Center
        ))

        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=BRAND_PRIMARY,
            spaceBefore=15,
            spaceAfter=10,
            borderWidth=1,
            borderColor=BRAND_PRIMARY,
            borderPadding=5
        ))

        self.styles.add(ParagraphStyle(
            name='ScoreText',
            parent=self.styles['Normal'],
            fontSize=36,
            textColor=BRAND_PRIMARY,
            alignment=1
        ))

        self.styles.add(ParagraphStyle(
            name='BodyText',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            spaceBefore=5,
            spaceAfter=5
        ))

        self.styles.add(ParagraphStyle(
            name='KeywordMatch',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=BRAND_SUCCESS,
            leftIndent=20
        ))

        self.styles.add(ParagraphStyle(
            name='KeywordMissing',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=BRAND_PRIMARY,
            leftIndent=20
        ))

        self.styles.add(ParagraphStyle(
            name='Footer',
            parent=self.styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
            alignment=1
        ))

    def _create_score_visual(self, score):
        """Create a visual score indicator."""
        drawing = Drawing(400, 100)

        # Background bar
        drawing.add(Rect(50, 40, 300, 30, fillColor=colors.lightgrey, strokeColor=None))

        # Score bar
        score_width = (score / 100) * 300
        if score >= 70:
            bar_color = BRAND_SUCCESS
        elif score >= 50:
            bar_color = BRAND_WARNING
        else:
            bar_color = BRAND_PRIMARY

        drawing.add(Rect(50, 40, score_width, 30, fillColor=bar_color, strokeColor=None))

        # Score text
        drawing.add(String(200, 10, f"{score}% Match Score",
                          fontSize=16, fillColor=BRAND_SECONDARY, textAnchor='middle'))

        return drawing

    def _create_keyword_chart(self, matched_count, missing_count):
        """Create a pie chart showing keyword coverage."""
        drawing = Drawing(200, 150)

        pie = Pie()
        pie.x = 50
        pie.y = 25
        pie.width = 100
        pie.height = 100
        pie.data = [matched_count, missing_count]
        pie.labels = [f'Found ({matched_count})', f'Missing ({missing_count})']
        pie.slices[0].fillColor = BRAND_SUCCESS
        pie.slices[1].fillColor = BRAND_PRIMARY
        pie.slices.strokeWidth = 0.5

        drawing.add(pie)
        return drawing

    def generate_report(self, analysis_result, optimization_result=None,
                       resume_filename="Resume", output_path=None):
        """
        Generate a professional PDF report.

        Args:
            analysis_result: Dict with match_score, matched_keywords, missing_keywords, etc.
            optimization_result: Optional dict with optimized content
            resume_filename: Original resume filename
            output_path: Where to save the PDF (optional, returns bytes if None)

        Returns:
            Path to saved file or BytesIO buffer
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer if output_path is None else output_path,
            pagesize=letter,
            rightMargin=50,
            leftMargin=50,
            topMargin=50,
            bottomMargin=50
        )

        story = []

        # Header
        story.append(Paragraph(self.business_name, self.styles['ReportTitle']))
        story.append(Paragraph("ATS Resume Optimization Report", self.styles['Heading2']))
        story.append(Spacer(1, 10))

        # Meta info
        meta_data = [
            ["Report Date:", datetime.now().strftime("%B %d, %Y")],
            ["Resume Analyzed:", resume_filename],
        ]
        meta_table = Table(meta_data, colWidths=[120, 300])
        meta_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        # Score Section
        story.append(Paragraph("ATS Compatibility Score", self.styles['SectionHeader']))
        score = analysis_result.get('match_score', 0)
        story.append(self._create_score_visual(score))
        story.append(Spacer(1, 10))

        # Score interpretation
        if score >= 80:
            interpretation = "Excellent! Your resume is highly optimized for this position."
        elif score >= 60:
            interpretation = "Good match. Some improvements recommended below."
        elif score >= 40:
            interpretation = "Moderate match. Significant improvements needed."
        else:
            interpretation = "Low match. Major revisions recommended."

        story.append(Paragraph(interpretation, self.styles['BodyText']))
        story.append(Spacer(1, 15))

        # Summary
        story.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        summary = analysis_result.get('summary', 'No summary available.')
        story.append(Paragraph(summary, self.styles['BodyText']))
        story.append(Spacer(1, 15))

        # Keywords Analysis
        story.append(Paragraph("Keyword Analysis", self.styles['SectionHeader']))

        matched = analysis_result.get('matched_keywords', [])
        missing = analysis_result.get('missing_keywords', [])

        # Keyword chart
        if matched or missing:
            story.append(self._create_keyword_chart(len(matched), len(missing)))

        # Matched keywords
        story.append(Paragraph(f"<b>Keywords Found ({len(matched)}):</b>", self.styles['BodyText']))
        for kw in matched[:10]:  # Limit to 10
            story.append(Paragraph(f"+ {kw}", self.styles['KeywordMatch']))

        story.append(Spacer(1, 10))

        # Missing keywords
        story.append(Paragraph(f"<b>Missing Keywords ({len(missing)}) - Add These!</b>", self.styles['BodyText']))
        for kw in missing[:10]:  # Limit to 10
            story.append(Paragraph(f"- {kw}", self.styles['KeywordMissing']))

        story.append(Spacer(1, 15))

        # Strengths and Gaps
        story.append(Paragraph("Strengths & Areas for Improvement", self.styles['SectionHeader']))

        strengths = analysis_result.get('strength_areas', [])
        gaps = analysis_result.get('gap_areas', [])

        # Create two-column table
        strength_text = "<br/>".join([f"+ {s}" for s in strengths]) if strengths else "None identified"
        gap_text = "<br/>".join([f"- {g}" for g in gaps]) if gaps else "None identified"

        sg_data = [
            [Paragraph("<b>Strengths</b>", self.styles['BodyText']),
             Paragraph("<b>Improvement Areas</b>", self.styles['BodyText'])],
            [Paragraph(strength_text, self.styles['BodyText']),
             Paragraph(gap_text, self.styles['BodyText'])]
        ]
        sg_table = Table(sg_data, colWidths=[240, 240])
        sg_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f5f5f5")),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(sg_table)
        story.append(Spacer(1, 15))

        # Optimization Results (if available)
        if optimization_result:
            story.append(Paragraph("Optimized Content Suggestions", self.styles['SectionHeader']))

            # Professional Summary
            summary = optimization_result.get('professional_summary', '')
            if summary:
                story.append(Paragraph("<b>Recommended Professional Summary:</b>", self.styles['BodyText']))
                story.append(Paragraph(summary, self.styles['BodyText']))
                story.append(Spacer(1, 10))

            # Optimized bullets
            bullets = optimization_result.get('optimized_experience', [])
            if bullets:
                story.append(Paragraph("<b>Optimized Experience Bullets:</b>", self.styles['BodyText']))
                for i, item in enumerate(bullets[:5], 1):  # Limit to 5
                    story.append(Paragraph(
                        f"<b>{i}.</b> {item.get('optimized', 'N/A')}",
                        self.styles['BodyText']
                    ))
                story.append(Spacer(1, 10))

            # Skills
            skills = optimization_result.get('skills_section', {})
            if skills:
                story.append(Paragraph("<b>Recommended Skills Section:</b>", self.styles['BodyText']))
                if skills.get('technical'):
                    story.append(Paragraph(f"Technical: {', '.join(skills['technical'][:8])}", self.styles['BodyText']))
                if skills.get('tools'):
                    story.append(Paragraph(f"Tools: {', '.join(skills['tools'][:8])}", self.styles['BodyText']))

        # Footer
        story.append(Spacer(1, 30))
        story.append(Paragraph("_" * 80, self.styles['Footer']))
        story.append(Paragraph(
            f"Generated by {self.business_name} | {self.contact_email}",
            self.styles['Footer']
        ))
        story.append(Paragraph(
            "This report is confidential and intended for the recipient only.",
            self.styles['Footer']
        ))

        # Build PDF
        doc.build(story)

        if output_path:
            return output_path
        else:
            buffer.seek(0)
            return buffer


def generate_client_report(analysis_result, optimization_result=None,
                          resume_filename="Resume", output_path="ATS_Report.pdf",
                          business_name="Resume Optimization Pro", contact_email=""):
    """
    Convenience function to generate a client-ready PDF report.

    Args:
        analysis_result: Analysis results dict
        optimization_result: Optional optimization results dict
        resume_filename: Original resume filename
        output_path: Where to save the PDF
        business_name: Your business name for branding
        contact_email: Your contact email for footer

    Returns:
        Path to the saved PDF
    """
    generator = ATSReportGenerator(business_name, contact_email)
    return generator.generate_report(
        analysis_result,
        optimization_result,
        resume_filename,
        output_path
    )


# Example usage
if __name__ == "__main__":
    # Test with sample data
    sample_analysis = {
        "match_score": 72,
        "summary": "Your resume shows strong technical skills but lacks specific industry keywords. Adding quantified achievements and ATS-friendly formatting will significantly improve your chances.",
        "matched_keywords": ["Python", "Data Analysis", "Excel", "SQL", "Project Management"],
        "missing_keywords": ["Machine Learning", "Agile", "Stakeholder Management", "KPIs", "Data Visualization", "Tableau", "Leadership"],
        "strength_areas": ["Strong technical foundation", "Clear work history progression", "Good education credentials"],
        "gap_areas": ["Missing quantified achievements", "No leadership examples", "Generic job descriptions"]
    }

    sample_optimization = {
        "professional_summary": "Results-driven Data Analyst with 3+ years of experience leveraging Python and SQL to deliver actionable insights. Proven track record of reducing reporting time by 40% and driving $500K in cost savings through data-driven recommendations.",
        "optimized_experience": [
            {"optimized": "Developed automated Python scripts that reduced data processing time by 60%, saving 15+ hours weekly"},
            {"optimized": "Led cross-functional team of 5 to implement new analytics dashboard, increasing stakeholder engagement by 35%"},
            {"optimized": "Analyzed customer data to identify trends, resulting in $200K revenue increase through targeted campaigns"}
        ],
        "skills_section": {
            "technical": ["Python", "SQL", "Excel", "Tableau", "Machine Learning"],
            "tools": ["Jupyter", "Git", "AWS", "Power BI"],
            "soft_skills": ["Leadership", "Communication", "Problem Solving"]
        }
    }

    output = generate_client_report(
        sample_analysis,
        sample_optimization,
        "John_Doe_Resume.pdf",
        "Sample_ATS_Report.pdf",
        "Kade's Resume Optimization",
        "kade@example.com"
    )
    print(f"Report generated: {output}")
