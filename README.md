# JFET / FET Bias & Q-Point Analyzer (ENG29 2121)

โปรเจกต์เดี่ยวต่อยอดจาก Lab 5 (JFET) เป็น **Lab 06: FET Bias & Q-Point Analyzer** สำหรับวิเคราะห์ DC Bias และหาจุดทำงาน Q-point ของทรานซิสเตอร์ FET (N-channel) ตามหลักการ Engineering Electronics

## ครอบคลุมตามโจทย์ Lab 06
- อุปกรณ์: **JFET, d-MOSFET, e-MOSFET**
- Bias: **Fixed Bias, Self-Bias, Voltage-Divider Bias, Drain-to-Gate Feedback Bias**
- กรณีที่รองรับครบ: **EE01–EE09**
- ผลลัพธ์: IDQ, VGSQ, VDSQ, VG, VS, VD + Operating Status/Warning
- กราฟ: **Transfer Characteristic + Bias Relation + Q** และ **DC Drain Load Line + Q**
- มี Parameter Study (ปรับค่าแล้ว Q/กราฟเปลี่ยน) และตรวจ Model Validity (Cutoff / Operating Region ไม่ผ่าน / Input Invalid)

## วิธีเปิดใช้งาน (Web UI)
**วิธีที่ 1 (แนะนำ):** เปิดไฟล์ web/index.html ด้วยเบราว์เซอร์ (ดับเบิลคลิกได้เลย)  
ไม่ต้องติดตั้ง server และไม่ต้องติดตั้ง library เพิ่ม

**วิธีที่ 2 (ออนไลน์ — GitHub Pages):** https://pormor1010.github.io/Lab-6-/  
เปิดตรงหน้าแอป: https://pormor1010.github.io/Lab-6-/web/index.html

**วิธีที่ 3 (สำรอง):** https://htmlpreview.github.io/?https://github.com/Pormor1010/Lab-6-/blob/main/web/index.html

## วิธีใช้งานบนเว็บ
1. เลือกกรณี **EE01–EE09**
2. กด "โหลดค่าตัวอย่าง" หรือกรอกพารามิเตอร์เอง (V, kΩ, mA, mA/V²)
3. ระบบจะคำนวณ IDQ, VGSQ, VDSQ, VG, VS, VD และแสดงสถานะโมเดลทันที
4. ดูกราฟ Transfer+Bias intersection และ DC Load Line
5. ใช้ส่วน **Parameter Study** เพื่อกวาดค่า (เช่น RS, VG, VT, VDD) และดูผลต่อ Q-point

## สมการที่ใช้ (สรุป)
- JFET / d-MOSFET (Shockley): ID = IDSS * (1 - VGS/VP)^2
- e-MOSFET (square-law): ID = K * (VGS - VT)^2 เมื่อ VGS > VT (ถ้า VGS <= VT => Cutoff)
- Bias relations:
  - Fixed: VGS = VG (source grounded)
  - Self: VG ≈ 0, VGS = -ID*RS
  - Voltage Divider: VG = VDD*R2/(R1+R2), VGS = VG - ID*RS
  - Drain-to-Gate Feedback (source grounded): VGS ≈ VD = VDD - ID*RD
- DC node/load: VS=ID*RS, VD=VDD-ID*RD, VDS=VDD-ID*(RD+RS)

## การตรวจ Operating Region / Model Validity
- JFET/d-MOSFET (Shockley saturation assumption): ตรวจ VDS >= VGS - VP
- e-MOSFET (saturation assumption): ตรวจ VDS >= VGS - VT เมื่ออุปกรณ์ ON
- JFET N-channel: ไม่ยืนยันกรณี VGS > 0 (นอกขอบเขตโมเดลที่ใช้ในแลบ)
- ถ้าไม่ผ่านเงื่อนไข ระบบจะแสดง warning/status เช่น CUTOFF, OPERATING_REGION_NOT_SATURATED, INPUT_INVALID, NO_PHYSICAL_ROOT และไม่ยืนยันว่าเป็น Q-point ใช้งานได้จริง

## ตัวอย่างค่าตรวจสอบ (จาก Lab 06)
- EE02 JFET Self-Bias: VDD=15,RD=2,RS=1,IDSS=8,VP=-4
- EE03 JFET Divider: VDD=15,RD=1,RS=1,IDSS=8,VP=-4,R1=400,R2=100
- EE04 d-MOSFET Fixed: VDD=15,RD=0.5,RS=0,IDSS=8,VP=-4,VG=+1
- EE06 d-MOSFET Divider: VDD=15,RD=0.5,RS=0.2,IDSS=8,VP=-4,R1=400,R2=100
- EE07 e-MOSFET Fixed: VDD=15,RD=2,RS=0,VT=2,K=1,VG=+4
- EE08 e-MOSFET Divider: VDD=15,RD=2,RS=0.5,VT=2,K=0.5,R1=200,R2=100
- EE09 e-MOSFET Drain Feedback: VDD=12,RD=2,RS=0,VT=2,K=1

> EE01 และ EE05 เป็นกรณีที่โจทย์ให้เลือกค่าที่เหมาะสมเอง (เว็บมี preset ตัวอย่างให้ และสามารถแก้ค่าได้)

## โครงสร้างโปรเจกต์
`
Lab-6-/
├── README.md
├── web/
│   └── index.html        # Web UI หลักสำหรับ Lab 06 (EE01-EE09)
├── src/
│   ├── main.py           # CLI เดิมของ Lab 5 (JFET self-bias/transfer)
│   ├── jfet_model.py     # Shockley model เดิม (Lab 5)
│   ├── self_bias.py      # Self-bias solver เดิม (Lab 5)
│   └── fet_model.py      # โมเดลรวมสำหรับ Lab 06 (JFET/d-MOSFET/e-MOSFET)
├── docs/
│   ├── validation.md     # บันทึกการตรวจสอบ
│   └── ...
└── outputs/
`

## หมายเหตุ
- โปรเจกต์นี้เป็น DC bias ideal-model เพื่อการเรียนรู้เชิงวิเคราะห์ ไม่ใช่ SPICE simulation
- ผลลัพธ์ต้องตีความร่วมกับ operating region และข้อจำกัดของสมการเสมอ


