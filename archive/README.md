# เอกสารประกอบฉบับสาธารณะ

คลังสาธารณะเก็บตัวบท หนังสือเวียน คำสั่งและแบบตามกฎหมาย แฟ้ม PDF ใน originals/ เป็นไฟล์จากผู้เผยแพร่ ส่วน pages/ เก็บสำเนาภาพหน้า B38 R45 และ L42 สำหรับตรวจทาน ข้อมูลข้างล่างบันทึกที่มาของการค้นคว้าฉบับเต็ม บางรายการอยู่เฉพาะที่ผู้เผยแพร่

คู่มือ วารสาร งานวิจัยและสำเนาภาพบางชุดให้เปิดจาก [ทะเบียนแหล่งข้อมูล](../outputs/sources.csv) ตามรหัส แยกจากตัวบทที่รวมไว้ที่นี่

[ทะเบียนสำเนา PDF ต้นทาง](references.csv) เก็บลิงก์และ SHA-256 ของไฟล์ที่ใช้วิจัยทั้งหมด ค่า available_in_public_tree เป็น 1 เฉพาะไฟล์ที่แนบใน originals/ ไฟล์บางฉบับมีข้อมูลผู้จัดทำฝังอยู่หรือมีไฟล์แนบ จึงเก็บเฉพาะลิงก์และค่าแฮชในคลังสาธารณะ

```sh
(cd archive/pages && shasum -a 256 -c SHA256SUMS)
(cd archive/originals && shasum -a 256 -c SHA256SUMS)
(cd archive/old-age && shasum -a 256 -c SHA256SUMS)
```

## ไฟล์ที่ดาวน์โหลดจากผู้เผยแพร่

[originals/](originals/) เก็บไฟล์ตามที่เซิร์ฟเวอร์ส่งมา ตัวอย่างเช่น R41 เป็น PDF หนังสือเวียนที่มหาวิทยาลัยขอนแก่นเผยแพร่ ภายในมีภาพราชกิจจานุเบกษาและบัญชีท้าย จึงตรวจตัวบทได้จากหน้า PDF 4–6

| ไฟล์ | เอกสารที่ตรวจ | หน้า | URL |
|---|---|---:|---|
| B38 | กฎกระทรวงฉบับที่ 7 พ.ศ. 2538 สำเนา สปส. | 1 | [URL ตั้งต้น](https://www.sso.go.th/wpr/download/download_by_pool_file/2387) |
| BOT98 | Annual Report 1998 ธปท. | 182 | [URL ตั้งต้น](https://www.bot.or.th/content/dam/bot/documents/en/research-and-publications/reports/others-report/Annual-98.pdf) |
| FPO | รายงาน สศค. การศึกษาภาระทางการคลังจากสวัสดิการทางสังคม | 199 | [URL ปลายทาง](https://www.fpo.go.th/eresearch/getattachment/2dee6891-6e37-4828-bc46-2cc1313ba910/12994.aspx) |
| R41 | หนังสือเวียนกระทรวงการคลังพร้อมกฎกระทรวงฉบับที่ 10 พ.ศ. 2541 | 6 | [URL ปลายทาง](https://personweb.kku.ac.th/e-administration/BackEnd/Program/Manage/view2.php?FILE_ID=122889) |
| R45 | กฎกระทรวงกำหนดอัตราเงินสมทบ พ.ศ. 2545 สำเนา สปส. | 3 | [URL ตั้งต้น](https://www.sso.go.th/wpr/download/download_by_pool_file/2385) |
| SSO45 | คู่มือกองเงินสมทบ สปส. 5/2545 | 54 | [URL ปลายทาง](https://e-cms.rmutl.ac.th/assets/upload/files/2019/12/20191204100751_23748.pdf) |

ตรวจจำนวนหน้าจากไฟล์และตรวจ SHA-256 ด้วย `(cd archive/originals && shasum -a 256 -c SHA256SUMS)` สคริปต์ `python3 archive/fetch.py [source IDs]` แสดง URL หลัง redirect เมื่อดาวน์โหลดไฟล์ใหม่ ตรวจกรอบ PDF และเก็บแยกจากภาพใน `pages/`

URL ของ L33, L37, และ L42 ตอบกลับโดยไม่มีกรอบ PDF ในการดาวน์โหลดตรง ส่วน G42 และ ILO08 ตอบ HTTP 403 รายงาน TDRI ฉบับหอสมุดแห่งชาติติดปัญหาใบรับรองในการดาวน์โหลดตรง

ค้นเลขเอกสารจาก [ดัชนี Open Law Data Thailand](https://huggingface.co/datasets/open-law-data-thailand/soc-ratchakitcha) และดาวน์โหลดจากราชกิจจานุเบกษาโดยตรง ตรวจภาพตัวบทและบัญชีท้ายแล้ว

| รหัส | เล่ม / ตอน / หน้า | จำนวนหน้า PDF |
|---|---|---:|
| [R34](https://ratchakitcha.soc.go.th/documents/1612730.pdf) | 108 / 26 / 53–54 | 3 |
| [D41](https://ratchakitcha.soc.go.th/documents/1694833.pdf) | 115 / 101 ก / 1–2 | 2 |
| [R41C](https://ratchakitcha.soc.go.th/documents/1694845.pdf) | 115 / 101 ก / 35–36 | 3 |
| [R42](https://ratchakitcha.soc.go.th/documents/1708764.pdf) | 116 / 55 ก / 5–6 | 5 |
| [R43](https://ratchakitcha.soc.go.th/documents/612640108813747016.pdf) | 117 / 120 ก / 12–13 | 4 |
| [G33](https://ratchakitcha.soc.go.th/documents/1602688.pdf) | 107 / 161 พิเศษ / 20 | 47 |
| [G37](https://ratchakitcha.soc.go.th/documents/1646981.pdf) | 111 / 63 ก / 7 | 13 |
| [GB38](https://ratchakitcha.soc.go.th/documents/1658076.pdf) | 112 / 13 ก / 21 | 2 |
| [F38](https://ratchakitcha.soc.go.th/documents/1664699.pdf) | 112 / 46 ง / 14 และแบบแนบ | 6 |

## หลักฐานประกอบการตีความ

- [OCS35](https://comment.ocs.go.th/main/download/dlf/pdf/%E0%B9%80%E0%B8%A3%E0%B8%B7%E0%B9%88%E0%B8%AD%E0%B8%87%E0%B9%80%E0%B8%AA%E0%B8%A3%E0%B9%87%E0%B8%88%E0%B8%97%E0%B8%B5%E0%B9%88%20%E0%B9%95%E0%B9%94%E0%B9%96-%E0%B9%92%E0%B9%95%E0%B9%93%E0%B9%95#page=4) ความเห็นกฤษฎีกา 546/2535 รวม 6 หน้า ดูคำถามหน้า 1 และคำตอบหน้า 4
- [NSO57](https://infocenter.oic.go.th/FILEWEB/CABINFOCENTER3/DRAWER071/GENERAL/DATA0000/00000111.PDF#page=92) คู่มือสำรวจ สสช. 100 หน้า เฉพาะข้อมูลการเริ่มหักปี 2534
- [SSO68H](https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/101c69ea7211314fec4a2780d8af6157.pdf#page=7) วารสาร สปส. 24 หน้า ทบทวนวันเริ่มสองกรณี

- [RF38](originals/RF38.pdf) ระเบียบขอคืนเงินสมทบ 6 หน้า ดูแบบคำขอหน้า 3
- [F42](originals/F42.pdf) ประกาศแก้แบบนำส่ง 5 หน้า ดูวันเริ่มใช้หน้า 1 และ สปส.1-10 หน้า 2–3

## เอกสารเพิ่มเติมถึง ธ.ค. 2569

รายชื่อไฟล์ทั้งหมดอยู่ใน [SHA256SUMS](originals/SHA256SUMS) ชื่อก่อน .pdf ตรงกับ [ทะเบียนแหล่งข้อมูล](../outputs/sources.csv) รัน python3 archive/fetch.py โดยไม่ระบุรหัสเพื่อดึงเฉพาะรายการในทะเบียนแฮช แล้วตรวจ SHA-256 ซ้ำ ไฟล์สแกนจากจุฬาฯ อาจมีลายน้ำวันดาวน์โหลดต่างกัน

- CU42A และ CU42B เก็บบท 2 กับส่วนท้ายจาก [Chula Digiverse](https://digiverse.chula.ac.th/Info/item/dc:47203) ตามไฟล์แยกของคลัง
- U46 ใช้สำเนา สปส. เนื่องจาก URL ราชกิจจาฯ หมายเลข 134283 ที่ดัชนีผูกกับปี 2546 กลับเปิดเอกสารพิทักษ์ทรัพย์ปี 2569 จึงตัดไฟล์นั้นออก
- ดู [แบบนำส่ง ประกาศขยายเวลา และพื้นที่ลดหย่อน](../docs/filing-review.md) และเลขหน้าที่ตรวจในทะเบียนแหล่งข้อมูล

## ติดตามเอกสารอบรมและแฟ้มอุบลราชธานี

- [SWU45](https://ir.swu.ac.th/server/api/core/bitstreams/8611d5b0-8c8e-4f99-b276-63886d09c1cc/content#page=23) กิตติพร รอดรุ่งเรือง (2545) สารนิพนธ์ มศว. 98 หน้า [ระเบียนถาวร](https://hdl.handle.net/20.500.14740/32876) เก็บไฟล์เดิมเพื่อการศึกษาและวิจัยตามเงื่อนไขของคลัง อ้างที่มา ไม่ดัดแปลงหรือใช้เชิงพาณิชย์
- [NAT35](catalog/NAT35.json) เก็บคำค้นและระเบียนจากหอจดหมายเหตุแห่งชาติสำหรับตรวจซ้ำ ใช้ POST ส่งเนื้อหาใน q ไปที่ endpoint รายการใน items เป็นข้อมูลระดับแฟ้ม ยังไม่มีภาพเอกสาร 31 แผ่น
- [SSO68C](originals/SSO68C.pdf#page=1) ประกาศช่องทางติดต่อ 10 หน้า ใช้ยืนยันที่อยู่รับคำขอเท่านั้น

## วิธีคำนวณสิทธิและข้อพิพาท

[ผลตรวจพร้อมเลขหน้า](../docs/calculation.md) ใช้ ACT58 ฉบับรวมกฤษฎีกาและ G58 แก้ไขปี 2558 สำหรับตรวจบทปัจจุบันของประเด็นที่เกี่ยวข้อง เก็บ ACT33 ในทะเบียนสำหรับการอ้างเดิม แยกแหล่งของสูตรออกจากผู้มีอำนาจดังนี้

- D41 และ SSO62 หน้า PDF 12 วันเริ่มเก็บและนับชราภาพ B39 ฐานมาตรา 39
- P50 MIN56 P65 P69 สูตรปกติ ขั้นต่ำ ฉบับแก้ไขและบทเปลี่ยนผ่าน LS52 LS55 LS65A LS65B ใช้เฉพาะส่วนเพิ่มบำเหน็จ
- ORG59 OFF68 AP50 LC58 CP58 หน้าที่ คำสั่ง อุทธรณ์และฎีกา อ่านคู่ ACT58 ม.9, 47 ทวิ, 56, 85–88
- J50 J64 J67 เก็บ URL ข้อความคำพิพากษาที่เผยแพร่ซ้ำในทะเบียน ยังไม่มีต้นฉบับ PDF จากศาล
- J64PDF และ J67PDF สำเนาจากผู้เผยแพร่ซ้ำ TOR69 ภาคผนวก ค หน้า 18, 21, 25 และ RSU109 หน้า PDF 125 ใช้ลิงก์และ SHA-256 ใน [ทะเบียน](references.csv)
- P42 และ RET2000–RET2026 ดู [ทะเบียนอัตรา](../data/old-age-returns.csv) รหัส RET2003 ใช้ไฟล์ 2003-02/2003-007456.pdf ใน ZIP ก.พ. 2546 ของ open-law-data-thailand ตรงกับเล่ม 120 ตอนพิเศษ 18 ง หน้า 1 เรียก `python3 archive/fetch.py RET2003` เพื่อดาวน์โหลด ZIP และอ่านเฉพาะสมาชิกหลัง # ใน URL ตรวจไฟล์กับ SHA-256 ในทะเบียน
- TOR69OCT และ TOR69NOV ใช้เทียบ TOR69 หน้า 21–26 ส่วน TFPA67 หน้า PDF 41–50 ใช้[ตรวจเศษปีและการตัดเศษรายปี](../docs/calculation.md#เศษปีและเศษสตางค์ของบำเหน็จ) เทียบ J59 ซึ่งมีเฉพาะข้อความเผยแพร่ซ้ำ ดู URL และ SHA-256 ของ PDF ทั้งสามใน [ทะเบียน](references.csv)
- BIDCANCEL69 BIDDRAFT69 CORE69 AUD64 และ MAN40CORE ใช้ตรวจ[ขอบเขต UAT และหลักฐานการจ่าย](../docs/calculation.md#ผลตรวจ-uat-และยอดจ่ายปัจจุบัน) ดูลิงก์และ SHA-256 ใน [ทะเบียน](references.csv)
