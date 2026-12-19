# ผลการทดสอบ T1–T5 / Validation

ค่าทดสอบอ้างอิงโจทย์งานกลุ่มและ Wk 1; T4 อ้างรายการคำนวณเดิมกลุ่ม 3 (ยังไม่ใช่การรับรองจากผู้ตรวจอิสระ).
T1–T3 ใช้สมมติฐาน US ตามบทเรียน แยกจาก production SI. ใช้ความคลาดเคลื่อน 2% โดยทั่วไป; 3% เฉพาะ psi ที่ปัดและ T2 ที่อ่านกราฟ. T3 ใช้ช่วง 207–210 ที่ Pu จริง 956 kip (ประมาณ 960).

| Test | จำนวน | ผ่าน | ไม่ผ่าน |
|---|---:|---:|---:|
| T1 | 7 | 7 | 0 |
| T2 | 5 | 5 | 0 |
| T3 | 3 | 3 | 0 |
| T4 | 16 | 16 | 0 |
| T5 | 6 | 6 | 0 |
| Demo | 3 | 3 | 0 |
| Extra | 16 | 16 | 0 |

| Test | Metric | Actual | Reference | Error (%) | Result |
|---|---|---:|---:|---:|---|
| T1 | psi from dimensions | 1.95434 | 2 | 2.28298 | PASS |
| T1 | k numerical | 0.855275 | 0.855 | 0.0322054 | PASS |
| T1 | k lu/r | 29.6181 | 29.6 | 0.0610433 | PASS |
| T1 | Pc kip | 4042.25 | 4042 | 0.00618316 | PASS |
| T1 | delta_ns | 1.17797 | 1.18 | 0.172073 | PASS |
| T1 | Mc kip-ft | 122.98 | 123.2 | 0.178555 | PASS |
| T1 | ACI19 ratio (single curvature) | -0.516284 | -0.516284 | 0 | PASS |
| T2 | k numerical | 1.58949 | 1.6 | 0.657029 | PASS |
| T2 | Pc chart kip | 2084.49 | 2084.4 | 0.00412083 | PASS |
| T2 | delta_s chart | 2.57401 | 2.57 | 0.15618 | PASS |
| T2 | Pc numerical kip | 2112.15 | 2084.4 | 1.3313 | PASS |
| T2 | delta_s numerical | 2.52202 | 2.57 | 1.86688 | PASS |
| T3 | phiPnmax kip | 1060.23 | 1057 | 0.305196 | PASS |
| T3 | phiMn kip-ft at Pu=956 kip | 207.876 | 208.5 | 0.299124 | PASS |
| T3 | phiMn kip-ft at Pu=960 kip | 206.232 | 207 | 0.371186 | PASS |
| Demo | ShortCol phiPnmax kip | 1060.23 | 1060 | 0.0213132 | PASS |
| Demo | ShortCol phiMn kip-ft at Pu=956 | 197.289 | 197 | 0.146781 | PASS |
| Demo | ShortCol demand/capacity % | 106.443 | 106 | 0.417686 | PASS |
| T4 | psi_C | 2.54962 | 2.54962 | 1.59154e-06 | PASS |
| T4 | k_NS | 0.824119 | 0.824119 | 8.79188e-08 | PASS |
| T4 | k lu/r | 38.4589 | 38.4589 | 8.93607e-05 | PASS |
| T4 | Q wind screening | 0.0345813 | 0.0345813 | 2.2792e-06 | PASS |
| T4 | Pu | 2340 | 2340 | 0 | PASS |
| T4 | ratio | 0.202487 | 0.202487 | 3.94738e-09 | PASS |
| T4 | limit | 36.4298 | 36.4298 | 5.75328e-09 | PASS |
| T4 | beta_dns | 0.769231 | 0.769231 | 4.00001e-09 | PASS |
| T4 | EI_ns | 2.19927e+13 | 2.19927e+13 | 2.21303e-06 | PASS |
| T4 | Pc_ns | 8052.25 | 8052.25 | 2.39484e-05 | PASS |
| T4 | Cm | 0.519005 | 0.519005 | 5.50993e-06 | PASS |
| T4 | Mmin | 66.69 | 66.69 | 0 | PASS |
| T4 | delta_ns | 1 | 1 | 0 | PASS |
| T4 | Mc | 225.2 | 225.2 | 0 | PASS |
| T4 | phiMn | 301.138 | 301.138 | 2.28484e-06 | PASS |
| T4 | utilization | 0.747831 | 0.74783 | 8.37761e-05 | PASS |
| T5 | at threshold returns None | True | True | — | PASS |
| T5 | at threshold denominator <=0 | True | True | — | PASS |
| T5 | above threshold returns None | True | True | — | PASS |
| T5 | above threshold denominator <=0 | True | True | — | PASS |
| T5 | member instability warning | True | True | — | PASS |
| T5 | story instability warning | True | True | — | PASS |
| Extra | G1 classification | False | False | — | PASS |
| Extra | G1 combination count | 2 | 2 | 0 | PASS |
| Extra | G2 classification | True | True | — | PASS |
| Extra | G2 combination count | 6 | 6 | 0 | PASS |
| Extra | G3 classification | False | False | — | PASS |
| Extra | G3 combination count | 2 | 2 | 0 | PASS |
| Extra | G4 classification | True | True | — | PASS |
| Extra | G4 combination count | 6 | 6 | 0 | PASS |
| Extra | single ratio | -0.5 | -0.5 | 0 | PASS |
| Extra | double ratio | 0.5 | 0.5 | 0 | PASS |
| Extra | reverse wind P | 320 | 320 | 0 | PASS |
| Extra | reverse wind Mtop | -118 | -118 | 0 | PASS |
| Extra | stale drift disables Q | True | True | — | PASS |
| Extra | Q magnifier >1.5 not permitted | True | True | — | PASS |
| Extra | fixed-fixed k NS | 0.5 | 0.5 | 0 | PASS |
| Extra | fixed-fixed k S | 1 | 1 | 0 | PASS |

## คำอธิบาย
- T2: k จากสมการ = 1.589488 เทียบกราฟ 1.6; δs จากสมการ ≈ 2.522 เทียบ 2.574 (−2.02%). Pc เพิ่มเล็กน้อยเพราะ k ลด.
- T3: φPn,max ≈ 1060.23 kip เทียบ 1057 (ต่าง 0.31%); φMn ที่ Pu=956 ≈207.88 kip-ft. ที่ 960 ≈206.23 kip-ft จึงต้องเปิดเผยว่าต่ำกว่าขอบช่วง 207 เล็กน้อย. ไม่บังคับผลให้เท่าตาราง.
- Demo: Shortcol141_demo.pdf ใช้เหล็กรอบหน้าตัด 5+2+2+2+5 เส้น จึงได้ φMn ≈197.29 kip-ft ที่ Pu=956 kip แตกต่างจาก T3 แบบเหล็กสองด้าน. ไม่แทนที่ T3.
- T4: กลุ่มต้องคำนวณด้วยมือต่างหากแล้วลงนามตรวจความต่าง ≤2%. ชุด assert นี้ตรึงค่าอ้างอิงจากรายการคำนวณเดิม ไม่ใช่การรับรองอิสระ.
- T5: คืนค่า None และแสดงคำเตือนทั้งรายต้นและทั้งชั้น; ไม่ใช้ค่า δ ติดลบ.
