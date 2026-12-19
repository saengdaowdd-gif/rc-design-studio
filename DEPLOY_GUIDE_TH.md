# คู่มือเผยแพร่ RC Design Studio V4.1 ออนไลน์

## 1. GitHub
- สมัครหรือเข้าสู่ระบบ https://github.com/ (บัญชีของคุณ)
- เปิด https://github.com/new ตั้งชื่อ repository `rc-design-studio`; แนะนำ Private เพื่อไม่เผยแพร่ source code โดยอัตโนมัติ
- เลือก Add README (เปิด On) เพื่อเริ่มต้น repo; คลิก Create repository
- แตกไฟล์ ZIP แล้วเปิดโฟลเดอร์ RC_Design_Studio_Cloud
- เลือก Add file > Upload files; ลาก **เนื้อหาภายใน** โฟลเดอร์ทั้งหมด (รวม assets, presets, .streamlit) เข้าหน้าเว็บ ไม่ลาก ZIP และไม่ลากโฟลเดอร์ชั้นนอก
- Commit changes เข้าสู่ main. ตรวจว่า app.py และ requirements.txt อยู่ที่ระดับเดียวกันบนหน้าแรกของ repo; assets ต้องเป็น folder
- อาจต้องเปิด Show hidden items ใน File Explorer เพื่อให้เห็น .streamlit/.gitignore (ทั้งสองเป็นการตั้งค่าเสริม)
- ทบทวนโจทย์/ข้อมูลกลุ่มที่อยู่ในโปรแกรมก่อนเปิดสาธารณะ; ไม่อัปโหลดไฟล์ส่วนตัว รหัสผ่าน หรือไฟล์รายงานนักศึกษา

## 2. Streamlit Community Cloud
- เปิด https://share.streamlit.io/ และลงชื่อเข้าใช้/เชื่อมบัญชี GitHub ของคุณ
- อนุญาตสิทธิ์เข้าถึง repository นี้เท่าที่จำเป็น
- กด Create app > Yup, I have an app.
- Repository = <GitHub username>/rc-design-studio
- Branch = main
- Main file path = app.py
- App URL = rc-design-studio-v41 หรือตั้งชื่ออื่นหากชื่อถูกใช้แล้ว
- Advanced settings: Python 3.12; ไม่ต้องใส่ Secrets; กด Save แล้ว Deploy
- รอระบบติดตั้ง dependencies และเปิดหน้าแอป

## 3. เปิดให้คนอื่นใช้
- ถ้า repo เป็น Private: ในแอปเลือก Share > Make this app public หรือ App settings > Sharing > This app is public and searchable
- ตรวจในหน้าต่าง Incognito ว่าเข้าเว็บไซต์ได้โดยไม่ต้องเข้าสู่ระบบ
- คัดลอก URL ที่ Streamlit ให้จริงและส่งให้อาจารย์/เพื่อน
- อย่าใช้ localhost:8506 เป็น URL สาธารณะ และอย่าแชร์ path ใน GitHub เป็นลิงก์เข้าโปรแกรม

## 4. หลังเปิดแล้ว
ทดสอบกลุ่ม 3, เปลี่ยนกลุ่ม, General (SI/US), ดาวน์โหลด PDF 2 หน้า/Word และตรวจสอบผลกับ V4.1 บนเครื่อง.
บันทึก JSON และผลรายงานลงเครื่องก่อนปิด เพราะ session อาจหมดอายุ; บริการฟรีมีโควตาและอาจพักแอป.
โปรแกรมสำหรับการศึกษา ไม่ใช่เอกสารรับรองแบบก่อสร้าง; ตรวจมาตรฐานและสมมติฐานตามโจทย์จริง.
ฉบับนี้ยังไม่ได้ deploy ไปยังบัญชี Streamlit จริง; ทดสอบ runtime ใน sandbox แยก.

เอกสารทางการ:
- https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app
