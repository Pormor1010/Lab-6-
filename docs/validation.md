# Validation / Engineering Evidence (Lab 06)

เอกสารนี้สรุปการตรวจสอบความถูกต้องเชิงวิศวกรรมของระบบ **FET Bias & Q-Point Analyzer (EE01-EE09)** โดยเทียบผลจากโปรแกรมกับสมการ DC bias ที่เรียนในวิชา Engineering Electronics

หน่วยที่ใช้ตลอด: VDD, VGS, VDS, VP, VT, VG, VS, VD เป็น **V**, RD, RS, R1, R2, RG เป็น **kΩ**, ID, IDSS, IDQ เป็น **mA**, K เป็น **mA/V²** (จึงใช้ความสัมพันธ์ V = mA * kΩ ได้โดยตรง)

---

## 1) Coverage (EE01–EE09)

ระบบรองรับครบทุกกรณีที่โจทย์กำหนด:

| Case | Device | Bias | สถานะทดสอบ |
|---|---|---|---|
| EE01 | JFET | Fixed Bias | รองรับ (preset ตัวอย่าง: VDD=16,RD=2,RS=0,IDSS=8,VP=-4,VG=-2) |
| EE02 | JFET | Self-Bias | รองรับ (ค่าตามโจทย์) |
| EE03 | JFET | Voltage Divider | รองรับ (ค่าตามโจทย์) |
| EE04 | d-MOSFET | Fixed Bias | รองรับ (ค่าตามโจทย์) |
| EE05 | d-MOSFET | Self-Bias | รองรับ (preset ตัวอย่าง: VDD=15,RD=1.5,RS=0.8,IDSS=10,VP=-4) |
| EE06 | d-MOSFET | Voltage Divider | รองรับ (ค่าตามโจทย์) |
| EE07 | e-MOSFET | Fixed Bias | รองรับ (ค่าตามโจทย์) |
| EE08 | e-MOSFET | Voltage Divider | รองรับ (ค่าตามโจทย์) |
| EE09 | e-MOSFET | Drain-to-Gate Feedback | รองรับ (ค่าตามโจทย์) |

หมายเหตุ: EE01 และ EE05 เป็นกรณีที่โจทย์ให้เลือกค่าที่เหมาะสมเองได้ โดย preset ที่เลือกให้ Q-point อยู่ในช่วง saturation และสมเหตุสมผลทาง DC

---

## 2) Equation Consistency (คำนวณมือเทียบผลโปรแกรม)

### 2.1 JFET Self-Bias (EE02) — Shockley + Self-bias line
Input: VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V

สมการอุปกรณ์ (Shockley, N-channel JFET):
ID = IDSS*(1 - VGS/VP)^2 = 8*(1 - VGS/(-4))^2

สมการ bias (self-bias, VG≈0):
VGS = -ID*RS = -ID*1 = -ID

แก้ร่วมกัน:
ID = 8*(1 - (-ID)/(-4))^2 = 8*(1 - ID/4)^2
ให้ x = ID/4 => 4x = 8*(1-x)^2 => x = 2*(1-2x+x^2) => 2x^2 -5x +2 = 0
ราก: x = 2 หรือ x = 0.5 => ID = 8 mA หรือ ID = 2 mA

เลือก physical root:
- ID=8 mA => VGS=-8 V แต่ VP=-4 V (หลุดช่วงใช้งาน Shockley ของ JFET) ไม่ใช้
- ID=2 mA => VGS=-2 V อยู่ในช่วง VP <= VGS <= 0 ใช้ได้

คำนวณโหนด:
VS = ID*RS = 2*1 = 2 V
VD = VDD - ID*RD = 15 - 2*2 = 11 V
VDS = VD-VS = 9 V (หรือ 15-2*(2+1)=9 V)

ตรวจ saturation (JFET Shockley assumption): VDS >= VGS-VP ?
9 >= -2 - (-4) = 2 => **ผ่าน**

**ผลโปรแกรม (ตรง):** IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, VG=0 V, VS=2 V, VD=11 V, Status=VALID_SATURATION_Q_POINT

### 2.2 d-MOSFET Fixed Bias (EE04) — Shockley with positive VGS
Input: VDD=15 V, RD=0.5 kΩ, RS=0, IDSS=8 mA, VP=-4 V, VG=+1 V

Fixed bias, source grounded:
VGS = VG = +1 V (d-MOSFET อนุญาต VGS บวกได้ในขอบเขตโมเดล)

ID = IDSS*(1 - VGS/VP)^2 = 8*(1 - 1/(-4))^2 = 8*(1 + 0.25)^2 = 8*(1.5625) = 12.5 mA

VS=0 V, VD = VDD - ID*RD = 15 - 12.5*0.5 = 15 - 6.25 = 8.75 V, VDS=8.75 V

ตรวจ saturation: VDS >= VGS-VP ?
8.75 >= 1 - (-4) = 5 => **ผ่าน**

**ผลโปรแกรม (ตรง):** IDQ=12.5 mA, VGSQ=1 V, VDSQ=8.75 V, VG=1 V, VS=0 V, VD=8.75 V, Status=VALID_SATURATION_Q_POINT

### 2.3 e-MOSFET Fixed Bias (EE07) — Square-law + threshold
Input: VDD=15 V, RD=2 kΩ, RS=0, VT=2 V, K=1 mA/V², VG=+4 V

VGS = VG = 4 V > VT = 2 V => อุปกรณ์ ON

ID = K*(VGS-VT)^2 = 1*(4-2)^2 = 1*4 = 4 mA

VS=0 V, VD = VDD - ID*RD = 15 - 4*2 = 7 V, VDS=7 V

ตรวจ saturation: VDS >= VGS-VT ?
7 >= 4-2 = 2 => **ผ่าน**

**ผลโปรแกรม (ตรง):** IDQ=4 mA, VGSQ=4 V, VDSQ=7 V, VG=4 V, VS=0 V, VD=7 V, Status=VALID_SATURATION_Q_POINT

### 2.4 e-MOSFET Drain-Feedback Bias (EE09) — Feedback relation
Input: VDD=12 V, RD=2 kΩ, RS=0, VT=2 V, K=1 mA/V², gate ต่อ drain ผ่าน RG (IG≈0)

ความสัมพันธ์ feedback: VGS = VD = VDD - ID*RD = 12 - 2*ID

สมการอุปกรณ์: ID = K*(VGS-VT)^2 = 1*(VGS-2)^2

แทน ID = (12-VGS)/2:
(12-VGS)/2 = (VGS-2)^2
12-VGS = 2*(VGS^2 -4VGS +4) = 2VGS^2 -8VGS +8
2VGS^2 -7VGS -4 = 0

ราก: VGS = (7 ± sqrt(49 + 32))/4 = (7 ± 9)/4 => VGS=4 V หรือ VGS=-0.5 V

เลือก physical root:
- VGS=4 V > VT => ID=1*(2)^2=4 mA, VD=12-8=4 V สอดคล้องกับ VGS=VD
- VGS=-0.5 V <= VT ไม่ใช่ ON root ของสมการนี้ (cutoff solution คนละเงื่อนไข)

ตรวจ saturation: VDS = 4 V >= VGS-VT = 2 V => **ผ่าน**

**ผลโปรแกรม (ตรง):** IDQ=4 mA, VGSQ=4 V, VDSQ=4 V, VG=4 V (≈VD), VS=0 V, VD=4 V, Status=VALID_SATURATION_Q_POINT

---

## 3) Graphical Q-point Check

บน Web UI แต่ละกรณีแสดง:
- กราฟ A (Transfer + Bias): จุดตัดของ Transfer curve กับ Bias relation ให้ VGSQ, IDQ เดียวกับผลคำนวณ
- กราฟ B (DC Load Line): จุด Q(VDSQ, IDQ) อยู่บนเส้นโหลด ID=(VDD-VDS)/(RD+RS) ตรงกับค่าที่คำนวณ

ตัวอย่างที่ตรวจ: EE02 ให้จุดตัดที่ (-2 V, 2 mA) และ load-line point ที่ (9 V, 2 mA); EE09 ให้ (4 V, 4 mA) และ (4 V, 4 mA) ตามลำดับ.

---

## 4) Parameter Study / Sensitivity

ตัวอย่างการปรับค่าบนเว็บ (ส่วน Parameter Study):

- **EE02 เปลี่ยน RS**: เมื่อ RS เพิ่มขึ้น เส้น self-bias (ID = -VGS/RS) มีความชันลดลง ทำให้จุดตัดกับ Shockley curve เลื่อนลง => IDQ ลดลงและ |VGSQ| เปลี่ยนตาม
- **EE07 เปลี่ยน VG**: เมื่อ VG ลดลง VGS ลดลง ทำให้ IDQ ลดลงตาม square-law; ถ้า VG <= VT ระบบรายงาน CUTOFF
- **EE03/EE08 เปลี่ยน R1,R2**: ค่า VG จาก divider เปลี่ยน ทำให้ bias relation เลื่อนและ Q-point เปลี่ยน
- **EE02 เปลี่ยน VDD**: ถ้า VDD ต่ำมากจน VDS < VGS-VP ระบบรายงาน OPERATING_REGION_NOT_SATURATED (ไม่ยืนยัน Q-point)

---

## 5) Model Limits / Warning Cases

### 5.1 Cutoff (e-MOSFET)
Input: EE07, VDD=15, RD=2, RS=0, VT=2, K=1, VG=1
- VGS=1 V <= VT=2 V => Cutoff
- **ผลโปรแกรม:** Status=CUTOFF, IDQ=0 mA (ไม่ใช้โมเดล square-law ในช่วงปิด)

### 5.2 Operating region not satisfied (JFET self-bias, VDD ต่ำ)
Input: EE02, VDD=6, RD=2, RS=1, IDSS=8, VP=-4
- จุดตัด transfer/bias ยังให้ VGSQ=-2 V, IDQ=2 mA
- แต่ VDS = VDD - IDQ*(RD+RS) = 6 - 2*(3) = 0 V
- เงื่อนไข saturation: VDS >= VGS-VP => 0 >= 2 **ไม่ผ่าน**
- **ผลโปรแกรม:** Status=OPERATING_REGION_NOT_SATURATED พร้อมข้อความเตือนว่าไม่ยืนยันเป็น Q-point ใช้งานได้จริง (ไม่แสดงว่า valid)

### 5.3 Invalid input / invalid model use
- VP >= 0 สำหรับ N-channel Shockley => INPUT_INVALID
- VT <= 0 หรือ K <= 0 สำหรับ e-MOSFET => INPUT_INVALID
- JFET ที่ได้ VGS > 0 => เตือนว่าอยู่นอกขอบเขตโมเดลที่ใช้ (ไม่ยืนยัน)

### 5.4 Cutoff consistency เมื่อมี RS หรือ Divider
เมื่อ ID=0 จะได้ VS=0 จึงต้องมี VGS=VG เสมอ (ไม่ใช่รากทางคณิตศาสตร์ของสมการ ON ที่อยู่นอกช่วง)
- กรณี Shockley (JFET/d-MOSFET): ถ้า VG <= VP ระบบรายงาน CUTOFF ทันทีด้วย IDQ=0, VGSQ=VG, VS=0, VD=VDD, VDS=VDD
  - ตัวอย่าง EE04: VDD=15, RD=0.5, RS=0.5, IDSS=8, VP=-4, VG=-5 => CUTOFF, IDQ=0 mA, VGSQ=-5 V, VDSQ=15 V
- กรณี e-MOSFET: ถ้า VG <= VT (Fixed/Divider) หรือ VDD <= VT (Drain Feedback) ระบบรายงาน CUTOFF ด้วย VGSQ=VG, IDQ=0 mA
  - ตัวอย่าง EE08: VG=0.714 V <= VT=2 V => CUTOFF, IDQ=0 mA, VGSQ=0.7143 V, VDSQ=15 V
- หาก VG > VP (หรือ VG > VT) แต่จุดตัด ON ไม่ผ่าน saturation ระบบจะรายงาน **OPERATING_REGION_NOT_SATURATED** จากจุดตัดจริง ไม่ไปเลือก CUTOFF จากรากปลอม
  - ตัวอย่าง EE08: ปรับ RD=20 kΩ => IDQ=2 mA, VGSQ=4 V, VDSQ=-26 V พร้อมเตือนว่า Operating Region ไม่ผ่าน

### 5.5 ผลตรวจสอบรอบสุดท้าย (24 กรณี)
เทียบผลระหว่าง `src/fet_model.py` (Python) และ solver ใน `web/index.html` (JavaScript) ครบ EE01–EE09 + การปรับ RS, VDD, VG, R2, RD ทั้งกรณีปกติ/Cutoff/Region ไม่ผ่าน/Input Invalid ผล IDQ, VGSQ, VDSQ, VG, VS, VD และ Operating Status ตรงกันทุกกรณี ไม่มี JavaScript error และไม่มีค่า NaN บนหน้าเว็บ

---

## 6) สรุป
ผลลัพธ์จากเว็บแอปสอดคล้องกับสมการที่คำนวณมือสำหรับกรณีตัวอย่าง JFET/d-MOSFET/e-MOSFET และสามารถแสดงกรณี cutoff/region-not-satisfied ได้อย่างถูกต้องตามหลักการ Engineering Electronics
