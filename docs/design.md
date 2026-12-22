# Design (Lab 05 - N-channel JFET Analyzer)

## 1. Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือช่วยคำนวณและตรวจสอบคำตอบของวงจร N-channel JFET แบบ DC โดยเฉพาะ Transfer characteristic (Shockley) และจุดทำงาน Self-bias Q-point ซึ่งการคำนวณมือมีหลายขั้นและเสี่ยงผิดพลาดเรื่องหน่วยและการเลือกคำตอบที่อยู่นอกช่วงทางฟิสิกส์

โปรแกรมนี้รับพารามิเตอร์ JFET และวงจร self-bias แล้วคำนวณกราฟ/ค่าจุดทำงานพร้อมแสดงหน่วยชัดเจน และแจ้งเตือนเมื่ออินพุตหรือผลลัพธ์อยู่นอกช่วงที่แบบจำลอง Shockley ใช้ได้ เพื่อให้ผู้ใช้ตรวจสอบผลได้อย่างมีหลักฐาน

## 2. Scope
- **In scope:** N-channel JFET, DC transfer characteristic, DC self-bias (Shockley model), Python CLI + plot
- **Out of scope:** AC analysis, MOSFET/BJT, SPICE/ngspice, transient analysis, web framework/server (Flask/Django)
- **Optional demo:** static `web/index.html` (single file, ไม่ใช้ server/library ภายนอก) เปิดเป็นไฟล์ในเครื่องได้ เพื่อสาธิตผลลัพธ์เดียวกับ CLI

## 3. Functional Requirements (FR)
- **FR-01 (Transfer calculation):** ระบบต้องรับ `IDSS (mA)` และ `VP (V, negative)` และคำนวณค่า `ID (mA)` จากสมการ Shockley `ID = IDSS*(1-VGS/VP)^2` สำหรับช่วง `VP <= VGS <= 0`
- **FR-02 (Transfer plot/data):** ระบบต้องสร้างชุดข้อมูลกราฟ Transfer (`VGS` vs `ID`) และบันทึกกราฟเป็นไฟล์ PNG พร้อมแกนและหน่วย (`VGS (V)`, `ID (mA)`)
- **FR-03 (Self-bias Q-point):** ระบบต้องรับ `VDD (V), RD (kOhm), RS (kOhm), IDSS (mA), VP (V)` แล้วคำนวณ `IDQ, VGSQ, VDS` โดยใช้ `VGS = -ID*RS` และแสดงสถานะผลลัพธ์
- **FR-04 (Validation/Warning):** ระบบต้องตรวจพารามิเตอร์และช่วงโมเดล และแสดง Error/Warning เมื่อค่านอกช่วง (เช่น `VP >= 0`, `VGS > 0`, ไม่ผ่านเงื่อนไข saturation)

## 4. Non-functional Requirements (NFR)
- **NFR-01 (Unit clarity):** ทุกอินพุต/เอาต์พุตต้องระบุหน่วยชัดเจน และใช้ชุดหน่วยสอดคล้องกัน (mA, kOhm, V)
- **NFR-02 (Reproducibility):** ผู้ใช้สามารถรันคำสั่งเดิมซ้ำและได้ผลลัพธ์แบบเดียวกัน โดยมีคำสั่งรันระบุใน README
- **NFR-03 (Safe failure):** เมื่ออินพุตผิดหรือโมเดลไม่ครอบคลุม โปรแกรมต้องไม่แสดงผลว่าเป็น Q-point ที่เชื่อถือได้โดยไม่มีคำเตือน

## 5. Input / Output Contract
### Inputs
| Name | Meaning | Unit | Valid range / rule |
|---|---|---:|---|
| IDSS | Drain saturation current | mA | > 0 |
| VP | Pinch-off voltage (VGS(off)) | V | < 0 (N-channel convention) |
| VGS | Gate-source voltage (transfer point) | V | `VP <= VGS <= 0` for Shockley; `VGS<=VP` cutoff; `VGS>0` out of scope |
| VDD | Supply voltage | V | > 0 |
| RD | Drain resistor | kOhm | >= 0 |
| RS | Source resistor | kOhm | > 0 (self-bias) |

### Outputs
- Transfer: ค่า `ID (mA)` ต่อ `VGS (V)`, ตารางจุดตัวอย่าง, กราฟ PNG
- Self-bias: `IDQ (mA), VGSQ (V), VS (V), VD (V), VDS (V)`, สถานะ (`valid`/`warning`), ข้อความตรวจสอบ
- Error/Warning: ข้อความเมื่อ parameter ผิดหรือเงื่อนไขโมเดลไม่ครอบคลุม

## 6. Acceptance Criteria
- **AC-01:** เมื่อ `IDSS=8 mA, VP=-4 V, VGS=0 V` โปรแกรมต้องให้ `ID = 8 mA`
- **AC-02:** เมื่อ `IDSS=8 mA, VP=-4 V, VGS=-4 V` โปรแกรมต้องให้ `ID = 0 mA` (cutoff boundary)
- **AC-03:** เมื่อ `IDSS=8 mA, VP=-4 V, VGS=-2 V` โปรแกรมต้องให้ `ID = 2 mA` (Shockley)
- **AC-04:** เมื่อ `VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V` โปรแกรมต้องได้ Q-point ที่สอดคล้องกับ `VGS = -ID*RS` และรายงานสถานะการตรวจช่วง
- **AC-05:** เมื่อเปลี่ยนจาก AC-04 เป็น `VDD=6 V` (ค่าอื่นคงเดิม) โปรแกรมต้องตรวจเงื่อนไข `VDS >= VGS-VP` และแสดง Warning หากไม่ผ่าน
- **AC-06:** เมื่อ `VP >= 0` หรือ `VGS > 0` โปรแกรมต้องปฏิเสธ/แจ้งว่าอยู่นอกขอบเขตโมเดล ไม่คำนวณเป็นผลปกติ

## 7. Architecture / Data Flow
```mermaid
flowchart LR
    A[User Input\nIDSS,VP,VGS,VDD,RD,RS] --> B[Validate\nunits/ranges/model scope]
    B -->|invalid| E[Error / Warning Message]
    B -->|valid| C1[Transfer Model\nShockley ID(VGS)]
    B -->|valid| C2[Self-Bias Solver\nbisection: VGS=-ID*RS]
    C1 --> D[Results\nTable + Plot PNG]
    C2 --> F[Q-point + Region Checks\nVDS >= VGS-VP?]
    F --> D
    F -->|not satisfied| E
    D --> G[Student Verification\nmanual equations + cases]
```

### Module responsibilities
- `src/jfet_model.py`: validate parameters, classify VGS region, compute Shockley ID, generate transfer curve points
- `src/self_bias.py`: solve self-bias Q-point (bisection), compute VDS/region checks, format report
- `src/main.py`: CLI commands (`transfer`, `self-bias`, `plot`) and user-facing output

## 8. Design Decision
Design reviewed and approved by me. I chose a small CLI + separate model/solver modules because it matches the lab scope (no web/UI required), makes manual verification easy, and keeps transfer calculation and self-bias solving testable independently.

ส่วน `web/index.html` เป็น demo เสริมแบบ static ล้วน (ไม่ใช้ server หรือ library ภายนอก) ใช้สมการและเงื่อนไขเดียวกับ `src/` เพื่อให้ตรวจผลเทียบกันได้ — ไม่ได้แทนที่ CLI ซึ่งเป็น deliverable หลัก
