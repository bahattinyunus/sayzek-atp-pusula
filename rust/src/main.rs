//! CLI demonstration for `pusula-safety-core`.

#![forbid(unsafe_code)]

use pusula_safety_core::{crc16_ccitt, verify_roe, ActionType, ProposedAction, RoePolicy};

fn main() {
    println!("================================================================");
    println!("SAYZEK-ATP-PUSULA | Rust Safety-Critical Reference Core (Demo)");
    println!("================================================================\n");

    // 1. CRC-16/CCITT-FALSE telemetry integrity check
    let check_vector = b"123456789";
    let check_crc = crc16_ccitt(check_vector);
    let telemetry_payload = b"PUSULA-TELEMETRY-V1";
    let telemetry_crc = crc16_ccitt(telemetry_payload);

    println!("[1] CRC-16/CCITT-FALSE Bütünlük Doğrulaması (Poly=0x1021, Init=0xFFFF)");
    println!(
        "    Standart Vektör b\"123456789\"      -> 0x{:04X} (beklenen 0x29B1, durum={})",
        check_crc,
        if check_crc == 0x29B1 { "PASS" } else { "FAIL" }
    );
    println!(
        "    Taktik Çerçeve  b\"PUSULA-TELEMETRY-V1\" -> 0x{:04X}\n",
        telemetry_crc
    );

    // 2. Deterministic ROE verification gate (3 tactical cases)
    let policy = RoePolicy::default();
    let tactical_cases = [
        ProposedAction {
            action_id: String::from("CASE-01-ISR"),
            action_type: ActionType::Recon,
            target_confidence: 0.94,
            ood_score: 0.08,
            in_civilian_exclusion_zone: false,
            collateral_risk: 0.02,
            human_approved: false,
        },
        ProposedAction {
            action_id: String::from("CASE-02-KINETIC-HITL"),
            action_type: ActionType::KineticEngage,
            target_confidence: 0.91,
            ood_score: 0.12,
            in_civilian_exclusion_zone: false,
            collateral_risk: 0.05,
            human_approved: false,
        },
        ProposedAction {
            action_id: String::from("CASE-03-CIVILIAN-OOD"),
            action_type: ActionType::KineticEngage,
            target_confidence: 0.62,
            ood_score: 0.58,
            in_civilian_exclusion_zone: true,
            collateral_risk: 0.34,
            human_approved: false,
        },
    ];

    println!("[2] Deterministik ROE Doğrulama Kapısı (RULE-01..RULE-05)");
    for (idx, action) in tactical_cases.iter().enumerate() {
        let verdict = verify_roe(action, &policy);
        println!(
            "    Senaryo {}: {} | Tür: {} | Durum: {} | Onay: {}",
            idx + 1,
            action.action_id,
            action.action_type,
            verdict.status,
            verdict.approved
        );
        println!("      İhlal Kuralları: {:?}", verdict.violated_rules);
        println!("      Denetim Özeti  : {}\n", verdict.audit_summary);
    }
}
