from __future__ import annotations

import io
from unittest import TestCase
from unittest.mock import patch

from pypdf import PdfReader

from app.rd_paper import (
    _build_stage_data,
    _evidence_scoped_prose,
    _is_thesis_relevant_source,
    rd_report_pdf_bytes,
    render_rd_report_html,
)


def _report(source_evaluations: list[dict] | None = None) -> dict:
    bibliography = [
        {
            "citation_key": "[1]",
            "full_reference": "Example Author. (2025). Relevant study.",
            "title": "Relevant study",
            "source_url": "https://example.test/source",
        }
    ]
    return {
        "paper_title": "A test thesis",
        "pattern_id": 1,
        "pattern_title": "A test thesis",
        "pattern_statement": "A claim requiring validation.",
        "hypothesis_formulation": "A claim requiring validation.",
        "abstract": "Preliminary research report.",
        "front_matter": {},
        "introduction_framework": {
            "problem_statement": "A claim requiring validation.",
            "literature_review": "Relevant literature is reviewed here.",
            "source_evaluations": source_evaluations or [],
            "objectives": [],
        },
        "methodology_design": {},
        "testing_evaluation": {
            "experimental_setup": "No experiment is documented.",
            "data_analysis_results": "No empirical result is established.",
            "discussion": "The source supports this limited point. [1] An unsupported claim is omitted.",
        },
        "back_matter": {
            "conclusion": "The source supports this limited conclusion. [1]",
            "recommended_solutions": "An action supported by the source. [1]",
            "future_scope": "Further validation is needed.",
            "references": bibliography,
        },
        "recommended_solutions": "An action supported by the source. [1]",
        "bibliography": bibliography,
        "matrix_evaluation": {},
        "matrix_scores": {},
        "indicators": {},
        "_meta": {},
    }


class RDReportIntegrityTests(TestCase):
    def test_unreviewed_upload_is_recorded_but_not_treated_as_relevant(self) -> None:
        stage = _build_stage_data(
            2,
            {"title": "A test thesis", "statement": "A claim requiring validation."},
            {
                "_comprehensive_sources": {
                    "source_records": [
                        {"num": 1, "title": "Uploaded study", "field": "research"}
                    ]
                }
            },
            fields=[],
            field_pretty="Research",
            evidence_excerpts=[],
            evaluation={},
            bibliography=[],
            llm_sections={},
        )

        source = stage["source_evaluations"][0]
        self.assertEqual(source["relevance"], "Insufficient Evidence")
        self.assertFalse(_is_thesis_relevant_source(source))

    def test_stage_two_withholds_uncited_problem_claims_and_cites_relevant_literature(self) -> None:
        source = {
            "source_num": 1,
            "source_title": "Relevant study",
            "relevance": "Directly Relevant",
            "relevance_reason": "It addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        stage = _build_stage_data(
            2,
            {"title": "A test thesis", "statement": "A claim requiring validation."},
            {},
            fields=[],
            field_pretty="Research",
            evidence_excerpts=[],
            evaluation={},
            bibliography=[{"title": "Relevant study"}],
            llm_sections={
                "problem_statement": "This unsupported problem claim has enough words to avoid the short fallback.",
                "literature_review": "The cited study reports a relevant finding [1]. An uncited result is omitted.",
                "objectives": ["Define the question and evaluate the proposed claim."],
                "source_evaluations": [source],
            },
        )

        self.assertNotIn("unsupported problem claim", stage["problem_statement"])
        self.assertIn("The cited study reports a relevant finding [1].", stage["literature_review"])
        self.assertNotIn("An uncited result", stage["literature_review"])
        self.assertIn("[1]", stage["source_evaluations"][0]["key_evidence_and_arguments"])

    def test_later_stages_require_support_citations_and_label_methodology_fallbacks(self) -> None:
        source = {
            "source_num": 1,
            "source_title": "Relevant study",
            "relevance": "Directly Relevant",
            "relevance_reason": "It addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        inputs = {
            "source_evaluations": [source],
            "system_architecture": "A cited architecture claim [1]. An uncited design claim.",
            "architecture_nodes": ["An uncited stage"],
            "technical_specifications": "An uncited technical specification.",
            "implementation_process": "An uncited implementation claim.",
            "experimental_setup": "A concise cited setup [1].",
            "data_analysis_results": "A result with a wrong source [2].",
            "discussion": "A cited discussion point [1].",
            "conclusion": "A conclusion with a wrong source [2].",
            "future_scope": "An uncited future claim.",
            "recommended_solutions": "A recommendation with a wrong source [2].",
        }
        existing = {
            "introduction_framework": {"problem_statement": "A question."},
            "testing_evaluation": {"discussion": "A cited discussion point [1]."},
        }
        common = {
            "fields": [],
            "field_pretty": "Research",
            "evidence_excerpts": [],
            "evaluation": {},
            "bibliography": [{"title": "Relevant study"}],
            "llm_sections": inputs,
        }

        methodology = _build_stage_data(3, {"title": "A test thesis"}, existing, **common)
        testing = _build_stage_data(4, {"title": "A test thesis"}, existing, **common)
        back_matter = _build_stage_data(5, {"title": "A test thesis"}, existing, **common)

        self.assertIn("A cited architecture claim [1].", methodology["system_architecture"])
        self.assertNotIn("An uncited design claim", methodology["system_architecture"])
        self.assertIn("Proposed validation methodology", methodology["implementation_process"])
        self.assertIn("[1]", testing["experimental_setup"])
        self.assertNotIn("A result with a wrong source", testing["data_analysis_results"])
        self.assertIn("A cited discussion point [1].", testing["discussion"])
        self.assertIn("no cited conclusion was generated", back_matter["conclusion"])
        self.assertIn("no cited recommendation was generated", back_matter["recommended_solutions"])
        self.assertIn("Proposed validation methodology", back_matter["future_scope"])

    def test_scopes_prose_to_relevant_supporting_citations_per_sentence(self) -> None:
        result = _evidence_scoped_prose(
            "First supported sentence [1]. Second supported sentence is uncited. "
            "Third sentence has a wrong citation [2].",
            {1},
            "No relevant support.",
        )

        self.assertIn("First supported sentence [1].", result)
        self.assertNotIn("Second supported sentence", result)
        self.assertNotIn("Third sentence", result)
        self.assertNotIn("[2]", result)
        self.assertIn("Uncited or unverified sentence(s) were omitted.", result)

    def test_discussion_cites_relevant_supporting_and_qualifying_sources(self) -> None:
        supporting = {
            "source_num": 1,
            "source_title": "Supporting study",
            "relevance": "Directly Relevant",
            "relevance_reason": "It addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        qualifying = {
            "source_num": 2,
            "source_title": "Qualifying study",
            "relevance": "Partially Relevant",
            "relevance_reason": "It qualifies the thesis scope.",
            "stance": "Partially Supports / Qualifies",
            "relationship_to_thesis": "It limits the stated mechanism.",
            "key_evidence_and_arguments": "It reports a relevant caveat.",
        }
        report = _report([supporting, qualifying])
        bibliography = report["bibliography"] + [
            {
                "citation_key": "[2]",
                "full_reference": "Example Author. (2024). Qualifying study.",
                "title": "Qualifying study",
                "source_url": "https://example.test/qualifying",
            }
        ]
        report["bibliography"] = bibliography
        report["back_matter"]["references"] = bibliography
        report["introduction_framework"]["literature_review"] = (
            "The qualifying study narrows the claim [2]. This uncited literature sentence is omitted."
        )
        report["testing_evaluation"]["discussion"] = (
            "The qualifying study challenges the argument [2]. The supporting study reports this point [1]."
        )

        html = render_rd_report_html(report)
        self.assertIn("The qualifying study narrows the claim", html)
        self.assertNotIn("This uncited literature sentence", html)
        self.assertIn("The qualifying study challenges the argument", html)
        self.assertIn("The supporting study reports this point", html)

        with patch("app.rd_paper.generate_visual_pdf_from_html", return_value=None):
            pdf = rd_report_pdf_bytes(report)
        text = " ".join(
            (page.extract_text() or "")
            for page in PdfReader(io.BytesIO(pdf)).pages
        )
        self.assertIn("The qualifying study narrows the claim", text)
        self.assertNotIn("This uncited literature sentence", text)
        self.assertIn("The qualifying study challenges the argument", text)
        self.assertIn("The supporting study reports this", text)

    def test_html_places_discussion_recommendations_and_conclusion_in_requested_sections(self) -> None:
        source = {
            "source_num": 1,
            "source_title": "Relevant study",
            "field": "research",
            "relevance": "Directly Relevant",
            "relevance_reason": "The excerpt addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        html = render_rd_report_html(_report([source]))

        self.assertNotIn("3.2b", html)
        self.assertIn("5.3 Discussion", html)
        self.assertNotIn("5.3 Thesis-Relevant Source Audit", html)
        self.assertIn("5.4 Evidence-Based Recommendations", html)
        self.assertLess(html.index("5.3 Discussion"), html.index("5.4 Evidence-Based Recommendations"))
        self.assertLess(html.index("5.4 Evidence-Based Recommendations"), html.index("6.1 Conclusion"))
        self.assertIn("Relevant study", html)

    def test_unrelated_upload_is_not_listed_in_references_or_discussion(self) -> None:
        relevant = {
            "source_num": 2,
            "source_title": "Relevant study",
            "relevance": "Directly Relevant",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        unrelated = {
            "source_num": 1,
            "source_title": "Unused dataset",
            "relevance": "Not Relevant",
            "stance": "Does Not Support / Contradicts Thesis",
            "relationship_to_thesis": "It does not address the thesis.",
            "key_evidence_and_arguments": "No relevant finding.",
        }
        report = _report([unrelated, relevant])
        bibliography = [
            {
                "citation_key": "[1]",
                "full_reference": "Unused Dataset. (2025). Unused dataset.",
                "title": "Unused dataset",
            },
            {
                "citation_key": "[2]",
                "full_reference": "Example Author. (2025). Relevant study.",
                "title": "Relevant study",
            },
        ]
        report["bibliography"] = bibliography
        report["back_matter"]["references"] = bibliography
        report["testing_evaluation"]["discussion"] = "The evidence supports this point [2]."

        html = render_rd_report_html(report)
        self.assertNotIn("Unused dataset", html)
        self.assertIn("id='bib-item-2'", html)
        self.assertIn("href=\"#bib-item-2\"", html)
        self.assertIn("Example Author. (2025). Relevant study.", html)

        with patch("app.rd_paper.generate_visual_pdf_from_html", return_value=None):
            pdf = rd_report_pdf_bytes(report)
        text = " ".join(
            (page.extract_text() or "")
            for page in PdfReader(io.BytesIO(pdf)).pages
        )
        self.assertNotIn("Unused dataset", text)
        self.assertIn("2. Example Author. (2025). Relevant study.", text)

    def test_html_and_pdf_fall_back_when_no_source_supports_the_thesis(self) -> None:
        irrelevant = {
            "source_num": 1,
            "source_title": "Unrelated study",
            "relevance": "Not Relevant",
            "relevance_reason": "The excerpt does not address the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "No direct relationship.",
            "key_evidence_and_arguments": "Unrelated finding.",
        }
        report = _report([irrelevant])
        report["testing_evaluation"]["discussion"] = "Unrelated assertion. [1]"
        report["back_matter"]["conclusion"] = "Unsupported conclusion. [1]"
        report["back_matter"]["recommended_solutions"] = "Unsupported recommendation. [1]"
        report["recommended_solutions"] = "Unsupported recommendation. [1]"

        html = render_rd_report_html(report)
        self.assertIn("No thesis-relevant uploaded source was assessed as supporting the thesis", html)
        self.assertNotIn("Unsupported conclusion.", html)
        self.assertNotIn("Unsupported recommendation.", html)

        with patch("app.rd_paper.generate_visual_pdf_from_html", return_value=None):
            pdf = rd_report_pdf_bytes(report)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("5.3 Discussion", text)
        self.assertIn("5.4 Evidence-Based Recommendations", text)
        self.assertIn("6.1 Conclusion", text)
        self.assertNotIn("3.2b", text)
        self.assertNotIn("Unsupported conclusion.", text)
        self.assertNotIn("Unsupported recommendation.", text)

    def test_supporting_source_with_missing_cited_prose_uses_accurate_fallbacks(self) -> None:
        supporting = {
            "source_num": 1,
            "source_title": "Relevant study",
            "relevance": "Directly Relevant",
            "relevance_reason": "The excerpt addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        report = _report([supporting])
        report["testing_evaluation"]["discussion"] = "Discussion without a usable citation. [99]"
        report["back_matter"]["conclusion"] = "Conclusion without a usable citation. [99]"
        report["back_matter"]["recommended_solutions"] = "Recommendation without a usable citation. [99]"
        report["recommended_solutions"] = "Recommendation without a usable citation. [99]"

        html = render_rd_report_html(report)
        self.assertIn("No source-cited discussion is available", html)
        self.assertIn("no cited recommendation was generated", html)
        self.assertIn("no cited conclusion was generated", html)
        self.assertNotIn("No thesis-relevant uploaded source was assessed as supporting the thesis", html)

        with patch("app.rd_paper.generate_visual_pdf_from_html", return_value=None):
            pdf = rd_report_pdf_bytes(report)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        normalized_text = " ".join(text.split())
        self.assertIn("No source-cited discussion is available", normalized_text)
        self.assertIn("no cited recommendation was generated", normalized_text)
        self.assertIn("no cited conclusion was generated", normalized_text)
        self.assertNotIn("No thesis-relevant uploaded source was assessed as supporting the thesis", normalized_text)
        self.assertEqual(normalized_text.count("[1]"), 0)

    def test_long_recommendations_and_conclusion_keep_all_cited_paragraphs_in_html_and_pdf(self) -> None:
        supporting = {
            "source_num": 1,
            "source_title": "Relevant study",
            "relevance": "Directly Relevant",
            "relevance_reason": "The excerpt addresses the thesis question.",
            "stance": "Supports Thesis",
            "relationship_to_thesis": "It addresses the stated mechanism.",
            "key_evidence_and_arguments": "It reports the relevant finding.",
        }
        report = _report([supporting])
        recommendation_paragraphs = [
            f"Recommendation paragraph {word} explains a cited feasible step [1]."
            for word in ("one", "two", "three", "four")
        ]
        conclusion_paragraphs = [
            f"Conclusion paragraph {word} evaluates cited thesis evidence [1]."
            for word in ("one", "two", "three", "four")
        ]
        report["recommended_solutions"] = "\n\n".join(recommendation_paragraphs)
        report["back_matter"]["recommended_solutions"] = report["recommended_solutions"]
        report["back_matter"]["conclusion"] = "\n\n".join(conclusion_paragraphs)

        html = render_rd_report_html(report)
        recommendations_html = html.split("5.4 Evidence-Based Recommendations", 1)[1].split(
            "6. Conclusions", 1
        )[0]
        conclusion_html = html.split("6.1 Conclusion", 1)[1].split("6.2 Proposed Future", 1)[0]
        self.assertEqual(recommendations_html.count("class='rec-item'"), 4)
        self.assertEqual(conclusion_html.count("<p class='body'>"), 4)
        for paragraph in recommendation_paragraphs + conclusion_paragraphs:
            self.assertIn(paragraph.split(" [1]")[0], html)

        with patch("app.rd_paper.generate_visual_pdf_from_html", return_value=None):
            pdf = rd_report_pdf_bytes(report)
        pdf_text = "\n".join(
            page.extract_text() or ""
            for page in PdfReader(io.BytesIO(pdf)).pages
        )
        recommendation_pdf = pdf_text.split("5.4 Evidence-Based Recommendations", 1)[1].split(
            "6. CONCLUSIONS", 1
        )[0]
        conclusion_pdf = pdf_text.split("6.1 Conclusion & Thesis Evaluation", 1)[1].split(
            "6.2 Proposed Future Validation Methodology", 1
        )[0]
        for paragraph in recommendation_paragraphs:
            self.assertIn(paragraph, recommendation_pdf)
        for paragraph in conclusion_paragraphs:
            self.assertIn(paragraph, conclusion_pdf)
        self.assertEqual(recommendation_pdf.count("[1]"), 4)
        self.assertEqual(conclusion_pdf.count("[1]"), 4)


if __name__ == "__main__":
    import unittest

    unittest.main()
