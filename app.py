#!/usr/bin/env python3
"""
LINE AI Chatbot - ตอบคำถามทั่วไปเกี่ยวกับหุ้น/การเงิน ด้วย Google Gemini
--------------------------------------------------------------------------
รับข้อความจากผู้ใช้ผ่าน LINE Webhook -> ส่งให้ Gemini ประมวลผล -> ตอบกลับ

Environment variables ที่ต้องตั้งค่า:
- LINE_CHANNEL_SECRET       (จาก LINE Developers Console แท็บ "Basic settings")
- LINE_CHANNEL_ACCESS_TOKEN (จาก LINE Developers Console แท็บ "Messaging API")
- GEMINI_API_KEY            (จาก https://aistudio.google.com/apikey)
"""

import hashlib
import hmac
import base64
import os
import json

from flask import Flask, request, abort
import requests

app = Flask(__name__)

LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

LINE_REPLY_URL = "https://api.line.me/v2/bot/message/reply"
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-flash-latest:generateContent"
)

SYSTEM_PROMPT = (
    "คุณเป็นผู้ช่วยตอบคำถามทั่วไปเกี่ยวกับหุ้นและการเงินในแชท LINE "
    "ตอบเป็นภาษาไทย กระชับ เข้าใจง่าย ไม่เกิน 5-6 บรรทัด "
    "คุณไม่ใช่ที่ปรึกษาการลงทุนที่มีใบอนุญาต ห้ามฟันธงแนะนำซื้อ/ขายหุ้นตัวใดตัวหนึ่งแบบเจาะจง "
    "ให้ข้อมูลเชิงข้อเท็จจริงและมุมมองรอบด้านแทน หากคำถามเกี่ยวกับการตัดสินใจลงทุนที่มีความเสี่ยงสูง "
    "ให้แนะนำให้ปรึกษาผู้เชี่ยวชาญที่มีใบอนุญาตเพิ่มเติมด้วย"
)


def verify_signature(body: bytes, signature: str) -> bool:
    if not LINE_CHANNEL_SECRET:
        return False
    hash_ = hmac.new(LINE_CHANNEL_SECRET.encode("utf-8"), body, hashlib.sha256).digest()
    expected_signature = base64.b64encode(hash_).decode("utf-8")
    return hmac.compare_digest(expected_signature, signature)


def ask_gemini(user_text: str) -> str:
    if not GEMINI_API_KEY:
        return "ยังไม่ได้ตั้งค่า GEMINI_API_KEY บนเซิร์ฟเวอร์ครับ"

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
    }
    try:
        resp = requests.post(
            f"{GEMINI_URL}?key={GEMINI_API_KEY}",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=50,
        )
        data = resp.json()

        if "candidates" not in data:
            # ปริ๊นท์รายละเอียดเต็มๆ ออก log เพื่อดูสาเหตุจริง
            print(f"!! Gemini ตอบกลับผิดปกติ (status {resp.status_code}): {data}")
            return "ขอโทษครับ ระบบ AI ไม่สามารถตอบคำถามนี้ได้ตอนนี้ ลองถามใหม่อีกครั้งนะครับ"

        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    except requests.exceptions.Timeout:
        print("!! เรียก Gemini timeout (เกิน 50 วินาที)")
        return "ขอโทษครับ ระบบ AI ตอบช้ากว่าปกติ ลองถามใหม่อีกครั้งนะครับ"
    except Exception as e:
        print(f"!! เรียก Gemini ไม่สำเร็จ: {e}")
        return "ขอโทษครับ ตอนนี้ระบบ AI ขัดข้องชั่วคราว ลองใหม่อีกครั้งนะครับ"


def reply_to_line(reply_token: str, text: str):
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
    }
    payload = {
        "replyToken": reply_token,
        "messages": [{"type": "text", "text": text}],
    }
    resp = requests.post(LINE_REPLY_URL, headers=headers, json=payload, timeout=15)
    if resp.status_code != 200:
        print(f"!! ตอบกลับ LINE ไม่สำเร็จ ({resp.status_code}): {resp.text}")


@app.route("/webhook", methods=["POST"])
def webhook():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data()

    if not verify_signature(body, signature):
        abort(400)

    events = json.loads(body).get("events", [])
    for event in events:
        if event.get("type") == "message" and event["message"].get("type") == "text":
            user_text = event["message"]["text"]
            reply_token = event["replyToken"]
            answer = ask_gemini(user_text)
            reply_to_line(reply_token, answer)

    return "OK", 200


@app.route("/", methods=["GET"])
def health_check():
    return "LINE AI chatbot is running", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
