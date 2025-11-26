import os
import json
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# بيانات البكسل ورمز الوصول
PIXEL_ID = 'D4JKKSJC77U4IAHDM710'
ACCESS_TOKEN = 'd51bc1505f28366a582c955ce98fe2761e1bbfcb'
TIKTOK_API_URL = f'https://business-api.tiktok.com/open_api/v1.3/pixel/track/?pixel_code={PIXEL_ID}'

# دالة لإرسال الحدث إلى TikTok Events API
def send_tiktok_event(event_name, event_data=None):
    """
    يرسل حدثًا إلى TikTok Events API.
    :param event_name: اسم الحدث (مثل InitiateCheckout, Contact)
    :param event_data: بيانات إضافية للحدث (مثل قيمة العملة)
    """
    # بناء حمولة (Payload) الحدث
    payload = {
        "event": event_name,
        "event_id": os.urandom(16).hex(), # معرف فريد للحدث
        "timestamp": int(request.json.get('timestamp', 0)), # استخدام الطابع الزمني المرسل من العميل
        "context": {
            "ip": request.remote_addr,
            "user_agent": request.headers.get('User-Agent'),
            "page": {
                "url": request.json.get('page_url')
            },
            "user": {
                # يمكن إضافة المزيد من بيانات المستخدم هنا إذا كانت متوفرة
                # مثل external_id, phone_number, email
            }
        },
        "properties": event_data if event_data else {},
        "event_source": "server",
        "event_source_id": PIXEL_ID,
    }

    # تجميع البيانات في قائمة الأحداث
    data = {
        "event": event_name,
        "event_id": payload["event_id"],
        "timestamp": payload["timestamp"],
        "context": payload["context"],
        "properties": payload["properties"],
        "event_source": payload["event_source"],
        "event_source_id": payload["event_source_id"],
    }

    headers = {
        'Access-Token': ACCESS_TOKEN,
        'Content-Type': 'application/json'
    }

    # إرسال الطلب إلى TikTok
    try:
        response = requests.post(
            TIKTOK_API_URL,
            headers=headers,
            json={"batch": [data]}
        )
        response.raise_for_status() # إثارة خطأ لحالات 4xx/5xx
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error sending event to TikTok: {e}")
        return {"error": str(e)}

# نقطة نهاية (Endpoint) لاستقبال حدث الضغط على المتجر (InitiateCheckout)
@app.route('/track/initiate_checkout', methods=['POST'])
def track_initiate_checkout():
    # قيمة المنتج هي 20 يورو كما في صفحة HTML
    event_data = {
        "value": 20.00,
        "currency": "EUR",
        "content_type": "product",
        "content_id": "AI_SUBSCRIPTION_YEARLY"
    }
    tiktok_response = send_tiktok_event("InitiateCheckout", event_data)
    return jsonify({"status": "success", "tiktok_response": tiktok_response})

# نقطة نهاية لاستقبال حدث الضغط على الواتساب (Contact)
@app.route('/track/contact', methods=['POST'])
def track_contact():
    tiktok_response = send_tiktok_event("Contact")
    return jsonify({"status": "success", "tiktok_response": tiktok_response})

# نقطة نهاية لتحسين تتبع الشراء (Purchase) - يمكن استدعاؤها بعد إتمام عملية الدفع
@app.route('/track/purchase', methods=['POST'])
def track_purchase():
    # يجب أن يتم استدعاء هذا الحدث من نظام الدفع الخاص بك بعد إتمام الشراء
    # هنا نفترض بيانات افتراضية لغرض التحسين
    event_data = {
        "value": 20.00,
        "currency": "EUR",
        "content_type": "product",
        "content_id": "AI_SUBSCRIPTION_YEARLY",
        "num_items": 1
    }
    tiktok_response = send_tiktok_event("Purchase", event_data)
    return jsonify({"status": "success", "tiktok_response": tiktok_response})

# تطبيق CORS يدويًا
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

if __name__ == '__main__':
    # تشغيل الخادم على المنفذ 5000
    app.run(host='0.0.0.0', port=5000)
