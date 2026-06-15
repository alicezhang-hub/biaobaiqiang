r"""
向 Supabase 灌 20 条帖子（覆盖各种类型/场景/情绪）。
仅追加，不清空数据。
执行：.\venv\Scripts\python.exe -X utf8 -u seed_20_posts.py
"""
import sys, os, uuid, random, json, subprocess
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database import _build_client  # noqa


def _now():
    return datetime.now()


def _iso(dt):
    return dt.isoformat()


# 20 条种子帖子：覆盖 7 种 type
SAMPLE_20 = [
    # ===== confession 表白 (3) =====
    {
        "type": "confession",
        "tags": ["表白", "暗恋", "图书馆"],
        "content": "上学期在图书馆三楼自习的时候注意到一个女生，总在靠窗的位置，戴着白色耳机，看书的样子特别安静。我默默观察了一学期没敢搭话，这学期她好像没来，我有点失落。请问那位戴白色耳机、扎马尾的女生，你还在吗？",
        "is_anonymous": True, "like_count": 87,
        "author_idx": 1,
    },
    {
        "type": "confession",
        "tags": ["表白", "心动"],
        "content": "表白咱们学院篮球队7号！上周三比赛你投进绝杀三分的那一刻，我整个人都愣住了。后来才知道你是大二新传学院的，阳光开朗，打球的样子太帅了。能不能认识一下呀~",
        "is_anonymous": False, "like_count": 56,
        "author_idx": 2,
    },
    {
        "type": "confession",
        "tags": ["表白", "结局"],
        "content": "结果汇报：在表白墙认识的那个男生上周跟我表白了！我们决定在一起了，谢谢表白墙这个平台。",
        "is_anonymous": False, "like_count": 132,
        "author_idx": 3,
    },
    # ===== share 美食/学习/分享 (4) =====
    {
        "type": "share",
        "tags": ["美食", "食堂"],
        "content": "强烈推荐南门小吃街新开的螺蛳粉店！老板给的料超足，加个卤蛋才12块，汤底是那种越煮越香的类型。吃过三次了，每次都要排队。",
        "is_anonymous": False, "like_count": 41,
        "author_idx": 1,
    },
    {
        "type": "share",
        "tags": ["学习", "考研", "干货"],
        "content": "考研数学130+经验分享：1. 张宇1000题做两遍；2. 错题本按题型分类；3. 真题近15年至少刷3遍。核心是计算速度和准确率，不要追新题。",
        "is_anonymous": False, "like_count": 78,
        "author_idx": 2,
    },
    {
        "type": "share",
        "tags": ["学习", "资源", "干货"],
        "content": "分享一个亲测好用的免费论文检索网站：Connected Papers，输入关键词就能生成关联图谱，特别适合找研究方向。",
        "is_anonymous": False, "like_count": 25,
        "author_idx": 0,
    },
    {
        "type": "share",
        "tags": ["美食", "推荐", "甜品"],
        "content": "理工楼后面那家新开的日式甜品店，抹茶千层绝了！环境也安静，适合下午去写论文，人均30左右。",
        "is_anonymous": False, "like_count": 19,
        "author_idx": 3,
    },
    # ===== activity 活动/约伴 (3) =====
    {
        "type": "activity",
        "tags": ["运动", "跑步", "搭子"],
        "content": "下周一开始连续30天晨跑计划，5:30校门口集合，5-7公里，配速6分半左右，男女不限。求监督员+搭子~",
        "is_anonymous": False, "like_count": 22,
        "author_idx": 2,
    },
    {
        "type": "activity",
        "tags": ["活动", "比赛", "组队"],
        "content": "互联网+大赛校内选拔开始报名！我们正在组一个跨学院队伍（计科+经管+艺术），差一个会做 UI/视觉的同学，奖金丰厚感兴趣的私我~",
        "is_anonymous": False, "like_count": 14,
        "author_idx": 1,
    },
    {
        "type": "activity",
        "tags": ["活动", "讲座", "免费"],
        "content": "下周三晚7点图书馆报告厅，知名科幻作家韩松分享《AI时代的人类想象》，免费入场，先到先得，限200人。",
        "is_anonymous": False, "like_count": 38,
        "author_idx": 0,
    },
    # ===== lost 失物招领 (2) =====
    {
        "type": "lost",
        "tags": ["寻物", "校园卡"],
        "content": "昨天在体育馆捡到一张校园卡，名字叫\"张同学\"，卡里还有余额20.5元。请失主私信我认领，确认信息后可约地点归还~",
        "is_anonymous": False, "like_count": 6,
        "author_idx": 3,
    },
    {
        "type": "lost",
        "tags": ["寻物", "钥匙"],
        "content": "急！今早在教学楼C栋3楼丢了一串钥匙（含一个小黄人挂件），对我很重要，麻烦看到的同学联系我，必有重谢！",
        "is_anonymous": False, "like_count": 11,
        "author_idx": 2,
    },
    # ===== rant 吐槽 (2) =====
    {
        "type": "rant",
        "tags": ["吐槽", "考试"],
        "content": "吐槽一下高数老师，上课照着PPT念就算了，下课还拖堂20分钟，谁没吃饭啊？希望教务能听听学生意见。",
        "is_anonymous": True, "like_count": 65,
        "author_idx": 1,
    },
    {
        "type": "rant",
        "tags": ["吐槽", "宿舍"],
        "content": "室友每天晚上12点开外放打游戏到3点，说了三次都不改，宿管也说管不了。真的快崩溃了，这种事除了换宿舍还有别的办法吗？",
        "is_anonymous": True, "like_count": 92,
        "author_idx": 0,
    },
    # ===== chitchat 树洞/闲聊 (2) =====
    {
        "type": "chitchat",
        "tags": ["树洞", "心情"],
        "content": "今天一个人在操场坐了一个小时，看夕阳一点点沉下去。觉得大学的孤独不是没人陪，是没人懂。但这种安静也挺好的。",
        "is_anonymous": True, "like_count": 47,
        "author_idx": 2,
    },
    {
        "type": "chitchat",
        "tags": ["树洞", "感谢"],
        "content": "感谢上周帮我搬行李的那个陌生学长，你说不客气然后跑掉的样子真的好帅！虽然不知道你名字，但这个善意我会记很久。",
        "is_anonymous": True, "like_count": 105,
        "author_idx": 3,
    },
    # ===== secondhand 二手 (2) =====
    {
        "type": "secondhand",
        "tags": ["二手", "教材"],
        "content": "出几本二手教材：《高等数学（同济第七版）》《线性代数》《大学英语综合教程1-3》，原价的3折，有笔记，几乎全新。",
        "is_anonymous": False, "like_count": 8,
        "author_idx": 1,
    },
    {
        "type": "secondhand",
        "tags": ["二手", "数码"],
        "content": "出闲置iPad Air 4 64G wifi版，去年9月购入，配件齐全无磕碰，3200包邮，送原装壳膜。原价4799，现在换新所以出。",
        "is_anonymous": False, "like_count": 13,
        "author_idx": 2,
    },
    # ===== help 求助 (2) =====
    {
        "type": "help",
        "tags": ["求助", "选课"],
        "content": "学长学姐求救！下学期想选机器学习但是听说老师给分很坑，是选张老师还是李老师？两个课容量都还有，求真实评价！",
        "is_anonymous": False, "like_count": 17,
        "author_idx": 0,
    },
    {
        "type": "help",
        "tags": ["求助", "实习"],
        "content": "求一份产品经理的实习简历模板！我是大三学生想暑假投大厂实习，但完全没经验，JD上要求的\"项目经历\"不知道写什么。",
        "is_anonymous": False, "like_count": 9,
        "author_idx": 3,
    },
]


def main():
    db = _build_client()
    print("[INFO] Connected to Supabase")

    # 拿现有用户
    ur = db.table("users").select("id,nickname").execute()
    users = ur.data or []
    if not users:
        print("[ERR] No users, run init_supabase.py first")
        return
    user_ids = [u["id"] for u in users]
    print(f"[INFO] Existing users: {len(users)}")

    # 删旧帖（按 type 区分保留 init_supabase.py 灌的 6 条；这里只清 type='post' 的，保留 type 规范的）
    # 简单做法：直接清掉 type 不在 (confession,share,activity,lost,rant,chitchat,secondhand,help) 的（应该是原来那批"post"）
    # 但保险起见，我们直接在帖子内容里加一个 tag 标记就能区分，本次不做删除，只追加
    # print("[INFO] Cleaning old loose posts...")
    # db.table("posts").delete().eq("type", "post").neq("type", "confession").execute()

    random.seed(42)
    now = _now()
    inserted = 0
    for i, p in enumerate(SAMPLE_20):
        author_id = user_ids[p["author_idx"] % len(user_ids)]
        # 时间错开：最近7天
        ts = now - timedelta(hours=random.randint(2, 168))
        record = {
            "id": str(uuid.uuid4()),
            "author_id": author_id,
            "content": p["content"],
            "type": p["type"],
            "tags": p["tags"],
            "media_urls": [],
            "is_anonymous": p["is_anonymous"],
            "like_count": p["like_count"],
            "comments": [],
            "status": 1,
            "created_at": _iso(ts),
        }
        db.table("posts").insert(record).execute()
        inserted += 1
        print(f"  [{i+1:2d}] {p['type']:10s} ❤️{p['like_count']:3d}  {p['content'][:30]}...")

    # 统计
    cnt = db.table("posts").select("id,type", count="exact").execute()
    print(f"\n[STATS]  total posts now: {len(cnt.data or [])}")
    # 按 type 统计
    by_type = {}
    for r in (cnt.data or []):
        by_type[r["type"]] = by_type.get(r["type"], 0) + 1
    print("[STATS]  by type:")
    for t, n in sorted(by_type.items(), key=lambda x: -x[1]):
        print(f"          {t:12s} {n}")
    print(f"\n[SUCCESS] Inserted {inserted} new posts!")


if __name__ == "__main__":
    main()
