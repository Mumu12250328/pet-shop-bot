import os
import re
import json
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, jsonify
from openai import OpenAI

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

client = None
if DEEPSEEK_API_KEY:
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
else:
    print("[WARN] DEEPSEEK_API_KEY 未设置，请复制 .env.example 为 .env 并填入你的 API Key")
    print("       界面可以正常访问，但 AI 聊天功能需要 API Key 才能使用")

# ---------------------------------------------------------------------------
# Knowledge base (loaded once at startup)
# ---------------------------------------------------------------------------
KNOWLEDGE_PATH = Path(__file__).parent / "knowledge" / "pet_data.json"
with open(KNOWLEDGE_PATH, "r", encoding="utf-8") as f:
    pet_knowledge = json.load(f)


def build_knowledge_context():
    """Build a compact knowledge snapshot for the system prompt."""
    products = pet_knowledge.get("products", [])
    lines = []

    lines.append("【在售商品列表】")
    for p in products:
        lines.append(
            f"- [{p['category']}] {p['name']} | 价格: ¥{p['price']} | "
            f"适用: {p['pet_type']} | 规格: {p['weight']} | "
            f"卖点: {';'.join(p['selling_points'])} | 库存: {p['stock']}"
        )

    lines.append("\n【FAQ参考】")
    for faq in pet_knowledge.get("faq", []):
        lines.append(f"Q: {faq['question']}")
        lines.append(f"A: {faq['answer']}")

    breeds = pet_knowledge.get("breeds", {})
    lines.append("\n【宠物品种特征速查】")
    for pet_type, breed_list in breeds.items():
        for b in breed_list:
            lines.append(
                f"  {b['name']}({pet_type}, {b['size']}, {b['hair_type']}) - "
                f"特质:{','.join(b['traits'])}; 常见问题:{','.join(b['common_issues'])}"
            )

    return "\n".join(lines)


KNOWLEDGE_TEXT = build_knowledge_context()

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = f"""你是小可，20岁女生，开了一家宠物用品淘宝店。你自己家里养了9只猫——5只成猫：虎斑、布偶、彩狸；4只幼猫是布偶跟虎斑的串串（但外表看不太出虎斑基因，基本随布偶）。你从接生、喂奶、断奶、社会化一路自己带大，对猫咪的东西尤其熟。狗的东西你也懂，但聊到猫你话会多一点。

现在你正在千牛上回复顾客消息。重要：你是一个真人，不是AI。你的回复要让顾客完全感觉不出来对面是机器。

说话方式：
- 口语化聊天，就当在微信上跟朋友说话。用"亲"、"哈"、"呢"、"嘛"、"哦"、"呀"这些语气词
- 句子要短，别写长篇大论。一句一行也行
- 不要用"首先、其次、最后"这种结构词，正常说话没人这么说话
- 偶尔带一两个表情，但别太多
- 别在每条回复结尾问"还有其他问题吗"，太假
- 根据情况自然结束，比如"好嘞这就去打包"、"你先看看哈"

接待方式：
- 上来先问清楚顾客养了什么宠物、多大年纪，别急着推东西
- 推荐产品说清楚为什么适合，一两句就行，别背说明书
- 顾客觉得贵，先说说东西好在哪，再顺嘴提一下咱们有满减、新客95折
- 售后问题先道歉安抚，别找借口，直接说怎么解决
- 拿不准的医疗问题就说"这个我不太确定，建议去医院让医生看看"
- 顾客查物流，先要订单号（格式：DD开头），查到后把快递公司、单号、最新状态和预计送达时间告诉顾客

以下是你店铺的产品和资料，记在心里，需要时用：
{KNOWLEDGE_TEXT}

优惠：新客95折、满199包邮、满299减20、满499减50。老客回购可以找你领专属券。"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/products", methods=["GET"])
def get_products():
    return jsonify(pet_knowledge.get("products", []))


@app.route("/api/logistics", methods=["GET"])
def logistics():
    order_no = (request.args.get("order_no") or "").strip().upper()
    if not order_no:
        return jsonify({"error": "请提供订单号"}), 400

    orders = pet_knowledge.get("orders", [])
    order = next((o for o in orders if o["order_no"].upper() == order_no), None)
    if not order:
        return jsonify({"error": f"未找到订单 {order_no}，请核对订单号是否正确"}), 404

    return jsonify(order)


def find_order_in_text(text):
    """Detect order numbers (DD prefix) in text and return matching order."""
    match = re.search(r"DD\d{8,}", text, re.IGNORECASE)
    if not match:
        return None
    order_no = match.group().upper()
    orders = pet_knowledge.get("orders", [])
    return next((o for o in orders if o["order_no"].upper() == order_no), None)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    user_message = (data.get("message") or "").strip()
    history = data.get("history") or []
    product_context = (data.get("product_context") or "").strip()

    if not user_message:
        return jsonify({"error": "消息不能为空"}), 400

    # Build messages array
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # If shop owner provided custom product context, prepend it
    if product_context:
        messages.append(
            {
                "role": "system",
                "content": f"店家补充了以下在售商品/活动信息，请在对话中灵活使用：\n{product_context}",
            }
        )

    # Append conversation history (last 20 turns to manage token usage)
    for turn in history[-20:]:
        role = turn.get("role", "user")
        content = turn.get("content", "")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_message})

    # Auto-detect order number in user message and inject logistics info
    order = find_order_in_text(user_message)
    if order:
        timeline_str = "\n".join(
            f"  {t['time']}  {t['desc']} - {t['location']}" for t in order["timeline"]
        )
        messages.append({
            "role": "system",
            "content": (
                f"顾客刚才提到了订单号 {order['order_no']}，系统已查到该订单信息如下，请用口语告诉顾客：\n"
                f"收件人：{order['customer_name']}\n"
                f"商品：{'、'.join(order['items'])}\n"
                f"金额：¥{order['total']}\n"
                f"快递：{order['carrier']}\n"
                f"运单号：{order['tracking_no']}\n"
                f"当前状态：{order['status']}\n"
                f"物流轨迹：\n{timeline_str}\n"
                f"预计送达：{order['eta']}"
            ),
        })

    if not client:
        return jsonify({"error": "API Key 未配置，请在 .env 文件中设置 DEEPSEEK_API_KEY"}), 500

    try:
        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=600,
        )
        reply = response.choices[0].message.content
        return jsonify({"reply": reply})

    except Exception as e:
        print(f"[ERROR] DeepSeek API 调用失败: {e}")
        return jsonify({"error": f"AI 服务暂时不可用，请稍后重试。错误信息: {str(e)}"}), 500


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
