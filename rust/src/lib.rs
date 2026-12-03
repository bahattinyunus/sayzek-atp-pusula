//! SAYZEK-ATP-PUSULA: Safety-Critical Reference Core (`pusula-safety-core`).
//!
//! Zero-dependency, `#![forbid(unsafe_code)]` Rust 2021 reference implementation of:
//! - CRC-16/CCITT-FALSE telemetry frame integrity verification (`src/pusula/telemetry.py`),
//! - Deterministic Neuro-Symbolic Rules of Engagement (ROE) verification gate
//!   enforcing `RULE-01`..`RULE-05` (`src/pusula/roe_verifier.py`).

#![forbid(unsafe_code)]

use std::fmt;

/// CRC-16/CCITT-FALSE generator polynomial (`x^16 + x^12 + x^5 + 1`).
pub const CRC16_CCITT_POLY: u16 = 0x1021;

/// CRC-16/CCITT-FALSE initial shift register value.
pub const CRC16_CCITT_INIT: u16 = 0xFFFF;

/// ROE rule identifier: civilian exclusion zone hard-block.
pub const RULE_01: &str = "RULE-01";
/// ROE rule identifier: out-of-distribution (OOD) anomaly threshold hard-block.
pub const RULE_02: &str = "RULE-02";
/// ROE rule identifier: minimum target classification confidence hard-block.
pub const RULE_03: &str = "RULE-03";
/// ROE rule identifier: maximum collateral risk threshold hard-block.
pub const RULE_04: &str = "RULE-04";
/// ROE rule identifier: mandatory Human-in-the-Loop (HITL) approval gate.
pub const RULE_05: &str = "RULE-05";

/// Returns the doctrine description for a given ROE rule identifier.
#[must_use]
pub fn rule_description(rule_code: &str) -> &'static str {
    match rule_code {
        RULE_01 => "Sivil yasak bölgesi (civilian exclusion zone) ihlali — kesin engelleme.",
        RULE_02 => "Dağılım dışı (OOD) anomali skoru güvenlik üst sınırını aşıyor.",
        RULE_03 => "Hedef sınıflandırma güven düzeyi asgari doktrin eşiğinin altında.",
        RULE_04 => "Tali hasar (collateral risk) olasılığı kabul edilebilir üst sınırı aşıyor.",
        RULE_05 => "Kinetik veya yüksek etkili eylem için İnsan-Döngüde (HITL) onayı zorunludur.",
        _ => "Bilinmeyen ROE kural kodu.",
    }
}

/// Computes the CRC-16/CCITT-FALSE checksum (polynomial `0x1021`, initial `0xFFFF`).
///
/// Matches `src/pusula/telemetry.py::crc16_ccitt` bit-for-bit with zero heap allocations
/// and zero panics.
#[must_use]
pub fn crc16_ccitt(data: &[u8]) -> u16 {
    crc16_ccitt_with_init(data, CRC16_CCITT_INIT)
}

/// Computes the CRC-16/CCITT-FALSE checksum using an explicit initial register value.
#[must_use]
pub fn crc16_ccitt_with_init(data: &[u8], init: u16) -> u16 {
    let mut crc = init;
    for &byte in data {
        crc ^= u16::from(byte) << 8;
        for _ in 0..8 {
            if (crc & 0x8000) != 0 {
                crc = (crc << 1) ^ CRC16_CCITT_POLY;
            } else {
                crc <<= 1;
            }
        }
    }
    crc
}

/// Tactical action classes proposed by an onboard AI decision component.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ActionType {
    /// Intelligence, Surveillance, and Reconnaissance (ISR).
    Recon,
    /// Electronic Warfare jamming / non-kinetic suppression.
    EwJam,
    /// Kinetic / lethal engagement requiring strict ROE and HITL gates.
    KineticEngage,
}

impl ActionType {
    /// Returns the canonical doctrine string representation.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::Recon => "RECON",
            Self::EwJam => "EW_JAM",
            Self::KineticEngage => "KINETIC_ENGAGE",
        }
    }
}

impl fmt::Display for ActionType {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Deterministic verification outcome produced by the ROE assurance gate.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RoeStatus {
    /// All safety invariants and HITL requirements are satisfied.
    Approved,
    /// Safety invariants passed, but mandatory human authorization is pending (`RULE-05`).
    HoldForHuman,
    /// One or more hard safety invariants (`RULE-01`..`RULE-04`) were violated.
    Denied,
}

impl RoeStatus {
    /// Returns the canonical status string representation.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::Approved => "APPROVED",
            Self::HoldForHuman => "HOLD_FOR_HUMAN",
            Self::Denied => "DENIED",
        }
    }
}

impl fmt::Display for RoeStatus {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Tactical action proposal submitted to the deterministic ROE verification gate.
#[derive(Debug, Clone, PartialEq)]
pub struct ProposedAction {
    pub action_id: String,
    pub action_type: ActionType,
    pub target_confidence: f64,
    pub ood_score: f64,
    pub in_civilian_exclusion_zone: bool,
    pub collateral_risk: f64,
    pub human_approved: bool,
}

/// Deterministic ROE and AI assurance policy thresholds.
#[derive(Debug, Clone, PartialEq)]
pub struct RoePolicy {
    pub max_ood_score: f64,
    pub min_target_confidence: f64,
    pub max_collateral_risk: f64,
    pub human_required_actions: Vec<ActionType>,
}

impl Default for RoePolicy {
    fn default() -> Self {
        Self {
            max_ood_score: 0.35,
            min_target_confidence: 0.80,
            max_collateral_risk: 0.15,
            human_required_actions: vec![ActionType::KineticEngage],
        }
    }
}

/// Audit-ready verdict produced by [`verify_roe`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AssuranceVerdict {
    pub approved: bool,
    pub status: RoeStatus,
    pub violated_rules: Vec<&'static str>,
    pub audit_summary: String,
}

#[inline]
fn is_valid_unit_interval(value: f64) -> bool {
    value.is_finite() && (0.0..=1.0).contains(&value)
}

/// Verifies a [`ProposedAction`] against deterministic `RULE-01`..`RULE-05` invariants.
///
/// Guarantees:
/// - **Zero panics**: invalid or `NaN` floating-point telemetry fails closed (`RoeStatus::Denied`)
///   instead of panicking or silently bypassing threshold checks.
/// - **Zero `unsafe` code**: memory safety enforced statically at compile time.
///
/// Rules:
/// - `RULE-01`: Civilian exclusion zone violation (hard-block -> `Denied`)
/// - `RULE-02`: OOD anomaly score exceeds `policy.max_ood_score` (hard-block -> `Denied`)
/// - `RULE-03`: Target confidence below `policy.min_target_confidence` (hard-block -> `Denied`)
/// - `RULE-04`: Collateral risk exceeds `policy.max_collateral_risk` (hard-block -> `Denied`)
/// - `RULE-05`: Mandatory Human-in-the-Loop (HITL) approval missing (`HoldForHuman`)
#[must_use]
pub fn verify_roe(action: &ProposedAction, policy: &RoePolicy) -> AssuranceVerdict {
    let mut has_hard_violation = false;
    let mut violated_rules: Vec<&'static str> = Vec::with_capacity(5);

    if action.in_civilian_exclusion_zone {
        has_hard_violation = true;
        violated_rules.push(RULE_01);
    }

    if !is_valid_unit_interval(action.ood_score)
        || !policy.max_ood_score.is_finite()
        || !(action.ood_score <= policy.max_ood_score)
    {
        has_hard_violation = true;
        violated_rules.push(RULE_02);
    }

    if !is_valid_unit_interval(action.target_confidence)
        || !policy.min_target_confidence.is_finite()
        || !(action.target_confidence >= policy.min_target_confidence)
    {
        has_hard_violation = true;
        violated_rules.push(RULE_03);
    }

    if !is_valid_unit_interval(action.collateral_risk)
        || !policy.max_collateral_risk.is_finite()
        || !(action.collateral_risk <= policy.max_collateral_risk)
    {
        has_hard_violation = true;
        violated_rules.push(RULE_04);
    }

    let requires_human = policy.human_required_actions.contains(&action.action_type);
    if requires_human && !action.human_approved {
        violated_rules.push(RULE_05);
    }

    if has_hard_violation {
        let reasons = violated_rules
            .iter()
            .map(|&rule| format!("{}: {}", rule, rule_description(rule)))
            .collect::<Vec<String>>()
            .join("; ");
        let audit_summary = format!(
            "[{} | {}] REDDEDİLDİ (DENIED). İhlal edilen kurallar -> {}",
            action.action_id, action.action_type, reasons
        );
        AssuranceVerdict {
            approved: false,
            status: RoeStatus::Denied,
            violated_rules,
            audit_summary,
        }
    } else if violated_rules.contains(&RULE_05) {
        let audit_summary = format!(
            "[{} | {}] İNSAN ONAYI BEKLENİYOR (HOLD_FOR_HUMAN). Emniyet eşikleri sağlandı ancak {}: {}",
            action.action_id,
            action.action_type,
            RULE_05,
            rule_description(RULE_05)
        );
        AssuranceVerdict {
            approved: false,
            status: RoeStatus::HoldForHuman,
            violated_rules,
            audit_summary,
        }
    } else {
        let hitl_note = if requires_human {
            "İnsan-döngüde (HITL) onayı doğrulandı."
        } else {
            "Otonom icra kapsamındadır."
        };
        let audit_summary = format!(
            "[{} | {}] ONAYLANDI (APPROVED). Tüm ROE ve YZ güvence değişmezleri sağlandı. {}",
            action.action_id, action.action_type, hitl_note
        );
        AssuranceVerdict {
            approved: true,
            status: RoeStatus::Approved,
            violated_rules,
            audit_summary,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn baseline_recon_action() -> ProposedAction {
        ProposedAction {
            action_id: String::from("ACT-TEST"),
            action_type: ActionType::Recon,
            target_confidence: 0.92,
            ood_score: 0.10,
            in_civilian_exclusion_zone: false,
            collateral_risk: 0.03,
            human_approved: false,
        }
    }

    #[test]
    fn crc16_ccitt_matches_standard_check_vector() {
        assert_eq!(crc16_ccitt(b"123456789"), 0x29B1);
    }

    #[test]
    fn crc16_ccitt_matches_python_reference_and_detects_bit_flip() {
        assert_eq!(crc16_ccitt(b""), 0xFFFF);
        let payload = b"PUSULA-TELEMETRY-V1";
        let expected = crc16_ccitt(payload);
        assert_eq!(expected, 0x4F30);

        let mut corrupted = *payload;
        corrupted[5] ^= 0x01;
        assert_ne!(crc16_ccitt(&corrupted), expected);
    }

    #[test]
    fn roe_approves_autonomous_recon_within_thresholds() {
        let policy = RoePolicy::default();
        let action = baseline_recon_action();
        let verdict = verify_roe(&action, &policy);

        assert!(verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Approved);
        assert!(verdict.violated_rules.is_empty());
    }

    #[test]
    fn roe_approves_kinetic_action_with_human_approval() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            action_id: String::from("ACT-KIN-OK"),
            action_type: ActionType::KineticEngage,
            human_approved: true,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Approved);
        assert!(verdict.violated_rules.is_empty());
    }

    #[test]
    fn roe_rule_01_denies_civilian_exclusion_zone() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            in_civilian_exclusion_zone: true,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_01]);
    }

    #[test]
    fn roe_rule_02_denies_high_ood_score() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            ood_score: 0.50,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_02]);
    }

    #[test]
    fn roe_rule_03_denies_low_target_confidence() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            target_confidence: 0.65,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_03]);
    }

    #[test]
    fn roe_rule_04_denies_excessive_collateral_risk() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            collateral_risk: 0.25,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_04]);
    }

    #[test]
    fn roe_rule_05_holds_kinetic_action_for_human_approval() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            action_id: String::from("ACT-KIN-HOLD"),
            action_type: ActionType::KineticEngage,
            human_approved: false,
            ..baseline_recon_action()
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::HoldForHuman);
        assert_eq!(verdict.violated_rules, vec![RULE_05]);
    }

    #[test]
    fn roe_hard_violations_take_precedence_over_hitl_hold() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            action_id: String::from("ACT-MULTI"),
            action_type: ActionType::KineticEngage,
            target_confidence: 0.90,
            ood_score: 0.72,
            in_civilian_exclusion_zone: true,
            collateral_risk: 0.10,
            human_approved: false,
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_01, RULE_02, RULE_05]);
    }

    #[test]
    fn roe_exact_boundary_values_are_approved() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            action_id: String::from("ACT-BOUNDARY"),
            action_type: ActionType::EwJam,
            target_confidence: 0.80,
            ood_score: 0.35,
            in_civilian_exclusion_zone: false,
            collateral_risk: 0.15,
            human_approved: false,
        };
        let verdict = verify_roe(&action, &policy);

        assert!(verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Approved);
        assert!(verdict.violated_rules.is_empty());
    }

    #[test]
    fn roe_nan_and_out_of_range_values_fail_closed_without_panic() {
        let policy = RoePolicy::default();
        let action = ProposedAction {
            action_id: String::from("ACT-NAN"),
            action_type: ActionType::Recon,
            target_confidence: 1.5,
            ood_score: f64::NAN,
            in_civilian_exclusion_zone: false,
            collateral_risk: -0.05,
            human_approved: false,
        };
        let verdict = verify_roe(&action, &policy);

        assert!(!verdict.approved);
        assert_eq!(verdict.status, RoeStatus::Denied);
        assert_eq!(verdict.violated_rules, vec![RULE_02, RULE_03, RULE_04]);
    }
}
