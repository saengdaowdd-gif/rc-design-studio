# RC Design Studio V4.1 — Cloud edition

Streamlit online edition prepared for Community Cloud. Same structural calculations and
report exporters as desktop V4.1; no credentials or sample student reports included.
See **DEPLOY_GUIDE_TH.md** for the Thai deployment guide.

Educational engineering design checking only: confirm all assumptions and results independently.
Users should save JSON and reports locally before ending an online session. The public app
makes its preset inputs and results available to viewers; do not upload confidential data.
The original desktop package is separate; no Windows launcher is needed on Community Cloud.

---

# RC Design Studio V4.1
**Slenderness Effects in RC Columns · ACI 318-19 · SI**

เครื่องมือสำหรับงานกลุ่ม 1–4 วิชา Advanced Design of RC Structures — พัฒนาจาก V2 ไม่ต้องลบโปรแกรมเดิม

## ใหม่ใน V4.1 — รายงานสองระดับ
- หน้าจอรายการคำนวณและหน้าตัวอย่างรายงาน: ตารางสรุปภาษาไทย ข้อมูลวัสดุ หน้าตัด จุดต่อ ชุดแรง การตรวจรายละเอียด และตารางสมการ → แทนค่า → ผล → อ้างอิง → คำอธิบาย
- PDF ใหม่: 2 หน้า A4 เสมอ (ไทย/อังกฤษ) หน้าแรกสรุปหน้าตัด ผลควบคุม ตรวจเหล็ก ดริฟต์ และ P–M; หน้าสองผลทุกชุดแรง สมการสำคัญของชุดควบคุม และข้อควรระวัง
- Word และ HTML: รายงานละเอียดภาษาไทย เลือกทุกชุดแรงหรือชุดควบคุม ไม่จำกัด 2 หน้า แยกจาก PDF สำหรับส่งอาจารย์
- เปิด Assignment → รายงาน 2 หน้า → V4.1 → สร้างชุดไฟล์จากผลปัจจุบัน; General → ส่งออกรายงาน → สร้างชุดไฟล์จากผลปัจจุบัน
- ผลตัวอย่างล่าสุดกลุ่ม 3 อยู่ที่ examples/V41_G3_Sample/; PDF เดิมเป็นทางเลือกสำหรับเปรียบเทียบ trial/ต้นทุน
- คง numerical engine เดิม; Q ref. max ใช้ชุดอ้างอิงที่เลือก สามารถต่างจาก Q ราย combination; R ใช้โมเมนต์อันดับหนึ่งจริงในตัวส่วนตาม engine เดิม ไม่ปรับสูตรให้ตามตัวอย่างของเพื่อนโดยไม่ได้รับการยืนยันจากอาจารย์
- PDF ฝังฟอนต์และแสดงภาษาไทยเป็นภาพตัวอักษรความละเอียดสูง (ข้อความไทยบางส่วนเลือกคัดลอกไม่ได้); Word/HTML เป็นข้อความแก้ไขได้
- ดูข้อจำกัดที่ระบุในรายงานทุกครั้ง ผลผ่านหมายถึงผ่านการคัดกรองเท่านั้น

## ใหม่ใน V4
General V4 เพิ่มตัวเลือก SI/US, งานใหม่, เหล็ก DB/US # และ perimeter, Ec/k/ψ/ΣPc override, 1–6 custom combinations, frame Auto/NS/S, รายการคำนวณ, sensitivity, benchmark และ live test; ส่งออก 7 รูปแบบได้ทั้งสองพื้นที่ทำงาน. อ่าน **V4_GUIDE_TH.md** สำหรับขั้นตอน ข้อจำกัดและแหล่งอ้างอิง. ตัวอย่างไฟล์ทั้งเจ็ดอยู่ที่ examples/V41_G3_Sample/. ใช้ port 8506.
## เพิ่มใน V3.1 (เก็บไว้ใน Assignment)
- แท็บ **คู่มือการใช้งาน**: คู่มือไทยตามหน้าจอและตัวอย่าง Group 3 พร้อมดาวน์โหลด USER_GUIDE_TH.md
- แท็บ **วิธีการคำนวณ**: สูตรพร้อมแทนค่าจริง 10 ขั้นตอน เลือก trial หรือข้อมูลปัจจุบัน และเลือก combination; ดาวน์โหลด Markdown แยกจากรายงาน 2 หน้า
- V4 ขยาย core ด้วย options โดยรักษาค่าเดิมเมื่อไม่ใช้ options; PDF ตัวอย่าง V3 เป็น archive
- V4 ใช้พอร์ต 8506 แยกจากโปรแกรมเดิม

## เริ่มใช้งาน (Windows)
1. แตกไฟล์ ZIP ทั้งโฟลเดอร์ ห้ามเปิดไฟล์ .bat ภายใน ZIP
2. ติดตั้ง Python 3.12 หากยังไม่มี (เครื่องที่เคยรัน V2 ได้ใช้ Python เดิมได้)
3. ดับเบิลคลิก `Start_RC_Studio.bat` โปรแกรมสร้าง .venv และติดตั้งไลบรารีครั้งแรก (ต้องใช้อินเทอร์เน็ต)
4. เบราว์เซอร์เปิด http://localhost:8506 หากไม่เปิด ให้พิมพ์ URL เอง
5. คงหน้าต่าง terminal ไว้เมื่อใช้งาน; กด Ctrl+C เพื่อปิด หรือปิด terminal หลัง export ข้อมูลแล้ว
6. ครั้งต่อไปดับเบิลคลิกไฟล์เดิมได้ สร้าง Desktop shortcut: คลิกขวา .bat → Send to → Desktop (create shortcut); เลือก Properties → Change Icon → Browse → `assets/RC_Design_Studio.ico`

macOS/Linux: เปิด Terminal ในโฟลเดอร์แล้ว `bash Start_RC_Studio.sh` (Python 3.10+ ที่รองรับ dependencies)

## วิธีใช้ 6 ขั้น
1. เลือกกลุ่มที่ Sidebar (เริ่มต้น Group 3 B-NS) ข้อมูล trial มาจากโจทย์ ไม่ต้องกรอกใหม่
2. แท็บ **ข้อมูลนำเข้า**: เลือก DB10, 12, 16, 20, 22, 25, 28, 32, 36, 40 หรือกำหนดเอง; จำนวนเหล็กต้องเป็นเลขคู่ (สองชั้นสมมาตร); แก้ b,h,fc,fy,Es,cover,tie,lc,lu,จุดต่อ คาน D/L/W และข้อมูลชั้น; กด **คำนวณ**
3. แท็บ **ผลคำนวณ** และ **P–M Diagram**: ดู Q, ψ, k, klu/r, EI, Pc, δ, Mc, φMn, R, utilization และเหตุผลผ่าน/ไม่ผ่านทุก combination; export CSV/TXT ได้
4. แท็บ **ออกแบบซ้ำ**: เริ่มที่โหมดตามโจทย์ DB20/DB25 (ขั้นขนาด 50 mm, เริ่ม 300–750 mm, เหล็ก 4–16 เส้น); โหมดสำรวจเพิ่มเติมเลือกได้ 10 ขนาดและจำนวน 4–32 เส้น; เปรียบเทียบราคาวัสดุต่อเมตร เลือกตัวเลือกที่ผ่านรายการใดก็ได้ ไม่จำเป็นต้องเลือกอันดับ 1 แล้วกดใช้เป็น Input หรือ export PDF โดยตรง
5. แท็บ **รายงาน 2 หน้า**: ตรวจหน้าตัดที่บันทึกล่าสุด ใส่ชื่อโครงการ/ผู้จัดทำเป็นอังกฤษ (PDF ใช้ฟอนต์วิศวกรรม Latin/Greek ตามตัวอย่าง ShortCol) ดาวน์โหลด PDF A4 **2 หน้าเสมอ**; หน้า 1 trial/current, section, material cost, P–M, controlling combination; หน้า 2 ตาราง ψ,k,klu/r,Q,EI,Pc,δ,Mc,φMn และ checks; กลุ่ม 1/3 มี sensitivity plots; การเปลี่ยนแบบที่ยังไม่ยืนยัน drift แสดง SCREENED / DRIFT REVIEW
6. **T1–T5 & Compare**: ผล benchmark และ regression อัตโนมัติ; กรอกค่าคำนวณมือ T4 แยกสำหรับกลุ่มและ combination ที่เลือก (ค่าจาก trial); ดาวน์โหลดผลทดสอบ PDF แยกจาก 2 หน้า ใช้ความต่างเทียบค่ามือ ≤2%; ไม่กรอก = PENDING ไม่ใช่ผ่าน

**Live test:** กดบันทึกค่าปัจจุบันเป็นฐาน → ไป Input เปลี่ยน lu, fc, W ฯลฯ → คำนวณ → กลับแท็บ Live test เพื่อเปรียบเทียบค่าเดิมกับค่าใหม่และส่งออก CSV; เปลี่ยนแรงลมต้องใช้แรง/แรงเฉือน/Δo ที่สัมพันธ์กับผลวิเคราะห์จริง

**บันทึกงาน:** Export inputs JSON จากแท็บ Input และนำกลับเข้าผ่าน Sidebar; เปลี่ยนกลุ่ม/รีเซ็ตจะคืน trial. การ import แบบที่แก้ไว้ต้องยืนยัน drift ใหม่

## ข้อกำหนดและสมมติฐานที่ต้องเข้าใจ
- โจทย์กลุ่ม 1 กำหนด DB20/25; โหมด extended เป็นการศึกษาเพิ่มเติม ไม่ใช่ผลตามโจทย์เดิมโดยอัตโนมัติ
- พื้นที่เหล็กใช้ πdb²/4; ตำแหน่งสองชั้นสมมาตรในทิศดัดตามโจทย์; ตัวเลือกพื้นที่เหล็กแบบกำหนดเองใช้เฉพาะเมื่อทราบ nominal area จริง
- ACI 318M-19 §25.2.3 ระยะห่างขั้นต่ำ max(40 mm,1.5db,4/3agg); §10.6.1.1 ρ=1–8%; §25.7.2.2 ตรวจเส้นผ่านศูนย์กลางปลอกขั้นต่ำ 10 mm ถึง DB32 และ 13 mm เมื่อเกิน DB32 (ขนาด metric แบบอนุรักษ์นิยม); DB36/40 กับปลอก DB10 จึงถูกคัดออก; ไม่ได้ออกแบบระยะปลอก/crosstie/รายละเอียดแผ่นดินไหว
- f′c หน่วย MPa; E หน่วย MPa, EI หน่วย N·mm², Pc/Pu kN, M kN·m; สัญญาณโจทย์ same sign = single curvature จึงใช้ M1/M2 แบบ ACI เป็นลบ
- k จากรากสมการ Jackson–Moreland ไม่อ่านกราฟ; stiffness จุดต่อ 0.70Ig เสา / 0.35Ig คาน; r=0.3h ตามโจทย์
- EI วิธี (b) เริ่มต้น (0.2EcIg+EsIse)/(1+β); (a) 0.4EcIg/(1+β); (c) ใช้ I/Ig จากผู้ใช้ที่ตรวจตาม §6.6.3.1.1(b) ไม่ใช่การคำนวณ I อัตโนมัติตามข้อ (c)
- Q จำแนกจากชุดแรงด้านข้าง; δs,Q ใช้ได้เมื่อ drift ยังใช้ได้และ δs≤1.5; หลัง resize ใช้ ΣPc ภายใต้สมมติฐานเสาเหมือนกันทั้งชั้นตามโจทย์; ต้องวิเคราะห์แรง/Δo ใหม่ก่อนสรุปจริง
- δns จาก §6.6.4.5 ด้วย Cm, M2,min; Sway ตรวจเพิ่มเติมจากโมเมนต์ปลายขยายและ k local=1 ตามแนวทางอนุรักษ์นิยม
- R=M2nd/M1st ใช้ค่าขนาดโมเมนต์รวมสูงสุด; กรณีหักล้างและ R>1.4 ต้องทบทวน ไม่ถือว่าผ่านแม้ U≤1
- P–M ใช้ strain compatibility, εcu=0.003, แรงเหล็กหักคอนกรีตทับซ้อน, φ แปรผันตาม εt−εy; จำกัด φPn,max=0.80×0.65Po สำหรับ tied column
- ไม่ใช่การออกแบบที่ใช้ก่อสร้างจริง: ดัดแกนเดียว, เสาปลอกเดี่ยว, ไม่มีการคำนวณ frame finite element, shear, seismic, tie spacing/crosstie, anchorage, foundation; ตรวจแบบโดยวิศวกรแยก
- ราคาตั้งต้น 2,500 บาท/m³ และ 30 บาท/kg เป็นสมมติฐาน ไม่ใช่ราคาตลาด; ไม่รวมปลอก แบบหล่อ ค่าแรง หรือฐานราก

## ไฟล์ตัวอย่างและการทดสอบ
`examples/` มี PDF trial และ selected ของ 4 กลุ่ม (8 ไฟล์ × 2 หน้า) และตัวอย่าง G3 extended DB22 แยกอีก 1 ไฟล์ (ศึกษาเพิ่มเติม) พร้อม CSV เปรียบเทียบ strict/extended และ T1–T5 กลุ่ม 3 แยก 4 หน้า (T4 ยัง PENDING). ตัวเลือก selected เป็นผลคัดกรองแบบเข้ม DB20/25; ผลอื่นค้นหาใหม่ได้จากโปรแกรมเอง.
`presets/` มี JSON สำหรับ trial/selected. `TEST_SUMMARY.md` สรุปสิ่งที่ทดสอบจริง; `AI_LOG_TEMPLATE.md` แบบร่างสำหรับกรอกการตรวจของสมาชิก.

ตรวจซ้ำใน terminal จากโฟลเดอร์โปรแกรม (Windows):
```
.venv\Scripts\python.exe validation.py
.venv\Scripts\python.exe regression_v2.py
.venv\Scripts\python.exe regression_v3.py
.venv\Scripts\python.exe ui_v3_test.py
```

T1/T2 ใช้สมมติฐานตัวอย่าง US ตามโจทย์อาจารย์; ไม่ได้มี Wk1 ฉบับเต็มให้ตรวจทุกบรรทัด. T3 สองชั้นสมมติ ≈207.88 kip-ft ที่ 956 kip; Shortcol141_demo.pdf ระบุ perimeter 5+2+2+2+5 เส้น, ค่า 197 kip-ft ที่ 956 kip, โปรแกรม benchmark แยกได้ ≈197.29 kip-ft. ห้ามใช้แทนกัน. ไฟล์ .xlsb ไม่ได้รัน macro; ใช้ข้อมูลที่อ่านได้ใน PDF เท่านั้น. 
T4 automated reference กลุ่ม 3 เป็น regression ไม่ใช่การรับรองด้วยมือ; ให้สมาชิกคำนวณเองและกรอกผล. 

## เอกสารอ้างอิง
- โจทย์งานกลุ่ม Slenderness Effects in RC Columns (ACI 318-19), และ Shortcol141_demo.pdf (เอกสารที่ผู้ใช้ให้)
- ACI 318-19/318M-19 §§6.2.5, 6.6.4.3–6.6.4.6, 10.6.1.1, Table 21.2.2, 22.2, 22.4, 25.2.3, 25.7.2.2; alignment chart commentary R6.2.5.1
- [ACI 318-19, moment magnification](https://www.coipsi.com/wp-content/uploads/ShortpixelBackups/wp-content/uploads/2020/09/ACI-318-19.pdf)
- [StructurePoint Non-Sway Example](https://structurepoint.org/publication/pdf/Slender-Concrete-Columns-Non-Sway-Frame-Moment-Magnification-ACI%20318-19.pdf)
- [StructurePoint Sway Example](https://structurepoint.org/publication/pdf/Slenderness-Effects-for-Concrete-Columns-in-Sway-Frame-Moment-Magnification-Method-ACI-318-19.pdf)
- [Mitrsteel nominal deformed-bar sizes](https://www.mitrsteel.co.th/2017/Specifications/Structural%20purpose/Specification-Deformed%20Bar%20TIS%2024.pdf)
