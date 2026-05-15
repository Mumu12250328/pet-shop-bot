# 宠物用品电商 AI 客服 - 小可

基于 Flask + DeepSeek API 的宠物用品电商智能客服系统。左侧可设置商品信息，右侧模拟买家与 AI 客服对话。

## 功能特性

- **产品适配推荐**：根据宠物品种、年龄、体型推荐最合适的商品
- **售后安抚**：共情式处理质量/物流问题
- **议价促单**：引导满减活动而非简单降价
- **养宠知识问答**：内置12款商品、11个宠物品种特征、8条常见FAQ
- **自定义商品**：左侧边栏可填写店铺在售商品信息，实时同步给客服

## 项目结构

```
pet-shop-bot/
├── static/
│   ├── style.css          # 前端样式
│   └── script.js          # 前端交互逻辑
├── templates/
│   └── index.html         # 聊天界面
├── knowledge/
│   └── pet_data.json      # 知识库（品种/商品/FAQ）
├── app.py                 # Flask 后端主程序
├── requirements.txt       # Python 依赖
├── .env.example           # 环境变量模板
├── .gitignore
└── README.md
```

## 快速开始

### 1. 克隆项目

```bash
cd pet-shop-bot
```

### 2. 创建虚拟环境（推荐）

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置 API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的 DeepSeek API Key
# 获取地址：https://platform.deepseek.com/api_keys
```

Windows 用户也可以手动创建 `.env` 文件，内容如下：

```
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
```

或者在终端直接设置环境变量：

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY="sk-xxxxxxxxxxxxxxxx"

# macOS / Linux
export DEEPSEEK_API_KEY="sk-xxxxxxxxxxxxxxxx"
```

### 5. 启动服务

```bash
python app.py
```

浏览器访问 **http://localhost:5000** 即可使用。

## 使用说明

1. **左侧边栏**：可查看知识库中的商品列表，也可在文本框中自定义在售商品信息
2. **快捷提问**：点击预设问题快速发起对话
3. **右侧聊天**：模拟买家输入问题，AI 客服「小可」会自动回复
4. **商品同步**：填写自定义商品信息后点击「同步到客服」按钮生效

## 技术栈

- **后端**：Python Flask
- **AI 模型**：DeepSeek Chat API
- **前端**：原生 HTML/CSS/JS（无框架依赖）
