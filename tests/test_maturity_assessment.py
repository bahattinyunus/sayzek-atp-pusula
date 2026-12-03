"""SAYZEK Geliştirici Olgunluk Değerlendirme Modülü için birim testleri."""

from __future__ import annotations

import math
import pytest

from pusula.maturity_assessment import (
    AXIS_KEYS,
    AXIS_MODULES,
    CompetencyProfile,
    MaturityAssessor,
    MaturityReport,
    assess_profile,
)


class TestCompetencyProfileValidation:
    """CompetencyProfile 0–100 aralığı ve tip doğrulama testleri."""

    def test_valid_boundary_scores(self) -> None:
        zero_profile = CompetencyProfile(0, 0, 0, 0, 0, 0)
        assert all(v == 0.0 for v in zero_profile.as_dict().values())

        max_profile = CompetencyProfile(100, 100.0, 100, 100.0, 100, 100)
        assert all(v == 100.0 for v in max_profile.as_dict().values())

    @pytest.mark.parametrize("axis", AXIS_KEYS)
    @pytest.mark.parametrize("bad_value", [-0.1, -50.0, 100.01, 150.0, math.nan, math.inf, -math.inf])
    def test_out_of_range_and_non_finite_scores_raise(self, axis: str, bad_value: float) -> None:
        kwargs = {k: 50.0 for k in AXIS_KEYS}
        kwargs[axis] = bad_value
        with pytest.raises(ValueError, match=axis):
            CompetencyProfile(**kwargs)

    def test_boolean_score_rejected(self) -> None:
        with pytest.raises(ValueError, match="edge_swap_c"):
            CompetencyProfile(
                edge_swap_c=True,  # type: ignore[arg-type]
                cpp_rtos=50,
                cognitive_ew=50,
                swarm_vslam=50,
                eo_ir_targeting=50,
                air_gapped_c2=50,
            )


class TestMaturityLevels:
    """Seviye 1 -> Seviye 4 sınıflandırma ve sınır değer testleri."""

    def test_level_1_arastirmaci(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=20,
            cpp_rtos=15,
            cognitive_ew=25,
            swarm_vslam=30,
            eo_ir_targeting=45,
            air_gapped_c2=35,
        )
        report = assess_profile(profile)
        assert isinstance(report, MaturityReport)
        assert report.level == 1
        assert report.role_title == "Araştırmacı"
        assert report.overall_score == pytest.approx(28.33, abs=0.01)

    def test_level_2_gomulu_yz_muhendisi(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=60,
            cpp_rtos=55,
            cognitive_ew=40,
            swarm_vslam=45,
            eo_ir_targeting=55,
            air_gapped_c2=45,
        )
        report = assess_profile(profile)
        assert report.level == 2
        assert report.role_title == "Gömülü Yapay Zekâ Mühendisi"
        assert report.overall_score == 50.0

    def test_level_3_sistem_entegratoru(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=75,
            cpp_rtos=70,
            cognitive_ew=65,
            swarm_vslam=82,
            eo_ir_targeting=78,
            air_gapped_c2=68,
        )
        report = assess_profile(profile)
        assert report.level == 3
        assert report.role_title == "Sistem Entegratörü"
        assert 65.0 <= report.overall_score < 85.0

    def test_level_4_sistem_mimari(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=92,
            cpp_rtos=88,
            cognitive_ew=90,
            swarm_vslam=95,
            eo_ir_targeting=87,
            air_gapped_c2=91,
        )
        report = assess_profile(profile)
        assert report.level == 4
        assert report.role_title == "Sistem Mimarı"
        assert report.overall_score >= 85.0

    @pytest.mark.parametrize(
        ("score", "expected_level", "expected_title"),
        [
            (0.0, 1, "Araştırmacı"),
            (39.99, 1, "Araştırmacı"),
            (40.0, 2, "Gömülü Yapay Zekâ Mühendisi"),
            (64.99, 2, "Gömülü Yapay Zekâ Mühendisi"),
            (65.0, 3, "Sistem Entegratörü"),
            (84.99, 3, "Sistem Entegratörü"),
            (85.0, 4, "Sistem Mimarı"),
            (100.0, 4, "Sistem Mimarı"),
        ],
    )
    def test_exact_level_thresholds(
        self, score: float, expected_level: int, expected_title: str
    ) -> None:
        profile = CompetencyProfile(score, score, score, score, score, score)
        report = MaturityAssessor().evaluate(profile)
        assert report.level == expected_level
        assert report.role_title == expected_title


class TestWeakestAxisRecommendations:
    """En zayıf eksen tespiti, modül eşleme ve eylem planı testleri."""

    def test_weakest_axes_map_to_expected_pusula_modules(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=85,
            cpp_rtos=80,
            cognitive_ew=25,
            swarm_vslam=90,
            eo_ir_targeting=78,
            air_gapped_c2=30,
        )
        report = MaturityAssessor().evaluate(profile)

        assert report.weakest_axes == ["cognitive_ew", "air_gapped_c2"]
        assert report.strongest_axes == ["swarm_vslam", "edge_swap_c"]

        expected_modules = [
            *AXIS_MODULES["cognitive_ew"],
            *AXIS_MODULES["air_gapped_c2"],
        ]
        assert report.recommended_modules == expected_modules
        # 2 zayıf eksen kilometre taşı + 1 seviye ilerleme adımı
        assert len(report.action_plan) == 3
        assert "Bilişsel Elektronik Harp" in report.action_plan[0]
        assert "Kapalı Ağ" in report.action_plan[1]

    def test_recommended_modules_are_deduplicated_preserving_order(self) -> None:
        # edge_swap_c ve cpp_rtos her ikisi de pusula.edge_ai içerir
        profile = CompetencyProfile(
            edge_swap_c=20,
            cpp_rtos=25,
            cognitive_ew=85,
            swarm_vslam=90,
            eo_ir_targeting=88,
            air_gapped_c2=80,
        )
        report = MaturityAssessor().evaluate(profile)
        assert report.weakest_axes == ["edge_swap_c", "cpp_rtos"]
        assert report.recommended_modules == [
            "pusula.edge_ai",
            "pusula.benchmarks",
            "cpp/edge_rt_demo.cpp",
        ]
        assert len(report.recommended_modules) == len(set(report.recommended_modules))

    def test_custom_weights_affect_overall_score_and_validation(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=100,
            cpp_rtos=100,
            cognitive_ew=20,
            swarm_vslam=20,
            eo_ir_targeting=20,
            air_gapped_c2=20,
        )
        heavy_edge = MaturityAssessor(
            weights={
                "edge_swap_c": 5.0,
                "cpp_rtos": 5.0,
                "cognitive_ew": 1.0,
                "swarm_vslam": 1.0,
                "eo_ir_targeting": 1.0,
                "air_gapped_c2": 1.0,
            }
        )
        report = heavy_edge.evaluate(profile)
        # (100*5 + 100*5 + 20*4) / 14 = 1080 / 14 = 77.14
        assert report.overall_score == pytest.approx(77.14, abs=0.01)
        assert report.level == 3

        with pytest.raises(ValueError, match="Ağırlıklar"):
            MaturityAssessor(weights={"edge_swap_c": 1.0})

        with pytest.raises(ValueError, match="pozitif"):
            MaturityAssessor(weights={k: 0.0 if k == "cpp_rtos" else 1.0 for k in AXIS_KEYS})


class TestMarkdownReport:
    """MaturityReport.to_markdown() çıktı formatı testleri."""

    def test_to_markdown_contains_required_sections_and_data(self) -> None:
        profile = CompetencyProfile(
            edge_swap_c=70,
            cpp_rtos=42,
            cognitive_ew=50,
            swarm_vslam=88,
            eo_ir_targeting=74,
            air_gapped_c2=66,
        )
        report = MaturityAssessor().evaluate(profile)
        md = report.to_markdown()

        assert "# SAYZEK Geliştirici Olgunluk Değerlendirme Raporu" in md
        assert f"**Seviye {report.level}**" in md
        assert f"**{report.role_title}**" in md
        assert f"`{report.overall_score:.2f} / 100`" in md
        assert "## Yetkinlik Özeti" in md
        assert "## Önerilen `pusula` Modülleri" in md
        assert "## Mühendislik Eylem Planı" in md

        for axis in report.weakest_axes:
            assert f"`{axis}`" in md
        for mod in report.recommended_modules:
            assert f"- `{mod}`" in md
        assert "1. " in md
        assert "2. " in md
