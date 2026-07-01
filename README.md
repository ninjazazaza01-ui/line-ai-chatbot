# LINE AI Chatbot - ตอบคำถามหุ้น/การเงินด้วย Gemini

บอทนี้จะรับข้อความที่คุณพิมพ์คุยกับ LINE OA "หุ้นนินจา" แล้วส่งไปให้ Google
Gemini ประมวลผล ก่อนตอบกลับเป็นภาษาไทยแบบทันที เหมือนคุยกับ ChatGPT ใน LINE

---

## ขั้นตอนที่ 1: ขอ Gemini API Key (ฟรี)

1. ไปที่ https://aistudio.google.com/apikey แล้ว login ด้วยบัญชี Google
2. กด **"Create API key"**
3. คัดลอก API key เก็บไว้ (จะใช้ในขั้นตอนที่ 4)

---

## ขั้นตอนที่ 2: หา Channel Secret เพิ่ม (นอกจาก Access Token ที่มีอยู่แล้ว)

1. ไปที่ https://developers.line.biz/console/ → เลือก channel "หุ้นนินจา"
2. แท็บ **"Basic settings"** เลื่อนหา **"Channel secret"**
3. คัดลอกเก็บไว้ (คนละตัวกับ Channel Access Token ที่ใช้ในระบบแจ้งเตือนเดิม)

---

## ขั้นตอนที่ 3: สร้าง repo ใหม่บน GitHub

1. สร้าง repo ใหม่ชื่อ เช่น `line-ai-chatbot` (แยกจาก repo แจ้งเตือนหุ้นเดิม)
2. อัปโหลดไฟล์ในโฟลเดอร์นี้ทั้งหมดขึ้น repo (`app.py`, `requirements.txt`)

---

## ขั้นตอนที่ 4: Deploy บน Render (ฟรี)

1. ไปที่ https://render.com แล้วสมัครสมาชิก (สมัครด้วยบัญชี GitHub ได้เลย ง่ายสุด)
2. กด **"New +"** → **"Web Service"**
3. เลือก **"Build and deploy from a Git repository"** แล้วเชื่อมกับ repo
   `line-ai-chatbot` ที่เพิ่งสร้าง
4. ตั้งค่า:
   - **Name**: ตั้งชื่ออะไรก็ได้ เช่น `line-ai-chatbot`
   - **Language/Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Instance Type**: เลือก **Free**
5. เลื่อนลงมาที่ **"Environment Variables"** กด **"Add Environment Variable"**
   เพิ่มทีละตัว 3 ตัว:
   | Key | Value |
   |---|---|
   | `LINE_CHANNEL_SECRET` | (จากขั้นตอนที่ 2) |
   | `LINE_CHANNEL_ACCESS_TOKEN` | (token ตัวเดียวกับที่ใช้ในระบบแจ้งเตือนหุ้น) |
   | `GEMINI_API_KEY` | (จากขั้นตอนที่ 1) |
6. กด **"Create Web Service"** รอ 2-5 นาทีให้ deploy เสร็จ
7. เมื่อเสร็จ จะได้ URL ประมาณ `https://line-ai-chatbot-xxxx.onrender.com`
   **คัดลอก URL นี้เก็บไว้**

---

## ขั้นตอนที่ 5: ตั้งค่า Webhook ใน LINE Developers Console

1. กลับไปที่ LINE Developers Console → channel "หุ้นนินจา" → แท็บ **Messaging API**
2. หาช่อง **"Webhook URL"** ใส่:
   ```
   https://line-ai-chatbot-xxxx.onrender.com/webhook
   ```
   (แทนที่ด้วย URL จริงจาก Render ของคุณ + ต่อท้ายด้วย `/webhook`)
3. กด **"Verify"** เพื่อทดสอบว่าเชื่อมต่อสำเร็จ (ควรขึ้น Success)
4. เปิดสวิตช์ **"Use webhook"** ให้เป็นสีเขียว

---

## ขั้นตอนที่ 6: ปิดโหมดตอบกลับอัตโนมัติแบบเดิม

เพื่อไม่ให้ชนกับบอท AI ตัวใหม่:
1. ไปที่ OA Manager (manager.line.biz) → บัญชี "หุ้นนินจา" → **ตั้งค่า → ตั้งค่าการตอบกลับ**
2. ปิด **"ข้อความตอบกลับอัตโนมัติ"**
3. เปิด **"Webhook"** ให้เป็นสีเขียว (ถ้ายังไม่เปิด)

---

## ขั้นตอนที่ 7: ทดสอบ

เปิดแชท LINE คุยกับ OA "หุ้นนินจา" แล้วลองพิมพ์ถามอะไรก็ได้ เช่น:
- "P/E ratio คืออะไร"
- "หุ้นปันผลกับหุ้นเติบโตต่างกันยังไง"
- "DCA คืออะไร"

รอสักครู่ (ถ้าบอทเพิ่งหลับจาก Render free tier อาจรอ 30-50 วินาทีในข้อความแรก)
ควรมีคำตอบจาก AI ตอบกลับมา

---

## หมายเหตุสำคัญ

- **บอทนี้ไม่ใช่ที่ปรึกษาการลงทุน** คำตอบเป็นข้อมูลทั่วไปเท่านั้น ไม่ควรใช้ตัดสินใจลงทุนโดยไม่ศึกษาเพิ่มเติม
- Render free tier จะ **หลับหลังไม่มีคนใช้ 15 นาที** ทำให้ตอบช้าในข้อความแรกหลังหลับ
  ถ้าอยากให้ตอบเร็วตลอดเวลา ต้องอัปเกรดเป็นแพ็กเกจเสีย
- Gemini API free tier มีโควต้าจำกัดต่อวัน/ต่อนาที ถ้าใช้งานหนักมากอาจเจอ error
  ชั่วคราว (บอทจะตอบว่า "ระบบ AI ขัดข้องชั่วคราว")
- ระบบนี้แยกอิสระจากระบบแจ้งเตือนหุ้นร่วง (repo `stock-line-alert`) ใช้ LINE OA
  เดียวกันได้ แต่ต้องใช้ Channel Access Token ตัวเดียวกัน ส่วน Channel Secret
  เป็นค่าใหม่ที่เพิ่งเอามาใช้ในระบบนี้
