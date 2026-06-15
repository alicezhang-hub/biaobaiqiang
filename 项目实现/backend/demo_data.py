"""
预设演示数据
为路演准备真实感的示例数据
"""

import uuid
from datetime import datetime, timedelta

SAMPLE_USERS = [
    {
        "id": "user_001",
        "openid": "openid_xiaoming",
        "nickname": "小明",
        "avatar": "/avatars/xiaoming.jpg",
        "gender": 1,
        "bio": "每天都要加油呀！",
        "college": "计算机学院",
        "grade": "2023级"
    },
    {
        "id": "user_002",
        "openid": "openid_xiaohong",
        "nickname": "小红",
        "avatar": "/avatars/xiaohong.jpg",
        "gender": 2,
        "bio": "爱美食爱生活~",
        "college": "经管学院",
        "grade": "2022级"
    },
    {
        "id": "user_003",
        "openid": "openid_xiaoli",
        "nickname": "小李",
        "avatar": "/avatars/xiaoli.jpg",
        "gender": 1,
        "bio": "寻找志同道合的朋友",
        "college": "软件学院",
        "grade": "2024级"
    },
    {
        "id": "user_004",
        "openid": "openid_xiaomei",
        "nickname": "小美",
        "avatar": "/avatars/xiaomei.jpg",
        "gender": 2,
        "bio": "吃喝玩乐爱好者",
        "college": "艺术学院",
        "grade": "2023级"
    }
]

SAMPLE_POSTS = [
    {
        "id": "post_001",
        "author_id": "user_002",
        "content": "今天在食堂发现一个超级好吃的窗口！推荐红烧肉拌饭~ 三楼窗口那个阿姨人特别好，每次都多给一块肉！",
        "type": "share",
        "tags": ["食堂", "美食", "推荐"],
        "like_count": 23,
        "comments": [
            {
                "id": "comment_001",
                "user_id": "user_001",
                "nickname": "小明",
                "content": "真的吗？哪个窗口？我明天去试试！",
                "parent_id": None,
                "created_at": (datetime.now() - timedelta(hours=1)).isoformat()
            },
            {
                "id": "comment_002",
                "user_id": "user_003",
                "nickname": "小李",
                "content": "三楼窗口，记住了！",
                "parent_id": "comment_001",
                "created_at": (datetime.now() - timedelta(minutes=30)).isoformat()
            }
        ],
        "status": 1
    },
    {
        "id": "post_002",
        "author_id": "user_003",
        "content": "图书馆三楼新开的自习室太棒了！空调足、插座多、灯光好，学习效率翻倍！推荐大家都去试试~",
        "type": "share",
        "tags": ["图书馆", "学习", "自习室"],
        "like_count": 15,
        "comments": [
            {
                "id": "comment_003",
                "user_id": "user_004",
                "nickname": "小美",
                "content": "谢谢推荐！周末去占个位置",
                "parent_id": None,
                "created_at": (datetime.now() - timedelta(hours=3)).isoformat()
            }
        ],
        "status": 1
    },
    {
        "id": "post_003",
        "author_id": "user_004",
        "content": "有没有人一起约跑步的？晚上8点操场见，5公里慢跑，男女不限~",
        "type": "activity",
        "tags": ["运动", "跑步", "约伴"],
        "like_count": 8,
        "comments": [],
        "status": 1
    },
    {
        "id": "post_004",
        "author_id": "user_001",
        "content": "表白今天在食堂帮我捡书的同学，谢谢你！穿白色T恤高高瘦瘦的男生，想认识一下~",
        "type": "confession",
        "tags": ["表白", "正能量"],
        "like_count": 45,
        "comments": [
            {
                "id": "comment_004",
                "user_id": "user_002",
                "nickname": "小红",
                "content": "好甜！祝福你们~",
                "parent_id": None,
                "created_at": (datetime.now() - timedelta(hours=5)).isoformat()
            }
        ],
        "status": 1
    },
    {
        "id": "post_005",
        "author_id": "user_002",
        "content": "食堂二楼的麻辣烫真的绝了！食材新鲜，汤底浓郁，老板娘调的小料一绝！强烈推荐",
        "type": "share",
        "tags": ["食堂", "美食", "麻辣烫"],
        "like_count": 31,
        "comments": [],
        "status": 1
    },
    {
        "id": "post_006",
        "author_id": "user_003",
        "content": "哪位同学丢了校园卡？卡上名字是李明，请联系计算机学院2024级物归原主~",
        "type": "lost",
        "tags": ["寻物", "校园卡"],
        "like_count": 2,
        "comments": [
            {
                "id": "comment_005",
                "user_id": "user_001",
                "nickname": "小明",
                "content": "已收到同学的联系信息，已回复",
                "parent_id": None,
                "created_at": (datetime.now() - timedelta(hours=2)).isoformat()
            }
        ],
        "status": 1
    }
]

SAMPLE_MESSAGES = [
    {
        "id": "msg_001",
        "sender_id": "user_001",
        "receiver_id": "user_002",
        "content": "你好呀！看到你在表白墙发的食堂推荐，想问一下红烧肉拌饭具体是哪个窗口呀？",
        "msg_type": "text",
        "is_read": True
    },
    {
        "id": "msg_002",
        "sender_id": "user_002",
        "receiver_id": "user_001",
        "content": "是三楼靠窗的那个窗口！招牌是红色背景写着的，很好找~",
        "msg_type": "text",
        "is_read": True
    }
]

DEMO_QUERIES = [
    {
        "query": "帮我看看有没有好吃的食堂推荐",
        "intent": {
            "intent_type": "query_post",
            "entities": {"keywords": ["食堂", "美食"], "type": "share"},
            "action": "search",
            "confidence": 0.95
        }
    },
    {
        "query": "有没有学习搭子一起自习",
        "intent": {
            "intent_type": "query_post",
            "entities": {"keywords": ["学习", "自习"], "type": "activity"},
            "action": "search",
            "confidence": 0.92
        }
    },
    {
        "query": "看看有没有失物招领",
        "intent": {
            "intent_type": "query_post",
            "entities": {"keywords": ["丢失", "招领"], "type": "lost"},
            "action": "search",
            "confidence": 0.90
        }
    }
]


def seed_database(db):
    """填充演示数据到数据库"""
    from models import User, Post, Like, Message

    print("开始填充演示数据...")

    for user_data in SAMPLE_USERS:
        existing = db.query(User).filter(User.id == user_data["id"]).first()
        if not existing:
            user = User(**user_data)
            db.add(user)
            print(f"  添加用户: {user_data['nickname']}")

    for post_data in SAMPLE_POSTS:
        existing = db.query(Post).filter(Post.id == post_data["id"]).first()
        if not existing:
            post = Post(**post_data)
            db.add(post)
            print(f"  添加帖子: {post_data['content'][:30]}...")

    for msg_data in SAMPLE_MESSAGES:
        existing = db.query(Message).filter(Message.id == msg_data["id"]).first()
        if not existing:
            msg = Message(**msg_data)
            db.add(msg)
            print(f"  添加消息: {msg_data['content'][:20]}...")

    db.commit()
    print("演示数据填充完成！")


def print_demo_info():
    """打印演示信息"""
    print("\n" + "="*60)
    print("🍱 智能校园表白墙 - 演示环境")
    print("="*60)
    print("\n📊 预设数据:")
    print(f"   - 用户: {len(SAMPLE_USERS)} 个")
    print(f"   - 帖子: {len(SAMPLE_POSTS)} 条")
    print(f"   - 消息: {len(SAMPLE_MESSAGES)} 条")

    print("\n🔍 示例AI查询:")
    for i, q in enumerate(DEMO_QUERIES, 1):
        print(f"   {i}. \"{q['query']}\"")

    print("\n🚀 启动命令:")
    print("   cd 项目实现/backend")
    print("   pip install -r requirements.txt")
    print("   python main.py")

    print("\n📡 API地址:")
    print("   http://localhost:8000")
    print("   http://localhost:8000/docs (Swagger文档)")

    print("\n🧪 测试AI工作流:")
    print("   GET /v1/ai/workflow?query=帮我看看有没有好吃的食堂推荐")

    print("\n" + "="*60 + "\n")
