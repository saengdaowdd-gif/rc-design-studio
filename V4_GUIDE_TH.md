# RC Design Studio V4 — คู่มือฉบับงานทั่วไป

## พื้นที่ทำงานสองแบบ
- **งานกลุ่ม 1–4 (Assignment):** คงโจทย์เดิม, วิธีคำนวณละเอียด, T1–T5, T4 คำนวณมือ, optimization, Live test และ PDF สรุป 2 หน้า; เพิ่มชุดส่งออกหลายรูปแบบในแท็บรายงาน
- **งานทั่วไป (General V4):** เลือกจาก Sidebar แล้วเลือก SI หรือ US; โหลดโจทย์กลุ่ม 1–4 หรืองานใหม่ (ไม่มีแรงจนกว่าจะกรอก). T1/T2/T3 เป็น fixture ศึกษาใน SI engine ไม่ใช่การแทนผล legacy Wk1; ผล benchmark แยกในแท็บ Benchmark

## กรอก General V4 ทีละขั้น
1. เลือกหน่วยใน Sidebar (SI: mm, kN, kN·m, MPa; US: in, kip, kip·ft, ksi). เก็บค่าภายใน SI เสมอ การสลับหน่วยแปลงจากค่าที่บันทึกล่าสุด
2. ใน "ตั้งค่า / ข้อมูลเข้า" เลือก frame Auto/Non-sway/Sway; Q max แบบโจทย์ใช้ lateral reference; งานทั่วไปเลือก Q จากทุก combination ได้. กรณีบังคับ NS แต่ Q สูง โปรแกรมไม่ให้ผ่าน
3. กรอก b,h, fc,fy,Es, Ec override ถ้ามี, cover, tie, aggregate. เหล็ก DB10–40, US #3–#18 จาก nominal catalog หรือระบุ diameter/area เอง. แบบ 2 ด้านสมมาตรหรือ perimeter (nx และ ny รวมมุม โดยจำนวนรวม = 2nx+2(ny−2)); แบบจำลอง P–M และ Ise จากตำแหน่งจริง
4. lc, lu, คานและเสาต่อ, ψ/k override (ใช้เฉพาะค่าที่ตรวจจากผลวิเคราะห์) เลือกวิธี EI, r และ δs
5. กรอก P และโมเมนต์ปลายของ D/L (ใช้งาน) และ W (กำลังตามโจทย์) แรงอัดบวก; ใช้ 1–6 combination ของ D/L/W ที่ตั้ง factor เอง ไม่ใช่การสร้างชุดแรงทุกประเภทอัตโนมัติ
6. ข้อมูลชั้น n, ΣPD, ΣPL, ΣPW, Vus, Δo และ sustained load; ใช้ ΣPc ที่คำนวณภายนอกกรณีเสาแต่ละต้นไม่เหมือนกัน. ยืนยันแรงและ drift เฉพาะเมื่อตรวจจริง
7. กดบันทึก/คำนวณ; อ่าน P–M และ demand points, ตรวจทุก combination และ warnings, เปิดรายการคำนวณ. หลังเปลี่ยนหน้าตัดต้องวิเคราะห์แรง/Δo และ ΣPc ใหม่.
8. ค้นหาหน้าตัด, sensitivity และ live baseline เพื่อศึกษาแนวโน้ม (ไม่ใช่การรับรองแบบ)
9. ส่งออกรายงาน → ใส่ชื่อโครงการและผู้จัดทำ → เลือกรายละเอียดเฉพาะ combination ควบคุมหรือทั้งหมด → สร้างชุดไฟล์จากผลปัจจุบัน → ดาวน์โหลดแต่ละชนิด.
10. บันทึก JSON ก่อนปิด; JSON General เปิดใน General V4 และต้องยืนยัน drift ใหม่, V3 JSON ใช้ Assignment.

## ไฟล์ผลลัพธ์ 7 ประเภท
| ไฟล์ | ใช้งาน |
|---|---|
| PDF | สรุป 2 หน้า A4 (ภาษาไทย/English; สมการสำคัญ) |
| DOCX | รายละเอียด แก้ไขใน Word |
| HTML | รายละเอียดพร้อมกราฟใน browser เปิด offline/พิมพ์ได้ |
| XLSX | ผล snapshot 6 แผ่น ไม่ใช่สูตรคำนวณใหม่จาก Excel |
| CSV | ตารางผลทุก combination เปิดได้ด้วย Excel |
| JSON | โมเดลและ options เก็บหน่วย SI เพื่อเปิดต่อ |
| PNG | P–M และรูปหน้าตัด |

ตัวอย่างทั้งหมดจาก Group 3 อยู่ที่ examples/V41_G3_Sample/; รายงานละเอียดแยกจากข้อกำหนดสรุป 2 หน้า.

## ขอบเขตและมาตรฐาน
Core เป็น ACI 318M-19 SI, US เป็นการแปลงหน่วย ไม่ใช่ implementation ACI inch-pound อิสระ. เมนู ACI 318-11 เทียบ sign convention และ legacy strain transition เท่านั้น ไม่ใช่การตรวจครบทุกข้อ. General normal-weight concrete 17–70 MPa, fy 200–550 MPa, หน้าตัดสี่เหลี่ยม 100–5000 mm, เหล็กรวม ≤76; ดัดแกนเดียว เสาปลอกเดี่ยว ไม่ครอบคลุมวงกลม/spiral, biaxial, shear, seismic, tie spacing/crosstie, frame FEA, load envelope กลางช่วง หรือการรับรองแบบก่อสร้าง. ค่าผ่านเป็น screening. กรุณาตรวจตามมาตรฐานและข้อกำหนดอาจารย์.

## แหล่งอ้างอิง
- NIST SP 811: https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9
- FHWA nominal rebar Table A.6 (ACI 318-11): https://www.fhwa.dot.gov/engineering/geotech/pubs/nhi14007.pdf
- StructurePoint slenderness flowchart ACI 318-19: https://structurepoint.org/pdfs/08_Concrete_Column_Slenderness%20Flowchart_Equations_ACI%20318-19.pdf
- StructurePoint strain transition comparison: https://structurepoint.org/publication/pdf/Interaction-Diagram-Tied-Reinforced-Concrete-Column-with-High-Strength-Reinforcing-Bars%20-ACI318-19.pdf
- ACI 318-19 §6.6.4.5/R6.6.4.5.3, §21.2.2, §22.2: ตรวจฉบับมาตรฐานที่มีสิทธิ์เข้าถึงและข้อกำหนดรายวิชา

## รายงาน V4.1
ดูตัวอย่างรายงานละเอียดในโปรแกรมก่อนสร้างไฟล์ แล้วเลือกเฉพาะ combination ควบคุมหรือทุกชุดแรงสำหรับ Word/HTML เท่านั้น PDF จะคง 2 หน้า A4 และใส่ผลทุก combination เสมอ; ไม่รวมกรณี T1–T5 (ส่งรายงานผลทดสอบแยก). ชุดแรงที่เลือกอ่านในหน้าจอไม่เปลี่ยนชุดแรงควบคุมในไฟล์; ข้อมูลจะมาจากอินพุตล่าสุดที่กดบันทึก/คำนวณแล้ว.
